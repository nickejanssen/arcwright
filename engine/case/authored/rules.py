"""The fairness rules A1 to A10 for a written case (spec 0093, Part A).

The check is pure rules and search. No model is called. Every rule returns
a ``RuleOutcome``; the author's detail lives in ``problems`` and is never
part of the founder's summary (see ``reports.py``).
"""

from __future__ import annotations

import re
from collections import Counter
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from typing import NamedTuple

from engine.case.authored.models import (
    AuthoredAnswer,
    AuthoredCase,
    AuthoredOpportunity,
    AuthoredSlot,
)

DEFAULT_CHOICE_BUDGET = 6
PLAN_SHAPE_WIDTH = 30.0
PLAN_SHAPE_HEIGHT = 20.0
"""Each place is drawn as a shape this wide and tall (percent of the plan's width
and height) centred on its position, with its number and short name inside. The
shapes are the same for every place, on phones and on the TV."""
PLAN_SHAPE_MARGIN = 2.0
"""Clear space between two shapes (percent), so a thumb never hits two and a
drawing or mark by one shape never lands on another."""
MAX_SHOWN_NAME = 40
"""The longest short name a concept may have, in characters."""
MAX_PLACE_NAME = 16
"""The longest text printed inside a place's shape (its short name, else its
label), in characters, so it fits the shape on the narrowest phone."""
MAX_PLACES_PER_BEAT = 6
"""Most plan places one beat may offer. More and the plan is a crowd, not a
choice."""

MALFORMED = "A0"
RULE_NAMES: dict[str, str] = {
    "A0": "malformed_file",
    "A1": "ids_duplicate_or_unknown",
    "A2": "truth_not_redundant",
    "A3": "case_not_solvable_in_budget",
    "A4": "deception_not_exposable",
    "A5": "opportunity_unreachable_or_beat_thin",
    "A6": "answer_unobtainable_or_slot_too_easy",
    "A7": "plan_crowded_or_untappable",
    "A8": "conversation_unfair",
    "A9": "opening_reveals_truth_or_answer",
    "A10": "bookkeeping_shown_as_a_find",
}


@dataclass(frozen=True)
class RuleOutcome:
    rule: str
    name: str
    status: str
    """``pass``, ``fail`` or ``not_run`` (an earlier rule failed first)."""
    checked: int
    problems: tuple[str, ...]

    @property
    def problem_count(self) -> int:
        return len(self.problems)


@dataclass(frozen=True)
class CaseCheck:
    outcomes: tuple[RuleOutcome, ...]
    participant_counts: tuple[int, ...]
    min_paid_choices: int | None
    warnings: tuple[str, ...] = ()
    """What a player would see and should not, but which breaks no rule. For the
    author only, like ``problems``. A warning never refuses a case."""

    @property
    def passed(self) -> bool:
        return all(o.status == "pass" for o in self.outcomes)

    @property
    def first_failure(self) -> RuleOutcome | None:
        return next((o for o in self.outcomes if o.status == "fail"), None)


class AuthoredCaseRefused(Exception):
    """A case was refused. ``str()`` is the rule's name only, so logs stay clean.

    The author's detail is on ``check``.
    """

    def __init__(self, check: CaseCheck) -> None:
        failure = check.first_failure
        assert failure is not None
        super().__init__(failure.name)
        self.check = check
        self.rule = failure.rule
        self.name = failure.name


def check_case(
    case: AuthoredCase,
    *,
    beat_order: Sequence[str],
    budget: int = DEFAULT_CHOICE_BUDGET,
) -> CaseCheck:
    """Run A1 to A10. ``beat_order`` is the arc's beats, first to last."""
    ids_outcome = _a1_ids(case, beat_order)
    outcomes = [ids_outcome]
    min_paid: int | None = None
    if ids_outcome.status == "fail":
        outcomes.extend(
            _not_run(rule)
            for rule in ("A2", "A3", "A4", "A5", "A6", "A7", "A8", "A9", "A10")
        )
    else:
        order = tuple(beat_order)
        outcomes.append(_a2_redundancy(case, order))
        a3, min_paid = _a3_solvable(case, order, budget)
        outcomes.append(a3)
        outcomes.append(_a4_deceptions(case, order))
        outcomes.append(_a5_reachable(case, order))
        outcomes.append(_a6_answers(case, order))
        outcomes.append(_a7_plan(case, order))
        outcomes.append(_a8_conversations(case, order))
        outcomes.append(_a9_opening(case))
        outcomes.append(_a10_bookkeeping(case))
    return CaseCheck(
        outcomes=tuple(outcomes),
        participant_counts=tuple(case.supported_participant_counts),
        min_paid_choices=min_paid,
        warnings=_shown_name_warnings(case),
    )


