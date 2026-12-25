"""The site plan: optional plan positions and drawing keys in the case format,
the fairness rule that reads them, the menu's plan and found objects, sharing
a finding, and what the public plan holds (AW-399 M2).

Made-up case only: ``fixtures/authored_case/valid_case_with_plan.json`` (the
plain ``valid_case.json`` must still load, which is also checked here).
"""

from __future__ import annotations

import json
from collections.abc import AsyncIterator, Callable
from pathlib import Path
from typing import Any
from uuid import uuid4

import pytest
import pytest_asyncio
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from engine.arc.models import ArcDefinition
from engine.case.authored import (
    AuthoredCaseRefused,
    CaseCheck,
    check_case,
    parse_authored_case,
    summary_report,
)
from engine.case.authored.rules import (
    MAX_PLACES_PER_BEAT,
    PLAN_SHAPE_HEIGHT,
    PLAN_SHAPE_MARGIN,
    PLAN_SHAPE_WIDTH,
    RuleOutcome,
)
from engine.db.orm import Decision
from engine.db.testing import make_sqlite_session_factory
from engine.events.models import AudienceTarget
from engine.session.choices import choose, read_holdings, read_menu, share_finding
from engine.session.phases import RoundError, host_move_on, tick
from engine.session.service import SessionService
from engine.session.site_plan import public_plan
from engine.tests.rounds_support import (
    Recorder,
    Seated,
    at,
    closing_arc,
    phased_arc,
    reach_phase,
    seat_session,
)

FIXTURES = Path(__file__).resolve().parent / "fixtures" / "authored_case"
PLAIN = FIXTURES / "valid_case.json"
WITH_PLAN = FIXTURES / "valid_case_with_plan.json"
BEATS = ["opening", "beat_one", "beat_two", "beat_three", "finale"]

Raw = dict[str, Any]


def raw(path: Path = WITH_PLAN) -> Raw:
    return json.loads(path.read_text(encoding="utf-8"))


def check(data: Raw) -> CaseCheck:
    return check_case(parse_authored_case(data), beat_order=BEATS)


def outcome(result: CaseCheck, rule: str) -> RuleOutcome:
    return next(o for o in result.outcomes if o.rule == rule)


class TestFormat:
    def test_a_case_with_no_plan_still_loads_and_passes_every_rule(self) -> None:
        result = check(raw(PLAIN))
        assert result.passed
        assert outcome(result, "A7").status == "pass"
        assert outcome(result, "A7").checked == 0

    def test_a_case_with_a_plan_and_drawings_passes_every_rule(self) -> None:
        result = check(raw())
        assert result.passed
        assert outcome(result, "A7").checked == 5

    @pytest.mark.parametrize("bad", [-1, 101])
    def test_a_position_must_sit_on_the_plan(self, bad: float) -> None:
        data = raw()
        data["subjects"][0]["plan"] = {"x": bad, "y": 10}
        with pytest.raises(AuthoredCaseRefused):
            parse_authored_case(data)

    @pytest.mark.parametrize("bad", ["Key", "a key", "9key", "", "x" * 40])
    def test_a_drawing_is_a_plain_lowercase_key(self, bad: str) -> None:
        data = raw()
        data["concepts"][2]["drawing"] = bad
        with pytest.raises(AuthoredCaseRefused):
            parse_authored_case(data)

    def test_an_unknown_plan_field_is_refused(self) -> None:
        data = raw()
        data["subjects"][0]["plan"] = {"x": 1, "y": 1, "z": 3}
        with pytest.raises(AuthoredCaseRefused):
            parse_authored_case(data)


