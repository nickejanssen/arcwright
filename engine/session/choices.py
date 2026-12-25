"""The investigation menu, the saved budget and what a participant holds
(spec 0093, Part D).

Each choice is one ``decisions`` row: the choice ID the phone sent, the menu it
was made from, what it cost and what it gave. The budget is never stored; it is
worked out from those rows in one place (``remaining_budget``), so extra budget
from a later reward is a saved grant and one added term, not a new rule.

Privacy: the written content of a choice goes to that player only. The shared
screen and every other player receive nothing from it; the host hears only that
a choice was made.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass, replace
from datetime import datetime
from random import Random
from typing import Any
from uuid import UUID, uuid5

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from engine.arc.models import ArcDefinition, PhaseKind
from engine.arc.registry import load_arc_definition
from engine.case.authored import AuthoredCase, AuthoredOpportunity, AuthoredSubject
from engine.db.orm import Decision, SessionParticipant
from engine.db.orm import Session as OrmSession
from engine.events.models import AudienceTarget, EventCategory
from engine.knowledge.holdings import concepts_held, grant_concept
from engine.session.case_seating import session_case
from engine.session.mini_game_reward import RewardGrant, rewards_from_rows
from engine.session.models import SessionStatus
from engine.session.phases import (
    PhaseState,
    Publish,
    RoundError,
    content_event,
    current_phase,
    emit,
    human_player_ids,
    session_lock,
)

CHOICE_DECISION = "choice"
BUDGET_GRANT_DECISION = "budget_grant"
MENU_SHOWN_DECISION = "menu_shown"
FREE_LOOK_BATCH = "free_look_batch"
SHARE_DECISION = "finding_shared"
CONFRONT_DECISION = "confrontation"


@dataclass(frozen=True)
class FoundObject:
    """What one found concept looks like on a screen: its name and the key of
    its small drawing. Never its text."""

    concept_id: str
    label: str
    drawing: str | None = None
    name: str | None = None
    """A few words a shared screen prints instead of the label, when the case
    gives them."""


@dataclass(frozen=True)
class LockedPlace:
    """A place on the plan this player cannot open yet, because the options
    there need something they have not found. It keeps its number and position
    so the plan has no gaps."""

    subject_id: str
    subject_kind: str
    subject_label: str
    subject_name: str | None
    plan: tuple[float, float]
    plan_number: int
    opens_round: int | None = None


@dataclass(frozen=True)
class MenuItem:
    opportunity_id: str
    subject_id: str
    subject_kind: str
    subject_label: str
    label: str
    cost: int
    taken: bool
    subject_name: str | None = None
    plan: tuple[float, float] | None = None
    """Where the subject sits on the site plan, in percent, or None."""
    plan_number: int | None = None
    """The number the subject's pin wears, or None when it is not on the plan."""
    found: tuple[FoundObject, ...] = ()
    """What this player found here. Empty until they have taken it."""
    shared: bool = False
    """Whether this player has shown what they found here to the room."""
    talks: bool = False
    visited_by_anyone: bool | None = None
    """True when this item opens a conversation with its subject; the questions
    of that conversation are not on the menu, they are in the conversation."""


@dataclass(frozen=True)
class Menu:
    open: bool
    remaining_budget: int
    items: tuple[MenuItem, ...]
    rewards: tuple[RewardGrant, ...] = ()
    locked_places: tuple[LockedPlace, ...] = ()
    """Places on this round's plan with nothing this player can open yet."""
    plan_order: tuple[str, ...] = ()
    """Every place on this round's plan, open or locked, by subject id in the
    order of their numbers, so a screen lists them 1, 2, 3 without sorting."""


@dataclass(frozen=True)
class ChoiceResult:
    choice_id: str
    opportunity_id: str
    content: str
    gave: list[str]
    cost: int
    first_time: bool
    replayed: bool
    remaining_budget: int
    found: tuple[FoundObject, ...] = ()
    """The concepts this choice gave (on a replay, the ones it gave first)."""


