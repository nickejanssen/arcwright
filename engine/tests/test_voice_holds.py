"""A voiced line holds the screen for as long as its recording lasts (AW-414,
D-194: timed text is never cut off)."""

from __future__ import annotations

import json
from collections.abc import AsyncIterator, Callable
from math import ceil

import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import AsyncSession

from engine.arc.models import VOICE_TAIL_MS, ArcDefinition, PhaseLine, reading_ms
from engine.case.authored.loader import parse_authored_case
from engine.case.authored.rules import AuthoredCaseRefused
from engine.db.testing import make_sqlite_session_factory
from engine.session.phases import current_phase, phase_lines, round_view, tick
from engine.tests.rounds_support import VALID_CASE, Recorder, at, seat_session
from engine.tests.test_agency_race_1a import BRIEFING_LINES, briefing_arc
from engine.tests.test_battle_of_wits import aware

LONG_MS = 28_000


@pytest_asyncio.fixture()
async def db() -> AsyncIterator[AsyncSession]:
    engine, factory = await make_sqlite_session_factory()
    try:
        async with factory() as session:
            yield session
    finally:
        await engine.dispose()


def valid_case() -> dict:
    return json.loads(VALID_CASE.read_text(encoding="utf-8"))


def voiced(text: str, **hints: object) -> PhaseLine:
    return PhaseLine(text=text, hints={"scene_id": "card", **hints})


async def holds(db: AsyncSession, arc: ArcDefinition, *lines: PhaseLine) -> list[int]:
    beat = arc.beats[0]
    phase = beat.phases[0].model_copy(update={"lines": list(lines)})
    seated = await seat_session(db, arc, players=2)
    staged = await phase_lines(db, seated.session_id, arc, phase)
    return [line.hints.duration_ms for line in staged]


async def test_a_voice_longer_than_reading_time_holds_the_line(
    db: AsyncSession, registered: Callable[[ArcDefinition], None], tmp_path
) -> None:
    arc = briefing_arc(tmp_path, [])
    registered(arc)
    assert await holds(
        db,
        arc,
        voiced("Go.", voice_ms=LONG_MS),
        voiced("Go.", voice_ms=500),
        voiced("Go."),
        voiced("Go.", voice_ms=5000, pause_before_ms=2240),
        voiced("Go.", voice_ms=9000, duration_ms=4000),
    ) == [
        LONG_MS + VOICE_TAIL_MS,
        reading_ms("Go."),
        reading_ms("Go."),
        2240 + 5000 + VOICE_TAIL_MS,
        9000 + VOICE_TAIL_MS,
    ]


async def test_no_written_line_has_a_voice_longer_than_its_hold(
    db: AsyncSession, registered: Callable[[ArcDefinition], None], tmp_path
) -> None:
    arc = briefing_arc(tmp_path, [])
    registered(arc)
    seated = await seat_session(db, arc, players=2)
    for beat in arc.beats:
        for phase in beat.phases or []:
            if phase.advance != "timed" or phase.source != "arc":
                continue
            for line in await phase_lines(db, seated.session_id, arc, phase):
                if line.hints.voice_ms is None:
                    continue
                spoken = line.hints.pause_before_ms + ceil(
                    line.hints.voice_ms / line.hints.voice_rate
                )
                assert spoken <= line.hints.duration_ms, line.text


def test_a_case_may_time_its_briefing_voice_and_old_cases_do_not() -> None:
    assert parse_authored_case(valid_case()).briefing_voice_ms == []
    raw = valid_case() | {"briefing": ["One.", "Two."]}
    assert parse_authored_case(raw | {"briefing_voice_ms": [900]})
    case = parse_authored_case(raw | {"briefing_voice_ms": [None, 900]})
    assert case.briefing_voice_ms == [None, 900]
    for wrong in ([1, 2, 3], [0], ["long"]):
        with pytest.raises(AuthoredCaseRefused):
            parse_authored_case(raw | {"briefing_voice_ms": wrong})


async def test_a_voiced_briefing_stretches_the_beat(
    db: AsyncSession,
    registered: Callable[[ArcDefinition], None],
    tmp_path,
) -> None:
    arc = briefing_arc(tmp_path, BRIEFING_LINES)
    path = tmp_path / "case.json"
    case = json.loads(path.read_text(encoding="utf-8"))
    case["briefing_voice_ms"] = [LONG_MS]
    path.write_text(json.dumps(case), encoding="utf-8")
    registered(arc)
    seated = await seat_session(db, arc, players=2)
    await tick(db, seated.session_id, at(0), Recorder())
    state = await current_phase(db, seated.session_id)
    assert state is not None and state.deadline_at is not None
    now = aware(state.deadline_at)
    await tick(db, seated.session_id, now, Recorder())
    view = await round_view(db, seated.session_id, now)
    assert [line["hints"].get("voice_ms") for line in view.lines] == [LONG_MS, None]
    assert view.lines[0]["hints"]["duration_ms"] == LONG_MS + VOICE_TAIL_MS
    total = sum(line["hints"]["duration_ms"] for line in view.lines)
    state = await current_phase(db, seated.session_id)
    assert state is not None and state.beat_id == "briefing_room"
    assert (aware(state.deadline_at) - now).total_seconds() * 1000 >= total
