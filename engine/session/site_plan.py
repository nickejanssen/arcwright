"""The shared site plan: where each player went and what they chose to show.

The plan is public. It names this beat's places and where they sit, which
players found something at each (a "found something" pin, with no content) and
what a player has chosen to show the room (the found object's name and the key
of its small drawing, never its text). Nothing a player found but did not show
is in here. Built from saved decisions, so a restart loses nothing.
"""

from __future__ import annotations

from dataclasses import dataclass
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from engine.arc.models import PhaseKind
from engine.arc.registry import load_arc_definition
from engine.case.authored import AuthoredCase
from engine.db.orm import Decision
from engine.db.orm import Session as OrmSession
from engine.session import phases
from engine.session.case_seating import session_case
from engine.session.choices import (
    CHOICE_DECISION,
    SHARE_DECISION,
    FoundObject,
    found_objects,
)


@dataclass(frozen=True)
class SharedFinding:
    participant_id: str
    found: tuple[FoundObject, ...]


@dataclass(frozen=True)
class PlanPlace:
    subject_id: str
    number: int
    kind: str
    label: str
    x: float
    y: float
    visitors: tuple[str, ...]
    """Participant IDs who found something here this beat, in the order they did."""
    shared: tuple[SharedFinding, ...]


@dataclass(frozen=True)
class PlanView:
    places: tuple[PlanPlace, ...]


def _places_this_beat(case: AuthoredCase, beat_id: str) -> list[str]:
    opening = set(case.opening)
    offered = {
        o.subject_id
        for o in case.opportunities
        if beat_id in o.beats and set(o.requires) <= opening
    }
    return [s.subject_id for s in case.subjects if s.plan and s.subject_id in offered]


async def public_plan(db: AsyncSession, session_id: UUID) -> PlanView | None:
    """The plan for the current beat while its choices phase runs, else None
    (also None when the beat has no place on the plan)."""
    orm = await db.get(OrmSession, session_id)
    if orm is None:
        return None
    arc = load_arc_definition(orm.arc_id)
    if arc is None or not arc.is_phased:
        return None
    state = await phases.current_phase(db, session_id)
    if state is None or state.phase != PhaseKind.choices.value:
        return None
    case = await session_case(db, session_id, arc)
    if case is None:
        return None
    beat_id = state.beat_id
    ids = _places_this_beat(case, beat_id)
    if not ids:
        return None

    rows = (
        (
            await db.execute(
                select(Decision)
                .where(
                    Decision.session_id == session_id,
                    Decision.decision_type.in_([CHOICE_DECISION, SHARE_DECISION]),
                )
                .order_by(Decision.timestamp, Decision.decision_id)
            )
        )
        .scalars()
        .all()
    )
    visitors: dict[str, list[str]] = {}
    shared: dict[str, list[SharedFinding]] = {}
    by_opportunity = {o.opportunity_id: o for o in case.opportunities}
    for row in rows:
        if row.context.get("beat_id") != beat_id:
            continue
        who = str(row.context["participant_id"])
        subject_id = str(row.context["subject_id"])
        if row.decision_type == CHOICE_DECISION:
            if row.outcome.get("first_time") and who not in visitors.setdefault(
                subject_id, []
            ):
                visitors[subject_id].append(who)
        else:
            opportunity = by_opportunity.get(str(row.context["opportunity_id"]))
            if opportunity is not None:
                shared.setdefault(subject_id, []).append(
                    SharedFinding(who, found_objects(case, opportunity.gives))
                )

    subjects = {s.subject_id: s for s in case.subjects}
    numbers = case.plan_numbers(beat_id)
    places = []
    for subject_id in ids:
        subject = subjects[subject_id]
        assert subject.plan is not None
        places.append(
            PlanPlace(
                subject_id=subject_id,
                number=numbers[subject_id],
                kind=subject.kind,
                label=subject.label,
                x=subject.plan.x,
                y=subject.plan.y,
                visitors=tuple(visitors.get(subject_id, ())),
                shared=tuple(shared.get(subject_id, ())),
            )
        )
    return PlanView(places=tuple(places))
