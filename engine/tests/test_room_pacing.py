"""The room waits for players (AW-399): a briefing holds a phase's timer, a
host-paced phase ignores readiness, and the room view names who it waits for.

Time is a value passed in. Everything is made up, and no model is called.
"""

from __future__ import annotations

from collections.abc import AsyncIterator, Callable
from typing import Any

import pytest
import pytest_asyncio
from pydantic import ValidationError
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from engine.arc.models import ArcDefinition, PhaseDefinition
from engine.db.orm import MiniGameRun
from engine.db.testing import make_sqlite_session_factory
from engine.session import host_seat
from engine.session.phases import (
    RoundError,
    current_phase,
    finish_mini_game_phase,
    freeze_phase,
    host_move_on,
    host_next_page,
    lock_theory,
    mark_ready,
    read_theory_form,
    save_theory_draft,
    thaw_phase,
    tick,
)
from engine.session.room_view import room_view
from engine.telemetry.play_records import stalled_phases, story_unit_visits
from engine.tests.rounds_support import (
    CLOSING_BEATS,
    COMMIT_SECONDS,
    MINI_GAME_SECONDS,
    Seated,
    at,
    closing_phases,
    phased_arc,
    reach_phase,
    seat_session,
    where,
)

BRIEFING = 45
BACKSTOP = 300


@pytest_asyncio.fixture()
async def db() -> AsyncIterator[AsyncSession]:
    engine, factory = await make_sqlite_session_factory()
    try:
        async with factory() as session:
            yield session
    finally:
        await engine.dispose()


def briefed_arc() -> ArcDefinition:
    """The fixture arc with a briefing before beat_one's mini-game and before
    the theory phase, and a host-paced ending."""
    phases = closing_phases()
    finale = phases["finale"]
    assert finale is not None
    finale[0]["briefing_seconds"] = BRIEFING
    for beat in ("finale", *CLOSING_BEATS):
        for phase in phases[beat] or []:
            if phase["kind"] != "commit":
                phase.update(advance="host", seconds=BACKSTOP)
    data = phased_arc(phases=phases, extra_beats=CLOSING_BEATS).model_dump(mode="json")
    beat = next(b for b in data["beats"] if b["beat_id"] == "beat_one")
    game = next(p for p in beat["phases"] if p["kind"] == "mini_game")
    game["briefing_seconds"] = BRIEFING
    return ArcDefinition.model_validate(data)


async def seated_in(
    db: AsyncSession,
    registered: Callable[[ArcDefinition], None],
    beat: str,
    phase: str,
) -> Seated:
    arc = briefed_arc()
    registered(arc)
    seated = await seat_session(db, arc, players=2)
    await tick(db, seated.session_id, at(0))
    await reach_phase(db, seated, beat, phase, at(1))
    return seated


async def state_of(db: AsyncSession, seated: Seated) -> Any:
    state = await current_phase(db, seated.session_id)
    assert state is not None
    return state


async def runs(db: AsyncSession, seated: Seated) -> list[MiniGameRun]:
    result = await db.execute(
        select(MiniGameRun).where(MiniGameRun.session_id == seated.session_id)
    )
    return list(result.scalars().all())


@pytest.mark.parametrize(
    "phase",
    [
        {"kind": "choices", "seconds": 10, "advance": "host"},
        {"kind": "choices", "seconds": 10, "advance": "timed"},
        {"kind": "commit", "seconds": 10, "advance": "timed"},
        {"kind": "mini_game", "seconds": 10, "advance": "timed"},
        {"kind": "reveal", "seconds": 10, "advance": "timed"},
        {"kind": "result", "seconds": 10, "advance": "timed"},
        {"kind": "winner", "seconds": 10, "advance": "timed"},
        {"kind": "scene", "seconds": 10, "briefing_seconds": 5},
        {"kind": "mini_game", "seconds": 10, "briefing_seconds": 0},
    ],
)
def test_pacing_settings_are_refused_where_they_mean_nothing(
    phase: dict[str, Any],
) -> None:
    with pytest.raises(ValidationError):
        PhaseDefinition.model_validate(phase)


