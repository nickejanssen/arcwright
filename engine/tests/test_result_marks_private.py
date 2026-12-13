"""Which cards were right reaches only the player they belong to (spec 0094).

The room hears who solved it and how many cards each player got. Checked for
both endings: the older one that names the winner with the result, and the one
that holds the winner back for its own step. Made-up case and arc only.
"""

from __future__ import annotations

from collections.abc import AsyncIterator, Callable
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
    at,
    closing_phases,
    phased_arc,
    reach_phase,
    seat_session,
    write_four_card_case,
)
from engine.tests.test_commit_phase import grant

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


def ending_arc(directory: Path, *, held_winner: bool) -> ArcDefinition:
    entries = closing_phases()
    if held_winner:
        verdict = entries["verdict"]
        assert verdict is not None
        verdict.insert(1, {"kind": "winner", "seconds": 20, "advance": "host_only"})
    return phased_arc(
        case_path=write_four_card_case(directory),
        phases=entries,
        extra_beats=CLOSING_BEATS,
    )


def marks_in(value: object) -> bool:
    """Whether anything in ``value`` says which cards were right."""
    if isinstance(value, dict):
        return bool({"right", "slots", "cards"} & value.keys()) or any(
            marks_in(item) for item in value.values()
        )
    if isinstance(value, list):
        return any(marks_in(item) for item in value)
    return False


@pytest.mark.asyncio
@pytest.mark.parametrize("held_winner", [False, True], ids=["legacy", "held"])
async def test_the_room_never_hears_which_cards_were_right(
    db: AsyncSession,
    registered: Callable[[ArcDefinition], None],
    tmp_path: Path,
    no_model_calls: None,
    held_winner: bool,
) -> None:
    arc = ending_arc(tmp_path, held_winner=held_winner)
    registered(arc)
    seated = await seat_session(db, arc, players=2)
    rec = Recorder()
    await phases.tick(db, seated.session_id, at(0), rec)
    await reach_phase(db, seated, "finale", "commit", at(10), rec)
    for index, theory in enumerate([RIGHT, PART_RIGHT]):
        for concept in ("c_ledger", "c_note", "c_how_true", "c_tool_marks"):
            await grant(db, seated, index, concept)
        player = seated.participants[index]
        await phases.save_theory_draft(
            db, seated.session_id, player, theory, None, at(20), rec
        )
        await phases.lock_theory(db, seated.session_id, player, at(21), rec)

    steps = ["result", "winner", "recap"] if held_winner else ["result", "recap"]
    for offset, step in enumerate(steps):
        now = at(30 + offset * 30)
        await reach_phase(db, seated, "verdict", step, now, rec)
        room = await room_view(db, seated.session_id, now)
        assert room.closing is not None and not marks_in(room.closing), step
        shared = await closing.closing_view(db, seated.session_id)
        assert shared.private is None and not marks_in(shared.result), step
        for player in seated.participants:
            view = await closing.closing_view(db, seated.session_id, player)
            assert view.result is not None and not marks_in(view.result), step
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
    assert not marks_in(public)
    assert sorted(private) == sorted(str(p) for p in seated.participants)
