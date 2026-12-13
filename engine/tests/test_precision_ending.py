"""A close result can run the authored contest and settle the winner."""

from __future__ import annotations

from collections.abc import AsyncIterator, Callable
from datetime import timedelta
from pathlib import Path

import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import AsyncSession

from engine.arc.models import ArcDefinition
from engine.db.testing import make_sqlite_session_factory
from engine.mini_games.plugins import default_registry
from engine.session import closing, mini_game_phase, phases
from engine.session.room_view import room_view
from engine.tests.rounds_support import (
    ROUND_BEATS,
    Recorder,
    Seated,
    at,
    closing_phases,
    phased_arc,
    reach_phase,
    write_four_card_case,
)
from engine.tests.test_commit_phase import at_commit, draft, grant, lock


@pytest_asyncio.fixture
async def db() -> AsyncIterator[AsyncSession]:
    engine, factory = await make_sqlite_session_factory()
    async with factory() as session:
        yield session
    await engine.dispose()


def duel_arc(directory: Path) -> ArcDefinition:
    entries = closing_phases()
    verdict = entries["verdict"]
    assert verdict is not None
    recap = verdict.pop()
    entries["contest"] = [
        {
            "kind": "mini_game",
            "seconds": 20,
            "briefing_seconds": 30,
            "result_public": True,
            "result_hold_seconds": 15,
            "advance": "host_only",
        }
        for _ in range(2)
    ]
    entries["champion"] = [
        {"kind": "winner", "seconds": 20, "advance": "host_only"},
        recap,
    ]
    games = {beat: [] for beat in ROUND_BEATS}
    games["contest"] = [
        {
            "binding_id": f"press-{attempt}",
            "game_id": "pin-precision",
            "version": "0.1.0",
            "release_content": False,
            "tie_break_attempt": attempt,
        }
        for attempt in (1, 2)
    ]
    return phased_arc(
        case_path=write_four_card_case(directory),
        phases=entries,
        mini_games=games,
        mini_game_root="nightcap/mini_games",
        extra_beats=["truth", "verdict", "contest", "champion"],
    )


async def tied_report(
    db: AsyncSession,
    registered: Callable[[ArcDefinition], None],
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    rec: Recorder | None = None,
) -> Seated:
    arc = duel_arc(tmp_path)
    seated, _ = await at_commit(db, registered, players=3, arc=arc)
    monkeypatch.setattr(mini_game_phase, "build_registry", default_registry)
    for index in range(3):
        await grant(db, seated, index, "c_ledger")
        await draft(
            db,
            seated,
            index,
            {
                "slot_who": "pinecone" if index == 2 else "marlowe",
                "slot_how": "c_how_true",
                "slot_context": "c_note",
                "slot_proof": "c_ledger",
            },
        )
        await lock(db, seated, index)
    await reach_phase(db, seated, "verdict", "result", at(120), rec)
    view = await closing.closing_view(db, seated.session_id)
    assert view.result is not None
    assert view.result["winners"] == []
    assert set(view.result["contenders"]) == {str(p) for p in seated.participants[:2]}
    return seated


async def play_attempt(
    db: AsyncSession, seated: Seated, start: int, first_press: int, attempt: int = 1
) -> None:
    session = seated.session_id
    state = await phases.host_move_on(db, session, at(start))
    assert state.briefing and state.phase == "mini_game"
    view = await room_view(db, session, at(start))
    assert view.briefing is not None and view.briefing["tie_break_attempt"] == attempt
    assert (
        await mini_game_phase.bound_run(db, session, state.beat_id, state.entry) is None
    )
    with pytest.raises(phases.RoundError, match="not_a_participant"):
        await phases.mark_ready(db, session, seated.participants[2], at(start + 1))
    await phases.mark_ready(db, session, seated.participants[0], at(start + 1))
    active = await phases.mark_ready(db, session, seated.participants[1], at(start + 1))
    assert not active.briefing
    run = await mini_game_phase.bound_run(db, session, active.beat_id, active.entry)
    assert run is not None and run.status == "active"
    for index, timing in enumerate((first_press, 1500)):
        received_at = at(start + 1) + timedelta(milliseconds=timing)
        runtime = mini_game_phase._runtime(db, received_at, None)
        reply = await runtime.submit_action(
            run.run_id,
            f"press-{index}",
            seated.characters[index],
            {"tap": True, "offset_ms": timing},
            participant_id=seated.participants[index],
        )
        assert reply.is_accepted
    await phases.tick(db, session, at(start + 3))
    held = await phases.current_phase(db, session)
    assert held is not None and held.result_run_id == str(run.run_id)
    assert held.deadline_at is None
    result = await phases.public_mini_game_result(db, session)
    assert result is not None
    assert result["landing_marks"] == {
        str(seated.participants[0]): first_press,
        str(seated.participants[1]): 1500,
    }