@dataclass(frozen=True)
class HeldConcept:
    """What a player sees of something they hold. Deliberately has no field for
    whether it is true or misleading."""

    concept_id: str
    label: str
    """The concept's short name, or its label when the case gives none."""
    text: str
    found_from: str | None = None
    """The subject it came from, by its short name when it has one; None for what
    they held at the start."""
    found_in_beat: str | None = None
    """The beat it was found in; None for what they held at the start."""
    found_in_round_title: str | None = None
    """That beat's name, the one a screen may print; None for what they held at the start."""
    found_in_round_number: int | None = None
    """That round's 1-based place among the rounds that offer choices."""
    drawing: str | None = None
    """The key of the concept's small drawing, when the case gives it one."""
    found_kind: str | None = None
    """What kind of subject it came from (a person, a place), so a screen can
    group by it; None for what they held at the start."""


# --- the budget, worked out in one place ----------------------------------------


def budget_allowance(arc: ArcDefinition, *, granted: Iterable[int]) -> int:
    """What a participant may spend over the whole game: the arc's base budget
    plus every saved grant (a mini-game reward, AW-328, is one more grant)."""
    return arc.choice_config.budget + sum(granted)


@dataclass(frozen=True)
class _Ledger:
    choices: list[Decision]
    granted: list[int]
    rewards: tuple[RewardGrant, ...] = ()
    shared: frozenset[str] = frozenset()
    """Opportunity IDs this player has shown to the room."""
    confrontations: tuple[Decision, ...] = ()
    """This player's shown findings, oldest first."""
    rows: tuple[Decision, ...] = ()
    visited_subjects: frozenset[str] = frozenset()
    """Every row above, in the order they happened."""

    @property
    def spent(self) -> int:
        return sum(int(row.outcome.get("cost", 0)) for row in self.choices)

    @property
    def taken(self) -> set[str]:
        return {
            str(row.context["opportunity_id"])
            for row in self.choices
            if row.outcome.get("first_time")
        }


async def _ledger(db: AsyncSession, session_id: UUID, participant_id: UUID) -> _Ledger:
    result = await db.execute(
        select(Decision)
        .where(
            Decision.session_id == session_id,
            Decision.decision_type.in_(
                [
                    CHOICE_DECISION,
                    BUDGET_GRANT_DECISION,
                    SHARE_DECISION,
                    CONFRONT_DECISION,
                ]
            ),
        )
        .order_by(Decision.timestamp, Decision.decision_id)
    )
    all_rows = result.scalars().all()
    mine = [
        row
        for row in all_rows
        if row.context.get("participant_id") == str(participant_id)
    ]
    return _Ledger(
        choices=[r for r in mine if r.decision_type == CHOICE_DECISION],
        granted=[
            int(r.outcome.get("amount", 0))
            for r in mine
            if r.decision_type == BUDGET_GRANT_DECISION
        ],
        rewards=rewards_from_rows(
            r for r in mine if r.decision_type == BUDGET_GRANT_DECISION
        ),
        shared=frozenset(
            str(r.context["opportunity_id"])
            for r in mine
            if r.decision_type == SHARE_DECISION
        ),
        confrontations=tuple(r for r in mine if r.decision_type == CONFRONT_DECISION),
        rows=tuple(mine),
        visited_subjects=frozenset(
            str(row.context["subject_id"])
            for row in all_rows
            if row.decision_type == CHOICE_DECISION
            and row.outcome.get("first_time")
            and "subject_id" in row.context
        ),
    )


async def remaining_budget(
    db: AsyncSession, session_id: UUID, participant_id: UUID
) -> int:
    orm = await db.get(OrmSession, session_id)
    if orm is None:
        raise RoundError("session_not_found")
    arc = load_arc_definition(orm.arc_id)
    if arc is None:
        raise RoundError("not_phased")
    ledger = await _ledger(db, session_id, participant_id)
    return budget_allowance(arc, granted=ledger.granted) - ledger.spent