@pytest.mark.parametrize("kind", ["scene", "bridge", "recap"])
def test_narration_can_opt_into_timed_advance(kind: str) -> None:
    data: dict[str, Any] = {"kind": kind, "seconds": 10, "advance": "timed"}
    if kind == "recap":
        data["recap"] = {"fallbacks": [{"text": "Good night from the jetty."}]}
    assert PhaseDefinition.model_validate(data).advance == "timed"


async def timed_narration(
    db: AsyncSession, registered: Callable[[ArcDefinition], None], beat: str, kind: str
) -> Seated:
    arc = phased_arc(phases=closing_phases(), extra_beats=CLOSING_BEATS)
    for definition in arc.beats:
        if definition.beat_id == beat:
            assert definition.phases
            for index, phase in enumerate(definition.phases):
                if phase.kind.value == kind:
                    definition.phases[index] = phase.model_copy(
                        update={"advance": "timed", "seconds": 10}
                    )
    registered(arc)
    seated = await seat_session(db, arc, players=2)
    await tick(db, seated.session_id, at(1))
    await reach_phase(db, seated, beat, kind, at(1))
    return seated


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("beat", "kind"),
    [("opening", "scene"), ("opening", "bridge"), ("verdict", "recap")],
)
async def test_timed_narration_does_not_wait_for_players(
    db: AsyncSession, registered, no_model_calls, beat: str, kind: str
) -> None:
    seated = await timed_narration(db, registered, beat, kind)
    state = await state_of(db, seated)
    view = await room_view(db, seated.session_id, at(2))
    assert not view.host_paced
    assert view.deadline_at == at(11)
    assert view.waiting_for == ()
    assert not any(p.ready for p in view.players)

    for participant in seated.participants:
        with pytest.raises(RoundError) as refused:
            await mark_ready(
                db, seated.session_id, participant, at(2), phase_entry=state.entry
            )
        assert refused.value.code == "phase_not_ready_able"

    await tick(db, seated.session_id, at(10))
    assert (await state_of(db, seated)).entry == state.entry
    await tick(db, seated.session_id, at(11))
    after = await state_of(db, seated)
    assert after.entry != state.entry or after.status == "ended"
    visits = await story_unit_visits(db, seated.session_id)
    assert next(v.left_reason for v in visits if v.entry == state.entry) == "time"


@pytest.mark.asyncio
async def test_timed_narration_gets_its_whole_time_again_after_a_pause(
    db: AsyncSession, registered, no_model_calls
) -> None:
    seated = await timed_narration(db, registered, "opening", "scene")
    state = await state_of(db, seated)
    await freeze_phase(db, seated.session_id, at(4))
    await tick(db, seated.session_id, at(30))
    view = await room_view(db, seated.session_id, at(30))
    assert view.phase_entry == state.entry
    assert view.waiting_for == ()
    assert not view.host_paced

    await thaw_phase(db, seated.session_id, at(30))
    assert (await state_of(db, seated)).deadline_at == at(40)
    await tick(db, seated.session_id, at(39))
    assert (await state_of(db, seated)).entry == state.entry
    await tick(db, seated.session_id, at(40))
    assert (await state_of(db, seated)).phase == "bridge"