def _not_run(rule: str) -> RuleOutcome:
    return RuleOutcome(rule, RULE_NAMES[rule], "not_run", 0, ())


def _outcome(rule: str, checked: int, problems: list[str]) -> RuleOutcome:
    return RuleOutcome(
        rule,
        RULE_NAMES[rule],
        "fail" if problems else "pass",
        checked,
        tuple(problems),
    )


# --- A1: ids -----------------------------------------------------------------


def _a1_ids(case: AuthoredCase, beat_order: Sequence[str]) -> RuleOutcome:
    problems: list[str] = []
    checked = 0

    id_groups: dict[str, list[str]] = {
        "cast": [c.cast_id for c in case.cast],
        "subject": [s.subject_id for s in case.subjects],
        "concept": [c.concept_id for c in case.concepts],
        "opportunity": [o.opportunity_id for o in case.opportunities],
        "essential truth": [t.truth_id for t in case.essential_truths],
        "solution slot": [s.slot_id for s in case.solution],
        "beat": list(beat_order),
    }
    for kind, ids in id_groups.items():
        checked += len(ids)
        for item, number in Counter(ids).items():
            if number > 1:
                problems.append(f"duplicate {kind} id {item!r} ({number} times)")

    cast_ids = set(id_groups["cast"])
    subject_ids = set(id_groups["subject"])
    concept_ids = set(id_groups["concept"])
    beat_ids = set(beat_order)

    def known(kind: str, known_ids: set[str], where: str, ref: str) -> None:
        nonlocal checked
        checked += 1
        if ref not in known_ids:
            problems.append(f"{where} refers to unknown {kind} {ref!r}")

    for cast in case.cast:
        for ref in cast.knows:
            known("concept", concept_ids, f"cast {cast.cast_id!r}", ref)
    for ref in case.opening:
        known("concept", concept_ids, "opening", ref)
    for opp in case.opportunities:
        where = f"opportunity {opp.opportunity_id!r}"
        known("subject", subject_ids, where, opp.subject_id)
        for ref in opp.beats:
            known("beat", beat_ids, where, ref)
        for ref in [*opp.requires, *opp.excludes, *opp.gives]:
            known("concept", concept_ids, where, ref)
    opportunity_ids = set(id_groups["opportunity"])
    for subject in case.subjects:
        confrontation = subject.confrontation
        if confrontation is None:
            continue
        where = f"subject {subject.subject_id!r} conversation"
        for ref in confrontation.openers:
            known("opportunity", opportunity_ids, where, ref)
        for catch in confrontation.catches:
            known("concept", concept_ids, where, catch.concept_id)
            for ref in catch.gives:
                known("concept", concept_ids, where, ref)
    for truth in case.essential_truths:
        for number, route in enumerate(truth.routes, start=1):
            for ref in route.concepts:
                known(
                    "concept",
                    concept_ids,
                    f"truth {truth.truth_id!r} route {number}",
                    ref,
                )
    for deception in case.deceptions:
        where = f"deception {deception.concept_id!r}"
        known("concept", concept_ids, where, deception.concept_id)
        for ref in deception.exposed_by:
            known("concept", concept_ids, where, ref)
    for slot in case.solution:
        where = f"slot {slot.slot_id!r}"
        value_ids = cast_ids if slot.kind == "cast" else concept_ids
        for value in slot.options or ():
            known(slot.kind, value_ids, where, value)
        for answer in slot.accepted:
            known(slot.kind, value_ids, where, answer.value)
            for ref in answer.needs:
                known("concept", concept_ids, where, ref)
    return _outcome("A1", checked, problems)


# --- shared search helpers -----------------------------------------------------