async def public_budget_totals(
    db: AsyncSession, session_id: UUID, arc: ArcDefinition, participants: Iterable[UUID]
) -> dict[str, tuple[int, int]]:
    """Public competition totals, without choices, findings or reward identifiers."""
    rows = await db.scalars(
        select(Decision).where(
            Decision.session_id == session_id,
            Decision.decision_type.in_([CHOICE_DECISION, BUDGET_GRANT_DECISION]),
        )
    )
    by_player: dict[str, list[Decision]] = {}
    for row in rows:
        by_player.setdefault(str(row.context.get("participant_id")), []).append(row)
    totals = {}
    for participant in participants:
        mine = by_player.get(str(participant), [])
        grants = [row for row in mine if row.decision_type == BUDGET_GRANT_DECISION]
        spent = sum(
            int(row.outcome.get("cost", 0))
            for row in mine
            if row.decision_type == CHOICE_DECISION
        )
        totals[str(participant)] = (
            budget_allowance(
                arc, granted=(int(row.outcome.get("amount", 0)) for row in grants)
            )
            - spent,
            len({reward.run_id for reward in rewards_from_rows(grants)}),
        )
    return totals


# --- shared checks --------------------------------------------------------------


@dataclass(frozen=True)
class _Context:
    orm: OrmSession
    arc: ArcDefinition
    case: AuthoredCase
    character_id: UUID


async def _context(
    db: AsyncSession, orm: OrmSession | None, participant_id: UUID
) -> _Context:
    if orm is None:
        raise RoundError("session_not_found")
    result = await db.execute(
        select(SessionParticipant.character_id).where(
            SessionParticipant.session_id == orm.session_id,
            SessionParticipant.participant_id == participant_id,
        )
    )
    character_id = result.scalar_one_or_none()
    if character_id is None or participant_id not in await human_player_ids(
        db, orm.session_id
    ):
        raise RoundError("not_a_participant")
    arc = load_arc_definition(orm.arc_id)
    if arc is None or not arc.is_phased:
        raise RoundError("not_phased", "this game does not run by phases")
    case = await session_case(db, orm.session_id, arc)
    if case is None:
        raise RoundError("no_written_case", "this game has no written case")
    return _Context(orm, arc, case, character_id)


async def _held_with_opening(
    db: AsyncSession, ctx: _Context, *, locked: bool
) -> frozenset[str]:
    """What the participant holds, giving them the opening first if they have
    not been given it (a player who joined after the start)."""
    session_id = ctx.orm.session_id
    held = await concepts_held(db, session_id=session_id, character_id=ctx.character_id)
    if set(ctx.case.opening) <= held:
        return held
    if locked:
        await _grant_opening(db, ctx)
    else:
        async with session_lock(db, session_id):
            await _grant_opening(db, ctx)
    return await concepts_held(db, session_id=session_id, character_id=ctx.character_id)


async def _grant_opening(db: AsyncSession, ctx: _Context) -> None:
    texts = {c.concept_id: c.text for c in ctx.case.concepts}
    for concept_id in ctx.case.opening:
        await grant_concept(
            db,
            session_id=ctx.orm.session_id,
            character_id=ctx.character_id,
            concept_id=concept_id,
            text=texts[concept_id],
        )


def found_objects(
    case: AuthoredCase, concept_ids: Iterable[str]
) -> tuple[FoundObject, ...]:
    """The name and drawing key of each concept, in the order given."""
    concepts = {c.concept_id: c for c in case.concepts if not c.hidden}
    return tuple(
        FoundObject(c.concept_id, c.label, c.drawing, c.name)
        for c in (concepts[i] for i in concept_ids if i in concepts)
    )


def shown_ids(case: AuthoredCase, concept_ids: Iterable[str]) -> list[str]:
    """The concept IDs a player may be told they received: hidden ones left out."""
    hidden = case.hidden_concept_ids
    return [i for i in concept_ids if i not in hidden]


def _locked_places(
    case: AuthoredCase, beat_id: str, items: list[MenuItem]
) -> tuple[LockedPlace, ...]:
    """The places this beat puts on the plan that have no option on the menu."""
    open_places = {i.subject_id for i in items}
    numbers = case.plan_numbers(beat_id)
    return tuple(
        LockedPlace(
            subject_id=s.subject_id,
            subject_kind=s.kind,
            subject_label=s.label,
            subject_name=s.name,
            plan=(s.plan.x, s.plan.y),
            plan_number=numbers[s.subject_id],
        )
        for s in case.plan_places(beat_id)
        if s.plan is not None and s.subject_id not in open_places
    )