@pytest.mark.asyncio
async def test_duel_only_runs_for_tied_players_and_decides_winner(
    db: AsyncSession,
    registered: Callable[[ArcDefinition], None],
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    seated = await tied_report(db, registered, tmp_path, monkeypatch)
    await play_attempt(db, seated, 122, 570)
    winner = await phases.host_move_on(db, seated.session_id, at(127))
    assert winner.phase == "winner"
    view = await closing.closing_view(db, seated.session_id)
    assert view.result is not None
    assert view.result["decided_by"] == "duel"
    assert [p["participant_id"] for p in view.result["winners"]] == [
        str(seated.participants[1])
    ]


@pytest.mark.asyncio
async def test_duel_replays_once_then_shares(
    db: AsyncSession,
    registered: Callable[[ArcDefinition], None],
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    seated = await tied_report(db, registered, tmp_path, monkeypatch)
    await play_attempt(db, seated, 122, 500)
    await play_attempt(db, seated, 127, 500, attempt=2)
    winner = await phases.host_move_on(db, seated.session_id, at(132))
    assert winner.phase == "winner"
    view = await closing.closing_view(db, seated.session_id)
    assert view.result is not None
    assert view.result["decided_by"] == "duel_shared"
    assert {p["participant_id"] for p in view.result["winners"]} == {
        str(player) for player in seated.participants[:2]
    }


@pytest.mark.asyncio
async def test_cancelled_heat_reaches_winner_without_claiming_a_played_tie(
    db: AsyncSession,
    registered: Callable[[ArcDefinition], None],
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    seated = await tied_report(db, registered, tmp_path, monkeypatch)
    briefing = await phases.host_move_on(db, seated.session_id, at(122))
    assert briefing.briefing
    active = await phases.host_move_on(db, seated.session_id, at(123))
    assert active.phase == "mini_game" and not active.briefing
    winner = await phases.host_move_on(db, seated.session_id, at(124))
    assert winner.phase == "winner"
    view = await closing.closing_view(db, seated.session_id)
    assert view.result is not None and view.result["decided_by"] == "duel_unavailable"
    assert {p["participant_id"] for p in view.result["winners"]} == {
        str(player) for player in seated.participants[:2]
    }


@pytest.mark.asyncio
async def test_tied_player_who_never_taps_loses_the_duel_without_stalling(
    db: AsyncSession,
    registered: Callable[[ArcDefinition], None],
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    seated = await tied_report(db, registered, tmp_path, monkeypatch)
    session = seated.session_id
    state = await phases.host_move_on(db, session, at(122))
    assert state.briefing
    await phases.mark_ready(db, session, seated.participants[0], at(123))
    active = await phases.mark_ready(db, session, seated.participants[1], at(123))
    run = await mini_game_phase.bound_run(db, session, active.beat_id, active.entry)
    assert run is not None and run.status == "active"
    runtime = mini_game_phase._runtime(db, at(123) + timedelta(milliseconds=800), None)
    reply = await runtime.submit_action(
        run.run_id,
        "press-0",
        seated.characters[0],
        {"tap": True, "offset_ms": 800},
        participant_id=seated.participants[0],
    )
    assert reply.is_accepted
    await phases.tick(db, session, at(140))
    held = await phases.current_phase(db, session)
    assert held is not None and held.result_run_id == str(run.run_id)
    result = await phases.public_mini_game_result(db, session)
    assert result is not None
    assert result["standing"] == [
        [str(seated.participants[0])],
        [str(seated.participants[1])],
    ]
    assert result["landing_marks"] == {str(seated.participants[0]): 800}
    winner = await phases.host_move_on(db, session, at(145))
    assert winner.phase == "winner"
    view = await closing.closing_view(db, session)
    assert view.result is not None and view.result["decided_by"] == "duel"
    assert [p["participant_id"] for p in view.result["winners"]] == [
        str(seated.participants[0])
    ]
