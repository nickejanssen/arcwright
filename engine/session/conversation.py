"""Conversations with a subject, and showing a finding in one (AW-399 M3).

A conversation is opened by one paid choice (the subject's opener). In it the
subject's other opportunities in the beat are questions, free to ask, each asked
with the ordinary ``choose``; what an answer gives (including hidden concepts)
changes which questions are offered next, so the order a player asks in changes
what they hear. The player may show one finding per conversation. Which findings
make the subject react, and what the reaction gives, is written in the case; the
engine looks it up. Nothing here is decided by a model.

Privacy: a conversation is read by the player who had it. The shared screen is
told only that this player made this subject react, never what was said or shown.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Literal
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from engine.case.authored import AuthoredCase, AuthoredCatch
from engine.db.orm import Decision
from engine.db.orm import Session as OrmSession
from engine.events.models import AudienceTarget, EventCategory
from engine.knowledge.holdings import grant_concept
from engine.session.choices import (
    CHOICE_DECISION,
    CONFRONT_DECISION,
    FoundObject,
    _choices_open,
    _context,
    _held_with_opening,
    _ledger,
    _menu_items,
    _opportunity,
    budget_allowance,
    found_objects,
)
from engine.session.models import SessionStatus
from engine.session.phases import (
    Publish,
    RoundError,
    content_event,
    current_phase,
    emit,
    session_lock,
)


@dataclass(frozen=True)
class Exchange:
    """One thing said in a conversation, in the order it happened."""

    kind: Literal["question", "show"]
    prompt: str
    """The question asked, or the label of the finding shown."""
    reply: str
    caught: bool | None = None
    """For a shown finding: whether the subject reacted."""
    drawing: str | None = None
    """For a shown finding: the key of its drawing, if it has one."""
    opportunity_id: str | None = None
    found: tuple[FoundObject, ...] = ()


@dataclass(frozen=True)
class Question:
    opportunity_id: str
    label: str


@dataclass(frozen=True)
class Conversation:
    open: bool
    """The choices phase of this beat is running."""
    subject_id: str
    subject_label: str
    subject_name: str | None
    opener_id: str
    opener_label: str
    opener_cost: int
    started: bool
    """Whether this player has opened the conversation."""
    greeting: str | None
    exchanges: tuple[Exchange, ...]
    questions: tuple[Question, ...]
    """What can be asked now, in the order the case lists them."""
    can_show: bool
    """The player has not yet shown a finding in this conversation."""
    show_options: tuple[FoundObject, ...]
    """The findings this player holds and may show."""
    remaining_budget: int


@dataclass(frozen=True)
class ShowResult:
    concept_id: str
    caught: bool
    line: str
    found: tuple[FoundObject, ...]
    """What a catch gave that the player may see; empty for a shrug."""


def _conversation_beat(
    case: AuthoredCase, subject_id: str, beat_id: str
) -> tuple[str, str, int]:
    opener = case.opener_for(subject_id, beat_id)
    if opener is None:
        raise RoundError("no_conversation", "there is nobody to talk to there")
    return opener.opportunity_id, opener.label, opener.cost


async def read_conversation(
    db: AsyncSession, session_id: UUID, participant_id: UUID, subject_id: str
) -> Conversation:
    """This player's conversation with one subject in the current beat: what was
    said so far, what can be asked now and whether a finding can still be shown.
    Refused when the subject has no conversation in this beat."""
    orm = await db.get(OrmSession, session_id)
    ctx = await _context(db, orm, participant_id)
    beat_id = ctx.orm.current_beat_id
    opener_id, opener_label, opener_cost = _conversation_beat(
        ctx.case, subject_id, beat_id
    )
    subject = next(s for s in ctx.case.subjects if s.subject_id == subject_id)
    ledger = await _ledger(db, session_id, participant_id)
    left = budget_allowance(ctx.arc, granted=ledger.granted) - ledger.spent
    is_open = await _choices_open(db, ctx.orm)
    started = opener_id in ledger.taken
    opener = _opportunity(ctx.case, opener_id)

    exchanges: list[Exchange] = []
    if started:
        rows = [
            r
            for r in ledger.rows
            if r.decision_type in (CHOICE_DECISION, CONFRONT_DECISION)
            and r.context.get("subject_id") == subject_id
            and r.context.get("beat_id") == beat_id
        ]
        shown = {c.concept_id: c for c in ctx.case.concepts}
        for row in rows:
            if row.decision_type == CONFRONT_DECISION:
                exchanges.append(
                    Exchange(
                        kind="show",
                        prompt=_shown_name(shown.get(str(row.context["concept_id"]))),
                        drawing=getattr(
                            shown.get(str(row.context["concept_id"])), "drawing", None
                        ),
                        reply=str(row.outcome.get("line", "")),
                        caught=bool(row.outcome.get("caught")),
                        found=found_objects(ctx.case, row.outcome.get("gave", [])),
                    )
                )
            elif (
                row.decision_type == CHOICE_DECISION
                and row.outcome.get("first_time")
                and row.context["opportunity_id"] != opener_id
            ):
                question = _opportunity(ctx.case, str(row.context["opportunity_id"]))
                exchanges.append(
                    Exchange(
                        kind="question",
                        prompt=question.label,
                        reply=question.content,
                        opportunity_id=question.opportunity_id,
                        found=found_objects(ctx.case, question.gives),
                    )
                )

    questions: list[Question] = []
    options: list[FoundObject] = []
    if started and is_open:
        held = await _held_with_opening(db, ctx, locked=False)
        questions = [
            Question(i.opportunity_id, i.label)
            for i in _menu_items(
                ctx.case, beat_id, held, ledger.taken, with_questions=True
            )
            if i.subject_id == subject_id
            and i.opportunity_id != opener_id
            and not i.taken
        ]
        options = [
            FoundObject(c.concept_id, c.label, c.drawing, c.name)
            for c in ctx.case.concepts
            if c.concept_id in held and not c.hidden
        ]
    shown_already = any(
        r.context.get("subject_id") == subject_id
        and r.context.get("beat_id") == beat_id
        for r in ledger.confrontations
    )
    return Conversation(
        open=is_open,
        subject_id=subject_id,
        subject_label=subject.label,
        subject_name=subject.name,
        opener_id=opener_id,
        opener_label=opener_label,
        opener_cost=opener_cost,
        started=started,
        greeting=opener.content if started else None,
        exchanges=tuple(exchanges),
        questions=tuple(questions),
        can_show=started and is_open and not shown_already,
        show_options=tuple(options),
        remaining_budget=left,
    )


def _shown_name(concept: object) -> str:
    name = getattr(concept, "name", None)
    return str(name or getattr(concept, "label", ""))


def _catch_for(
    case: AuthoredCase, subject_id: str, concept_id: str
) -> AuthoredCatch | None:
    subject = next(s for s in case.subjects if s.subject_id == subject_id)
    assert subject.confrontation is not None
    return next(
        (c for c in subject.confrontation.catches if c.concept_id == concept_id),
        None,
    )


async def show_finding(
    db: AsyncSession,
    session_id: UUID,
    participant_id: UUID,
    subject_id: str,
    concept_id: str,
    now: datetime,
    publish: Publish = None,
) -> ShowResult:
    """Show one finding to the subject of a conversation this player has opened.

    One per conversation. A finding the case lists as a catch gets that catch's
    reaction line and its gifts; anything else gets the subject's one shrug.
    Looked up from the case; nothing is made up. The shared screen is told only
    that this player made this subject react."""
    async with session_lock(db, session_id) as orm:
        ctx = await _context(db, orm, participant_id)
        if ctx.orm.status != SessionStatus.active.value:
            raise RoundError("session_not_active", f"session is {ctx.orm.status}")
        if not await _choices_open(db, ctx.orm):
            raise RoundError("not_in_choices_phase")
        beat_id = ctx.orm.current_beat_id
        opener_id, _, _ = _conversation_beat(ctx.case, subject_id, beat_id)
        ledger = await _ledger(db, session_id, participant_id)
        if opener_id not in ledger.taken:
            raise RoundError("conversation_not_open", "talk to them first")
        earlier = next(
            (
                r
                for r in ledger.confrontations
                if r.context.get("subject_id") == subject_id
                and r.context.get("beat_id") == beat_id
            ),
            None,
        )
        if earlier is not None:
            if earlier.context.get("concept_id") == concept_id:
                return ShowResult(
                    concept_id=concept_id,
                    caught=bool(earlier.outcome.get("caught")),
                    line=str(earlier.outcome.get("line", "")),
                    found=found_objects(ctx.case, earlier.outcome.get("gave", [])),
                )
            raise RoundError("already_shown", "you have already shown them something")
        state = await current_phase(db, session_id)
        if (
            state is not None
            and state.deadline_at is not None
            and now >= state.deadline_at
        ):
            raise RoundError("phase_time_up", "the time for this phase is up")
        held = await _held_with_opening(db, ctx, locked=True)
        concept = next(
            (c for c in ctx.case.concepts if c.concept_id == concept_id), None
        )
        if concept is None or concept.hidden or concept_id not in held:
            raise RoundError("not_found_yet", "you have not found that yet")

        catch = _catch_for(ctx.case, subject_id, concept_id)
        subject = next(s for s in ctx.case.subjects if s.subject_id == subject_id)
        assert subject.confrontation is not None
        line = catch.reaction if catch else subject.confrontation.shrug
        gave = list(catch.gives) if catch else []
        db.add(
            Decision(
                session_id=session_id,
                timestamp=now,
                decision_type=CONFRONT_DECISION,
                context={
                    "participant_id": str(participant_id),
                    "beat_id": beat_id,
                    "subject_id": subject_id,
                    "opportunity_id": opener_id,
                    "concept_id": concept_id,
                },
                outcome={"caught": catch is not None, "gave": gave, "line": line},
            )
        )
        await db.flush()
        texts = {c.concept_id: c.text for c in ctx.case.concepts}
        for given in gave:
            await grant_concept(
                db,
                session_id=session_id,
                character_id=ctx.character_id,
                concept_id=given,
                text=texts[given],
            )
        if catch is not None:
            await emit(
                publish,
                content_event(
                    session_id,
                    now,
                    category=EventCategory.state_transition,
                    event_type="subject_squirmed",
                    audience=AudienceTarget.shared_display,
                    payload={"beat_id": beat_id},
                ),
            )
        return ShowResult(
            concept_id=concept_id,
            caught=catch is not None,
            line=line,
            found=found_objects(ctx.case, gave),
        )


__all__ = [
    "Conversation",
    "Exchange",
    "Question",
    "ShowResult",
    "read_conversation",
    "show_finding",
]