def _future_places(
    case: AuthoredCase, arc: ArcDefinition, beat_id: str
) -> tuple[LockedPlace, ...]:
    """Show only authored positions that first become available in a later choice round."""
    rounds = [
        beat.beat_id
        for beat in arc.beats
        if any(phase.kind.value == "choices" for phase in beat.phases or [])
    ]
    if beat_id not in rounds:
        return ()
    current = rounds.index(beat_id)
    seen = {
        subject.subject_id
        for round_id in rounds[: current + 1]
        for subject in case.plan_places(round_id)
    }
    future = []
    number = len(case.plan_places(beat_id))
    for index, round_id in enumerate(rounds[current + 1 :], start=current + 2):
        for subject in case.plan_places(round_id):
            if subject.subject_id in seen or subject.plan is None:
                continue
            seen.add(subject.subject_id)
            number += 1
            future.append(
                LockedPlace(
                    subject.subject_id,
                    subject.kind,
                    subject.label,
                    subject.name,
                    (subject.plan.x, subject.plan.y),
                    number,
                    opens_round=index,
                )
            )
    return tuple(future)


def offered(
    case: AuthoredCase,
    o: AuthoredOpportunity,
    beat_id: str,
    held: frozenset[str],
    taken: set[str],
) -> bool:
    """Whether an opportunity is on a player's menu: it is in this beat, they hold
    what it needs, and they hold nothing that hides it (unless they have already
    taken it, when it stays to be read again)."""
    if beat_id not in o.beats or not set(o.requires) <= held:
        return False
    return o.opportunity_id in taken or not set(o.excludes) & held


def _menu_items(
    case: AuthoredCase,
    beat_id: str,
    held: frozenset[str],
    taken: set[str],
    shared: frozenset[str] = frozenset(),
    *,
    with_questions: bool = False,
) -> list[MenuItem]:
    subjects = {s.subject_id: s for s in case.subjects}
    numbers = case.plan_numbers(beat_id)
    items: list[MenuItem] = []
    for o in case.opportunities:
        if not offered(case, o, beat_id, held, taken):
            continue
        opener = case.opener_for(o.subject_id, beat_id)
        if (
            opener is not None
            and opener.opportunity_id != o.opportunity_id
            and not with_questions
        ):
            continue
        subject = subjects[o.subject_id]
        done = o.opportunity_id in taken
        items.append(
            MenuItem(
                opportunity_id=o.opportunity_id,
                subject_id=o.subject_id,
                subject_kind=subject.kind,
                subject_label=subject.label,
                label=o.label,
                cost=o.cost,
                taken=done,
                subject_name=subject.name,
                plan=(subject.plan.x, subject.plan.y) if subject.plan else None,
                plan_number=numbers.get(o.subject_id),
                found=found_objects(case, o.gives) if done else (),
                shared=o.opportunity_id in shared,
                talks=opener is not None and opener.opportunity_id == o.opportunity_id,
            )
        )
    return items


async def _choices_open(db: AsyncSession, orm: OrmSession) -> bool:
    if orm.status != SessionStatus.active.value:
        return False
    state = await current_phase(db, orm.session_id)
    return (
        state is not None
        and state.status == "running"
        and state.phase == PhaseKind.choices.value
        and state.beat_id == orm.current_beat_id
    )


# --- public engine functions ----------------------------------------------------


async def read_menu(
    db: AsyncSession,
    session_id: UUID,
    participant_id: UUID,
    now: datetime | None = None,
) -> Menu:
    """This participant's menu: every choice available in this beat whose
    prerequisites they hold, marked new or already taken, with their budget.
    Closed (no items) outside a choices phase.

    The first read in each visit to the choices phase saves what was offered
    (a ``menu_shown`` row), so the record shows the menu of a player who then
    chose nothing."""
    orm = await db.get(OrmSession, session_id)
    ctx = await _context(db, orm, participant_id)
    ledger = await _ledger(db, session_id, participant_id)
    left = budget_allowance(ctx.arc, granted=ledger.granted) - ledger.spent
    rewards = ledger.rewards
    if not await _choices_open(db, ctx.orm):
        return Menu(open=False, remaining_budget=left, items=(), rewards=rewards)
    held = await _held_with_opening(db, ctx, locked=False)
    items = _menu_items(
        ctx.case, ctx.orm.current_beat_id, held, ledger.taken, ledger.shared
    )
    if ctx.arc.choice_config.public_progress:
        items = [
            replace(item, visited_by_anyone=item.subject_id in ledger.visited_subjects)
            for item in items
        ]
    await _save_menu_shown(db, ctx, participant_id, items, now)
    future = (
        _future_places(ctx.case, ctx.arc, ctx.orm.current_beat_id)
        if ctx.arc.choice_config.public_progress
        else ()
    )
    return Menu(
        open=True,
        remaining_budget=left,
        items=tuple(items),
        rewards=rewards,
        locked_places=(
            *_locked_places(ctx.case, ctx.orm.current_beat_id, items),
            *future,
        ),
        plan_order=tuple(
            s.subject_id
            for s in ctx.case.plan_places(ctx.orm.current_beat_id)
            if s.plan is not None
        )
        + tuple(place.subject_id for place in future),
    )