@pytest.mark.asyncio
@pytest.mark.parametrize(("beat", "kind"), [("truth", "scene"), ("verdict", "recap")])
async def test_open_host_only_narration_keeps_host_paging_when_arc_changes(
    db: AsyncSession, registered, no_model_calls, beat: str, kind: str
) -> None:
    phases = closing_phases()
    beat_phases = phases[beat]
    assert beat_phases is not None
    narration = next(phase for phase in beat_phases if phase["kind"] == kind)
    narration["advance"] = "host_only"
    legacy = phased_arc(phases=phases, extra_beats=CLOSING_BEATS)
    registered(legacy)
    seated = await seat_session(db, legacy, players=2)
    await tick(db, seated.session_id, at(1))
    await reach_phase(db, seated, beat, kind, at(1))
    state = await state_of(db, seated)
    assert state.deadline_at is None and state.remaining_seconds is None
    await host_next_page(
        db, seated.session_id, at(2), phase_entry=state.entry, from_page=0
    )

    narration["advance"] = "timed"
    registered(phased_arc(phases=phases, extra_beats=CLOSING_BEATS))
    await tick(db, seated.session_id, at(1000))
    view = await room_view(db, seated.session_id, at(1000))
    assert view.phase_entry == state.entry and view.host_paced and view.host_page == 1

    _, page = await host_next_page(
        db, seated.session_id, at(1001), phase_entry=state.entry, from_page=1
    )
    assert page == 2
    await host_move_on(db, seated.session_id, at(1002), phase_entry=state.entry)
    visits = await story_unit_visits(db, seated.session_id)
    assert next(v.left_reason for v in visits if v.entry == state.entry) == "host"


@pytest.mark.asyncio
async def test_timed_narration_does_not_consume_a_stale_ready_or_block_host_skip(
    db: AsyncSession, registered, no_model_calls
) -> None:
    seated = await timed_narration(db, registered, "opening", "scene")
    state = await state_of(db, seated)
    participant = seated.participants[0]
    await host_move_on(db, seated.session_id, at(3), phase_entry=state.entry)
    bridge = await mark_ready(
        db, seated.session_id, participant, at(4), phase_entry=state.entry
    )
    assert bridge.phase == "bridge" and bridge.entry != state.entry
    view = await room_view(db, seated.session_id, at(4))
    assert set(view.waiting_for) == {str(p) for p in seated.participants}


@pytest.mark.asyncio
async def test_a_briefing_holds_the_game_until_everyone_is_ready(
    db: AsyncSession, registered, no_model_calls
) -> None:
    seated = await seated_in(db, registered, "beat_one", "mini_game")
    briefing = await state_of(db, seated)
    assert briefing.briefing
    assert not await runs(db, seated), "nothing starts while the rules show"
    # Longer than the mini-game phase itself: only the briefing's clock runs.
    assert (briefing.deadline_at - at(1)).total_seconds() == BRIEFING

    first, second = seated.participants
    await mark_ready(db, seated.session_id, first, at(2), phase_entry=briefing.entry)
    view = await room_view(db, seated.session_id, at(2))
    assert view.briefing == {"game_id": "timer-race", "definition_version": "0.1.0"}
    assert view.waiting_for == (str(second),)
    assert await finish_mini_game_phase(db, seated.session_id, at(2)) is False
    await tick(db, seated.session_id, at(BRIEFING))
    assert (await state_of(db, seated)).entry == briefing.entry

    await mark_ready(db, seated.session_id, second, at(40), phase_entry=briefing.entry)
    game = await state_of(db, seated)
    assert (game.phase, game.briefing) == ("mini_game", False)
    assert game.entry == briefing.entry + 1
    assert (game.deadline_at - at(40)).total_seconds() == MINI_GAME_SECONDS
    assert len(await runs(db, seated)) == 1
    assert (await room_view(db, seated.session_id, at(40))).briefing is None


@pytest.mark.asyncio
@pytest.mark.parametrize("how", ["host", "backstop"])
async def test_the_host_or_the_backstop_ends_a_briefing(
    db: AsyncSession, registered, no_model_calls, how: str
) -> None:
    seated = await seated_in(db, registered, "beat_one", "mini_game")
    if how == "host":
        await host_move_on(db, seated.session_id, at(2))
    else:
        await tick(db, seated.session_id, at(1 + BRIEFING))
    game = await state_of(db, seated)
    assert (game.phase, game.briefing) == ("mini_game", False)
    assert len(await runs(db, seated)) == 1