def _reach(
    case: AuthoredCase,
    beat_order: Sequence[str],
    removed: frozenset[str] = frozenset(),
) -> tuple[frozenset[str], frozenset[str]]:
    """Everything a player could ever hold, and every opportunity they could
    ever take, ignoring the budget but obeying beats and prerequisites."""
    held = set(case.opening)
    taken: set[str] = set()
    opportunities = case.rule_opportunities()
    for beat in beat_order:
        changed = True
        while changed:
            changed = False
            for opp in opportunities:
                oid = opp.opportunity_id
                if oid in removed or oid in taken or beat not in opp.beats:
                    continue
                if set(opp.requires) & set(opp.excludes):
                    continue
                if set(opp.requires) <= held:
                    taken.add(oid)
                    held.update(opp.gives)
                    changed = True
    return frozenset(held), frozenset(taken)


def _answer_needs(slot: AuthoredSlot, answer: AuthoredAnswer) -> set[str]:
    needs = set(answer.needs)
    if slot.kind == "concept" and (slot.options is None or not needs):
        needs.add(answer.value)
    return needs


# --- A2: redundancy ----------------------------------------------------------


def _a2_redundancy(case: AuthoredCase, beat_order: Sequence[str]) -> RuleOutcome:
    problems: list[str] = []
    full_held, _ = _reach(case, beat_order)
    reach_without = {
        opp.opportunity_id: _reach(case, beat_order, frozenset({opp.opportunity_id}))[0]
        for opp in case.opportunities
    }
    for truth in case.essential_truths:
        if len(truth.routes) < 2:
            problems.append(f"truth {truth.truth_id!r} has fewer than two routes")
            continue
        if not any(set(r.concepts) <= full_held for r in truth.routes):
            continue
        for oid, held in reach_without.items():
            if not any(set(r.concepts) <= held for r in truth.routes):
                problems.append(
                    f"truth {truth.truth_id!r}: every route needs opportunity {oid!r}"
                )
    return _outcome("A2", len(case.essential_truths), problems)


# --- A3: solvable by one player within the budget ------------------------------


def _a3_solvable(
    case: AuthoredCase, beat_order: Sequence[str], budget: int
) -> tuple[RuleOutcome, int | None]:
    best = _min_paid_choices(case, beat_order, budget)
    problems: list[str] = []
    if best is None:
        paid = sum(1 for o in case.opportunities if o.cost > 0)
        needed = _min_paid_choices(case, beat_order, paid, above=budget)
        detail = (
            "cannot be solved at all"
            if needed is None
            else f"needs {needed} paid choices, budget is {budget}"
        )
        problems.extend(
            f"participant count {n}: {detail}"
            for n in case.supported_participant_counts
        )
    return (
        _outcome("A3", len(case.supported_participant_counts), problems),
        best,
    )


