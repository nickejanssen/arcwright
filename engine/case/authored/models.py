"""Typed models for a written case (format version 1).

Spec 0093, Part A. Every field of the file format lives in this one module,
so a field change is an edit here and, where a rule reads the field, in
``rules.py``. The names are generic on purpose: the engine does not learn
the vocabulary of any one game.
"""

from __future__ import annotations

import re
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

FORMAT_VERSION = 1

_BLANK = re.compile(r"\{([^{}]*)\}")


def split_account(account: str) -> list[tuple[str, str | None]]:
    """Cut an account text into ordered parts: ``(text, None)`` for written
    text, ``("", slot_id)`` for a blank. Empty text is left out.

    The blanks are written as ``{slot_id}``.
    """
    parts: list[tuple[str, str | None]] = []
    position = 0
    for match in _BLANK.finditer(account):
        if match.start() > position:
            parts.append((account[position : match.start()], None))
        parts.append(("", match.group(1)))
        position = match.end()
    if position < len(account):
        parts.append((account[position:], None))
    return parts


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class AuthoredCast(_Strict):
    """A character in the story. Becomes one character in the engine."""

    cast_id: str
    display_name: str
    knows: list[str] = Field(default_factory=list)
    nameable: bool = False
    """Whether a player may name this character in the final theory."""


DRAWING_KEY = r"^[a-z][a-z0-9_]{0,31}$"
PLAN_ROW_TOLERANCE = 8.0
"""Two plan positions whose heights differ by no more than this (percent of the
plan's height) count as one row when places are numbered."""


class PlanPoint(_Strict):
    """Where a subject sits on the site plan, in percent of the plan's width
    and height from its top left corner."""

    x: float = Field(ge=0, le=100)
    y: float = Field(ge=0, le=100)


class AuthoredCatch(_Strict):
    """What happens when a player shows one finding to a subject in a
    conversation and the subject has something to say about it."""

    concept_id: str
    """The finding that causes the catch."""
    reaction: str
    """The line the subject gives back. Authored; never made up at run time."""
    gives: list[str] = Field(min_length=1)
    """What the catch gives the player: usually a hidden concept that unlocks one
    more question, and sometimes a finding."""


class AuthoredConfrontation(_Strict):
    """How a conversation with a subject can be pressed with a finding.

    A conversation is opened by an opener (an ordinary one-choice opportunity
    on this subject). In it the subject's other opportunities in that beat are
    the questions, free to ask. The player may show one finding per
    conversation: if it is one of the ``catches`` the subject reacts and the
    catch gives what it lists; anything else gets the one ``shrug`` line."""

    openers: list[str] = Field(min_length=1)
    """Opportunity IDs on this subject that open a conversation, at most one
    offered in any beat."""
    shrug: str
    catches: list[AuthoredCatch] = Field(default_factory=list)


class AuthoredSubject(_Strict):
    """Something a player can look into: a person, place, object or record."""

    subject_id: str
    kind: str
    label: str
    name: str | None = None
    """A few words a screen can print beside the subject's pin on the plan.
    A screen with no name prints the whole label."""
    plan: PlanPoint | None = None
    """Where a screen pins this subject on the shared site plan; None when it
    is not on the plan (it is then listed beside the plan)."""
    confrontation: AuthoredConfrontation | None = None
    """Set when a player can hold a conversation with this subject; None for a
    subject that is only looked into."""


class AuthoredConcept(_Strict):
    """A unit of information a player can hold."""

    concept_id: str
    label: str
    name: str | None = None
    """A few words a shared screen prints for the found object. A screen with
    no name prints the whole label."""
    text: str
    standing: Literal["true", "misleading"]
    drawing: str | None = Field(default=None, pattern=DRAWING_KEY)
    """A key for a small generic picture of the found object (a letter, a key),
    drawn by the screens. It never carries what the finding says; a screen with no
    picture for the key draws a plain tag."""
    hidden: bool = False
    """A hidden concept is a token the case uses to remember what happened
    (a subject warmed up, a question was asked). It gates opportunities like any
    other concept but is never shown to a player as a finding, never drawn on a
    plan and never offered as an answer."""


class AuthoredOpportunity(_Strict):
    """One investigation choice."""

    opportunity_id: str
    subject_id: str
    label: str
    content: str
    beats: list[str] = Field(min_length=1)
    requires: list[str] = Field(default_factory=list)
    excludes: list[str] = Field(default_factory=list)
    """Concepts that hide this opportunity: while a player holds any of them it
    is not offered, unless they have already taken it. With ``requires`` this is
    how the order a player does things in changes what they are offered."""
    cost: int = Field(ge=0, le=1)
    """1 for a normal choice, 0 for a follow-up."""
    gives: list[str] = Field(min_length=1)


