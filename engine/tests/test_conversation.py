"""Conversations with a subject (AW-399 M3): the case format (``excludes``,
hidden concepts, a per-subject confrontation), the fairness rule that reads them,
asking in an order, and showing a finding.

Made-up case only: ``fixtures/authored_case/valid_case_with_conversation.json``.
The fixture's porter is talked to in ``beat_one``: a friendly question first
warms him up (the night question then gets the fuller answer), the night
question first rattles him (he then gives short answers), showing the ledger
makes him squirm and unlocks one more question, showing anything else gets a
shrug.
"""

from __future__ import annotations

import copy
import heapq
import json
import random
from collections.abc import AsyncIterator, Callable
from itertools import count
from pathlib import Path
from typing import Any
from uuid import uuid4

import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from engine.arc.models import ArcDefinition
from engine.case.authored import (
    AuthoredCase,
    AuthoredCaseRefused,
    CaseCheck,
    check_case,
    parse_authored_case,
    rules,
)
from engine.case.authored.rules import RuleOutcome
from engine.db.testing import make_sqlite_session_factory
from engine.events.models import AudienceTarget
from engine.session.choices import choose, read_holdings, read_menu, share_finding
from engine.session.conversation import read_conversation, show_finding
from engine.session.phases import RoundError, host_move_on, tick
from engine.session.site_plan import public_plan
from engine.tests.case_goals import route_done, slots_done
from engine.tests.rounds_support import (
    Recorder,
    Seated,
    at,
    phased_arc,
    reach_phase,
    seat_session,
)

FIXTURES = Path(__file__).resolve().parent / "fixtures" / "authored_case"
PLAIN = FIXTURES / "valid_case.json"
CONVERSATION = FIXTURES / "valid_case_with_conversation.json"
BEATS = ["opening", "beat_one", "beat_two", "beat_three", "finale"]
SUBJECT = "s_porter"

Raw = dict[str, Any]


def raw(path: Path = CONVERSATION) -> Raw:
    return json.loads(path.read_text(encoding="utf-8"))


def check(data: Raw) -> CaseCheck:
    return check_case(parse_authored_case(data), beat_order=BEATS)


def outcome(result: CaseCheck, rule: str) -> RuleOutcome:
    return next(o for o in result.outcomes if o.rule == rule)


def by_id(items: list[Raw], key: str, value: str) -> Raw:
    return next(i for i in items if i[key] == value)


class TestFormat:
    def test_a_case_with_no_conversation_still_loads_and_passes_every_rule(
        self,
    ) -> None:
        result = check(raw(PLAIN))
        assert result.passed
        assert outcome(result, "A8").status == "pass"
        assert outcome(result, "A8").checked == 0

    def test_the_conversation_case_passes_every_rule_at_two_three_and_four(
        self,
    ) -> None:
        result = check(raw())
        assert result.passed
        assert outcome(result, "A8").checked == 1
        assert result.participant_counts == (2, 3, 4)

    def test_an_unknown_field_on_a_confrontation_is_refused(self) -> None:
        data = raw()
        by_id(data["subjects"], "subject_id", SUBJECT)["confrontation"]["wink"] = 1
        with pytest.raises(AuthoredCaseRefused):
            parse_authored_case(data)

    def test_an_opener_that_is_not_an_opportunity_is_refused_by_the_id_rule(
        self,
    ) -> None:
        data = raw()
        by_id(data["subjects"], "subject_id", SUBJECT)["confrontation"]["openers"] = [
            "o_nowhere"
        ]
        result = check(data)
        assert result.first_failure is not None and result.first_failure.rule == "A1"

    def test_an_excluded_concept_that_does_not_exist_is_refused_by_the_id_rule(
        self,
    ) -> None:
        data = raw()
        by_id(data["opportunities"], "opportunity_id", "q_ledger")["excludes"] = [
            "c_nowhere"
        ]
        result = check(data)
        assert result.first_failure is not None and result.first_failure.rule == "A1"