def _min_paid_choices(
    case: AuthoredCase, beat_order: Sequence[str], budget: int, *, above: int = -1
) -> int | None:
    """Fewest paid choices one player needs to reach a route to every truth and
    hold an accepted answer for every slot. Exact search, no model. ``above`` is
    a budget already known to be too small."""
    opportunities = case.rule_opportunities()

    # A held concept can affect this search only if it satisfies a goal, unlocks
    # an opportunity that can eventually satisfy one, or hides one (``excludes``).
    # Work backwards through all alternatives, including prerequisites obtained
    # for free.
    relevant = {
        concept
        for truth in case.essential_truths
        for route in truth.routes
        for concept in route.concepts
    }
    for slot in case.solution:
        for answer in slot.accepted:
            relevant.update(_answer_needs(slot, answer))
    while True:
        before = len(relevant)
        for opp in opportunities:
            if not relevant.isdisjoint(opp.gives):
                relevant.update(opp.requires)
                relevant.update(opp.excludes)
        if len(relevant) == before:
            break

    # Each relevant concept is one bit, so a set of holdings is one number.
    bits = {concept: 1 << n for n, concept in enumerate(sorted(relevant))}

    def mask(concepts: Iterable[str]) -> int:
        return sum(bits[c] for c in relevant.intersection(concepts))

    # A free opportunity that hides nothing and gives nothing that hides another
    # can only help, so it is always taken at once. Every other opportunity is a
    # branch: taking it may close a door, so the order matters.
    blockers = {concept for opp in opportunities for concept in opp.excludes}
    by_beat: list[tuple[list[_Step], list[_Step]]] = []
    for beat in beat_order:
        always: list[_Step] = []
        branching: list[_Step] = []
        for opp in opportunities:
            if beat not in opp.beats or relevant.isdisjoint(opp.gives):
                continue
            if set(opp.requires) & set(opp.excludes):
                continue
            step = _Step(
                mask(opp.requires),
                mask(opp.excludes),
                mask(opp.gives),
                1 if opp.cost > 0 else 0,
            )
            if opp.cost == 0 and not opp.excludes and blockers.isdisjoint(opp.gives):
                always.append(step)
            else:
                branching.append(step)
        by_beat.append((always, branching))

    goals = [
        [mask(route.concepts) for route in truth.routes]
        for truth in case.essential_truths
    ]
    goals += [
        [mask(_answer_needs(slot, answer)) for answer in slot.accepted]
        for slot in case.solution
    ]
    opening = mask(case.opening)
    # With nothing hidden and nothing to pay, a player holds the most they ever
    # could. If that is not enough, no order of choices is.
    everything = opening
    for always, branching in by_beat:
        everything = _close([*always, *branching], everything)
    if not _meets(goals, everything):
        return None

    # The number of holdings to look at grows steeply with the budget, so small
    # budgets are tried first, one at a time and then in doubling steps.
    allowed = above
    while allowed < budget:
        allowed = min(budget, allowed + 1 if allowed < 6 else allowed * 2)
        cheapest = _cheapest_within(allowed, opening, by_beat, goals)
        if cheapest is not None:
            return cheapest
    return None


def _close(steps: Sequence[_Step], held: int) -> int:
    """What is held once every step in ``steps`` that can be taken is taken."""
    while True:
        before = held
        for step in steps:
            if step.needs & ~held == 0:
                held |= step.gives
        if held == before:
            return held


def _meets(goals: Sequence[Sequence[int]], held: int) -> bool:
    return all(any(need & ~held == 0 for need in goal) for goal in goals)


def _cheapest_within(
    budget: int,
    opening: int,
    by_beat: Sequence[tuple[Sequence[_Step], Sequence[_Step]]],
    goals: Sequence[Sequence[int]],
) -> int | None:
    """The least any order of choices pays to meet every goal, up to ``budget``."""
    layer = {opening: 0}
    for always, branching in by_beat:
        best: dict[int, int] = {}
        for held, spent in layer.items():
            closed = _close(always, held)
            if spent < best.get(closed, budget + 1):
                best[closed] = spent
        # Costs are 0 or 1, so each price has its own pile, cheapest first.
        piles: list[list[int]] = [[] for _ in range(budget + 1)]
        for held, spent in best.items():
            piles[spent].append(held)
        for spent, pile in enumerate(piles):
            while pile:
                held = pile.pop()
                if spent > best[held]:
                    continue
                for needs, blocked, gives, cost in branching:
                    total = spent + cost
                    if (
                        total > budget
                        or needs & ~held
                        or blocked & held
                        or not gives & ~held
                    ):
                        continue
                    grown = _close(always, held | gives)
                    if total < best.get(grown, budget + 1):
                        best[grown] = total
                        piles[total].append(grown)
        layer = best
    return min(
        (spent for held, spent in layer.items() if _meets(goals, held)), default=None
    )


class _Step(NamedTuple):
    needs: int
    blocked: int
    gives: int
    cost: int


# --- A4: deceptions ------------------------------------------------------------