async def _save_menu_shown(
    db: AsyncSession,
    ctx: _Context,
    participant_id: UUID,
    items: list[MenuItem],
    now: datetime | None,
) -> None:
    state = await current_phase(db, ctx.orm.session_id)
    if state is None:
        return
    result = await db.execute(
        select(Decision.context).where(
            Decision.session_id == ctx.orm.session_id,
            Decision.decision_type == MENU_SHOWN_DECISION,
        )
    )
    contexts: list[dict[str, Any]] = list(result.scalars().all())
    if any(
        c.get("participant_id") == str(participant_id)
        and c.get("phase_entry") == state.entry
        for c in contexts
    ):
        return
    row = Decision(
        session_id=ctx.orm.session_id,
        decision_type=MENU_SHOWN_DECISION,
        context={
            "participant_id": str(participant_id),
            "beat_id": ctx.orm.current_beat_id,
            "phase_entry": state.entry,
            "offered": [item.opportunity_id for item in items],
            "subjects": {
                item.opportunity_id: [item.subject_id, item.subject_kind]
                for item in items
            },
        },
        outcome={},
    )
    if now is not None:
        row.timestamp = now
    db.add(row)
    await db.flush()


async def read_holdings(
    db: AsyncSession, session_id: UUID, participant_id: UUID
) -> list[HeldConcept]:
    """What this participant holds, with its written text: what they found,
    newest first, then what they started with, in case order. Screens show this
    order as it is."""
    orm = await db.get(OrmSession, session_id)
    ctx = await _context(db, orm, participant_id)
    held = await _held_with_opening(db, ctx, locked=False)
    ledger = await _ledger(db, session_id, participant_id)
    subjects = {s.subject_id: s for s in ctx.case.subjects}
    # A catch gives findings too. A held concept with no source here reads as
    # one everyone was told at the start, so every way of earning one is listed.
    found: dict[str, tuple[AuthoredSubject, str]] = {}
    newness: dict[str, int] = {}
    for position, row in enumerate(ledger.rows):
        first_look = row.decision_type == CHOICE_DECISION and row.outcome.get(
            "first_time"
        )
        if not first_look and row.decision_type != CONFRONT_DECISION:
            continue
        for concept_id in row.outcome.get("gave", []):
            newness.setdefault(concept_id, position)
            found.setdefault(
                concept_id,
                (subjects[row.context["subject_id"]], str(row.context["beat_id"])),
            )
    rounds = [
        b
        for b in ctx.arc.beats
        if any(p.kind is PhaseKind.choices for p in (b.phases or []))
    ]
    titles = {b.beat_id: (b.beat_name, n) for n, b in enumerate(rounds, start=1)}
    held_concepts: list[HeldConcept] = []
    for c in ctx.case.concepts:
        if c.concept_id not in held or c.hidden:
            continue
        subject, beat = found.get(c.concept_id, (None, None))
        title, number = titles.get(beat, (None, None)) if beat else (None, None)
        held_concepts.append(
            HeldConcept(
                c.concept_id,
                c.name or c.label,
                c.text,
                (subject.name or subject.label) if subject else None,
                beat,
                title,
                number,
                c.drawing,
                subject.kind if subject else None,
            )
        )
    # Stable: one look's findings, and the unfound ones, keep case order.
    held_concepts.sort(key=lambda h: -newness.get(h.concept_id, -1))
    return held_concepts