class TestFairness:
    def test_a_catch_that_gives_a_concept_nothing_uses_is_refused(self) -> None:
        data = raw()
        catch = by_id(data["subjects"], "subject_id", SUBJECT)["confrontation"][
            "catches"
        ][0]
        catch["gives"] = ["c_orphan"]
        a8 = outcome(check(data), "A8")
        assert a8.status == "fail"
        assert any("which nothing uses" in p for p in a8.problems)

    def test_a_fourth_question_that_can_never_unlock_is_refused(self) -> None:
        data = raw()
        by_id(data["opportunities"], "opportunity_id", "q_why")["requires"] = [
            "tk_talk",
            "tk_never_given",
        ]
        data["concepts"].append(
            {
                "concept_id": "tk_never_given",
                "label": "token",
                "text": "A private marker.",
                "standing": "true",
                "hidden": True,
            }
        )
        a8 = outcome(check(data), "A8")
        assert a8.status == "fail"
        assert any("'q_why' can never be asked" in p for p in a8.problems)

    def test_removing_the_catch_leaves_the_fourth_question_locked_and_refused(
        self,
    ) -> None:
        data = raw()
        by_id(data["subjects"], "subject_id", SUBJECT)["confrontation"]["catches"] = []
        result = check(data)
        assert not result.passed

    def test_a_token_that_is_both_required_and_excluded_is_refused(self) -> None:
        data = raw()
        question = by_id(data["opportunities"], "opportunity_id", "q_ledger")
        question["requires"] = ["tk_talk", "tk_warm"]
        question["excludes"] = ["tk_warm"]
        a8 = outcome(check(data), "A8")
        assert a8.status == "fail"
        assert any("both needs and is hidden by" in p for p in a8.problems)

    def test_a_question_that_does_not_need_the_conversation_is_refused(self) -> None:
        data = raw()
        by_id(data["opportunities"], "opportunity_id", "q_ledger")["requires"] = []
        a8 = outcome(check(data), "A8")
        assert a8.status == "fail"
        assert any("does not need the conversation" in p for p in a8.problems)

    def test_a_catch_on_a_hidden_concept_is_refused(self) -> None:
        data = raw()
        by_id(data["subjects"], "subject_id", SUBJECT)["confrontation"]["catches"][0][
            "concept_id"
        ] = "tk_warm"
        a8 = outcome(check(data), "A8")
        assert any("is hidden" in p for p in a8.problems)

    def test_a_catch_on_a_finding_nobody_can_hold_is_refused(self) -> None:
        data = raw()
        by_id(data["subjects"], "subject_id", SUBJECT)["confrontation"]["catches"][0][
            "concept_id"
        ] = "c_orphan"
        a8 = outcome(check(data), "A8")
        assert any("no player can ever hold" in p for p in a8.problems)

    def test_two_catches_on_one_finding_are_refused(self) -> None:
        data = raw()
        catches = by_id(data["subjects"], "subject_id", SUBJECT)["confrontation"][
            "catches"
        ]
        catches.append(copy.deepcopy(catches[0]))
        a8 = outcome(check(data), "A8")
        assert any("more than one catch" in p for p in a8.problems)

    def test_a_conversation_opener_must_give_a_hidden_concept(self) -> None:
        data = raw()
        by_id(data["opportunities"], "opportunity_id", "o_porter_talk")["gives"] = [
            "c_witness"
        ]
        a8 = outcome(check(data), "A8")
        assert any("gives no hidden concept" in p for p in a8.problems)

    def test_the_summary_names_the_rule_and_no_case_text(self) -> None:
        from engine.case.authored import summary_report

        text = summary_report(check(raw()))
        assert "A8 conversation_unfair: PASS" in text
        assert "porter" not in text