def _a4_deceptions(case: AuthoredCase, beat_order: Sequence[str]) -> RuleOutcome:
    problems: list[str] = []
    held, _ = _reach(case, beat_order)
    standing = {c.concept_id: c.standing for c in case.concepts}
    misleading = [c.concept_id for c in case.concepts if c.standing == "misleading"]
    by_concept = {d.concept_id: d for d in case.deceptions}
    for concept_id in misleading:
        deception = by_concept.get(concept_id)
        if deception is None or not deception.exposed_by:
            problems.append(
                f"misleading concept {concept_id!r} has nothing exposing it"
            )
            continue
        true_exposers = [e for e in deception.exposed_by if standing[e] == "true"]
        if not true_exposers:
            problems.append(f"misleading concept {concept_id!r} has no true exposer")
        elif not any(e in held for e in true_exposers):
            problems.append(f"exposers of {concept_id!r} can never be obtained")
    problems.extend(
        f"deception names {d.concept_id!r}, which is not misleading"
        for d in case.deceptions
        if standing[d.concept_id] != "misleading"
    )
    return _outcome("A4", len(misleading), problems)


# --- A5: reachable opportunities, enough choices per beat ----------------------


def _a5_reachable(case: AuthoredCase, beat_order: Sequence[str]) -> RuleOutcome:
    problems: list[str] = []
    _, taken = _reach(case, beat_order)
    problems.extend(
        f"opportunity {o.opportunity_id!r} can never become available"
        for o in case.opportunities
        if o.opportunity_id not in taken
    )
    opening = set(case.opening)
    choice_beats = [
        beat for beat in beat_order if any(beat in o.beats for o in case.opportunities)
    ]
    for beat in choice_beats:
        fresh = sum(
            1
            for o in case.opportunities
            if beat in o.beats and set(o.requires) <= opening
        )
        if fresh < 2:
            problems.append(f"beat {beat!r} offers a fresh player {fresh} choice(s)")
    return _outcome("A5", len(case.opportunities) + len(choice_beats), problems)


# --- A6: answers ---------------------------------------------------------------


def _a6_answers(case: AuthoredCase, beat_order: Sequence[str]) -> RuleOutcome:
    problems: list[str] = []
    held, _ = _reach(case, beat_order)
    true_concepts = {c.concept_id for c in case.concepts if c.standing == "true"}
    not_selectable = {c.cast_id for c in case.cast if not c.nameable}
    for slot in case.solution:
        accepted_values = {a.value for a in slot.accepted}
        problems.extend(
            f"slot {slot.slot_id!r}: accepted answer {a.value!r} is a hidden "
            "marker, which a player is never offered"
            for a in slot.accepted
            if slot.kind == "concept" and a.value in case.hidden_concept_ids
        )
        for answer in slot.accepted:
            if not _answer_needs(slot, answer) <= held:
                problems.append(
                    f"slot {slot.slot_id!r}: accepted answer {answer.value!r} "
                    "needs a concept that can never be obtained"
                )
        if slot.kind == "cast":
            problems.extend(
                f"slot {slot.slot_id!r}: accepted answer {a.value!r} "
                "is a cast member a player may not name"
                for a in slot.accepted
                if a.value in not_selectable
            )
        if slot.options is not None:
            where = f"slot {slot.slot_id!r}"
            offered = set(slot.options)
            if not 3 <= len(slot.options) <= 6:
                problems.append(f"{where} needs three to six options")
            if len(offered) != len(slot.options):
                problems.append(f"{where} repeats an option")
            if len(accepted_values) != 1 or not accepted_values <= offered:
                problems.append(f"{where} must offer exactly one accepted value")
            if slot.kind == "cast" and offered & not_selectable:
                problems.append(f"{where} offers a cast member a player may not name")
            if slot.kind == "concept" and offered & case.hidden_concept_ids:
                problems.append(f"{where} offers a hidden marker")
            if slot.kind == "concept" and (offered - accepted_values) & true_concepts:
                problems.append(f"{where} offers a proven concept as a distractor")
            continue
        wrong = _wrong_answers(case, slot, accepted_values, held)
        if len(wrong) < 2:
            problems.append(
                f"slot {slot.slot_id!r} has {len(wrong)} obtainable wrong answer(s)"
            )
    return _outcome("A6", len(case.solution), problems)


# --- A7: the site plan can be tapped, and is not a crowd ------------------------


