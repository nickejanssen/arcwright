"""A one-press contest uses the opted-in players and the shared sweep."""

from __future__ import annotations

from collections.abc import AsyncIterator, Callable
from datetime import timedelta

import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import AsyncSession

from engine.arc.models import ArcDefinition
from engine.db.testing import make_sqlite_session_factory
from engine.events.bus import SessionEventBus
from engine.mini_games.plugins import default_registry
from engine.mini_games.resolver import RunBinding
from engine.mini_games.runtime import MiniGameRuntime, RunStateError
from engine.tests.rounds_support import at, phased_arc, seat_session
from engine.tests.test_mini_game_runtime import make_snapshot


@pytest_asyncio.fixture
async def db() -> AsyncIterator[AsyncSession]:
    engine, factory = await make_sqlite_session_factory()
    async with factory() as session:
        yield session
    await engine.dispose()


@pytest.mark.asyncio
async def test_precision_uses_the_frozen_roster_and_the_closest_press(
    db: AsyncSession,
    registered: Callable[[ArcDefinition], None],
) -> None:
    arc = phased_arc()
    registered(arc)
    room = await seat_session(db, arc, players=3)
    clock = at(0)
    runtime = MiniGameRuntime(
        db, SessionEventBus(), default_registry(), clock=lambda: clock
    )
    snapshot = make_snapshot(
        mechanic_type="precision-tap",
        duration_seconds=6,
        behavioral_outputs=[],
    ).model_copy(
        update={
            "min_players": 2,
            "max_players": 4,
            "rules": {"period_ms": 2000, "target_half_width_ms": 100},
            "binding": RunBinding(
                beat_id="fixture",
                binding_id="mock",
                phase_entry=3,
                release_content=False,
            ),
        }
    )
    run = await runtime.create_run(room.session_id, snapshot)
    first, second, spectator = room.participants
    people = frozenset((first, second))
    await runtime.start_run(run.run_id, eligible_players=people)

    clock = at(1)
    with pytest.raises(RunStateError, match="eligible"):
        await runtime.submit_action(
            run.run_id,
            "spectator",
            room.characters[2],
            {"tap": True, "offset_ms": 650},
            participant_id=spectator,
        )
    clock = at(1) + timedelta(milliseconds=650)
    first_reply = await runtime.submit_action(
        run.run_id,
        "first",
        room.characters[0],
        {"tap": True, "offset_ms": 1650, "elapsed_ms": 500},
        participant_id=first,
    )
    assert first_reply.is_accepted
    assert first_reply.payload == {"elapsed_ms": 1650}
    clock = at(2)
    await runtime.pause_run(run.run_id)
    clock = at(10)
    await runtime.resume_run(run.run_id)
    clock += timedelta(milliseconds=760)
    second_reply = await runtime.submit_action(
        run.run_id,
        "second",
        room.characters[1],
        {"tap": True, "offset_ms": 2760},
        participant_id=second,
    )
    assert second_reply.is_accepted
    assert second_reply.payload == {"elapsed_ms": 2760}
    await db.refresh(run)
    assert run.status == "completed"
    assert run.outcome is not None
    assert run.outcome["standing"] == [[str(first)], [str(second)]]

    retry = await runtime.submit_action(
        run.run_id,
        "second",
        room.characters[1],
        {"tap": True, "offset_ms": 2760},
        participant_id=second,
    )
    assert retry.submission_id == second_reply.submission_id
    assert retry.is_accepted


async def steady_run(db, registered, players=2):
    arc = phased_arc()
    registered(arc)
    room = await seat_session(db, arc, players=players)
    snapshot = make_snapshot(
        mechanic_type="precision-tap",
        duration_seconds=6,
        behavioral_outputs=[],
    ).model_copy(
        update={
            "min_players": 2,
            "max_players": 4,
            "rules": {"period_ms": 2000, "target_half_width_ms": 100},
        }
    )
    clock = [at(0)]
    runtime = MiniGameRuntime(
        db, SessionEventBus(), default_registry(), clock=lambda: clock[0]
    )
    run = await runtime.create_run(room.session_id, snapshot)
    await runtime.start_run(run.run_id)

    async def press(seat, key, payload, seconds):
        clock[0] = at(0) + timedelta(seconds=seconds)
        return await runtime.submit_action(
            run.run_id,
            key,
            room.characters[seat],
            payload,
            participant_id=room.participants[seat],
        )

    return room, run, press


@pytest.mark.asyncio
async def test_the_reported_offset_is_judged_however_late_it_arrives(db, registered):
    room, run, press = await steady_run(db, registered)
    # On the middle at 500 ms, delivered four seconds later.
    late = await press(0, "a", {"tap": True, "offset_ms": 500}, 4.5)
    # Off the middle, delivered at the instant the marker was on it.
    prompt = await press(1, "b", {"tap": True, "offset_ms": 900}, 4.5)
    assert late.payload == {"elapsed_ms": 500}
    assert prompt.payload == {"elapsed_ms": 900}
    await db.refresh(run)
    first, second = room.participants
    assert run.outcome["standing"] == [[str(first)], [str(second)]]


@pytest.mark.asyncio
@pytest.mark.parametrize("sent,seconds,kept", [(-400, 1, 0), (6400, 5.5, 5999)])
async def test_an_offset_is_held_to_the_track(db, registered, sent, seconds, kept):
    _, _, press = await steady_run(db, registered)
    reply = await press(0, "a", {"tap": True, "offset_ms": sent}, seconds)
    assert reply.payload == {"elapsed_ms": kept}


@pytest.mark.asyncio
async def test_late_duplicate_and_offsetless_taps_do_not_count(db, registered):
    _, _, press = await steady_run(db, registered)
    blind = await press(0, "a", {"tap": True}, 1)
    assert not blind.is_accepted
    assert (await press(0, "b", {"tap": True, "offset_ms": 900}, 1)).is_accepted
    with pytest.raises(RunStateError, match="locked"):
        await press(0, "c", {"tap": True, "offset_ms": 500}, 2)
    with pytest.raises(RunStateError, match="window has closed"):
        await press(1, "d", {"tap": True, "offset_ms": 500}, 6.5)


@pytest.mark.asyncio
async def test_a_tap_cannot_claim_a_time_that_had_not_come(db, registered):
    _, _, press = await steady_run(db, registered)
    ahead = await press(0, "a", {"tap": True, "offset_ms": 2001}, 1)
    assert not ahead.is_accepted
    skewed = await press(1, "b", {"tap": True, "offset_ms": 2000}, 1)
    assert skewed.is_accepted