def _result_from_row(
    case: AuthoredCase, row: Decision, left: int, *, replayed: bool
) -> ChoiceResult:
    opportunity = _opportunity(case, str(row.context["opportunity_id"]))
    return ChoiceResult(
        choice_id=str(row.context["choice_id"]),
        opportunity_id=opportunity.opportunity_id,
        content=opportunity.content,
        gave=shown_ids(case, row.outcome.get("gave", [])),
        cost=int(row.outcome.get("cost", 0)),
        first_time=bool(row.outcome.get("first_time")),
        replayed=replayed,
        remaining_budget=left,
        found=found_objects(case, opportunity.gives),
    )


async def share_finding(
    db: AsyncSession,
    session_id: UUID,
    participant_id: UUID,
    opportunity_id: str,
    now: datetime,
    publish: Publish = None,
) -> tuple[FoundObject, ...]:
    """Show what this player found at one place to the room: the shared screen
    then pins each found object's name and drawing on the plan (never its
    text). Allowed only for something this player has taken, in the choices
    phase of the beat it belongs to. Sharing twice has one effect."""
    async with session_lock(db, session_id) as orm:
        ctx = await _context(db, orm, participant_id)
        if ctx.orm.status != SessionStatus.active.value:
            raise RoundError("session_not_active", f"session is {ctx.orm.status}")
        if not await _choices_open(db, ctx.orm):
            raise RoundError("not_in_choices_phase")
        ledger = await _ledger(db, session_id, participant_id)
        opportunity = _opportunity(ctx.case, opportunity_id)
        beat_id = ctx.orm.current_beat_id
        if opportunity_id not in ledger.taken or beat_id not in opportunity.beats:
            raise RoundError("not_found_yet", "you have not found that yet")
        found = found_objects(ctx.case, opportunity.gives)
        if not found:
            raise RoundError("nothing_to_show", "there is nothing to show there")
        if opportunity_id in ledger.shared:
            return found
        db.add(
            Decision(
                session_id=session_id,
                timestamp=now,
                decision_type=SHARE_DECISION,
                context={
                    "participant_id": str(participant_id),
                    "beat_id": beat_id,
                    "opportunity_id": opportunity_id,
                    "subject_id": opportunity.subject_id,
                },
                outcome={"concepts": list(opportunity.gives)},
            )
        )
        await db.flush()
        await emit(
            publish,
            content_event(
                session_id,
                now,
                category=EventCategory.state_transition,
                event_type="site_plan_changed",
                audience=AudienceTarget.shared_display,
                payload={"beat_id": beat_id},
            ),
        )
        return found


def _subject_kind(case: AuthoredCase, subject_id: str) -> str:
    for subject in case.subjects:
        if subject.subject_id == subject_id:
            return subject.kind
    return ""


def _opportunity(case: AuthoredCase, opportunity_id: str) -> AuthoredOpportunity:
    for opportunity in case.opportunities:
        if opportunity.opportunity_id == opportunity_id:
            return opportunity
    raise RoundError("not_on_menu")