def _a7_plan(case: AuthoredCase, beat_order: Sequence[str]) -> RuleOutcome:
    """A case with no plan positions passes with nothing checked. Where there
    are positions: every place's shape sits wholly on the plan, no two shapes in
    a beat overlap, no beat offers more places than the plan can show, the
    text printed inside a shape is short, and every short name a shared screen
    prints is short."""
    placed = [s for s in case.subjects if s.plan is not None]
    problems: list[str] = []
    half_w, half_h = PLAN_SHAPE_WIDTH / 2, PLAN_SHAPE_HEIGHT / 2
    for subject in placed:
        assert subject.plan is not None
        x, y = subject.plan.x, subject.plan.y
        if not (half_w <= x <= 100 - half_w and half_h <= y <= 100 - half_h):
            problems.append(
                f"subject {subject.subject_id!r} sits so near an edge of the plan "
                f"that its shape would be clipped (x {half_w} to {100 - half_w}, "
                f"y {half_h} to {100 - half_h})"
            )
        shown = subject.name or subject.label
        if len(shown) > MAX_PLACE_NAME:
            problems.append(
                f"subject {subject.subject_id!r} prints {len(shown)} characters "
                f"in its shape; give it a name of at most {MAX_PLACE_NAME}"
            )
    if placed:
        for subject in case.subjects:
            if subject.name is not None and len(subject.name) > MAX_SHOWN_NAME:
                problems.append(
                    f"subject {subject.subject_id!r} has a name over "
                    f"{MAX_SHOWN_NAME} characters"
                )
        for concept in case.concepts:
            if concept.name is not None and len(concept.name) > MAX_SHOWN_NAME:
                problems.append(
                    f"concept {concept.concept_id!r} has a name over "
                    f"{MAX_SHOWN_NAME} characters"
                )
    on_plan = {s.subject_id for s in placed}
    for beat in beat_order:
        places = {
            o.subject_id
            for o in case.opportunities
            if beat in o.beats and o.subject_id in on_plan
        }
        if len(places) > MAX_PLACES_PER_BEAT:
            problems.append(
                f"beat {beat!r} offers {len(places)} places on the plan, "
                f"more than {MAX_PLACES_PER_BEAT}"
            )
        shown_places = [s for s in placed if s.subject_id in places]
        for i, first in enumerate(shown_places):
            for second in shown_places[i + 1 :]:
                assert first.plan is not None and second.plan is not None
                across = abs(first.plan.x - second.plan.x)
                down = abs(first.plan.y - second.plan.y)
                if (
                    across < PLAN_SHAPE_WIDTH + PLAN_SHAPE_MARGIN
                    and down < PLAN_SHAPE_HEIGHT + PLAN_SHAPE_MARGIN
                ):
                    problems.append(
                        f"beat {beat!r}: subjects {first.subject_id!r} and "
                        f"{second.subject_id!r} overlap on the plan (need "
                        f"{PLAN_SHAPE_WIDTH + PLAN_SHAPE_MARGIN} across or "
                        f"{PLAN_SHAPE_HEIGHT + PLAN_SHAPE_MARGIN} down)"
                    )
    return _outcome("A7", len(placed), problems)


# --- A8: a conversation is fair ---------------------------------------------------


def _used_concepts(case: AuthoredCase) -> set[str]:
    """Every concept something in the case reads: a prerequisite, a hider, a
    route, an answer, an exposer, an exposed lie."""
    used: set[str] = set()
    for opp in case.opportunities:
        used.update(opp.requires)
        used.update(opp.excludes)
    for truth in case.essential_truths:
        for route in truth.routes:
            used.update(route.concepts)
    for slot in case.solution:
        for answer in slot.accepted:
            used.update(_answer_needs(slot, answer))
    for deception in case.deceptions:
        used.add(deception.concept_id)
        used.update(deception.exposed_by)
    for subject in case.subjects:
        if subject.confrontation is not None:
            used.update(c.concept_id for c in subject.confrontation.catches)
    return used