class TestFairness:
    def test_two_shapes_that_overlap_are_refused(self) -> None:
        data = raw()
        by_id = {s["subject_id"]: s for s in data["subjects"]}
        # Both are offered in beat_three; 20 across and 0 down is far under a
        # shape's width, so a thumb could not pick one.
        by_id["s_cellar"]["plan"] = {
            "x": by_id["s_attic"]["plan"]["x"] - 20,
            "y": by_id["s_attic"]["plan"]["y"],
        }
        result = check(data)
        assert not result.passed
        assert result.first_failure is not None and result.first_failure.rule == "A7"
        assert "overlap on the plan" in result.first_failure.problems[0]

    def test_shapes_that_are_apart_across_or_down_pass(self) -> None:
        data = raw()
        by_id = {s["subject_id"]: s for s in data["subjects"]}
        base = by_id["s_attic"]["plan"]
        # Side by side (just clear across) and stacked (just clear down).
        by_id["s_cellar"]["plan"] = {
            "x": base["x"] - (PLAN_SHAPE_WIDTH + PLAN_SHAPE_MARGIN),
            "y": 80,
        }
        assert check(data).passed
        by_id["s_cellar"]["plan"] = {
            "x": base["x"],
            "y": base["y"] + PLAN_SHAPE_HEIGHT + PLAN_SHAPE_MARGIN,
        }
        assert check(data).passed

    def test_text_too_long_for_a_shape_is_refused_until_it_has_a_short_name(
        self,
    ) -> None:
        data = raw()
        data["subjects"][0]["label"] = "The old garden shed behind the barn"
        a7 = outcome(check(data), "A7")
        assert a7.status == "fail"
        assert any("in its shape" in p for p in a7.problems)
        data["subjects"][0]["name"] = "Shed"
        assert check(data).passed

    def test_a_beat_with_too_many_places_is_refused(self) -> None:
        data = raw()
        count = MAX_PLACES_PER_BEAT + 1
        data["subjects"] = [
            {
                "subject_id": f"s_extra_{n}",
                "kind": "place",
                "label": f"Extra {n}",
                "plan": {"x": 10 + 12 * (n % 7), "y": 10 + 20 * (n // 7)},
            }
            for n in range(count)
        ] + data["subjects"]
        data["opportunities"] += [
            {
                "opportunity_id": f"o_extra_{n}",
                "subject_id": f"s_extra_{n}",
                "label": "Sleuth",
                "content": "Nothing.",
                "beats": ["beat_one"],
                "cost": 1,
                "gives": ["c_orphan"],
            }
            for n in range(count)
        ]
        a7 = outcome(check(data), "A7")
        assert a7.status == "fail"
        assert any("beat 'beat_one'" in p for p in a7.problems)

    def test_the_summary_names_the_rule_and_no_case_text(self) -> None:
        text = summary_report(check(raw()))
        assert "A7 plan_crowded_or_untappable: PASS" in text
        assert "s_shed" not in text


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
    arc = phased_arc(case_path=WITH_PLAN)
    registered(arc)
    seated = await seat_session(db, arc, players=2)
    rec = Recorder()
    await tick(db, seated.session_id, at(0), rec)
    await reach_phase(db, seated, beat, "choices", at(100), rec)
    return seated, rec


async def pick(
    db: AsyncSession,
    seated: Seated,
    who: int,
    opportunity: str,
    rec: Recorder,
    *,
    now: float = 101,
):
    return await choose(
        db,
        seated.session_id,
        seated.participants[who],
        f"c-{uuid4()}",
        opportunity,
        at(now),
        rec,
    )


class TestPlanNumbers:
    def test_each_round_numbers_only_its_own_places_in_reading_order(self) -> None:
        case = parse_authored_case(raw())
        assert case.plan_numbers("beat_one") == {"s_shed": 1}
        assert case.plan_numbers("beat_two") == {"s_bench": 1, "s_gate": 2}
        assert case.plan_numbers("beat_three") == {
            "s_gate": 1,
            "s_attic": 2,
            "s_cellar": 3,
        }

    def test_places_at_nearly_the_same_height_are_one_row_read_left_to_right(
        self,
    ) -> None:
        data = raw()
        by_id = {s["subject_id"]: s for s in data["subjects"]}
        by_id["s_cellar"]["plan"] = {"x": 30, "y": 66}
        by_id["s_attic"]["plan"] = {"x": 78, "y": 62}
        case = parse_authored_case(data)
        assert case.plan_numbers("beat_three") == {
            "s_gate": 1,
            "s_cellar": 2,
            "s_attic": 3,
        }

    def test_a_beat_with_no_places_has_no_numbers(self) -> None:
        assert parse_authored_case(raw()).plan_numbers("opening") == {}


class TestMenuAndFinding:
    @pytest.mark.asyncio
    async def test_the_menu_carries_each_places_position_and_nothing_found_yet(
        self, db: AsyncSession, registered: Callable[[ArcDefinition], None]
    ) -> None:
        seated, _ = await open_choices(db, registered)
        menu = await read_menu(db, seated.session_id, seated.participants[0])
        items = {i.opportunity_id: i for i in menu.items}
        assert items["o_shed"].plan == (20, 30)
        assert items["o_porter"].plan is None
        assert all(i.found == () and not i.shared for i in menu.items)

    @pytest.mark.asyncio
    async def test_a_choice_returns_the_found_objects_with_drawing_keys(
        self, db: AsyncSession, registered: Callable[[ArcDefinition], None]
    ) -> None:
        seated, rec = await open_choices(db, registered)
        result = await pick(db, seated, 0, "o_shed", rec)
        found = {f.concept_id: f.drawing for f in result.found}
        assert found == {"c_shed_key": "key", "c_how_false1": None}
        menu = await read_menu(db, seated.session_id, seated.participants[0])
        shed = next(i for i in menu.items if i.opportunity_id == "o_shed")
        assert shed.taken and {f.concept_id for f in shed.found} == set(found)

    @pytest.mark.asyncio
    async def test_holdings_carry_the_drawing_key(
        self, db: AsyncSession, registered: Callable[[ArcDefinition], None]
    ) -> None:
        seated, rec = await open_choices(db, registered)
        await pick(db, seated, 0, "o_shed", rec)
        held = await read_holdings(db, seated.session_id, seated.participants[0])
        assert {h.concept_id: h.drawing for h in held}["c_shed_key"] == "key"


class TestPublicPlan:
    @pytest.mark.asyncio
    async def test_the_plan_lists_this_beats_places_with_no_visitors_at_first(
        self, db: AsyncSession, registered: Callable[[ArcDefinition], None]
    ) -> None:
        seated, _ = await open_choices(db, registered)
        plan = await public_plan(db, seated.session_id)
        assert plan is not None
        assert {p.subject_id for p in plan.places} == {"s_shed"}
        assert not any(p.searched for p in plan.places)
        assert all(p.visitors == () for p in plan.places)
        assert plan.cards == ()

    @pytest.mark.asyncio
    async def test_a_visit_pins_the_visitor_without_any_finding(
        self, db: AsyncSession, registered: Callable[[ArcDefinition], None]
    ) -> None:
        seated, rec = await open_choices(db, registered)
        await pick(db, seated, 0, "o_shed", rec)
        plan = await public_plan(db, seated.session_id)
        assert plan is not None
        shed = next(p for p in plan.places if p.subject_id == "s_shed")
        assert shed.visitors == (str(seated.participants[0]),)
        assert plan.cards == ()
        case = parse_authored_case(raw())
        for concept in case.concepts:
            assert concept.text not in repr(plan)
            assert concept.label not in repr(plan)

    @pytest.mark.asyncio
    async def test_a_shared_finding_shows_name_and_drawing_but_not_text(
        self, db: AsyncSession, registered: Callable[[ArcDefinition], None]
    ) -> None:
        seated, rec = await open_choices(db, registered)
        await pick(db, seated, 0, "o_shed", rec)
        await share_finding(
            db, seated.session_id, seated.participants[0], "o_shed", at(102), rec
        )
        plan = await public_plan(db, seated.session_id)
        assert plan is not None
        (shared,) = plan.cards
        assert shared.subject_id == "s_shed" and shared.number == 1
        assert {f.drawing for f in shared.found} == {"key", None}
        case = parse_authored_case(raw())
        labels = {c.label for c in case.concepts if c.concept_id == "c_shed_key"}
        assert labels <= {f.label for f in shared.found}
        for concept in case.concepts:
            assert concept.text not in repr(plan)

    @pytest.mark.asyncio
    async def test_sharing_twice_has_one_effect(
        self, db: AsyncSession, registered: Callable[[ArcDefinition], None]
    ) -> None:
        seated, rec = await open_choices(db, registered)
        await pick(db, seated, 0, "o_shed", rec)
        for _ in range(2):
            await share_finding(
                db, seated.session_id, seated.participants[0], "o_shed", at(102), rec
            )
        rows = (
            (
                await db.execute(
                    select(Decision).where(Decision.decision_type == "finding_shared")
                )
            )
            .scalars()
            .all()
        )
        assert len(rows) == 1

    @pytest.mark.asyncio
    async def test_you_cannot_share_what_you_have_not_found(
        self, db: AsyncSession, registered: Callable[[ArcDefinition], None]
    ) -> None:
        seated, rec = await open_choices(db, registered)
        await pick(db, seated, 0, "o_shed", rec)
        with pytest.raises(RoundError) as error:
            await share_finding(
                db, seated.session_id, seated.participants[1], "o_shed", at(102), rec
            )
        assert error.value.code == "not_found_yet"

    @pytest.mark.asyncio
    async def test_the_plan_is_gone_outside_a_choices_phase(
        self, db: AsyncSession, registered: Callable[[ArcDefinition], None]
    ) -> None:
        seated, rec = await open_choices(db, registered)
        await host_move_on(db, seated.session_id, at(110), rec)
        assert await public_plan(db, seated.session_id) is None

    @pytest.mark.asyncio
    async def test_the_shared_screen_is_told_only_that_the_plan_changed(
        self, db: AsyncSession, registered: Callable[[ArcDefinition], None]
    ) -> None:
        seated, rec = await open_choices(db, registered)
        await pick(db, seated, 0, "o_shed", rec)
        await share_finding(
            db, seated.session_id, seated.participants[0], "o_shed", at(102), rec
        )
        to_tv = [
            e
            for e in rec.events
            if e.target_audience is AudienceTarget.shared_display
            and e.event_type == "site_plan_changed"
        ]
        assert len(to_tv) == 2
        for event in to_tv:
            assert set(event.payload) == {"beat_id"}


class TestWhereabouts:
    """The place on the plan each player searched last (AW-462 N2)."""

    async def where(
        self, db: AsyncSession, seated: Seated
    ) -> list[tuple[int, int, str]]:
        plan = await public_plan(db, seated.session_id)
        assert plan is not None
        names = [str(p) for p in seated.participants]
        return [
            (w.seq, names.index(w.participant_id), w.subject_id)
            for w in plan.whereabouts
        ]

    @pytest.mark.asyncio
    async def test_each_players_latest_place_in_the_order_they_got_there(
        self, db: AsyncSession, registered: Callable[[ArcDefinition], None]
    ) -> None:
        seated, rec = await open_choices(db, registered)
        assert await self.where(db, seated) == []
        await pick(db, seated, 1, "o_shed", rec, now=101)
        await pick(db, seated, 0, "o_shed", rec, now=102)
        assert await self.where(db, seated) == [(1, 1, "s_shed"), (2, 0, "s_shed")]
        await reach_phase(db, seated, "beat_two", "choices", at(200), rec)
        assert await self.where(db, seated) == [(1, 1, "s_shed"), (2, 0, "s_shed")]
        await pick(db, seated, 1, "o_bench", rec, now=201)
        assert await self.where(db, seated) == [(2, 0, "s_shed"), (3, 1, "s_bench")]

    @pytest.mark.asyncio
    async def test_a_visit_off_the_plan_leaves_no_trace_and_no_gap(
        self, db: AsyncSession, registered: Callable[[ArcDefinition], None]
    ) -> None:
        arc = phased_arc(case_path=WITH_PLAN, public_progress=True)
        registered(arc)
        seated = await seat_session(db, arc, players=2)
        rec = Recorder()
        await tick(db, seated.session_id, at(0), rec)
        await reach_phase(db, seated, "beat_one", "choices", at(100), rec)
        await pick(db, seated, 0, "o_porter", rec, now=101)
        plan = await public_plan(db, seated.session_id, now=at(102))
        assert plan is not None
        assert plan.whereabouts == () and plan.activity == ()
        await pick(db, seated, 1, "o_shed", rec, now=103)
        await pick(db, seated, 1, "o_ledger", rec, now=104)
        assert await self.where(db, seated) == [(1, 1, "s_shed")]
        plan = await public_plan(db, seated.session_id, now=at(105))
        assert plan is not None
        assert plan.activity == ({"seq": 1, "kind": "first_find"},)
        assert "s_porter" not in repr(plan) and "s_ledger" not in repr(plan)

    @pytest.mark.asyncio
    async def test_the_commit_phase_has_the_places_and_whereabouts_and_nothing_more(
        self, db: AsyncSession, registered: Callable[[ArcDefinition], None]
    ) -> None:
        arc = closing_arc(case_path=WITH_PLAN)
        registered(arc)
        seated = await seat_session(db, arc, players=2)
        rec = Recorder()
        await tick(db, seated.session_id, at(0), rec)
        await reach_phase(db, seated, "beat_one", "choices", at(100), rec)
        await pick(db, seated, 0, "o_shed", rec)
        await share_finding(
            db, seated.session_id, seated.participants[0], "o_shed", at(102), rec
        )
        await pick(db, seated, 1, "o_porter", rec, now=103)
        await reach_phase(db, seated, "finale", "commit", at(300), rec)
        plan = await public_plan(db, seated.session_id, now=at(301))
        assert plan is not None
        assert [(p.number, p.subject_id) for p in plan.places] == [
            (1, "s_shed"),
            (2, "s_bench"),
            (3, "s_gate"),
            (4, "s_attic"),
            (5, "s_cellar"),
        ]
        assert all(p.visitors == () for p in plan.places)
        assert [p.subject_id for p in plan.places if p.searched] == ["s_shed"]
        assert (plan.cards, plan.squirms, plan.activity) == ((), (), ())
        assert not plan.inactive and plan.visit_revision == 0
        assert await self.where(db, seated) == [(1, 0, "s_shed")]
        assert "s_porter" not in repr(plan)


class TestOffPlanShares:
    @pytest.mark.asyncio
    async def test_a_find_shown_at_a_person_gets_a_card_with_the_name_not_a_number(
        self, db: AsyncSession, registered: Callable[[ArcDefinition], None]
    ) -> None:
        seated, rec = await open_choices(db, registered)
        await pick(db, seated, 0, "o_porter", rec)
        await share_finding(
            db, seated.session_id, seated.participants[0], "o_porter", at(102), rec
        )
        plan = await public_plan(db, seated.session_id)
        assert plan is not None
        (card,) = plan.cards
        assert card.subject_id == "s_porter"
        assert card.number is None
        assert str(card.participant_id) == str(seated.participants[0])


class TestLockedPlaces:
    @pytest.mark.asyncio
    async def test_a_place_needing_a_find_is_a_locked_pin_until_it_is_found(
        self, db: AsyncSession, registered: Callable[[ArcDefinition], None]
    ) -> None:
        seated, rec = await open_choices(db, registered, beat="beat_two")
        first = await read_menu(db, seated.session_id, seated.participants[0])
        assert [p.subject_id for p in first.locked_places] == ["s_gate"]
        assert first.locked_places[0].plan_number == 2
        other = await read_menu(db, seated.session_id, seated.participants[1])
        assert [p.subject_id for p in other.locked_places] == ["s_gate"]

    @pytest.mark.asyncio
    async def test_phone_and_tv_number_the_same_places_with_no_gap(
        self, db: AsyncSession, registered: Callable[[ArcDefinition], None]
    ) -> None:
        seated, _ = await open_choices(db, registered, beat="beat_two")
        plan = await public_plan(db, seated.session_id)
        assert plan is not None
        tv = {p.subject_id: p.number for p in plan.places}
        assert sorted(tv.values()) == [1, 2]
        for who in (0, 1):
            menu = await read_menu(db, seated.session_id, seated.participants[who])
            phone = {i.subject_id: i.plan_number for i in menu.items if i.plan} | {
                p.subject_id: p.plan_number for p in menu.locked_places
            }
            assert phone == tv


class TestPlanOrder:
    @pytest.mark.asyncio
    async def test_every_place_is_listed_in_number_order_open_or_locked(
        self, db: AsyncSession, registered: Callable[[ArcDefinition], None]
    ) -> None:
        seated, _ = await open_choices(db, registered, beat="beat_two")
        menu = await read_menu(db, seated.session_id, seated.participants[0])
        numbers = {i.subject_id: i.plan_number for i in menu.items if i.plan} | {
            p.subject_id: p.plan_number for p in menu.locked_places
        }
        assert list(menu.plan_order) == sorted(numbers, key=lambda s: numbers[s])
        # The gate is locked yet holds number 2, after the place that opens.
        assert [p.subject_id for p in menu.locked_places] == ["s_gate"]
        assert menu.plan_order == ("s_bench", "s_gate")

    @pytest.mark.asyncio
    async def test_a_round_with_one_place_lists_it(
        self, db: AsyncSession, registered: Callable[[ArcDefinition], None]
    ) -> None:
        seated, _ = await open_choices(db, registered, beat="beat_one")
        menu = await read_menu(db, seated.session_id, seated.participants[0])
        assert menu.plan_order == ("s_shed",)


class TestSharesCarryAcrossRounds:
    @pytest.mark.asyncio
    async def test_a_find_shown_in_round_one_is_still_shown_in_round_two(
        self, db: AsyncSession, registered: Callable[[ArcDefinition], None]
    ) -> None:
        seated, rec = await open_choices(db, registered)
        await pick(db, seated, 0, "o_shed", rec)
        await share_finding(
            db, seated.session_id, seated.participants[0], "o_shed", at(102), rec
        )
        await reach_phase(db, seated, "beat_two", "choices", at(200), rec)
        plan = await public_plan(db, seated.session_id)
        assert plan is not None
        (card,) = plan.cards
        assert card.subject_id == "s_shed" and card.number is None


class TestNewestShare:
    @pytest.mark.asyncio
    async def test_cards_carry_the_order_they_were_shown_in(
        self, db: AsyncSession, registered: Callable[[ArcDefinition], None]
    ) -> None:
        seated, rec = await open_choices(db, registered)
        await pick(db, seated, 0, "o_shed", rec)
        await pick(db, seated, 0, "o_porter", rec)
        await share_finding(
            db, seated.session_id, seated.participants[0], "o_porter", at(110), rec
        )
        await share_finding(
            db, seated.session_id, seated.participants[0], "o_shed", at(120), rec
        )
        plan = await public_plan(db, seated.session_id)
        assert plan is not None
        assert [(c.seq, c.subject_id) for c in plan.cards] == [
            (1, "s_porter"),
            (2, "s_shed"),
        ]


class TestSharingNeedsAnOpenGame:
    @pytest.mark.asyncio
    async def test_a_paused_session_refuses_a_share(
        self, db: AsyncSession, registered: Callable[[ArcDefinition], None]
    ) -> None:
        seated, rec = await open_choices(db, registered)
        await pick(db, seated, 0, "o_shed", rec)
        await SessionService().pause_session(db, seated.session_id, now=at(105))
        with pytest.raises(RoundError) as refused:
            await share_finding(
                db, seated.session_id, seated.participants[0], "o_shed", at(106), rec
            )
        assert refused.value.code == "session_not_active"
