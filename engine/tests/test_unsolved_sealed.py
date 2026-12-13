"""An unsolved case stays secret (AW-409, D-192).

When no locked theory names the ``shown_first`` answer correctly, nothing the
engine sends or reads back may say what the answer was: not the written truth,
not which card was right, not a proof. When somebody did, the truth plays as
before. Made-up case, arc and lines only.
"""

from __future__ import annotations

import json
from collections.abc import AsyncIterator, Callable
from pathlib import Path

import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import AsyncSession

from engine.arc.models import ArcDefinition, PhaseDefinition
from engine.db.testing import make_sqlite_session_factory
from engine.session import closing, phases
from engine.session.room_view import room_view
from engine.tests.rounds_support import (
    CLOSING_BEATS,
    VALID_CASE,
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

GOT_AWAY = ["They slipped out.", "Come back and try again."]
# Every accepted answer and written line of the four-card fixture case.
ACCEPTED = ["marlowe", "c_how_true", "c_note", "c_tool_marks"]
CLOSING_LINES = json.loads(VALID_CASE.read_text(encoding="utf-8"))["closing"]

ALL_WRONG = {
    "slot_who": "pinecone",
    "slot_how": "c_how_false1",
    "slot_context": "c_how_false1",
    "slot_proof": "c_ledger",
}
TWO_RIGHT = {
    "slot_who": "pinecone",
    "slot_how": "c_how_true",
    "slot_context": "c_note",
    "slot_proof": "c_ledger",
}
WHO_RIGHT_ONLY = {**ALL_WRONG, "slot_who": "marlowe"}


@pytest_asyncio.fixture
async def db() -> AsyncIterator[AsyncSession]:
    engine, factory = await make_sqlite_session_factory()
    async with factory() as session:
        yield session
    await engine.dispose()


def sealing_arc(directory: Path) -> ArcDefinition:
    entries = closing_phases()
    truth = entries["truth"]
    assert truth is not None
    truth[0]["unsolved_lines"] = [{"text": line} for line in GOT_AWAY]
    return phased_arc(
        case_path=write_four_card_case(directory),
        phases=entries,
        extra_beats=CLOSING_BEATS,
    )


async def to_result(
    db: AsyncSession,
    registered: Callable[[ArcDefinition], None],
    directory: Path,
    theories: list[dict[str, str] | None],
) -> tuple[Seated, Recorder, int]:
    """Play to the result. Returns the events sent from the reveal onward."""
    arc = sealing_arc(directory)
    registered(arc)
    seated = await seat_session(db, arc, players=len(theories))
    rec = Recorder()
    await phases.tick(db, seated.session_id, at(0), rec)
    await reach_phase(db, seated, "finale", "commit", at(10), rec)
    for index, theory in enumerate(theories):
        for concept in ("c_ledger", "c_note", "c_how_true"):
            await grant(db, seated, index, concept)
        if theory is None:
            continue
        player = seated.participants[index]
        await phases.save_theory_draft(
            db, seated.session_id, player, theory, None, at(20), rec
        )
        await phases.lock_theory(db, seated.session_id, player, at(21), rec)
    before = len(rec.events)
    await reach_phase(db, seated, "verdict", "result", at(30), rec)
    return seated, rec, before


def truth_lines(rec: Recorder) -> list[str]:
    return [
        event.payload["text"]
        for event in rec.of_type(phases.PHASE_LINE_EVENT)
        if event.payload["beat_id"] == "truth"
    ]


async def everything_shown(
    db: AsyncSession, seated: Seated, rec: Recorder, start: int
) -> str:
    """Every payload a screen can get once theories are locked."""
    shown: list[object] = [
        {"payload": e.payload, "hints": e.presentation_hints.model_dump()}
        for e in rec.events[start:]
    ]
    for who in (None, *seated.participants):
        view = await closing.closing_view(db, seated.session_id, who)
        shown.append([view.reveal, view.result, view.recap, view.private])
    room = await room_view(db, seated.session_id, at(40))
    shown.append([room.lines, room.closing])
    return json.dumps(shown, default=str)


@pytest.mark.asyncio
async def test_nothing_sent_after_an_unsolved_case_carries_the_solution(
    db: AsyncSession,
    registered: Callable[[ArcDefinition], None],
    tmp_path: Path,
    no_model_calls: None,
) -> None:
    seated, rec, start = await to_result(
        db, registered, tmp_path, [ALL_WRONG, ALL_WRONG]
    )
    await reach_phase(db, seated, "verdict", "recap", at(50), rec)

    assert truth_lines(rec) == GOT_AWAY
    shown = await everything_shown(db, seated, rec, start)
    for secret in [*ACCEPTED, *CLOSING_LINES]:
        assert secret not in shown, secret
    assert '"right": true' not in shown and '"right": false' not in shown
    view = await closing.closing_view(db, seated.session_id, seated.participants[0])
    assert view.result is not None and view.private is not None
    assert view.result["solution_sealed"] is True
    assert [player["cards"] for player in view.result["players"]] == [[], []]
    assert view.private["sealed"] is True
    assert {slot["right"] for slot in view.private["slots"]} == {None}


@pytest.mark.asyncio
async def test_a_sealed_case_still_names_the_closest_detective_and_only_counts(
    db: AsyncSession,
    registered: Callable[[ArcDefinition], None],
    tmp_path: Path,
    no_model_calls: None,
) -> None:
    seated, rec, _ = await to_result(db, registered, tmp_path, [TWO_RIGHT, ALL_WRONG])
    first = seated.participants[0]
    view = await closing.closing_view(db, seated.session_id, first)

    assert view.result is not None and view.private is not None
    assert view.result["solution_sealed"] is True
    assert view.result["decided_by"] == "closest"
    assert view.result["winners"] == [{"participant_id": str(first), "proof": None}]
    counts = {p["participant_id"]: p["correct_count"] for p in view.result["players"]}
    assert counts[str(first)] == 2
    assert view.private["correct_count"] == 2
    assert {slot["right"] for slot in view.private["slots"]} == {None}


@pytest.mark.asyncio
async def test_naming_the_culprit_plays_the_truth_even_if_nobody_solved_it(
    db: AsyncSession,
    registered: Callable[[ArcDefinition], None],
    tmp_path: Path,
    no_model_calls: None,
) -> None:
    seated, rec, _ = await to_result(
        db, registered, tmp_path, [WHO_RIGHT_ONLY, ALL_WRONG]
    )
    view = await closing.closing_view(db, seated.session_id, seated.participants[0])

    assert truth_lines(rec) == CLOSING_LINES
    assert view.result is not None and view.private is not None
    assert view.result["solution_sealed"] is False
    assert sum(c["right"] for p in view.result["players"] for c in p["cards"]) == 1
    assert sum(slot["right"] for slot in view.private["slots"]) == 1


@pytest.mark.asyncio
async def test_no_locked_report_keeps_the_solution_sealed(
    db: AsyncSession,
    registered: Callable[[ArcDefinition], None],
    tmp_path: Path,
    no_model_calls: None,
) -> None:
    seated, rec, start = await to_result(db, registered, tmp_path, [None, None])

    assert truth_lines(rec) == GOT_AWAY
    shown = await everything_shown(db, seated, rec, start)
    for secret in [*ACCEPTED, *CLOSING_LINES]:
        assert secret not in shown, secret


def test_unsolved_lines_belong_only_to_the_written_truth() -> None:
    with pytest.raises(ValueError, match="unsolved_lines"):
        PhaseDefinition.model_validate(
            {"kind": "scene", "seconds": 5, "unsolved_lines": [{"text": "No."}]}
        )