def _a8_conversations(case: AuthoredCase, beat_order: Sequence[str]) -> RuleOutcome:
    """Where a subject has a conversation: at most one opener per beat, the
    opener gives a hidden concept, every question in that beat needs it, no
    opportunity needs and hides the same concept, every question can be asked in
    some order, every catch rests on a visible finding a player can hold, no two
    catches share one, and everything a catch gives is read by something."""
    problems: list[str] = []
    checked = 0
    by_id = {o.opportunity_id: o for o in case.opportunities}
    hidden = case.hidden_concept_ids
    full_held, _ = _reach(case, beat_order)
    used = _used_concepts(case)

    for opp in case.opportunities:
        both = set(opp.requires) & set(opp.excludes)
        if both:
            problems.append(
                f"opportunity {opp.opportunity_id!r} both needs and is hidden by "
                f"{sorted(both)[0]!r}, so it can never be offered"
            )

    for subject in case.subjects:
        confrontation = subject.confrontation
        if confrontation is None:
            continue
        checked += 1
        where = f"subject {subject.subject_id!r}"
        openers = [by_id[i] for i in confrontation.openers if i in by_id]
        for opener in openers:
            if opener.subject_id != subject.subject_id:
                problems.append(
                    f"{where}: opener {opener.opportunity_id!r} is about a "
                    "different subject"
                )
            if not any(g in hidden for g in opener.gives):
                problems.append(
                    f"{where}: opener {opener.opportunity_id!r} gives no hidden "
                    "concept, so nothing can need the conversation to be open"
                )
        for beat in beat_order:
            offered = [o for o in openers if beat in o.beats]
            if len(offered) > 1:
                problems.append(f"{where}: more than one opener in beat {beat!r}")
        catch_concepts = [c.concept_id for c in confrontation.catches]
        for concept_id, number in Counter(catch_concepts).items():
            if number > 1:
                problems.append(
                    f"{where}: finding {concept_id!r} causes more than one catch"
                )
        for catch in confrontation.catches:
            if catch.concept_id in hidden:
                problems.append(
                    f"{where}: catch on {catch.concept_id!r}, which is hidden and "
                    "so can never be shown"
                )
            elif catch.concept_id not in full_held:
                problems.append(
                    f"{where}: catch on {catch.concept_id!r}, which no player can "
                    "ever hold"
                )
            problems.extend(
                f"{where}: a catch gives {given!r}, which nothing uses"
                for given in catch.gives
                if given not in used
            )
        for opener in openers:
            problems.extend(
                _conversation_problems(
                    case, subject.subject_id, opener, full_held, hidden, where
                )
            )
    return _outcome("A8", checked, problems)


def _conversation_problems(
    case: AuthoredCase,
    subject_id: str,
    opener: AuthoredOpportunity,
    full_held: frozenset[str],
    hidden: frozenset[str],
    where: str,
) -> list[str]:
    subject = next(s for s in case.subjects if s.subject_id == subject_id)
    confrontation = subject.confrontation
    assert confrontation is not None
    beats = set(opener.beats)
    questions = [
        o
        for o in case.opportunities
        if o.subject_id == subject_id
        and o.opportunity_id not in confrontation.openers
        and beats & set(o.beats)
    ]
    problems: list[str] = []
    for question in questions:
        if not set(question.requires) & set(opener.gives):
            problems.append(
                f"{where}: question {question.opportunity_id!r} does not need the "
                "conversation to be open"
            )
    # Every order a player could play the conversation in, with every finding
    # the case lets anyone hold, and one finding shown at most.
    made_here = {
        concept
        for gives in (
            *(question.gives for question in questions),
            *(catch.gives for catch in confrontation.catches),
        )
        for concept in gives
        if concept in hidden
    }
    start = frozenset((full_held - made_here) | set(opener.gives))
    seen: set[tuple[frozenset[str], frozenset[str], bool]] = set()
    askable: set[str] = set()
    stack: list[tuple[frozenset[str], frozenset[str], bool]] = [
        (start, frozenset(), False)
    ]
    while stack:
        state = stack.pop()
        if state in seen:
            continue
        seen.add(state)
        held, asked, shown = state
        for question in questions:
            qid = question.opportunity_id
            if (
                qid in asked
                or not set(question.requires) <= held
                or set(question.excludes) & held
            ):
                continue
            askable.add(qid)
            stack.append((held | set(question.gives), asked | {qid}, shown))
        if not shown:
            stack.extend(
                (held | set(catch.gives), asked, True)
                for catch in confrontation.catches
                if catch.concept_id in held and catch.concept_id not in hidden
            )
    problems.extend(
        f"{where}: question {q.opportunity_id!r} can never be asked in any order"
        for q in questions
        if q.opportunity_id not in askable and not set(q.requires) & set(q.excludes)
    )
    return problems


