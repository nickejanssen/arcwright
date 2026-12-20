"""Which cards were right reaches only the player they belong to (spec 0094).

The room hears who solved it and how many cards each player got, and a player
entry holds nothing else. Checked for the older ending that names the winner
with the result, the one that holds the winner back for its own step, a case
kept secret, and a tie settled by sudden death. Made-up case and arc only.
"""

from __future__ import annotations

from collections.abc import AsyncIterator, Callable
from datetime import datetime
from pathlib import Path
from typing import Any

import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import AsyncSession

from engine.arc.models import ArcDefinition
from engine.db.testing import make_sqlite_session_factory
from engine.events.models import AudienceTarget
from engine.session import closing, phases
from engine.session.room_view import room_view
from engine.tests.rounds_support import (
    CLOSING_BEATS,
    Recorder,
    Seated,
    at,
    closing_phases,
    phased_arc,
    reach_phase,
    seat_session,
    write_four_card_case,
)
from engine.tests.test_commit_phase import grant
from engine.tests.test_precision_ending import play_attempt, tied_report
from engine.tests.test_unsolved_sealed import ALL_WRONG, TWO_RIGHT, sealing_arc

RIGHT = {
    "slot_who": "marlowe",
    "slot_how": "c_how_true",
    "slot_context": "c_note",
    "slot_proof": "c_tool_marks",
}
PART_RIGHT = {**RIGHT, "slot_how": "c_how_false1", "slot_proof": "c_ledger"}


@pytest_asyncio.fixture
async def db() -> AsyncIterator[AsyncSession]:
    engine, factory = await make_sqlite_session_factory()
    async with factory() as session:
        yield session
    await engine.dispose()


PLAYER_KEYS = {"participant_id", "solved", "correct_count"}


def ending_arc(directory: Path, *, ending: str) -> ArcDefinition:
    if ending == "sealed":
        return sealing_arc(directory)
    entries = closing_phases()
    if ending == "held":
        verdict = entries["verdict"]
        assert verdict is not None
        verdict.insert(1, {"kind": "winner", "seconds": 20, "advance": "host_only"})
    return phased_arc(
        case_path=write_four_card_case(directory),
        phases=entries,
        extra_beats=CLOSING_BEATS,
    )


def results_in(value: object) -> list[dict[str, Any]]:
    """Every result anywhere inside ``value``."""
    if isinstance(value, dict):
        found = [value] if "decided_by" in value else []
        return found + [r for item in value.values() for r in results_in(item)]
    if isinstance(value, list):
        return [r for item in value for r in results_in(item)]
    return []


def assert_counts_only(value: object) -> None:
    """``value`` holds a result, and no player entry in it says more than who,
    whether they solved it and how many cards they got."""
    found = results_in(value)
    assert found
    for result in found:
        assert result["players"]
        for entry in result["players"]:
            expected = (
                PLAYER_KEYS - {"correct_count"}
                if result.get("solution_sealed")
                else PLAYER_KEYS
            )
            assert set(entry) == expected


async def assert_nothing_public_says_which(
    db: AsyncSession, seated: Seated, rec: Recorder, now: datetime
) -> None:
    """Every read and event so far: the room gets counts, and each player's
    card marks go to that player alone."""
    room = await room_view(db, seated.session_id, now)
    assert_counts_only(room.closing)
    shared = await closing.closing_view(db, seated.session_id)
    assert shared.private is None
    assert_counts_only(shared.result)
    for player in seated.participants:
        view = await closing.closing_view(db, seated.session_id, player)
        assert_counts_only(view.result)
        assert view.private is not None
        assert view.private["participant_id"] == str(player)

    public: list[Any] = []
    private: list[str] = []
    for event in rec.events:
        if event.target_audience is AudienceTarget.specific_player:
            if event.event_type == closing.PRIVATE_RESULT_EVENT:
                assert event.payload["participant_id"] == str(event.target_player_id)
                private.append(event.payload["participant_id"])
        else:
            public.append(event.payload)
    assert_counts_only(public)
    assert sorted(private) == sorted(str(p) for p in seated.participants)


@pytest.mark.asyncio
@pytest.mark.parametrize("ending", ["legacy", "held", "sealed"])
async def test_the_room_never_hears_which_cards_were_right(
    db: AsyncSession,
    registered: Callable[[ArcDefinition], None],
    tmp_path: Path,
    no_model_calls: None,
    ending: str,
) -> None:
    arc = ending_arc(tmp_path, ending=ending)
    registered(arc)
    seated = await seat_session(db, arc, players=2)
    rec = Recorder()
    await phases.tick(db, seated.session_id, at(0), rec)
    await reach_phase(db, seated, "finale", "commit", at(10), rec)
    theories = [TWO_RIGHT, ALL_WRONG] if ending == "sealed" else [RIGHT, PART_RIGHT]
    for index, theory in enumerate(theories):
        for concept in ("c_ledger", "c_note", "c_how_true", "c_tool_marks"):
            await grant(db, seated, index, concept)
        player = seated.participants[index]
        await phases.save_theory_draft(
            db, seated.session_id, player, theory, None, at(20), rec
        )
        await phases.lock_theory(db, seated.session_id, player, at(21), rec)

    steps = ["result", "winner", "recap"] if ending == "held" else ["result", "recap"]
    for offset, step in enumerate(steps):
        now = at(30 + offset * 30)
        await reach_phase(db, seated, "verdict", step, now, rec)
        await assert_nothing_public_says_which(db, seated, rec, now)

    view = await closing.closing_view(db, seated.session_id, seated.participants[0])
    assert view.result is not None and view.private is not None
    assert view.result["solution_sealed"] is (ending == "sealed")
    if ending == "sealed":
        assert "slots" not in view.private
        assert "correct_count" not in view.private


@pytest.mark.asyncio
async def test_a_sudden_death_tie_gives_the_room_counts_only(
    db: AsyncSession,
    registered: Callable[[ArcDefinition], None],
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    rec = Recorder()
    seated = await tied_report(db, registered, tmp_path, monkeypatch, rec)
    await assert_nothing_public_says_which(db, seated, rec, at(121))

    await play_attempt(db, seated, 122, 570)
    winner = await phases.host_move_on(db, seated.session_id, at(127), rec)
    assert winner.phase == "winner"
    await assert_nothing_public_says_which(db, seated, rec, at(128))
    view = await closing.closing_view(db, seated.session_id)
    assert view.result is not None and view.result["decided_by"] == "duel"