async def choose(
    db: AsyncSession,
    session_id: UUID,
    participant_id: UUID,
    choice_id: str,
    opportunity_id: str,
    now: datetime,
    publish: Publish = None,
    *,
    expected_entry: int | None = None,
) -> ChoiceResult:
    """Make a choice from the menu.

    Order of checks (spec 0093, Part D): the phase is open; the opportunity is
    on this player's menu; the budget covers it. Then it is saved, the concepts
    are given, and the content goes to this player only. Something already
    taken costs nothing and shows the same content again. The same ``choice_id``
    from the same player has one effect and returns the same answer, with the
    budget as it was then. Choices are refused once the phase deadline has
    passed, even before the tick has ended the phase.
    """
    async with session_lock(db, session_id) as orm:
        ctx = await _context(db, orm, participant_id)
        ledger = await _ledger(db, session_id, participant_id)
        left = budget_allowance(ctx.arc, granted=ledger.granted) - ledger.spent

        for row in ledger.choices:
            if row.context.get("choice_id") == choice_id:
                if row.context.get("opportunity_id") != opportunity_id:
                    raise RoundError(
                        "choice_id_reused",
                        "that choice_id was already used for a different choice",
                    )
                # A replay repeats the first answer, budget included.
                saved = row.outcome
                then = (
                    int(saved["allowance"]) - int(saved["spent_after"])
                    if "allowance" in saved and "spent_after" in saved
                    else left
                )
                return _result_from_row(ctx.case, row, then, replayed=True)

        if ctx.orm.status != SessionStatus.active.value:
            raise RoundError("session_not_active", f"session is {ctx.orm.status}")
        if not await _choices_open(db, ctx.orm):
            raise RoundError("not_in_choices_phase")
        state = await current_phase(db, session_id)
        if expected_entry is not None and (
            state is None or state.entry != expected_entry
        ):
            raise RoundError("stale_phase")
        if (
            state is not None
            and state.deadline_at is not None
            and now >= state.deadline_at
        ):
            raise RoundError("phase_time_up", "the time for this phase is up")

        held = await _held_with_opening(db, ctx, locked=True)
        beat_id = ctx.orm.current_beat_id
        taken = ledger.taken
        menu = _menu_items(ctx.case, beat_id, held, taken, with_questions=True)
        if opportunity_id not in {item.opportunity_id for item in menu}:
            raise RoundError("not_on_menu")
        opportunity = _opportunity(ctx.case, opportunity_id)
        opener = ctx.case.opener_for(opportunity.subject_id, beat_id)
        if (
            opener is not None
            and opener.opportunity_id != opportunity_id
            and opener.opportunity_id not in taken
        ):
            raise RoundError("not_on_menu")

        first_time = opportunity_id not in taken
        cost = opportunity.cost if first_time else 0
        if cost > left:
            raise RoundError("budget_exhausted")

        return await _record_choice(
            db,
            ctx,
            ledger,
            participant_id,
            choice_id,
            opportunity,
            menu,
            state,
            now,
            publish,
            cost=cost,
            first_time=first_time,
        )


async def _record_choice(
    db: AsyncSession,
    ctx: _Context,
    ledger: _Ledger,
    participant_id: UUID,
    choice_id: str,
    opportunity: AuthoredOpportunity,
    menu: list[MenuItem],
    state: PhaseState | None,
    now: datetime,
    publish: Publish,
    *,
    cost: int,
    first_time: bool,
    source: str = "player",
) -> ChoiceResult:
    session_id = ctx.orm.session_id
    beat_id = ctx.orm.current_beat_id
    opportunity_id = opportunity.opportunity_id
    gave = list(opportunity.gives) if first_time else []
    db.add(
        Decision(
            session_id=session_id,
            timestamp=now,
            decision_type=CHOICE_DECISION,
            context={
                "choice_id": choice_id,
                "participant_id": str(participant_id),
                "beat_id": beat_id,
                "phase_entry": state.entry if state else None,
                **({"source": source} if source != "player" else {}),
                "offered": [item.opportunity_id for item in menu],
                "opportunity_id": opportunity_id,
                "subject_id": opportunity.subject_id,
                "subject_kind": _subject_kind(ctx.case, opportunity.subject_id),
            },
            outcome={
                "cost": cost,
                "gave": gave,
                "first_time": first_time,
                "allowance": budget_allowance(ctx.arc, granted=ledger.granted),
                "spent_after": ledger.spent + cost,
            },
        )
    )
    await db.flush()
    if first_time:
        texts = {c.concept_id: c.text for c in ctx.case.concepts}
        for concept_id in gave:
            await grant_concept(
                db,
                session_id=session_id,
                character_id=ctx.character_id,
                concept_id=concept_id,
                text=texts[concept_id],
            )
    left = budget_allowance(ctx.arc, granted=ledger.granted) - ledger.spent - cost
    result = ChoiceResult(
        choice_id=choice_id,
        opportunity_id=opportunity_id,
        content=opportunity.content,
        gave=shown_ids(ctx.case, gave),
        cost=cost,
        first_time=first_time,
        replayed=False,
        remaining_budget=left,
        found=found_objects(ctx.case, opportunity.gives),
    )
    await _announce(publish, session_id, participant_id, beat_id, result, now)
    return result