class AuthoredRoute(_Strict):
    """A set of concepts that together establish a truth."""

    concepts: list[str] = Field(min_length=1)


class AuthoredTruth(_Strict):
    """Something that must be established to solve the case."""

    truth_id: str
    routes: list[AuthoredRoute]


class AuthoredDeception(_Strict):
    """A misleading concept and the true concepts that expose it."""

    concept_id: str
    exposed_by: list[str]


class AuthoredAnswer(_Strict):
    """One accepted answer for a slot.

    ``value`` is a cast ID for a cast slot, a concept ID for a concept slot.
    ``needs`` are concepts a player must hold to be able to give the answer.
    For a concept slot the value itself is also needed.
    """

    value: str
    needs: list[str] = Field(default_factory=list)


class AuthoredSlot(_Strict):
    """One slot of the final theory."""

    slot_id: str
    label: str
    kind: Literal["cast", "concept"]
    accepted: list[AuthoredAnswer] = Field(min_length=1)
    shown_first: bool = False
    options: list[str] | None = None
    """Fixed choices to offer in authored order. Omit for the original offer."""

    @model_validator(mode="after")
    def _cast_answers_state_their_needs(self) -> AuthoredSlot:
        if self.kind == "cast" and any(not a.needs for a in self.accepted):
            msg = "an accepted answer for a cast slot must list its needs"
            raise ValueError(msg)
        return self


class BriefPerson(_Strict):
    cast_id: str
    description: str
    line: int = Field(ge=0)


class BriefPage(_Strict):
    """Opening facts written by the case author, suitable for all seats."""

    summary: str
    where: str
    when: str
    people: list[BriefPerson]
    summary_line: int = Field(default=0, ge=0)
    where_line: int = Field(default=0, ge=0)
    when_line: int = Field(default=0, ge=0)
    questions_line: int | None = Field(default=None, ge=0)
    tonight_line: int | None = Field(default=None, ge=0)