class TestPaidChoiceSearchWithExcludes:
    """The search for the fewest paid choices knows an excluded opportunity is
    not offered, so an order that closes a door is not counted as a way through."""

    def test_a_route_through_a_door_the_only_path_closes_is_not_counted(self) -> None:
        data = raw()
        # The one way to the confession is the catch; make the catch the only
        # source and hide the question behind a token the opener itself gives.
        why = by_id(data["opportunities"], "opportunity_id", "q_why")
        why["excludes"] = ["tk_talk"]
        case = parse_authored_case(data)
        assert "A8" in {o.rule for o in check_case(case, beat_order=BEATS).outcomes}
        assert any(
            "both needs and is hidden by" in p
            for o in check_case(case, beat_order=BEATS).outcomes
            for p in o.problems
        )

    def test_the_search_matches_a_brute_force_search_with_excludes(self) -> None:
        rng = random.Random(399)
        template = parse_authored_case(raw(PLAIN))
        agreed = set()
        for index in range(1500):
            concepts = [f"k{i}" for i in range(rng.randint(3, 7))]
            beats = BEATS[1 : rng.randint(2, 3) + 1]
            ops = []
            for j in range(rng.randint(4, 9)):
                ops.append(
                    template.opportunities[0].model_copy(
                        update={
                            "opportunity_id": f"x{j}",
                            "requires": rng.sample(concepts, rng.randrange(2)),
                            "excludes": rng.sample(concepts, rng.randrange(2)),
                            "gives": rng.sample(concepts, rng.randint(1, 2)),
                            "cost": rng.randrange(2),
                            "beats": rng.sample(beats, rng.randint(1, len(beats))),
                        }
                    )
                )
            truth = template.essential_truths[0]
            routes = [
                truth.routes[0].model_copy(
                    update={"concepts": rng.sample(concepts, rng.randint(1, 2))}
                )
            ]
            slot = template.solution[0]
            answers = [
                slot.accepted[0].model_copy(
                    update={"value": rng.choice(concepts), "needs": []}
                )
            ]
            case = template.model_copy(
                update={
                    "concepts": [
                        template.concepts[0].model_copy(update={"concept_id": c})
                        for c in concepts
                    ],
                    "opening": rng.sample(concepts, rng.randrange(2)),
                    "opportunities": ops,
                    "essential_truths": [truth.model_copy(update={"routes": routes})],
                    "solution": [
                        slot.model_copy(update={"kind": "concept", "accepted": answers})
                    ],
                }
            )
            budget = len(ops)
            expected = brute_force_minimum(case, beats, budget)
            assert rules._min_paid_choices(case, beats, budget) == expected, index
            agreed.add(expected is None)
        assert agreed == {False, True}


def brute_force_minimum(
    case: AuthoredCase, beats: list[str], budget: int
) -> int | None:
    """Plain search over every set of held concepts, each opportunity taken one
    at a time in any order, with no pruning. A taken opportunity is remembered, so
    one that has been taken stays taken even if a concept now hides it."""
    layer: dict[tuple[frozenset[str], frozenset[str]], int] = {
        (frozenset(case.opening), frozenset()): 0
    }
    for beat in beats:
        best: dict[tuple[frozenset[str], frozenset[str]], int] = {}
        heap: list[tuple[int, int, frozenset[str], frozenset[str]]] = []
        tie = count()
        for (held, taken), spent in layer.items():
            if spent < best.get((held, taken), budget + 1):
                best[(held, taken)] = spent
                heapq.heappush(heap, (spent, next(tie), held, taken))
        while heap:
            spent, _, held, taken = heapq.heappop(heap)
            if spent > best[(held, taken)]:
                continue
            for opp in case.opportunities:
                if (
                    beat not in opp.beats
                    or opp.opportunity_id in taken
                    or not set(opp.requires) <= held
                    or set(opp.excludes) & held
                ):
                    continue
                cost = 1 if opp.cost > 0 else 0
                if spent + cost > budget:
                    continue
                state = (held | frozenset(opp.gives), taken | {opp.opportunity_id})
                if spent + cost < best.get(state, budget + 1):
                    best[state] = spent + cost
                    heapq.heappush(heap, (spent + cost, next(tie), *state))
        layer = best
    done = [
        spent
        for (held, _), spent in layer.items()
        if route_done(case, held) and slots_done(case, held)
    ]
    return min(done) if done else None


# --- the engine --------------------------------------------------------------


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


async def open_choices(
    db: AsyncSession,
    registered: Callable[[ArcDefinition], None],
    *,
    beat: str = "beat_one",
) -> tuple[Seated, Recorder]:
    arc = phased_arc(case_path=CONVERSATION)
    registered(arc)
    seated = await seat_session(db, arc, players=2)
    rec = Recorder()
    await tick(db, seated.session_id, at(0), rec)
    await reach_phase(db, seated, beat, "choices", at(100), rec)
    return seated, rec