def _wrong_answers(
    case: AuthoredCase,
    slot: AuthoredSlot,
    accepted_values: set[str],
    held: frozenset[str],
) -> list[str]:
    if slot.kind == "cast":
        return [
            c.cast_id
            for c in case.cast
            if c.nameable and c.cast_id not in accepted_values
        ]
    return [
        c.concept_id
        for c in case.concepts
        if c.concept_id in held and c.concept_id not in accepted_values
    ]


def _a9_opening(case: AuthoredCase) -> RuleOutcome:
    """The information granted to everyone must not establish a goal."""
    held = set(case.opening)
    problems = [
        f"opening completes truth {truth.truth_id!r}"
        for truth in case.essential_truths
        if any(set(route.concepts) <= held for route in truth.routes)
    ]
    problems.extend(
        f"opening proves an answer in slot {slot.slot_id!r}"
        for slot in case.solution
        if any(_answer_needs(slot, answer) <= held for answer in slot.accepted)
    )
    return _outcome("A9", len(case.essential_truths) + len(case.solution), problems)


# --- A10: bookkeeping is never shown ----------------------------------------------


def _a10_bookkeeping(case: AuthoredCase) -> RuleOutcome:
    """A concept that only opens or closes other opportunities is bookkeeping:
    no truth, answer, lie, catch, opening or cast member uses what it says. A
    player would still see it as a finding, so the author must decide. Hide it,
    or give it a name or a drawing because it is a real find.

    What a concept is comes from how the case uses it, never from its label."""
    gates = {
        concept_id
        for opp in case.opportunities
        for concept_id in (*opp.requires, *opp.excludes)
    }
    given = {concept_id for opp in case.opportunities for concept_id in opp.gives}
    says_something = set(case.opening)
    for member in case.cast:
        says_something.update(member.knows)
    for truth in case.essential_truths:
        for route in truth.routes:
            says_something.update(route.concepts)
    for slot in case.solution:
        for answer in slot.accepted:
            says_something.update(_answer_needs(slot, answer))
        if slot.kind == "concept":
            says_something.update(slot.options or ())
    for deception in case.deceptions:
        says_something.add(deception.concept_id)
        says_something.update(deception.exposed_by)
    for subject in case.subjects:
        if subject.confrontation is not None:
            for catch in subject.confrontation.catches:
                says_something.add(catch.concept_id)
                given.update(catch.gives)
    problems = [
        f"concept {c.concept_id!r} only opens or closes other opportunities, and "
        "a player would be shown it as a find; mark it hidden, or give it a name"
        for c in case.concepts
        if c.concept_id in (gates & given) - says_something
        and not (c.hidden or (c.name or "").strip() or c.drawing)
    ]
    return _outcome("A10", len(case.concepts), problems)


# --- Warnings: names that look broken ---------------------------------------------

_QUOTE_OPENS = re.compile(r"(?<!\w)'(?=\w)")
_QUOTE_CLOSES = re.compile(r"(?<=[^\s'])'(?!\w)")
_CURLY_CLOSES = re.compile("\u2019(?!\\w)")


def _quote_left_open(text: str) -> bool:
    """An apostrophe inside or at the end of a word opens nothing."""
    return (
        text.count('"') % 2 == 1
        or text.count("\u201c") > text.count("\u201d")
        or text.count("\u2018") > len(_CURLY_CLOSES.findall(text))
        or len(_QUOTE_OPENS.findall(text)) > len(_QUOTE_CLOSES.findall(text))
    )


def _shown_name_warnings(case: AuthoredCase) -> tuple[str, ...]:
    """Each find whose printed name (its name, else its label) looks cut off."""
    warnings: list[str] = []
    for concept in case.concepts:
        if concept.hidden:
            continue
        shown = (concept.name or concept.label).strip()
        if shown.endswith(("...", "\u2026")):
            warnings.append(f"concept {concept.concept_id!r} has a name cut short")
        if _quote_left_open(shown):
            warnings.append(
                f"concept {concept.concept_id!r} has a name that opens a quote "
                "and never closes it"
            )
    return tuple(warnings)