class AuthoredCase(_Strict):
    """A whole written case."""

    case_id: str
    format_version: Literal[1]
    title: str
    supported_participant_counts: list[int] = Field(min_length=1)
    cast: list[AuthoredCast]
    subjects: list[AuthoredSubject]
    concepts: list[AuthoredConcept]
    opening: list[str]
    opportunities: list[AuthoredOpportunity]
    essential_truths: list[AuthoredTruth] = Field(min_length=1)
    deceptions: list[AuthoredDeception]
    solution: list[AuthoredSlot] = Field(min_length=1)
    account: str | None = None
    """A short written account of what happened, with one ``{slot_id}`` blank
    per solution slot, in the slots' order (D-138). Optional."""
    closing: list[str]
    briefing: list[Annotated[str, Field(min_length=1)]] = Field(default_factory=list)
    """Lines read to the players before play begins. Optional; an arc phase
    with ``source: case_briefing`` shows them."""
    briefing_voice_ms: list[Annotated[int, Field(gt=0)] | None] = Field(
        default_factory=list
    )
    """How long each briefing line's recorded voice lasts, in order; null or a
    shorter list for lines with none."""
    brief_page: BriefPage | None = None

    @model_validator(mode="after")
    def _voices_belong_to_briefing_lines(self) -> AuthoredCase:
        if len(self.briefing_voice_ms) > len(self.briefing):
            msg = "briefing_voice_ms is longer than briefing"
            raise ValueError(msg)
        return self

    @model_validator(mode="after")
    def _brief_people_belong_to_cast(self) -> AuthoredCase:
        if self.brief_page is not None:
            cast = {person.cast_id for person in self.cast if person.nameable}
            people = self.brief_page.people
            if len({person.cast_id for person in people}) != len(people):
                raise ValueError("brief page repeats a person")
            if any(
                person.cast_id not in cast or person.line >= len(self.briefing)
                for person in people
            ):
                raise ValueError(
                    "brief page refers to an unknown person or narration line"
                )
            positions = [
                self.brief_page.summary_line,
                self.brief_page.where_line,
                self.brief_page.when_line,
                self.brief_page.questions_line,
                self.brief_page.tonight_line,
            ]
            if any(
                position is not None and position >= len(self.briefing)
                for position in positions
            ):
                raise ValueError("brief page refers to a missing narration line")
        return self

    @property
    def four_card_report(self) -> bool:
        return len(self.solution) == 4 and any(
            slot.options is not None for slot in self.solution
        )

    def plan_places(self, beat_id: str) -> list[AuthoredSubject]:
        """The places on the site plan in one beat, in the order they are
        numbered: every subject with a position that the beat offers, whether or
        not a player holds what it needs yet. Rows run top to bottom and, in a
        row, left to right; two places whose heights differ by less than
        ``PLAN_ROW_TOLERANCE`` are in the same row. The one place this is worked
        out, so a phone and the shared screen always agree."""
        offered = {o.subject_id for o in self.opportunities if beat_id in o.beats}
        placed = sorted(
            (
                s
                for s in self.subjects
                if s.plan is not None and s.subject_id in offered
            ),
            key=lambda s: (s.plan.y, s.plan.x, s.subject_id),  # type: ignore[union-attr]
        )
        rows: list[list[AuthoredSubject]] = []
        row_top = 0.0
        for subject in placed:
            assert subject.plan is not None
            if not rows or subject.plan.y - row_top > PLAN_ROW_TOLERANCE:
                rows.append([])
                row_top = subject.plan.y
            rows[-1].append(subject)
        ordered: list[AuthoredSubject] = []
        for row in rows:
            ordered.extend(
                sorted(
                    row,
                    key=lambda s: (s.plan.x, s.subject_id),  # type: ignore[union-attr]
                )
            )
        return ordered

    def plan_numbers(self, beat_id: str) -> dict[str, int]:
        """The number each place wears on the plan in one beat, from 1, in the
        order of ``plan_places``."""
        return {
            s.subject_id: n for n, s in enumerate(self.plan_places(beat_id), start=1)
        }

    def opener_for(self, subject_id: str, beat_id: str) -> AuthoredOpportunity | None:
        """The opportunity that opens a conversation with this subject in this
        beat, or None when the subject has no conversation there."""
        subject = next((s for s in self.subjects if s.subject_id == subject_id), None)
        if subject is None or subject.confrontation is None:
            return None
        openers = set(subject.confrontation.openers)
        return next(
            (
                o
                for o in self.opportunities
                if o.opportunity_id in openers
                and o.subject_id == subject_id
                and beat_id in o.beats
            ),
            None,
        )

    @property
    def hidden_concept_ids(self) -> frozenset[str]:
        return frozenset(c.concept_id for c in self.concepts if c.hidden)

    def rule_opportunities(self) -> list[AuthoredOpportunity]:
        """The opportunities the fairness rules reason over: the written ones,
        plus one free step for each catch (showing that finding in a
        conversation that has been opened gives what the catch gives). A step
        also gives a token that hides every other catch of the same
        conversation, because only one finding may be shown."""
        steps: list[AuthoredOpportunity] = []
        by_id = {o.opportunity_id: o for o in self.opportunities}
        for subject in self.subjects:
            confrontation = subject.confrontation
            if confrontation is None:
                continue
            for opener_id in confrontation.openers:
                opener = by_id.get(opener_id)
                if opener is None:
                    continue
                used = f"~shown:{subject.subject_id}:{opener_id}"
                steps.extend(
                    AuthoredOpportunity(
                        opportunity_id=f"~catch:{subject.subject_id}:{opener_id}:{n}",
                        subject_id=subject.subject_id,
                        label="",
                        content="",
                        beats=list(opener.beats),
                        requires=[catch.concept_id, *opener.gives],
                        excludes=[used],
                        cost=0,
                        gives=[*catch.gives, used],
                    )
                    for n, catch in enumerate(confrontation.catches)
                )
        return [*self.opportunities, *steps]

    @model_validator(mode="after")
    def _account_has_one_blank_per_slot_in_order(self) -> AuthoredCase:
        if self.account is None:
            return self
        blanks = [slot for _, slot in split_account(self.account) if slot is not None]
        stray = _BLANK.sub("", self.account)
        if blanks != [slot.slot_id for slot in self.solution] or re.search(
            r"[{}]", stray
        ):
            msg = "account must hold one {slot_id} blank per solution slot, in order"
            raise ValueError(msg)
        return self

    @model_validator(mode="after")
    def _one_slot_shown_first(self) -> AuthoredCase:
        if sum(1 for slot in self.solution if slot.shown_first) != 1:
            msg = "exactly one solution slot must be marked shown_first"
            raise ValueError(msg)
        return self

    @model_validator(mode="after")
    def _counts_are_positive(self) -> AuthoredCase:
        if any(count < 1 for count in self.supported_participant_counts):
            msg = "supported_participant_counts must all be at least 1"
            raise ValueError(msg)
        return self
