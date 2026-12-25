"""A find goes by its short name wherever it is printed, and a player's finds
say where they came from (AW-462, package N1).

Made-up case only; no model is called.
"""

from __future__ import annotations

import json
from collections.abc import AsyncIterator, Callable
from pathlib import Path
from typing import Any

import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from engine.arc.models import ArcDefinition
from engine.db.orm import Decision
from engine.db.testing import make_sqlite_session_factory
from engine.session import case_brief
from engine.session.choices import SHARE_DECISION, choose, read_holdings
from engine.session.phases import tick
from engine.tests.rounds_support import (
    VALID_CASE,
    Recorder,
    at,
    closing_arc,
    phased_arc,
    reach_phase,
    seat_session,
)
from engine.tests.test_closing_phases import lock_everyone
from engine.tests.test_endgame_headless import RIGHT, everyone_ready, play_to_last_call

# c_shed_key keeps no short name, so it must still print its label.
NAMES = {"c_ledger": "Ledger line", "c_how_true": "True how", "c_open_a": "Open one"}
LEDGER_NAME = "The book"


def named_case(directory: Path, **extra: Any) -> Path:
    raw = json.loads(VALID_CASE.read_text(encoding="utf-8"))
    for concept in raw["concepts"]:
        if concept["concept_id"] in NAMES:
            concept["name"] = NAMES[concept["concept_id"]]
    for subject in raw["subjects"]:
        if subject["subject_id"] == "s_ledger":
            subject["name"] = LEDGER_NAME
    raw.update(extra)
    path = directory / "named.json"
    path.write_text(json.dumps(raw), encoding="utf-8")
    return path


def label_of(concept_id: str) -> str:
    raw = json.loads(VALID_CASE.read_text(encoding="utf-8"))
    return next(c["label"] for c in raw["concepts"] if c["concept_id"] == concept_id)


@pytest_asyncio.fixture()
async def factory() -> AsyncIterator[async_sessionmaker[AsyncSession]]:
    engine, session_factory = await make_sqlite_session_factory()
    try:
        yield session_factory
    finally:
        await engine.dispose()


@pytest_asyncio.fixture()
async def db(
    factory: async_sessionmaker[AsyncSession],
) -> AsyncIterator[AsyncSession]:
    async with factory() as session:
        try:
            yield session
        finally:
            await session.rollback()


@pytest.mark.asyncio
async def test_the_notebook_prints_short_names_and_says_where_each_came_from(
    db: AsyncSession,
    registered: Callable[[ArcDefinition], None],
    tmp_path: Path,
) -> None:
    arc = phased_arc(case_path=named_case(tmp_path))
    registered(arc)
    seated = await seat_session(db, arc, players=2)
    rec = Recorder()
    await tick(db, seated.session_id, at(0), rec)
    await reach_phase(db, seated, "beat_one", "choices", at(20), rec)
    me = seated.participants[0]
    for number, opportunity in enumerate(("o_ledger", "o_shed", "o_porter")):
        await choose(
            db, seated.session_id, me, f"pick-{number}", opportunity, at(30), rec
        )

    mine = {h.concept_id: h for h in await read_holdings(db, seated.session_id, me)}

    assert mine["c_ledger"].label == "Ledger line"
    assert mine["c_shed_key"].label == label_of("c_shed_key")
    assert (mine["c_ledger"].found_from, mine["c_ledger"].found_kind) == (
        LEDGER_NAME,
        "record",
    )
    assert mine["c_witness"].found_kind == "person"
    assert mine["c_shed_key"].found_kind == "place"
    # What everyone was told at the start came from no one subject.
    assert mine["c_open_a"].label == "Open one"
    assert (mine["c_open_a"].found_from, mine["c_open_a"].found_kind) == (None, None)


@pytest.mark.asyncio
async def test_the_shared_board_prints_short_names(
    db: AsyncSession,
    registered: Callable[[ArcDefinition], None],
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    arc = phased_arc(case_path=named_case(tmp_path))
    registered(arc)
    seated = await seat_session(db, arc, players=2)
    await tick(db, seated.session_id, at(0), Recorder())
    await reach_phase(db, seated, "beat_one", "choices", at(20), Recorder())
    for opportunity in ("o_ledger", "o_shed"):
        db.add(
            Decision(
                session_id=seated.session_id,
                timestamp=at(31),
                decision_type=SHARE_DECISION,
                context={"opportunity_id": opportunity},
                outcome={},
            )
        )
    await db.flush()
    case = await case_brief.session_case(db, seated.session_id, arc)
    assert case is not None

    async def opening_page_is_out(*_: Any) -> Any:
        return case, arc, None, False, 0

    monkeypatch.setattr(case_brief, "_context", opening_page_is_out)
    monkeypatch.setattr(
        case_brief,
        "_page",
        lambda _case: {
            "summary": "",
            "where": "",
            "when": "",
            "summary_line": 0,
            "where_line": 0,
            "when_line": 0,
            "questions_line": 0,
            "tonight_line": 0,
            "people": [],
        },
    )

    page = await case_brief.public(db, seated.session_id, at(32), include_board=True)

    assert page is not None
    assert sorted(page["shared_board"]) == sorted(
        ["Ledger line", label_of("c_shed_key"), label_of("c_how_false1")]
    )


@pytest.mark.asyncio
async def test_the_winners_proof_prints_its_short_name(
    db: AsyncSession,
    registered: Callable[[ArcDefinition], None],
    tmp_path: Path,
    no_model_calls: None,
) -> None:
    arc = closing_arc(case_path=named_case(tmp_path))
    registered(arc)
    seated = await seat_session(db, arc, players=2)
    rec = Recorder()
    now = await play_to_last_call(db, seated, rec) + 5
    wrong = {"slot_who": "pinecone", "slot_how": "c_how_true"}
    await lock_everyone(db, seated, rec, [RIGHT, wrong], now)
    await everyone_ready(db, seated, rec, now + 1)
    await everyone_ready(db, seated, rec, now + 2)

    payload = rec.of_type("endgame_result")[0].payload

    assert [w["proof"]["label"] for w in payload["winners"]] == ["True how"]