class Table:
    """One game with two players, and short helpers to talk and ask."""

    def __init__(self, db: AsyncSession, seated: Seated, rec: Recorder) -> None:
        self.db = db
        self.seated = seated
        self.rec = rec
        self.clock = 101.0

    def player(self, n: int) -> Any:
        return self.seated.participants[n]

    async def pick(self, who: int, opportunity: str) -> Any:
        self.clock += 1
        return await choose(
            self.db,
            self.seated.session_id,
            self.player(who),
            f"c-{uuid4()}",
            opportunity,
            at(self.clock),
            self.rec,
        )

    async def talk(self, who: int) -> Any:
        return await self.pick(who, "o_porter_talk")

    async def view(self, who: int) -> Any:
        return await read_conversation(
            self.db, self.seated.session_id, self.player(who), SUBJECT
        )

    async def show(self, who: int, concept: str) -> Any:
        self.clock += 1
        return await show_finding(
            self.db,
            self.seated.session_id,
            self.player(who),
            SUBJECT,
            concept,
            at(self.clock),
            self.rec,
        )

    async def replies(self, who: int) -> list[tuple[str, str]]:
        return [(e.prompt, e.reply) for e in (await self.view(who)).exchanges]


@pytest_asyncio.fixture()
async def table(db: AsyncSession, registered: Callable[[ArcDefinition], None]) -> Table:
    seated, rec = await open_choices(db, registered)
    return Table(db, seated, rec)


class TestOpening:
    @pytest.mark.asyncio
    async def test_the_menu_offers_the_opener_but_not_the_questions(
        self, table: Table
    ) -> None:
        menu = await read_menu(table.db, table.seated.session_id, table.player(0))
        ids = {i.opportunity_id for i in menu.items}
        assert "o_porter_talk" in ids
        assert not {i for i in ids if i.startswith("q_")}
        opener = next(i for i in menu.items if i.opportunity_id == "o_porter_talk")
        assert opener.talks and opener.cost == 1
        assert not any(
            i.talks for i in menu.items if i.opportunity_id != opener.opportunity_id
        )

    @pytest.mark.asyncio
    async def test_before_talking_nothing_can_be_asked(self, table: Table) -> None:
        view = await table.view(0)
        assert not view.started and view.questions == () and not view.can_show
        assert view.opener_cost == 1
        with pytest.raises(RoundError) as error:
            await table.pick(0, "q_ledger")
        assert error.value.code == "not_on_menu"

    @pytest.mark.asyncio
    async def test_talking_costs_one_sleuth_and_opens_the_three_starter_questions(
        self, table: Table
    ) -> None:
        before = (
            await read_menu(table.db, table.seated.session_id, table.player(0))
        ).remaining_budget
        result = await table.talk(0)
        assert result.cost == 1 and result.remaining_budget == before - 1
        view = await table.view(0)
        assert view.started and view.greeting == result.content
        assert [q.opportunity_id for q in view.questions] == [
            "q_greet_warm",
            "q_night_cold",
            "q_ledger",
        ]
        assert view.remaining_budget == before - 1

    @pytest.mark.asyncio
    async def test_questions_cost_nothing_inside_the_conversation(
        self, table: Table
    ) -> None:
        await table.talk(0)
        left = (await table.view(0)).remaining_budget
        for question in ("q_greet_warm", "q_night_warm", "q_ledger"):
            result = await table.pick(0, question)
            assert result.cost == 0 and result.remaining_budget == left

    @pytest.mark.asyncio
    async def test_talking_again_is_free_and_changes_nothing(
        self, table: Table
    ) -> None:
        await table.talk(0)
        again = await table.pick(0, "o_porter_talk")
        assert again.cost == 0 and not again.first_time

    @pytest.mark.asyncio
    async def test_the_reply_is_in_the_conversation_as_well_as_the_notes(
        self, table: Table
    ) -> None:
        await table.talk(0)
        result = await table.pick(0, "q_ledger")
        (exchange,) = (await table.view(0)).exchanges
        assert exchange.kind == "question" and exchange.reply == result.content
        held = await read_holdings(table.db, table.seated.session_id, table.player(0))
        assert "c_porter_claim" in {h.concept_id for h in held}

    @pytest.mark.asyncio
    async def test_a_subject_with_no_conversation_in_this_beat_is_refused(
        self, table: Table
    ) -> None:
        with pytest.raises(RoundError) as error:
            await read_conversation(
                table.db, table.seated.session_id, table.player(0), "s_shed"
            )
        assert error.value.code == "no_conversation"