@pytest.mark.asyncio
async def test_a_paused_briefing_resumes_as_a_briefing(
    db: AsyncSession, registered, no_model_calls
) -> None:
    seated = await seated_in(db, registered, "beat_one", "mini_game")
    entry = (await state_of(db, seated)).entry
    await freeze_phase(db, seated.session_id, at(11))
    await thaw_phase(db, seated.session_id, at(500))
    state = await state_of(db, seated)
    assert state.briefing and state.entry == entry
    assert (state.deadline_at - at(500)).total_seconds() == BRIEFING - 10
    assert not await runs(db, seated)


@pytest.mark.asyncio
async def test_no_theory_is_taken_while_its_rules_show(
    db: AsyncSession, registered, no_model_calls
) -> None:
    seated = await seated_in(db, registered, "finale", "commit")
    first, second = seated.participants
    form = await read_theory_form(db, seated.session_id, first, at(2))
    assert not form.open and form.phase_entry is None
    for attempt in (
        save_theory_draft(db, seated.session_id, first, {}, None, at(2)),
        lock_theory(db, seated.session_id, first, at(2)),
    ):
        with pytest.raises(RoundError) as refused:
            await attempt
        assert refused.value.code == "briefing_running"
    view = await room_view(db, seated.session_id, at(2))
    assert view.briefing == {"game_id": None, "definition_version": None}
    assert set(view.waiting_for) == {str(first), str(second)}

    for participant in seated.participants:
        await mark_ready(db, seated.session_id, participant, at(3))
    building = await state_of(db, seated)
    assert (building.phase, building.briefing) == ("commit", False)
    assert (building.deadline_at - at(3)).total_seconds() == COMMIT_SECONDS
    assert (await read_theory_form(db, seated.session_id, first, at(4))).open
    # Saying ready is not locking: the theory phase still waits.
    view = await room_view(db, seated.session_id, at(4))
    assert not any(p.locked or p.ready for p in view.players)
    assert set(view.waiting_for) == {str(first), str(second)}


@pytest.mark.asyncio
async def test_a_host_paced_phase_ignores_readiness_and_moves_on_the_hosts_tap(
    db: AsyncSession, registered, no_model_calls
) -> None:
    seated = await seated_in(db, registered, "finale", "reveal")
    before = await state_of(db, seated)
    for participant in seated.participants:
        await mark_ready(db, seated.session_id, participant, at(5))
    await tick(db, seated.session_id, at(1 + BACKSTOP - 2))
    assert (await state_of(db, seated)).entry == before.entry

    view = await room_view(db, seated.session_id, at(6))
    host = await host_seat.current_host(db, seated.session_id)
    assert view.host_paced
    assert view.waiting_for == ((str(host),) if host else ())

    await host_move_on(db, seated.session_id, at(7), phase_entry=before.entry)
    after = await state_of(db, seated)
    assert (after.beat_id, after.phase) == ("truth", "scene")
    # The same tap again, late: it names a step that is over, so nothing skips.
    await host_move_on(db, seated.session_id, at(8), phase_entry=before.entry)
    assert (await state_of(db, seated)).entry == after.entry
    # The backstop still moves a room that has gone quiet.
    await tick(db, seated.session_id, at(7 + BACKSTOP))
    assert (await where(db, seated.session_id))[:2] == ("verdict", "result")


@pytest.mark.asyncio
async def test_m4_ending_advances_only_on_host_actions(
    db: AsyncSession, registered, no_model_calls
) -> None:
    phases = closing_phases()
    for beat in ("finale", *CLOSING_BEATS):
        for phase in phases[beat] or []:
            if phase["kind"] != "commit":
                phase["advance"] = "host_only"
    arc = phased_arc(phases=phases, extra_beats=CLOSING_BEATS)
    registered(arc)
    seated = await seat_session(db, arc, players=2)
    await tick(db, seated.session_id, at(0))
    await reach_phase(db, seated, "finale", "reveal", at(1))

    for index, phase_name in enumerate(("reveal", "scene", "result", "recap")):
        state = await state_of(db, seated)
        assert state.phase == phase_name
        for participant in seated.participants:
            await mark_ready(db, seated.session_id, participant, at(5 + 1000 * index))
        await tick(db, seated.session_id, at(999 + 1000 * index))
        view = await room_view(db, seated.session_id, at(999 + 1000 * index))
        assert view.phase_entry == state.entry
        assert view.host_paced and view.deadline_at is None and view.host_page == 0

        _, page = await host_next_page(
            db,
            seated.session_id,
            at(1000 + 1000 * index),
            phase_entry=state.entry,
            from_page=0,
        )
        assert page == 1
        await host_move_on(
            db, seated.session_id, at(1001 + 1000 * index), phase_entry=state.entry
        )


