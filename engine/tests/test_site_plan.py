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
from engine.case.authored.rules import MAX_PLACES_PER_BEAT, MIN_PLAN_GAP, RuleOutcome
from engine.db.orm import Decision
from engine.db.testing import make_sqlite_session_factory
from engine.events.models import AudienceTarget
from engine.session.choices import choose, read_holdings, read_menu, share_finding
from engine.session.phases import RoundError, host_move_on, tick
from engine.session.site_plan import public_plan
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
    def test_two_pins_too_close_to_tap_apart_are_refused(self) -> None:
        data = raw()
        by_id = {s["subject_id"]: s for s in data["subjects"]}
        by_id["s_cellar"]["plan"] = {
            "x": by_id["s_attic"]["plan"]["x"] + MIN_PLAN_GAP / 2,
            "y": by_id["s_attic"]["plan"]["y"],
        }
        result = check(data)
        assert not result.passed
        assert result.first_failure is not None and result.first_failure.rule == "A7"
        assert "apart on the plan" in result.first_failure.problems[0]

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
    db: AsyncSession, seated: Seated, who: int, opportunity: str, rec: Recorder
):
    return await choose(
        db,
        seated.session_id,
        seated.participants[who],
        f"c-{uuid4()}",
        opportunity,
        at(101),
        rec,
    )


class TestPlanNumbers:
    def test_each_beat_numbers_only_its_own_places_left_to_right(self) -> None:
        case = parse_authored_case(raw())
        assert case.plan_numbers("beat_one") == {"s_shed": 1}
        assert case.plan_numbers("beat_two") == {
            "s_gate": 1,
            "s_bench": 2,
        }
        assert case.plan_numbers("beat_three") == {
            "s_cellar": 1,
            "s_gate": 2,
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
        assert all(p.visitors == () and p.shared == () for p in plan.places)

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
        assert shed.shared == ()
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
        shed = next(p for p in plan.places if p.subject_id == "s_shed")
        (shared,) = shed.shared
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