class TestOrderMatters:
    @pytest.mark.asyncio
    async def test_the_same_order_always_gives_the_same_answers(
        self, table: Table
    ) -> None:
        order = ["q_greet_warm", "q_night_warm", "q_ledger"]
        for who in (0, 1):
            await table.talk(who)
            for question in order:
                await table.pick(who, question)
        assert await table.replies(0) == await table.replies(1)
        # And reading the same conversation twice shows the same thing.
        assert await table.replies(0) == await table.replies(0)

    @pytest.mark.asyncio
    async def test_a_friendly_question_first_gets_the_fuller_answer(
        self, table: Table
    ) -> None:
        await table.talk(0)
        await table.pick(0, "q_greet_warm")
        view = await table.view(0)
        offered = {q.opportunity_id for q in view.questions}
        assert "q_night_warm" in offered and "q_night_cold" not in offered
        await table.pick(0, "q_night_warm")
        assert "lantern burned" in (await table.replies(0))[-1][1]

    @pytest.mark.asyncio
    async def test_pressing_first_closes_him_up_for_the_rest(
        self, table: Table
    ) -> None:
        await table.talk(1)
        await table.pick(1, "q_night_cold")
        view = await table.view(1)
        offered = {q.opportunity_id for q in view.questions}
        assert "q_greet_cold" in offered and "q_greet_warm" not in offered

    @pytest.mark.asyncio
    async def test_two_different_orders_give_different_answers(
        self, table: Table
    ) -> None:
        await table.talk(0)
        await table.pick(0, "q_greet_warm")
        await table.pick(0, "q_night_warm")
        await table.talk(1)
        await table.pick(1, "q_night_cold")
        await table.pick(1, "q_greet_cold")
        friendly = dict(await table.replies(0))
        pressed = dict(await table.replies(1))
        assert (
            friendly["Ask where he was on the night"]
            != pressed["Ask where he was on the night"]
        )
        assert friendly["Ask about the weather"] != pressed["Ask about the weather"]

    @pytest.mark.asyncio
    async def test_an_answered_question_is_not_asked_again_in_another_form(
        self, table: Table
    ) -> None:
        await table.talk(0)
        await table.pick(0, "q_night_cold")
        view = await table.view(0)
        assert "q_night_warm" not in {q.opportunity_id for q in view.questions}
        assert "q_night_cold" not in {q.opportunity_id for q in view.questions}

    @pytest.mark.asyncio
    async def test_no_hidden_concept_is_ever_shown_to_the_player(
        self, table: Table
    ) -> None:
        opener = await table.talk(0)
        asked = await table.pick(0, "q_greet_warm")
        view = await table.view(0)
        held = await read_holdings(table.db, table.seated.session_id, table.player(0))
        menu = await read_menu(table.db, table.seated.session_id, table.player(0))
        assert opener.gave == [] and asked.gave == []
        assert all(not h.concept_id.startswith("tk_") for h in held)
        assert all(not f.concept_id.startswith("tk_") for f in view.show_options)
        assert all(
            not f.concept_id.startswith("tk_") for i in menu.items for f in i.found
        )
        assert all(
            not f.concept_id.startswith("tk_") for e in view.exchanges for f in e.found
        )


