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

It also says which place on the plan each player searched last, in the order they
got there. A visit to anything that has no position on the plan stays private: it
never appears here, moves nobody and leaves no gap in the numbers. In the commit
phase the plan is only that: the places, and where everyone ended up.
"""

from __future__ import annotations

from collections.abc import Collection, Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from engine.arc.models import ArcDefinition, PhaseKind
from engine.arc.registry import load_arc_definition
from engine.case.authored.models import AuthoredCase, AuthoredSubject
from engine.db.orm import Decision
from engine.db.orm import Session as OrmSession
from engine.session import phases
from engine.session.case_seating import session_case
from engine.session.choices import (
    CHOICE_DECISION,
    CONFRONT_DECISION,
    SHARE_DECISION,
    FoundObject,
    found_objects,
)

SQUIRMS_KEPT = 3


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
    searched: bool = False
    """Somebody has searched here in this game, this round or an earlier one."""


@dataclass(frozen=True)
class Squirm:
    """A subject reacted to a finding a player showed. Public: who, and which
    subject. Never the finding, the question or the reply."""

    seq: int
    """1 for the first reaction in the game, then 2, 3 and so on."""
    participant_id: str
    subject_id: str
    subject_label: str
    subject_name: str | None


@dataclass(frozen=True)
class Whereabouts:
    """The place on the plan a player searched last. Says that they went there,
    never what they found."""

    seq: int
    """1 for the first move between places in the game, then 2, 3 and so on. A
    move is a first search at a place other than the one the player is at."""
    participant_id: str
    subject_id: str


@dataclass(frozen=True)
class PlanView:
    places: tuple[PlanPlace, ...]
    cards: tuple[SharedCard, ...]
    squirms: tuple[Squirm, ...] = ()
    """The newest reactions, oldest first."""
    activity: tuple[dict[str, str | int], ...] = ()
    inactive: bool = False
    visit_revision: int = 0
    whereabouts: tuple[Whereabouts, ...] = ()
    """One entry for each player who has searched a place, latest move last."""


async def public_plan(
    db: AsyncSession, session_id: UUID, *, now: datetime | None = None
) -> PlanView | None:
    """The plan for the current beat while its choices phase runs, or every place
    offered so far while the commit phase does, else None (also None when there
    is no place on the plan)."""
    orm = await db.get(OrmSession, session_id)
    if orm is None:
        return None
    arc = load_arc_definition(orm.arc_id)
    if arc is None or not arc.is_phased:
        return None
    state = await phases.current_phase(db, session_id)
    if state is None or state.phase not in (
        PhaseKind.choices.value,
        PhaseKind.commit.value,
    ):
        return None
    case = await session_case(db, session_id, arc)
    if case is None:
        return None
    beat_id = state.beat_id
    if state.phase == PhaseKind.commit.value:
        return await _closing_plan(db, session_id, arc, case, beat_id)
    on_plan = case.plan_places(beat_id)
    if not on_plan:
        return None

    rows = (
        (
            await db.execute(
                select(Decision)
                .where(
                    Decision.session_id == session_id,
                    Decision.decision_type.in_(
                        [CHOICE_DECISION, SHARE_DECISION, CONFRONT_DECISION]
                    ),
                )
                .order_by(Decision.timestamp, Decision.decision_id)
            )
        )
        .scalars()
        .all()
    )
    visitors: dict[str, list[str]] = {}
    shares: list[tuple[str, str, str]] = []
    reactions: list[tuple[str, str]] = []
    activity: list[dict[str, str | int]] = []
    retained: dict[str, int] = {}
    retained_events: dict[str, tuple[int, datetime]] = {}
    last_action: dict[str, datetime] = {}
    first_find = False
    visit_revision = 0
    searched = _searched(rows)
    placed = {s.subject_id for s in case.subjects if s.plan is not None}
    seq = 0

    def recent(timestamp: datetime) -> bool:
        if now is None:
            return True
        if timestamp.tzinfo is None:
            timestamp = timestamp.replace(tzinfo=timezone.utc)
        return now - timestamp <= timedelta(seconds=40)

    for row in rows:
        who = str(row.context["participant_id"])
        subject_id = str(row.context["subject_id"])
        # Only what the room may know is counted, so a private visit leaves no gap.
        if (
            row.decision_type == SHARE_DECISION
            or (row.decision_type == CONFRONT_DECISION and row.outcome.get("caught"))
            or (
                row.decision_type == CHOICE_DECISION
                and row.outcome.get("first_time")
                and subject_id in placed
            )
        ):
            seq += 1
        if arc.choice_config.public_progress and row.context.get("beat_id") == beat_id:
            if row.decision_type == SHARE_DECISION:
                if recent(row.timestamp):
                    activity.append({"seq": seq, "kind": "shared"})
                retained[who] = 0
                retained_events.pop(who, None)
                last_action[who] = row.timestamp
            elif row.decision_type == CHOICE_DECISION and row.outcome.get("first_time"):
                visit_revision += 1
                last_action[who] = row.timestamp
                if row.outcome.get("gave") and subject_id in placed:
                    if not first_find:
                        if recent(row.timestamp):
                            activity.append({"seq": seq, "kind": "first_find"})
                        first_find = True
                    retained[who] = retained.get(who, 0) + 1
                    if retained[who] == 3:
                        retained_events[who] = (seq, row.timestamp)
        if row.decision_type == CONFRONT_DECISION:
            if row.outcome.get("caught"):
                reactions.append((who, subject_id))
        elif row.decision_type == SHARE_DECISION:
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

    places = [
        _place(
            subject,
            numbers[subject.subject_id],
            tuple(visitors.get(subject.subject_id, ())),
            subject.subject_id in searched,
        )
        for subject in on_plan
    ]
    squirms = [
        Squirm(
            seq=seq,
            participant_id=who,
            subject_id=subject_id,
            subject_label=subjects[subject_id].label,
            subject_name=subjects[subject_id].name,
        )
        for seq, (who, subject_id) in enumerate(reactions, start=1)
        if subject_id in subjects
    ]
    inactive = False
    if (
        arc.choice_config.public_progress
        and now is not None
        and state.deadline_at is not None
        and state.status == "running"
        and any(not place.visitors for place in places)
    ):
        beat = next(b for b in arc.beats if b.beat_id == beat_id)
        duration = (beat.phases or [])[state.phase_index].seconds
        start = state.deadline_at - timedelta(seconds=duration)
        seats = await phases.human_player_ids(db, session_id)
        for seat in seats:
            last = last_action.get(str(seat), start)
            if last.tzinfo is None:
                last = last.replace(tzinfo=timezone.utc)
            if now - last >= timedelta(seconds=60):
                inactive = True
                break
    for seq, timestamp in retained_events.values():
        if recent(timestamp):
            activity.append({"seq": seq, "kind": "retained"})
    return PlanView(
        places=tuple(places),
        cards=tuple(cards),
        squirms=tuple(squirms[-SQUIRMS_KEPT:]),
        activity=tuple(sorted(activity, key=lambda event: int(event["seq"]))),
        inactive=inactive,
        visit_revision=visit_revision,
        whereabouts=_whereabouts(rows, placed),
    )


def _searched(rows: Sequence[Decision]) -> frozenset[str]:
    return frozenset(
        str(row.context["subject_id"])
        for row in rows
        if row.decision_type == CHOICE_DECISION and row.outcome.get("first_time")
    )


def _whereabouts(
    rows: Sequence[Decision], placed: Collection[str]
) -> tuple[Whereabouts, ...]:
    """Each player's latest place on the plan, from the choices in the order they
    were made."""
    latest: dict[str, Whereabouts] = {}
    moves = 0
    for row in rows:
        subject_id = str(row.context["subject_id"])
        if (
            row.decision_type != CHOICE_DECISION
            or not row.outcome.get("first_time")
            or subject_id not in placed
        ):
            continue
        who = str(row.context["participant_id"])
        if who in latest and latest[who].subject_id == subject_id:
            continue
        moves += 1
        latest[who] = Whereabouts(moves, who, subject_id)
    return tuple(sorted(latest.values(), key=lambda at: at.seq))


async def _closing_plan(
    db: AsyncSession,
    session_id: UUID,
    arc: ArcDefinition,
    case: AuthoredCase,
    beat_id: str,
) -> PlanView | None:
    """Every place offered up to this beat, and where each player ended up."""
    subjects: dict[str, AuthoredSubject] = {}
    for beat in arc.beats:
        for subject in case.plan_places(beat.beat_id):
            subjects.setdefault(subject.subject_id, subject)
        if beat.beat_id == beat_id:
            break
    if not subjects:
        return None
    rows = (
        (
            await db.execute(
                select(Decision)
                .where(
                    Decision.session_id == session_id,
                    Decision.decision_type == CHOICE_DECISION,
                )
                .order_by(Decision.timestamp, Decision.decision_id)
            )
        )
        .scalars()
        .all()
    )
    searched = _searched(rows)
    return PlanView(
        places=tuple(
            _place(subject, number, (), subject.subject_id in searched)
            for number, subject in enumerate(subjects.values(), start=1)
        ),
        cards=(),
        whereabouts=_whereabouts(rows, subjects),
    )


def _place(
    subject: AuthoredSubject, number: int, visitors: tuple[str, ...], searched: bool
) -> PlanPlace:
    assert subject.plan is not None
    return PlanPlace(
        subject_id=subject.subject_id,
        number=number,
        kind=subject.kind,
        label=subject.label,
        name=subject.name,
        x=subject.plan.x,
        y=subject.plan.y,
        visitors=visitors,
        searched=searched,
    )