async def grant_free_looks(
    db: AsyncSession,
    orm: OrmSession,
    arc: ArcDefinition,
    state: PhaseState,
    now: datetime,
    publish: Publish,
) -> None:
    """Resolve one authored catch-up look per trailing player under the session lock.

    A saved batch makes retries and another entry into the same hunt a no-op.
    Only currently offered paid place choices are eligible; no answer or concept
    standing is an input to the random selection. A place is globally visited
    as soon as a player takes its first choice, including an earlier free look.
    """
    if state.beat_id not in arc.choice_config.free_look_beats:
        return
    session_id = orm.session_id
    rows = list(
        (
            await db.scalars(
                select(Decision).where(
                    Decision.session_id == session_id,
                    Decision.decision_type.in_([FREE_LOOK_BATCH, CHOICE_DECISION]),
                )
            )
        ).all()
    )
    if any(
        row.decision_type == FREE_LOOK_BATCH
        and row.context.get("beat_id") == state.beat_id
        for row in rows
    ):
        return
    visited = {
        row.context.get("subject_id")
        for row in rows
        if row.decision_type == CHOICE_DECISION and row.outcome.get("first_time")
    }
    ledgers = {
        player: await _ledger(db, session_id, player)
        for player in await human_player_ids(db, session_id)
    }
    if not ledgers:
        return
    prizes = {
        player: sum(reward.amount for reward in ledger.rewards)
        for player, ledger in ledgers.items()
    }
    lowest = min(prizes.values())
    seed = uuid5(session_id, f"free-look:{state.beat_id}")
    rng = Random(seed.int)
    recipients = sorted(player for player, total in prizes.items() if total == lowest)
    rng.shuffle(recipients)
    for player in recipients:
        ledger = ledgers[player]
        ctx = await _context(db, orm, player)
        held = await _held_with_opening(db, ctx, locked=True)
        menu = _menu_items(ctx.case, state.beat_id, held, ledger.taken)
        candidates: dict[str, MenuItem] = {}
        for item in sorted(menu, key=lambda item: item.opportunity_id):
            if (
                item.subject_kind == "place"
                and item.cost == 1
                and not item.taken
                and item.subject_id not in visited
            ):
                candidates.setdefault(item.subject_id, item)
        if not candidates:
            continue
        place = rng.choice(sorted(candidates))
        opportunity = _opportunity(ctx.case, candidates[place].opportunity_id)
        await _record_choice(
            db,
            ctx,
            ledger,
            player,
            str(uuid5(seed, str(player))),
            opportunity,
            menu,
            state,
            now,
            publish,
            cost=0,
            first_time=True,
            source="free_look",
        )
        visited.add(place)
    db.add(
        Decision(
            session_id=session_id,
            timestamp=now,
            decision_type=FREE_LOOK_BATCH,
            context={"beat_id": state.beat_id},
            outcome={},
        )
    )
    await db.flush()


async def _announce(
    publish: Publish,
    session_id: UUID,
    participant_id: UUID,
    beat_id: str,
    result: ChoiceResult,
    now: datetime,
) -> None:
    payload: dict[str, Any] = {
        "choice_id": result.choice_id,
        "opportunity_id": result.opportunity_id,
        "content": result.content,
        "gave": result.gave,
        "cost": result.cost,
        "first_time": result.first_time,
        "remaining_budget": result.remaining_budget,
    }
    await emit(
        publish,
        content_event(
            session_id,
            now,
            category=EventCategory.private_delivery,
            event_type="choice_result",
            audience=AudienceTarget.specific_player,
            target_player_id=participant_id,
            payload=payload,
        ),
    )
    if result.first_time:
        await emit(
            publish,
            content_event(
                session_id,
                now,
                category=EventCategory.state_transition,
                event_type="choice_made",
                audience=AudienceTarget.host_only,
                payload={"participant_id": str(participant_id), "beat_id": beat_id},
            ),
        )
        # The shared screen is told only that the plan changed. What it draws
        # comes from the public room view, which holds no finding.
        await emit(
            publish,
            content_event(
                session_id,
                now,
                category=EventCategory.state_transition,
                event_type="site_plan_changed",
                audience=AudienceTarget.shared_display,
                payload={"beat_id": beat_id},
            ),
        )