class TestShowAFinding:
    @pytest.mark.asyncio
    async def test_a_catch_plays_the_reaction_and_unlocks_the_fourth_question(
        self, table: Table
    ) -> None:
        await table.pick(0, "o_ledger")
        await table.talk(0)
        assert "q_why" not in {
            q.opportunity_id for q in (await table.view(0)).questions
        }
        result = await table.show(0, "c_ledger")
        assert result.caught
        assert result.line == "The porter goes the colour of old paper."
        view = await table.view(0)
        assert "q_why" in {q.opportunity_id for q in view.questions}
        confession = await table.pick(0, "q_why")
        assert confession.cost == 0 and "I moved it" in confession.content
        held = await read_holdings(table.db, table.seated.session_id, table.player(0))
        assert "c_confession" in {h.concept_id for h in held}

    @pytest.mark.asyncio
    async def test_a_shrug_does_not_unlock_anything(self, table: Table) -> None:
        await table.talk(0)
        result = await table.show(0, "c_open_a")
        assert not result.caught and result.found == ()
        assert "shrugs" in result.line
        view = await table.view(0)
        assert "q_why" not in {q.opportunity_id for q in view.questions}
        with pytest.raises(RoundError) as error:
            await table.pick(0, "q_why")
        assert error.value.code == "not_on_menu"

    @pytest.mark.asyncio
    async def test_only_one_finding_can_be_shown_per_conversation(
        self, table: Table
    ) -> None:
        await table.pick(0, "o_ledger")
        await table.talk(0)
        await table.show(0, "c_open_a")
        assert not (await table.view(0)).can_show
        with pytest.raises(RoundError) as error:
            await table.show(0, "c_ledger")
        assert error.value.code == "already_shown"
        assert "q_why" not in {
            q.opportunity_id for q in (await table.view(0)).questions
        }

    @pytest.mark.asyncio
    async def test_showing_needs_the_conversation_to_be_open(
        self, table: Table
    ) -> None:
        with pytest.raises(RoundError) as error:
            await table.show(0, "c_open_a")
        assert error.value.code == "conversation_not_open"

    @pytest.mark.asyncio
    async def test_a_player_cannot_show_what_they_do_not_hold(
        self, table: Table
    ) -> None:
        await table.talk(0)
        with pytest.raises(RoundError) as error:
            await table.show(0, "c_ledger")
        assert error.value.code == "not_found_yet"

    @pytest.mark.asyncio
    async def test_a_hidden_token_cannot_be_shown(self, table: Table) -> None:
        await table.talk(0)
        with pytest.raises(RoundError) as error:
            await table.show(0, "tk_talk")
        assert error.value.code == "not_found_yet"

    @pytest.mark.asyncio
    async def test_the_other_players_conversation_is_not_affected(
        self, table: Table
    ) -> None:
        await table.pick(0, "o_ledger")
        await table.talk(0)
        await table.show(0, "c_ledger")
        await table.talk(1)
        other = await table.view(1)
        assert other.can_show and other.exchanges == ()

    @pytest.mark.asyncio
    async def test_the_conversation_reads_back_in_the_order_it_happened(
        self, table: Table
    ) -> None:
        await table.pick(0, "o_ledger")
        await table.talk(0)
        await table.pick(0, "q_ledger")
        await table.show(0, "c_ledger")
        await table.pick(0, "q_why")
        kinds = [(e.kind, e.caught) for e in (await table.view(0)).exchanges]
        assert kinds == [("question", None), ("show", True), ("question", None)]

    @pytest.mark.asyncio
    async def test_showing_after_the_choices_phase_is_refused(
        self, table: Table
    ) -> None:
        await table.talk(0)
        await host_move_on(table.db, table.seated.session_id, at(150), table.rec)
        with pytest.raises(RoundError) as error:
            await table.show(0, "c_open_a")
        assert error.value.code == "not_in_choices_phase"


class TestSharingOutsideChoices:
    @pytest.mark.asyncio
    async def test_sharing_a_find_after_the_choices_phase_is_refused(
        self, table: Table
    ) -> None:
        await table.pick(0, "o_shed")
        await host_move_on(table.db, table.seated.session_id, at(150), table.rec)
        with pytest.raises(RoundError) as error:
            await share_finding(
                table.db,
                table.seated.session_id,
                table.player(0),
                "o_shed",
                at(151),
                table.rec,
            )
        assert error.value.code == "not_in_choices_phase"

    @pytest.mark.asyncio
    async def test_a_hidden_only_opener_has_nothing_to_show_the_room(
        self, table: Table
    ) -> None:
        await table.talk(0)
        with pytest.raises(RoundError) as error:
            await share_finding(
                table.db,
                table.seated.session_id,
                table.player(0),
                "o_porter_talk",
                at(103),
                table.rec,
            )
        assert error.value.code == "nothing_to_show"