@pytest.mark.asyncio
async def test_only_the_hosts_tap_turns_a_page_and_every_screen_reads_it(
    db: AsyncSession, registered, no_model_calls
) -> None:
    seated = await seated_in(db, registered, "finale", "reveal")
    step = await state_of(db, seated)
    told: list[tuple[str, dict[str, Any]]] = []

    async def publish(event: Any) -> None:
        told.append((event.event_type, event.payload))

    async def turn(second: int, entry: int, from_page: int) -> int:
        _, page = await host_next_page(
            db,
            seated.session_id,
            at(second),
            publish,
            phase_entry=entry,
            from_page=from_page,
        )
        return page

    async def shown(second: int) -> int:
        return (await room_view(db, seated.session_id, at(second))).host_page

    assert await shown(2) == 0
    # Time alone never turns it.
    await tick(db, seated.session_id, at(1 + BACKSTOP - 2))
    assert await shown(1 + BACKSTOP - 2) == 0

    assert await turn(3, step.entry, 0) == 1
    assert told == [("host_page_changed", {"phase_entry": step.entry, "page": 1})]
    assert await shown(4) == 1
    # A double tap, and a tap for a step that is not the current one, do nothing.
    assert await turn(5, step.entry, 0) == 1
    assert await turn(5, step.entry + 1, 1) == 1
    assert len(told) == 1
    assert (await state_of(db, seated)).entry == step.entry

    await freeze_phase(db, seated.session_id, at(6))
    assert await turn(7, step.entry, 1) == 1
    await thaw_phase(db, seated.session_id, at(8))
    assert await shown(9) == 1, "a pause keeps the page"
    assert await turn(10, step.entry, 1) == 2

    # The next step starts at its first page.
    await host_move_on(db, seated.session_id, at(11), phase_entry=step.entry)
    after = await state_of(db, seated)
    assert after.entry != step.entry
    assert await shown(12) == 0
    assert await turn(13, after.entry, 0) == 1


@pytest.mark.asyncio
async def test_a_timed_phase_has_no_pages_to_turn(
    db: AsyncSession, registered, no_model_calls
) -> None:
    seated = await seated_in(db, registered, "beat_one", "mini_game")
    step = await state_of(db, seated)
    with pytest.raises(RoundError) as refused:
        await host_next_page(
            db, seated.session_id, at(2), phase_entry=step.entry, from_page=0
        )
    assert refused.value.code == "phase_not_host_paced"


@pytest.mark.asyncio
async def test_a_briefing_is_recorded_as_its_own_visit(
    db: AsyncSession, registered, no_model_calls
) -> None:
    seated = await seated_in(db, registered, "beat_one", "mini_game")
    first, second = seated.participants
    await mark_ready(db, seated.session_id, first, at(2))
    await host_move_on(db, seated.session_id, at(3))
    visits = [
        v
        for v in await story_unit_visits(db, seated.session_id)
        if (v.beat_id, v.phase) == ("beat_one", "mini_game")
    ]
    assert [(v.briefing, v.left_reason) for v in visits] == [
        (True, "host"),
        (False, None),
    ]
    stalls = await stalled_phases(db, seated.session_id)
    briefing = next(s for s in stalls if s.entry == visits[0].entry)
    assert briefing.not_ready == (second,)
