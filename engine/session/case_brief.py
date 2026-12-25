"""The case author's public opening page and a player's private first read."""

from datetime import datetime
from typing import Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from engine.arc.models import ArcDefinition
from engine.arc.registry import load_arc_definition
from engine.case.authored import AuthoredCase
from engine.db.orm import Decision, Session
from engine.session import choices, phases
from engine.session.case_seating import session_case

PIN_DECISION = "briefing_pin"


def evening_lineup(arc: ArcDefinition) -> list[dict[str, str | int]]:
    """Public schedule, excluding conditional tie-break games."""
    return [
        {
            "game": binding.game_id,
            "prize": binding.reward.amount if binding.reward else 0,
        }
        for beat in arc.beats
        for binding in beat.mini_games or []
        if binding.tie_break_attempt is None
    ]


def _page(case: AuthoredCase) -> dict[str, Any]:
    """Only explicit case-author wording belongs on the opening page."""
    cast = {person.cast_id: person for person in case.cast if person.nameable}
    page = case.brief_page
    assert page is not None
    return {
        "summary": page.summary,
        "where": page.where,
        "when": page.when,
        "summary_line": page.summary_line,
        "where_line": page.where_line,
        "when_line": page.when_line,
        "questions_line": page.questions_line
        if page.questions_line is not None
        else len(case.briefing) - 1,
        "tonight_line": page.tonight_line
        if page.tonight_line is not None
        else len(case.briefing) - 1,
        "people": [
            {
                "id": person.cast_id,
                "name": cast[person.cast_id].display_name,
                "description": person.description,
                "line": person.line,
            }
            for person in page.people
        ],
    }


async def _context(
    db: AsyncSession, session_id: UUID, now: datetime
) -> tuple[AuthoredCase, ArcDefinition, phases.PhaseState, bool, int] | None:
    orm = await db.get(Session, session_id)
    if orm is None:
        raise phases.RoundError("session_not_found")
    arc = load_arc_definition(orm.arc_id)
    state = await phases.current_phase(db, session_id)
    if arc is None or state is None:
        return None
    briefing = next(
        (
            (beat, phase)
            for beat in arc.beats
            for phase in beat.phases or []
            if phase.source == "case_briefing"
        ),
        None,
    )
    if briefing is None:
        return None
    beat, definition = briefing
    order = [b.beat_id for b in arc.beats]
    if state.beat_id not in order or order.index(state.beat_id) < order.index(
        beat.beat_id
    ):
        return None
    case = await session_case(db, session_id, arc)
    if case is None or case.brief_page is None:
        return None
    during = state.beat_id == beat.beat_id and state.status in ("running", "paused")
    shown = len(case.briefing)
    if state.beat_id == beat.beat_id and state.status in ("running", "paused"):
        lines = await phases.phase_lines(db, session_id, arc, definition)
        total = phases._phase_seconds(definition, lines)
        remaining = (
            state.remaining_seconds
            if state.deadline_at is None
            else (state.deadline_at - now).total_seconds()
        )
        elapsed = max(0, (total - (remaining or 0)) * 1000)
        start = 0
        shown = 0
        for line in lines:
            if start > elapsed:
                break
            shown += 1
            start += line.hints.duration_ms or 0
    return case, arc, state, during, shown


async def public(
    db: AsyncSession, session_id: UUID, now: datetime, *, include_board: bool = False
) -> dict[str, Any] | None:
    context = await _context(db, session_id, now)
    if context is None:
        return None
    case, arc, state, during, shown = context
    page = _page(case)
    # Only findings explicitly shown by a player are on the shared page.
    rows = await db.scalars(
        select(Decision)
        .where(
            Decision.session_id == session_id,
            Decision.decision_type == choices.SHARE_DECISION,
        )
        .order_by(Decision.timestamp.desc(), Decision.decision_id.desc())
    )
    opportunities = {item.opportunity_id: item for item in case.opportunities}
    concepts = {item.concept_id: item for item in case.concepts}
    shared: list[str] = []
    for row in rows:
        opportunity_id = row.context.get("opportunity_id")
        opportunity = (
            opportunities.get(opportunity_id)
            if isinstance(opportunity_id, str)
            else None
        )
        if opportunity is not None:
            shared.extend(
                concepts[key].name or concepts[key].label
                for key in opportunity.gives
                if key in concepts and not concepts[key].hidden
            )
    tonight = evening_lineup(arc)
    return {
        "title": case.title,
        "summary": page["summary"]
        if shown > page["summary_line"] or not during
        else "",
        "where": page["where"] if shown > page["where_line"] or not during else "",
        "when": page["when"] if shown > page["when_line"] or not during else "",
        "people": [
            {key: value for key, value in person.items() if key != "line"}
            for person in page["people"]
            if person["line"] < shown or not during
        ],
        # The briefing lines that introduce someone, counted from 0: a screen
        # shows this page on those and may stage the others.
        "introductions": sorted({person["line"] for person in page["people"]}),
        "shared": shared[:3],
        "shared_count": len(shared),
        **({"shared_board": shared} if include_board else {}),
        "pin_open": during and state.status == "running",
        "questions_visible": not during or shown > page["questions_line"],
        "tonight": tonight if not during or shown > page["tonight_line"] else [],
    }


async def read_pin(
    db: AsyncSession, session_id: UUID, participant_id: UUID
) -> str | None:
    """For authorized ending code consuming the saved first read later."""
    records = await db.scalars(
        select(Decision)
        .where(
            Decision.session_id == session_id, Decision.decision_type == PIN_DECISION
        )
        .order_by(Decision.timestamp.desc(), Decision.decision_id.desc())
    )
    return next(
        (
            str(record.outcome["cast_id"])
            for record in records
            if record.context.get("participant_id") == str(participant_id)
        ),
        None,
    )


async def private(
    db: AsyncSession, session_id: UUID, participant_id: UUID, now: datetime
) -> dict[str, Any] | None:
    page = await public(db, session_id, now, include_board=True)
    if page is None:
        return None
    if participant_id not in await phases.human_player_ids(db, session_id):
        raise phases.RoundError("not_a_participant")
    holdings = await choices.read_holdings(db, session_id, participant_id)
    return {
        **page,
        "sleuths": await choices.remaining_budget(db, session_id, participant_id),
        "find_count": sum(item.found_from is not None for item in holdings),
        "pin": await read_pin(db, session_id, participant_id)
        if page["pin_open"]
        else None,
    }


async def set_pin(
    db: AsyncSession,
    session_id: UUID,
    participant_id: UUID,
    cast_id: str,
    now: datetime,
) -> dict[str, Any]:
    async with phases.session_lock(db, session_id):
        page = await private(db, session_id, participant_id, now)
        if (
            page is None
            or not page["pin_open"]
            or cast_id not in {person["id"] for person in page["people"]}
        ):
            raise phases.RoundError("invalid_response")
        if page["pin"] != cast_id:
            records = await db.scalars(
                select(Decision).where(
                    Decision.session_id == session_id,
                    Decision.decision_type == PIN_DECISION,
                )
            )
            record = next(
                (
                    item
                    for item in records
                    if item.context.get("participant_id") == str(participant_id)
                ),
                None,
            )
            if record is None:
                record = Decision(
                    session_id=session_id,
                    decision_type=PIN_DECISION,
                    context={"participant_id": str(participant_id)},
                )
                db.add(record)
            record.timestamp = now
            record.outcome = {"cast_id": cast_id}
            await db.flush()
        return {**page, "pin": cast_id}