class TestCaughtFindingsInTheNotebook:
    """AW-406: what a catch gives is that player's own find, never one of the
    entries everyone is told at the start."""

    @pytest.mark.asyncio
    async def test_a_finding_from_a_catch_says_who_and_when_and_stays_private(
        self,
        db: AsyncSession,
        registered: Callable[[ArcDefinition], None],
        tmp_path: Path,
    ) -> None:
        data = raw()
        porter = by_id(data["subjects"], "subject_id", SUBJECT)
        porter["confrontation"]["catches"][0]["gives"].append("c_receipt")
        path = tmp_path / "catch-gives-a-finding.json"
        path.write_text(json.dumps(data), encoding="utf-8")
        arc = phased_arc(case_path=path)
        registered(arc)
        seated = await seat_session(db, arc, players=2)
        rec = Recorder()
        await tick(db, seated.session_id, at(0), rec)
        await reach_phase(db, seated, "beat_one", "choices", at(100), rec)
        table = Table(db, seated, rec)
        await table.pick(0, "o_ledger")
        await table.talk(0)
        await table.show(0, "c_ledger")

        mine = {
            h.concept_id: h
            for h in await read_holdings(db, seated.session_id, table.player(0))
        }
        assert mine["c_receipt"].found_from == porter["label"]
        assert mine["c_receipt"].found_in_round_number == 1
        theirs = await read_holdings(db, seated.session_id, table.player(1))
        assert {h.concept_id for h in theirs} == {"c_open_a", "c_open_b"}


class TestWhatTheTvLearns:
    @pytest.mark.asyncio
    async def test_a_catch_tells_the_tv_who_and_which_subject_and_nothing_else(
        self, table: Table
    ) -> None:
        await table.pick(0, "o_ledger")
        await table.talk(0)
        await table.show(0, "c_ledger")
        plan = await public_plan(table.db, table.seated.session_id)
        assert plan is not None
        (squirm,) = plan.squirms
        assert squirm.participant_id == str(table.player(0))
        assert squirm.subject_id == SUBJECT
        shown = repr(plan)
        case = parse_authored_case(raw())
        for text in (
            "The porter goes the colour of old paper.",
            "Never touched it",
            "I moved it",
            "Ask about the ledger",
        ):
            assert text not in shown
        for concept in case.concepts:
            assert concept.text not in shown
        to_tv = [
            e
            for e in table.rec.events
            if e.target_audience is AudienceTarget.shared_display
            and e.event_type == "subject_squirmed"
        ]
        assert len(to_tv) == 1 and set(to_tv[0].payload) == {"beat_id"}

    @pytest.mark.asyncio
    async def test_a_shrug_is_for_the_phone_only(self, table: Table) -> None:
        await table.talk(0)
        await table.show(0, "c_open_a")
        plan = await public_plan(table.db, table.seated.session_id)
        assert plan is not None and plan.squirms == ()
        assert not [e for e in table.rec.events if e.event_type == "subject_squirmed"]

    @pytest.mark.asyncio
    async def test_the_tv_is_never_sent_an_answer_meant_for_one_phone(
        self, table: Table
    ) -> None:
        await table.talk(0)
        await table.pick(0, "q_ledger")
        for event in table.rec.events:
            if event.target_audience is AudienceTarget.shared_display:
                assert "Never touched it" not in json.dumps(event.payload)


