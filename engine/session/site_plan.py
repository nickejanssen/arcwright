"""The shared site plan: where each player went and what they chose to show.

The plan is public. It holds this round's places and where they sit (every place
the round offers, whether or not anyone can open it yet, so the numbers have no
gaps), which players found something at each (a "found something" mark with no
content), and a card for every find a player has chosen to show the room since
the game began: who showed it, where it was found, and the found object's name
and the key of its small drawing, never its text. A find shown at a person or a
brief, or in an earlier round, has a card too; its place is named instead of
numbered when it is not on this round's plan. Nothing a player found but did not
show is in here. Built from saved decisions, so a restart loses nothing.
"""

from __future__ import annotations

from dataclasses import dataclass
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from engine.arc.models import PhaseKind
from engine.arc.registry import load_arc_definition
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
class SharedCard:
    seq: int
    """1 for the first find shown in the game, then 2, 3 and so on."""
    participant_id: str
    subject_id: str
    subject_label: str
    subject_name: str | None
    number: int | None
    """The pin number of the place on this round's plan; None when the find was
    shown at something that is not on it."""
    found: tuple[FoundObject, ...]


@dataclass(frozen=True)
class PlanPlace:
    subject_id: str
    number: int
    kind: str
    label: str
    name: str | None
    x: float
    y: float
    visitors: tuple[str, ...]
    """Participant IDs who found something here this round, in the order they did."""


@dataclass(frozen=True)
class PlanView:
    places: tuple[PlanPlace, ...]
    cards: tuple[SharedCard, ...]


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
    on_plan = case.plan_places(beat_id)
    if not on_plan:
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
    shares: list[tuple[str, str, str]] = []
    for row in rows:
        who = str(row.context["participant_id"])
        subject_id = str(row.context["subject_id"])
        if row.decision_type == SHARE_DECISION:
            shares.append((who, subject_id, str(row.context["opportunity_id"])))
        elif (
            row.context.get("beat_id") == beat_id
            and row.outcome.get("first_time")
            and who not in visitors.setdefault(subject_id, [])
        ):
            visitors[subject_id].append(who)

    subjects = {s.subject_id: s for s in case.subjects}
    by_opportunity = {o.opportunity_id: o for o in case.opportunities}
    numbers = case.plan_numbers(beat_id)
    cards = []
    for seq, (who, subject_id, opportunity_id) in enumerate(shares, start=1):
        opportunity = by_opportunity.get(opportunity_id)
        subject = subjects.get(subject_id)
        if opportunity is None or subject is None:
            continue
        cards.append(
            SharedCard(
                seq=seq,
                participant_id=who,
                subject_id=subject_id,
                subject_label=subject.label,
                subject_name=subject.name,
                number=numbers.get(subject_id),
                found=found_objects(case, opportunity.gives),
            )
        )

    places = []
    for subject in on_plan:
        assert subject.plan is not None
        places.append(
            PlanPlace(
                subject_id=subject.subject_id,
                number=numbers[subject.subject_id],
                kind=subject.kind,
                label=subject.label,
                name=subject.name,
                x=subject.plan.x,
                y=subject.plan.y,
                visitors=tuple(visitors.get(subject.subject_id, ())),
            )
        )
    return PlanView(places=tuple(places), cards=tuple(cards))