class TestReviewFixes:
    @pytest.mark.asyncio
    async def test_hidden_markers_are_never_offered_on_the_theory_form(
        self, table: Table
    ) -> None:
        from engine.session import commit_phase

        await table.pick(0, "o_ledger")
        await table.talk(0)
        case = parse_authored_case(raw())
        character = await commit_phase._character_id(
            table.db, table.seated.session_id, table.player(0)
        )
        held = await commit_phase._held(
            table.db, table.seated.session_id, character, case
        )
        assert "tk_talk" in held, "the marker is held, so the filter is what hides it"
        options = commit_phase._concept_options(case, held)
        assert "c_ledger" in {o.value for o in options}
        assert not {o.value for o in options} & case.hidden_concept_ids

    def test_a_solution_answer_that_is_a_hidden_marker_is_refused(self) -> None:
        data = raw()
        by_id(data["solution"], "slot_id", "slot_how")["accepted"][0]["value"] = (
            "tk_talk"
        )
        a6 = outcome(check(data), "A6")
        assert a6.status == "fail"
        assert any("hidden marker" in p for p in a6.problems)

    @pytest.mark.asyncio
    async def test_the_shown_finding_goes_by_its_short_name_with_its_drawing(
        self, table: Table
    ) -> None:
        await table.pick(0, "o_ledger")
        await table.talk(0)
        await table.show(0, "c_ledger")
        (shown,) = [e for e in (await table.view(0)).exchanges if e.kind == "show"]
        assert shown.prompt == "The ledger"
        assert shown.drawing == "ledger"

    @pytest.mark.asyncio
    async def test_a_question_needs_this_beats_opener_even_with_a_carried_token(
        self,
        db: AsyncSession,
        registered: Callable[[ArcDefinition], None],
        tmp_path: Path,
    ) -> None:
        data = raw()
        porter = by_id(data["subjects"], "subject_id", SUBJECT)
        by_id(data["opportunities"], "opportunity_id", "o_porter")["beats"] = [
            "beat_three"
        ]
        by_id(data["opportunities"], "opportunity_id", "q_ledger")["beats"] = [
            "beat_one",
            "beat_two",
        ]
        second = copy.deepcopy(
            by_id(data["opportunities"], "opportunity_id", "o_porter_talk")
        )
        second.update(
            {
                "opportunity_id": "o_porter_talk_two",
                "beats": ["beat_two"],
                "gives": ["tk_talk"],
            }
        )
        data["opportunities"].append(second)
        porter["confrontation"]["openers"].append("o_porter_talk_two")
        path = tmp_path / "carried.json"
        path.write_text(json.dumps(data), encoding="utf-8")
        arc = phased_arc(case_path=path)
        registered(arc)
        seated = await seat_session(db, arc, players=2)
        rec = Recorder()
        await tick(db, seated.session_id, at(0), rec)
        await reach_phase(db, seated, "beat_one", "choices", at(100), rec)
        table = Table(db, seated, rec)
        await table.talk(0)
        await reach_phase(db, seated, "beat_two", "choices", at(200), rec)
        table.clock = 201.0
        with pytest.raises(RoundError) as error:
            await table.pick(0, "q_ledger")
        assert error.value.code == "not_on_menu"
        await table.pick(0, "o_porter_talk_two")
        assert (await table.pick(0, "q_ledger")).cost == 0

    @pytest.mark.asyncio
    async def test_showing_the_same_finding_again_returns_the_first_result(
        self, table: Table
    ) -> None:
        await table.pick(0, "o_ledger")
        await table.talk(0)
        first = await table.show(0, "c_ledger")
        told = len(table.rec.events)
        again = await table.show(0, "c_ledger")
        assert (again.caught, again.line, again.concept_id) == (
            first.caught,
            first.line,
            first.concept_id,
        )
        assert len(table.rec.events) == told, "the TV is not told twice"
        with pytest.raises(RoundError) as error:
            await table.show(0, "c_open_a")
        assert error.value.code == "already_shown"

    @pytest.mark.asyncio
    async def test_a_finding_cannot_be_shown_after_the_choices_deadline(
        self, table: Table
    ) -> None:
        await table.pick(0, "o_ledger")
        await table.talk(0)
        table.clock = 100000.0
        with pytest.raises(RoundError) as error:
            await table.show(0, "c_ledger")
        assert error.value.code == "phase_time_up"
        assert not table.rec.of_type("subject_squirmed")
