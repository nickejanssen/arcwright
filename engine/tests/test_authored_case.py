"""Written case format, fairness check and holdings (AW-324, spec 0093 A and B).

Uses only the made-up case in ``fixtures/authored_case/valid_case.json``. No
real case file is read. Database tests run on in-memory SQLite and no model
is involved anywhere.
"""

from __future__ import annotations

import asyncio
import copy
import heapq
import json
import random
import re
from collections.abc import AsyncIterator, Callable
from itertools import count
from pathlib import Path
from typing import Any
from uuid import UUID, uuid4

import pytest
import pytest_asyncio
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from engine.arc.models import ArcDefinition
from engine.arc.registry import load_arc_definition
from engine.case.authored import (
    RULE_NAMES,
    AuthoredCase,
    AuthoredCaseRefused,
    check_authored_case_file,
    check_case,
    full_report,
    load_authored_case,
    parse_authored_case,
    rules,
    summary_report,
)
from engine.case.authored import __main__ as authored_cli
from engine.db.orm import Character, Event, Fact, KnowledgeState
from engine.db.testing import make_sqlite_session_factory
from engine.knowledge.graph import (
    assert_knowledge,
    get_character_knowledge,
    revoke_fact_in_session,
)
from engine.knowledge.holdings import CONCEPT_FACT_TYPE, concepts_held, grant_concept
from engine.session import case_seating
from engine.session.case_seating import CAST_SEATED_EVENT
from engine.session.service import SessionService, SessionStateError
from engine.tests.case_goals import route_done, slots_done
from engine.tests.rounds_support import phased_arc

ENGINE_DIR = Path(__file__).resolve().parent.parent
FIXTURES = Path(__file__).resolve().parent / "fixtures" / "authored_case"
VALID_CASE = FIXTURES / "valid_case.json"
BEATS = ["opening", "beat_one", "beat_two", "beat_three", "finale"]
LEDGER_TEXT = "The ledger shows a crate signed out at nine."

Raw = dict[str, Any]


def valid_raw() -> Raw:
    return json.loads(VALID_CASE.read_text(encoding="utf-8"))


def test_a_case_may_carry_briefing_lines_and_old_cases_have_none() -> None:
    assert parse_authored_case(valid_raw()).briefing == []
    raw = valid_raw() | {"briefing": ["Read the room."]}
    assert parse_authored_case(raw).briefing == ["Read the room."]
    with pytest.raises(AuthoredCaseRefused):
        parse_authored_case(valid_raw() | {"briefing": [""]})


def run_check(raw: Raw, budget: int = 6) -> Any:
    return check_case(parse_authored_case(raw), beat_order=BEATS, budget=budget)


def failed_rules(check: Any) -> list[str]:
    return [o.rule for o in check.outcomes if o.status == "fail"]


def find(raw: Raw, section: str, key: str, value: str) -> Raw:
    return next(item for item in raw[section] if item[key] == value)


# --- Each way to break the case, in exactly one way ---------------------------


def a1_duplicate_id(raw: Raw) -> None:
    raw["concepts"].append(copy.deepcopy(raw["concepts"][0]))


def a1_unknown_concept(raw: Raw) -> None:
    find(raw, "opportunities", "opportunity_id", "o_bench")["gives"].append("c_nope")


def a1_unknown_beat(raw: Raw) -> None:
    find(raw, "opportunities", "opportunity_id", "o_bench")["beats"] = ["beat_nope"]


def a1_unknown_answer(raw: Raw) -> None:
    raw["solution"][0]["accepted"][0]["value"] = "nobody"


def a2_one_route(raw: Raw) -> None:
    find(raw, "essential_truths", "truth_id", "t_how")["routes"].pop()


def a2_single_opportunity_on_every_route(raw: Raw) -> None:
    find(raw, "essential_truths", "truth_id", "t_who")["routes"][1]["concepts"] = [
        "c_ledger",
        "c_witness",
    ]


def a3_order_makes_it_unsolvable(raw: Raw) -> None:
    find(raw, "opportunities", "opportunity_id", "o_cellar")["beats"] = ["beat_one"]


def a4_nothing_exposes(raw: Raw) -> None:
    raw["deceptions"] = [
        d for d in raw["deceptions"] if d["concept_id"] != "c_how_false1"
    ]


def a4_exposer_unobtainable(raw: Raw) -> None:
    find(raw, "deceptions", "concept_id", "c_how_false1")["exposed_by"] = ["c_orphan"]


def a5_never_available(raw: Raw) -> None:
    raw["opportunities"].append(
        {
            "opportunity_id": "o_dead",
            "subject_id": "s_shed",
            "label": "Dead end",
            "content": "Never reachable.",
            "beats": ["beat_two"],
            "requires": ["c_orphan"],
            "cost": 1,
            "gives": ["c_note"],
        }
    )


def a5_thin_beat(raw: Raw) -> None:
    find(raw, "opportunities", "opportunity_id", "o_porter")["beats"] = [
        "beat_one",
        "beat_two",
    ]


def a6_answer_unobtainable(raw: Raw) -> None:
    raw["solution"][0]["accepted"].append({"value": "marlowe", "needs": ["c_orphan"]})


def a6_slot_too_easy(raw: Raw) -> None:
    find(raw, "cast", "cast_id", "quillby")["nameable"] = False


def a6_accepted_cast_not_selectable(raw: Raw) -> None:
    find(raw, "cast", "cast_id", "marlowe")["nameable"] = False


def a10_visit_marker(raw: Raw, **extra: Any) -> None:
    """A search also notes that it happened, and only a follow-up reads the note."""
    raw["concepts"].append(
        {
            "concept_id": "c_visit_note",
            "label": "Bench looked at",
            "text": "A note that the bench was looked at.",
            "standing": "true",
            **extra,
        }
    )
    find(raw, "opportunities", "opportunity_id", "o_bench")["gives"].append(
        "c_visit_note"
    )
    raw["opportunities"].append(
        {
            "opportunity_id": "o_bench_again",
            "subject_id": "s_shed",
            "label": "Look at the bench again",
            "content": "Nothing new on the bench.",
            "beats": ["beat_two"],
            "requires": ["c_visit_note"],
            "cost": 0,
            "gives": ["c_note"],
        }
    )


BREAKS: list[tuple[str, str, Callable[[Raw], None]]] = [
    ("A1", "duplicate_id", a1_duplicate_id),
    ("A1", "unknown_concept", a1_unknown_concept),
    ("A1", "unknown_beat", a1_unknown_beat),
    ("A1", "unknown_answer", a1_unknown_answer),
    ("A2", "one_route", a2_one_route),
    ("A2", "single_opportunity", a2_single_opportunity_on_every_route),
    ("A3", "order_makes_unsolvable", a3_order_makes_it_unsolvable),
    ("A4", "nothing_exposes", a4_nothing_exposes),
    ("A4", "exposer_unobtainable", a4_exposer_unobtainable),
    ("A5", "never_available", a5_never_available),
    ("A5", "thin_beat", a5_thin_beat),
    ("A6", "answer_unobtainable", a6_answer_unobtainable),
    ("A6", "slot_too_easy", a6_slot_too_easy),
    ("A6", "accepted_cast_not_selectable", a6_accepted_cast_not_selectable),
    ("A10", "bookkeeping_shown", a10_visit_marker),
]
BREAK_IDS = [f"{rule}-{name}" for rule, name, _ in BREAKS]


# --- Part A: format, rules, reports --------------------------------------------


class TestValidCase:
    def test_valid_case_passes_every_rule_at_two_three_and_four_players(self) -> None:
        check = run_check(valid_raw())
        assert check.passed
        assert [o.status for o in check.outcomes] == ["pass"] * 10
        assert check.participant_counts == (2, 3, 4)

    def test_fewest_paid_choices_is_found_by_search(self) -> None:
        assert run_check(valid_raw()).min_paid_choices == 4

    def test_loading_the_same_file_twice_gives_equal_objects(self) -> None:
        first = load_authored_case(VALID_CASE, beat_order=BEATS)
        second = load_authored_case(VALID_CASE, beat_order=BEATS)
        assert first == second
        assert first is not second

    def test_every_rule_has_a_name(self) -> None:
        assert sorted(RULE_NAMES) == [
            "A0",
            "A1",
            "A10",
            "A2",
            "A3",
            "A4",
            "A5",
            "A6",
            "A7",
            "A8",
            "A9",
        ]
        assert len(set(RULE_NAMES.values())) == 11


class TestNothingBrokenIsShown:
    """A10, and the warnings about names (AW-455)."""

    def test_the_author_is_told_which_marker_and_how_to_fix_it(self) -> None:
        raw = valid_raw()
        a10_visit_marker(raw)
        check = run_check(raw)
        assert failed_rules(check) == ["A10"]
        assert "c_visit_note" in full_report(check)
        assert "c_visit_note" not in summary_report(check)

    @pytest.mark.parametrize(
        "decided", [{"hidden": True}, {"name": "Tidy bench"}, {"drawing": "bench"}]
    )
    def test_a_marker_that_is_hidden_or_a_find_the_author_presents_passes(
        self, decided: Raw
    ) -> None:
        raw = valid_raw()
        a10_visit_marker(raw, **decided)
        assert failed_rules(run_check(raw)) == []

    @pytest.mark.parametrize(
        "read_by",
        [
            lambda raw: raw["cast"][0]["knows"].append("c_visit_note"),
            lambda raw: raw["deceptions"][0]["exposed_by"].append("c_visit_note"),
            lambda raw: raw["essential_truths"][0]["routes"].append(
                {"concepts": ["c_visit_note"]}
            ),
        ],
        ids=["cast", "deception", "truth"],
    )
    def test_a_find_the_story_uses_is_never_taken_for_bookkeeping(
        self, read_by: Callable[[Raw], None]
    ) -> None:
        raw = valid_raw()
        a10_visit_marker(raw)
        read_by(raw)
        assert "A10" not in failed_rules(run_check(raw))

    def test_a_blank_name_is_no_name(self) -> None:
        raw = valid_raw()
        a10_visit_marker(raw, name=" ")
        assert failed_rules(run_check(raw)) == ["A10"]

    def test_a_shown_marker_that_only_closes_a_choice_is_refused(self) -> None:
        raw = valid_raw()
        a10_visit_marker(raw)
        again = find(raw, "opportunities", "opportunity_id", "o_bench_again")
        again["excludes"] = again.pop("requires")
        assert "A10" in failed_rules(run_check(raw))

    @pytest.mark.parametrize(
        ("label", "warnings"),
        [
            ("The crate was signed out by...", 1),
            ("The crate was signed out by\u2026 ", 1),
            ("Porter: 'I never saw", 1),
            ('Porter: "I never saw', 1),
            ("Porter: \u201cI never saw", 1),
            ("Porter: \u2018I didn\u2019t see it.\u2019", 0),
            ("Porter: \u2018I didn\u2019t see", 1),
            ("Porter: 'I never saw...", 2),
            ("Porter: 'I didn't see it.'", 0),
            ("The porters' note doesn't match", 0),
            ("A plain name", 0),
        ],
    )
    def test_a_name_that_looks_broken_warns_and_never_refuses(
        self, label: str, warnings: int
    ) -> None:
        raw = valid_raw()
        find(raw, "concepts", "concept_id", "c_note")["label"] = label
        check = run_check(raw)
        assert len(check.warnings) == warnings
        assert check.passed
        assert f"left open): {warnings}" in summary_report(check)
        assert "c_note" not in summary_report(check)
        assert ("c_note" in full_report(check)) is bool(warnings)

    def test_a_short_name_is_what_counts_and_hidden_names_never_warn(self) -> None:
        raw = valid_raw()
        note = find(raw, "concepts", "concept_id", "c_note")
        note["label"] = "The note says..."
        note["name"] = "Folded note"
        assert run_check(raw).warnings == ()
        raw = valid_raw()
        a10_visit_marker(raw, hidden=True, label="Bench...")
        assert run_check(raw).warnings == ()


@pytest.fixture
def fixed_options_case() -> Raw:
    raw = valid_raw()
    slot = raw["solution"][1]
    slot["options"] = ["c_how_false1", "c_how_true", "c_how_false2"]
    slot["accepted"][0]["needs"] = ["c_how_true"]
    distractor = next(c for c in raw["concepts"] if c["concept_id"] == "c_how_false1")
    for number in range(4):
        concept_id = f"c_distraction_{number}"
        raw["concepts"].append(
            {
                **distractor,
                "concept_id": concept_id,
                "label": f"Distraction {number}",
                "text": f"This is invented distractor {number}.",
            }
        )
        raw["deceptions"].append(
            {"concept_id": concept_id, "exposed_by": ["c_how_true"]}
        )
    return raw


def test_authored_slot_options_accept_valid_choices(fixed_options_case: Raw) -> None:
    assert run_check(fixed_options_case).passed


def test_authored_slot_options_refuse_less_than_three(fixed_options_case: Raw) -> None:
    fixed_options_case["solution"][1]["options"].pop()
    assert failed_rules(run_check(fixed_options_case)) == ["A6"]


def test_authored_slot_options_refuse_more_than_six(fixed_options_case: Raw) -> None:
    fixed_options_case["solution"][1]["options"].extend(
        f"c_distraction_{number}" for number in range(4)
    )
    assert failed_rules(run_check(fixed_options_case)) == ["A6"]


def test_authored_slot_options_refuse_no_accepted_choice(
    fixed_options_case: Raw,
) -> None:
    fixed_options_case["solution"][1]["options"][1] = "c_distraction_0"
    assert failed_rules(run_check(fixed_options_case)) == ["A6"]


def test_authored_slot_options_refuse_two_accepted_choices(
    fixed_options_case: Raw,
) -> None:
    fixed_options_case["solution"][1]["accepted"].append(
        {"value": "c_how_false1", "needs": ["c_how_true"]}
    )
    assert failed_rules(run_check(fixed_options_case)) == ["A6"]


def test_authored_slot_options_refuse_duplicate(fixed_options_case: Raw) -> None:
    fixed_options_case["solution"][1]["options"].append("c_how_false2")
    assert failed_rules(run_check(fixed_options_case)) == ["A6"]


def test_authored_slot_options_refuse_hidden_choice(fixed_options_case: Raw) -> None:
    hidden = next(
        c
        for c in fixed_options_case["concepts"]
        if c["concept_id"] == "c_distraction_0"
    )
    hidden["hidden"] = True
    fixed_options_case["solution"][1]["options"].append(hidden["concept_id"])
    assert failed_rules(run_check(fixed_options_case)) == ["A6"]


def test_authored_slot_options_refuse_proven_distractor(
    fixed_options_case: Raw,
) -> None:
    fixed_options_case["solution"][1]["options"].append("c_tool_marks")
    assert failed_rules(run_check(fixed_options_case)) == ["A6"]


class TestRefusals:
    @pytest.mark.parametrize(("rule", "name", "mutate"), BREAKS, ids=BREAK_IDS)
    def test_each_broken_case_is_refused_with_that_rules_name(
        self, rule: str, name: str, mutate: Callable[[Raw], None], tmp_path: Path
    ) -> None:
        raw = valid_raw()
        mutate(raw)
        path = tmp_path / "case.json"
        path.write_text(json.dumps(raw), encoding="utf-8")
        with pytest.raises(AuthoredCaseRefused) as caught:
            load_authored_case(path, beat_order=BEATS)
        assert caught.value.rule == rule
        assert str(caught.value) == RULE_NAMES[rule]

    @pytest.mark.parametrize(("rule", "name", "mutate"), BREAKS, ids=BREAK_IDS)
    def test_only_the_intended_rule_fails(
        self, rule: str, name: str, mutate: Callable[[Raw], None]
    ) -> None:
        raw = valid_raw()
        mutate(raw)
        failures = failed_rules(run_check(raw))
        if name == "order_makes_unsolvable":
            assert failures[0] == rule
        else:
            assert failures == [rule]

    def test_true_concepts_count_as_wrong_answers_for_a_concept_slot(self) -> None:
        """A player may pick any concept they hold, so a true concept that is
        not the accepted answer is a wrong answer (spec 0094)."""
        raw = valid_raw()
        for concept in raw["concepts"]:
            concept["standing"] = "true"
        raw["deceptions"] = []
        assert run_check(raw).passed

    def test_a3_refuses_when_the_budget_is_too_small(self) -> None:
        assert run_check(valid_raw(), budget=4).passed
        check = run_check(valid_raw(), budget=3)
        assert failed_rules(check) == ["A3"]
        assert check.min_paid_choices is None

    def test_a3_problem_names_the_cost_for_the_author(self) -> None:
        check = run_check(valid_raw(), budget=3)
        a3 = next(o for o in check.outcomes if o.rule == "A3")
        assert a3.problem_count == 3
        assert "needs 4 paid choices, budget is 3" in a3.problems[0]

    def test_when_a1_fails_the_later_rules_are_not_run(self) -> None:
        raw = valid_raw()
        a1_duplicate_id(raw)
        check = run_check(raw)
        assert [o.status for o in check.outcomes][:2] == ["fail", "not_run"]
        assert {o.status for o in check.outcomes[1:]} == {"not_run"}

    def test_malformed_files_are_refused_by_name(self, tmp_path: Path) -> None:
        no_first = valid_raw()
        no_first["solution"][0]["shown_first"] = False
        missing = valid_raw()
        del missing["title"]
        cast_without_needs = valid_raw()
        cast_without_needs["solution"][0]["accepted"][0]["needs"] = []
        for index, raw in enumerate([no_first, missing, cast_without_needs]):
            with pytest.raises(AuthoredCaseRefused) as caught:
                parse_authored_case(raw)
            assert str(caught.value) == "malformed_file", index
        bad_json = tmp_path / "bad.json"
        bad_json.write_text("{not json", encoding="utf-8")
        case, check = check_authored_case_file(bad_json, beat_order=BEATS)
        assert case is None
        assert failed_rules(check) == ["A0"]

    def test_malformed_report_never_carries_the_offending_value(self) -> None:
        raw = valid_raw()
        raw["format_version"] = "secret-version-text"
        with pytest.raises(AuthoredCaseRefused) as caught:
            parse_authored_case(raw)
        text = full_report(caught.value.check)
        assert "secret-version-text" not in text
        assert "format_version" in text


def _strings(value: Any) -> set[str]:
    if isinstance(value, str):
        return {value}
    if isinstance(value, dict):
        return {s for v in value.values() for s in _strings(v)}
    if isinstance(value, list):
        return {s for v in value for s in _strings(v)}
    return set()


class TestReports:
    @pytest.mark.parametrize(("rule", "name", "mutate"), BREAKS, ids=BREAK_IDS)
    def test_summary_prints_nothing_from_the_case_file(
        self, rule: str, name: str, mutate: Callable[[Raw], None]
    ) -> None:
        raw = valid_raw()
        mutate(raw)
        output = summary_report(run_check(raw))
        leaked = [s for s in _strings(raw) if len(s) > 2 and s in output]
        assert leaked == []
        assert RULE_NAMES[rule] in output
        assert "FAIL" in output

    def test_summary_for_the_valid_case_prints_nothing_from_the_case_file(self) -> None:
        raw = valid_raw()
        output = summary_report(run_check(raw))
        assert [s for s in _strings(raw) if len(s) > 2 and s in output] == []
        assert "Result: PASS" in output
        assert "Participant counts checked: 2, 3, 4" in output

    def test_summary_holds_names_pass_fail_and_counts(self) -> None:
        output = summary_report(run_check(valid_raw()))
        for rule, name in RULE_NAMES.items():
            if rule != "A0":
                assert f"{rule} {name}: PASS (checked" in output
        assert "problems 0)" in output

    def test_full_report_names_ids_for_the_author(self) -> None:
        raw = valid_raw()
        a1_unknown_concept(raw)
        check = run_check(raw)
        assert "c_nope" in full_report(check)
        assert "c_nope" not in summary_report(check)

    def test_command_line_prints_the_summary_by_default(
        self, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
    ) -> None:
        arc = fixture_arc(VALID_CASE)
        monkeypatch.setattr(authored_cli, "load_arc_definition", lambda _id: arc)
        assert authored_cli.main([str(VALID_CASE), "--arc-id", "x"]) == 0
        out = capsys.readouterr().out
        assert "Result: PASS" in out
        assert "c_ledger" not in out
        assert authored_cli.main([str(VALID_CASE), "--arc-id", "x", "--full"]) == 0


# --- A made-up arc: the real couch-race file with its beats replaced -------------


def fixture_arc(case_path: Path | None) -> ArcDefinition:
    couch = ArcDefinition.model_validate_json(
        (ENGINE_DIR.parent / "nightcap" / "couch-race.arc.json").read_text("utf-8")
    )
    template = couch.beats[0].model_copy(
        update={
            "mini_games": None,
            "interaction_ids": [],
            "authored_content": None,
            "exit_conditions": [],
            "entry_conditions": [],
        }
    )
    beats = [template.model_copy(update={"beat_id": b, "beat_name": b}) for b in BEATS]
    graph = {a: [b] for a, b in zip(BEATS, BEATS[1:])} | {BEATS[-1]: []}
    return couch.model_copy(
        update={
            "arc_id": "fixture-arc-v1",
            "beats": beats,
            "beat_graph": graph,
            "interactions": [],
            "resource_effects": [],
            "obligations": [],
            "authorial_intent": None,
            "case_file": str(case_path) if case_path else None,
        }
    )


# --- Part B: what each participant holds ----------------------------------------


@pytest_asyncio.fixture()
async def db() -> AsyncIterator[AsyncSession]:
    engine, factory = await make_sqlite_session_factory()
    async with factory() as session:
        try:
            yield session
        finally:
            await session.rollback()
    await engine.dispose()


async def make_session(db: AsyncSession, arc: ArcDefinition, players: int = 2) -> Any:
    svc = SessionService()
    created, _ = await svc.create_session(
        db, arc_id=arc.arc_id, host_account_id=uuid4()
    )
    characters: list[UUID] = []
    for _ in range(players):
        participant, _ = await svc.add_player(db, created.session_id)
        characters.append(participant.character_id)
    return svc, created.session_id, characters


@pytest.fixture()
def patched_arc(monkeypatch: pytest.MonkeyPatch) -> ArcDefinition:
    arc = fixture_arc(VALID_CASE)
    monkeypatch.setattr("engine.session.service.load_arc_definition", lambda _id: arc)
    return arc


class TestHoldings:
    @pytest.mark.asyncio
    async def test_a_granted_concept_is_held_by_that_participant_only(
        self, db: AsyncSession, patched_arc: ArcDefinition
    ) -> None:
        _, session_id, (alice, bob) = await make_session(db, patched_arc)
        assert await grant_concept(
            db,
            session_id=session_id,
            character_id=alice,
            concept_id="c_ledger",
            text=LEDGER_TEXT,
        )
        held_alice = await concepts_held(db, session_id=session_id, character_id=alice)
        held_bob = await concepts_held(db, session_id=session_id, character_id=bob)
        assert held_alice == {"c_ledger"}
        assert held_bob == frozenset()

    @pytest.mark.asyncio
    async def test_granting_twice_saves_nothing_the_second_time(
        self, db: AsyncSession, patched_arc: ArcDefinition
    ) -> None:
        _, session_id, (alice, _) = await make_session(db, patched_arc)
        assert await grant_concept(
            db,
            session_id=session_id,
            character_id=alice,
            concept_id="c_ledger",
            text=LEDGER_TEXT,
        )
        assert not await grant_concept(
            db,
            session_id=session_id,
            character_id=alice,
            concept_id="c_ledger",
            text=LEDGER_TEXT,
        )
        rows = await db.scalar(
            select(func.count())
            .select_from(KnowledgeState)
            .where(KnowledgeState.character_id == alice)
        )
        assert rows == 1

    @pytest.mark.asyncio
    async def test_a_concept_only_heard_is_not_held(
        self, db: AsyncSession, patched_arc: ArcDefinition
    ) -> None:
        _, session_id, (alice, bob) = await make_session(db, patched_arc)
        await grant_concept(
            db,
            session_id=session_id,
            character_id=alice,
            concept_id="c_ledger",
            text=LEDGER_TEXT,
        )
        await assert_knowledge(
            db,
            session_id=session_id,
            character_id=bob,
            fact_type=CONCEPT_FACT_TYPE,
            fact_content={"concept_id": "c_ledger", "text": LEDGER_TEXT},
            source_character_id=alice,
        )
        assert (
            await concepts_held(db, session_id=session_id, character_id=bob)
            == frozenset()
        )
        assert await concepts_held(db, session_id=session_id, character_id=alice) == {
            "c_ledger"
        }

    @pytest.mark.asyncio
    async def test_hearing_then_finding_it_yourself_counts_as_held(
        self, db: AsyncSession, patched_arc: ArcDefinition
    ) -> None:
        _, session_id, (alice, bob) = await make_session(db, patched_arc)
        await grant_concept(
            db,
            session_id=session_id,
            character_id=alice,
            concept_id="c_ledger",
            text=LEDGER_TEXT,
        )
        await assert_knowledge(
            db,
            session_id=session_id,
            character_id=bob,
            fact_type=CONCEPT_FACT_TYPE,
            fact_content={"concept_id": "c_ledger", "text": LEDGER_TEXT},
            source_character_id=alice,
        )
        assert await grant_concept(
            db,
            session_id=session_id,
            character_id=bob,
            concept_id="c_ledger",
            text=LEDGER_TEXT,
        )
        assert await concepts_held(db, session_id=session_id, character_id=bob) == {
            "c_ledger"
        }

    @pytest.mark.asyncio
    async def test_a_revoked_concept_is_no_longer_held(
        self, db: AsyncSession, patched_arc: ArcDefinition
    ) -> None:
        _, session_id, (alice, _) = await make_session(db, patched_arc)
        await grant_concept(
            db,
            session_id=session_id,
            character_id=alice,
            concept_id="c_ledger",
            text=LEDGER_TEXT,
        )
        fact_id = await db.scalar(select(Fact.fact_id))
        assert fact_id is not None
        await revoke_fact_in_session(db, session_id=session_id, fact_id=fact_id)
        assert (
            await concepts_held(db, session_id=session_id, character_id=alice)
            == frozenset()
        )

    @pytest.mark.asyncio
    async def test_reading_holdings_writes_no_event(
        self, db: AsyncSession, patched_arc: ArcDefinition
    ) -> None:
        _, session_id, (alice, _) = await make_session(db, patched_arc)
        before = await db.scalar(select(func.count()).select_from(Event))
        await concepts_held(db, session_id=session_id, character_id=alice)
        assert await db.scalar(select(func.count()).select_from(Event)) == before


class TestSessionStart:
    @pytest.mark.asyncio
    async def test_cast_knowledge_is_saved_into_the_graph_at_start(
        self, db: AsyncSession, patched_arc: ArcDefinition
    ) -> None:
        svc, session_id, _ = await make_session(db, patched_arc)
        await svc.start_session(db, session_id)
        payload = await db.scalar(
            select(Event.payload).where(Event.event_type == CAST_SEATED_EVENT)
        )
        assert payload is not None
        raw = valid_raw()
        for cast in raw["cast"]:
            character_id = UUID(payload["cast"][cast["cast_id"]])
            states = await get_character_knowledge(
                db, session_id=session_id, character_id=character_id
            )
            saved = {ks.fact.fact_content["concept_id"] for ks in states}
            assert saved == set(cast["knows"])
            # Generation copies fact content as it is, so the written text
            # must travel with the ID.
            texts = {c["concept_id"]: c["text"] for c in raw["concepts"]}
            for ks in states:
                content = ks.fact.fact_content
                assert content["text"] == texts[content["concept_id"]]
            profile = await db.scalar(
                select(Character.behavior_profile).where(
                    Character.character_id == character_id
                )
            )
            assert profile is not None
            assert profile["case_cast_id"] == cast["cast_id"]

    @pytest.mark.asyncio
    async def test_every_participant_is_given_the_opening_but_the_host_is_not(
        self, db: AsyncSession, patched_arc: ArcDefinition
    ) -> None:
        svc, session_id, players = await make_session(db, patched_arc, players=3)
        await svc.start_session(db, session_id)
        for character_id in players:
            held = await concepts_held(
                db, session_id=session_id, character_id=character_id
            )
            assert held == set(valid_raw()["opening"])
        participants = await svc.list_participants(db, session_id)
        host = next(p for p in participants if p.surface_type == "host")
        assert (
            await concepts_held(
                db, session_id=session_id, character_id=host.character_id
            )
            == frozenset()
        )

    @pytest.mark.asyncio
    async def test_seating_twice_changes_nothing(
        self, db: AsyncSession, patched_arc: ArcDefinition
    ) -> None:
        svc, session_id, _ = await make_session(db, patched_arc)
        await svc.start_session(db, session_id)
        case = load_authored_case(VALID_CASE, beat_order=BEATS)

        async def totals() -> tuple[int, int, int]:
            return (
                await db.scalar(select(func.count()).select_from(Character)) or 0,
                await db.scalar(select(func.count()).select_from(KnowledgeState)) or 0,
                await db.scalar(select(func.count()).select_from(Event)) or 0,
            )

        before = await totals()
        await case_seating.seat_authored_case(db, session_id=session_id, case=case)
        assert await totals() == before

    @pytest.mark.asyncio
    async def test_an_arc_with_no_case_file_starts_as_before(
        self, db: AsyncSession, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        arc = fixture_arc(None)
        monkeypatch.setattr(
            "engine.session.service.load_arc_definition", lambda _id: arc
        )
        svc, session_id, players = await make_session(db, arc)
        await svc.start_session(db, session_id)
        assert await db.scalar(select(func.count()).select_from(KnowledgeState)) == 0
        assert (
            await concepts_held(db, session_id=session_id, character_id=players[0])
            == frozenset()
        )

    @pytest.mark.asyncio
    async def test_an_unfair_case_stops_the_session_from_starting(
        self,
        db: AsyncSession,
        monkeypatch: pytest.MonkeyPatch,
        tmp_path: Path,
    ) -> None:
        raw = valid_raw()
        a2_one_route(raw)
        path = tmp_path / "unfair.json"
        path.write_text(json.dumps(raw), encoding="utf-8")
        arc = fixture_arc(path)
        monkeypatch.setattr(
            "engine.session.service.load_arc_definition", lambda _id: arc
        )
        svc, session_id, _ = await make_session(db, arc)
        with pytest.raises(SessionStateError, match="truth_not_redundant"):
            await svc.start_session(db, session_id)


# --- Guards -----------------------------------------------------------------------


class TestGuards:
    def test_both_registered_arc_files_still_load_with_no_case_file(self) -> None:
        for arc_id in ("nightcap-v1", "nightcap-couch-race-v1"):
            arc = load_arc_definition(arc_id)
            assert arc is not None
            assert arc.case_file is None

    def test_new_engine_code_uses_no_game_word_and_calls_no_model(self) -> None:
        files = [
            *sorted((ENGINE_DIR / "case" / "authored").glob("*.py")),
            ENGINE_DIR / "knowledge" / "holdings.py",
            ENGINE_DIR / "session" / "case_seating.py",
        ]
        words = re.compile(
            r"suspect|accusation|killer|murder|detective|culprit|clue|victim"
            r"|contradiction|interrogation|nightcap|\bround",
            re.IGNORECASE,
        )
        model_use = re.compile(r"engine\.routing|litellm|anthropic|groq", re.IGNORECASE)
        for path in files:
            text = path.read_text(encoding="utf-8")
            assert words.findall(text) == [], path.name
            assert model_use.findall(text) == [], path.name


@pytest.mark.asyncio
async def test_concurrent_checks_share_result_and_changed_inputs_are_checked(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    raw = valid_raw()
    raw["case_id"] = "cache-regression"
    path = tmp_path / "case.json"
    path.write_text(json.dumps(raw), encoding="utf-8")
    arc = fixture_arc(path)
    calls = 0
    original = case_seating._validate

    def counted(inputs: case_seating._CaseInputs) -> AuthoredCase:
        nonlocal calls
        calls += 1
        return original(inputs)

    monkeypatch.setattr(case_seating, "_validate", counted)
    first, second = await asyncio.gather(
        case_seating.cached_arc_case(arc), case_seating.cached_arc_case(arc)
    )
    assert first is not None and first is second and calls == 1
    changed_budget = arc.model_copy(
        update={"choice_config": arc.choice_config.model_copy(update={"budget": 0})}
    )
    with pytest.raises(case_seating.CaseRefusedAtStartError):
        await case_seating.cached_arc_case(changed_budget)
    reordered = arc.model_copy(update={"beats": list(reversed(arc.beats))})
    with pytest.raises(case_seating.CaseRefusedAtStartError):
        await case_seating.cached_arc_case(reordered)
    phased = phased_arc(case_path=path)
    assert await case_seating.cached_arc_case(phased) is not None
    without_choices = phased.model_copy(
        update={
            "beats": [
                beat.model_copy(
                    update={
                        "phases": [
                            phase
                            for phase in beat.phases or []
                            if phase.kind.value != "choices"
                        ]
                    }
                )
                for beat in phased.beats
            ]
        }
    )
    with pytest.raises(case_seating.CaseRefusedAtStartError, match="no choices phase"):
        await case_seating.cached_arc_case(without_choices)
    a2_one_route(raw)
    path.write_text(json.dumps(raw), encoding="utf-8")
    with pytest.raises(
        case_seating.CaseRefusedAtStartError, match="truth_not_redundant"
    ):
        await case_seating.cached_arc_case(arc)


@pytest.mark.asyncio
async def test_each_start_pins_its_own_validated_file(
    db: AsyncSession, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    raw = valid_raw()
    path = tmp_path / "invented.json"
    arc = fixture_arc(path)
    monkeypatch.setattr("engine.session.service.load_arc_definition", lambda _: arc)
    ids = []
    for title in ("first version", "second version"):
        raw["title"] = title
        path.write_text(json.dumps(raw), encoding="utf-8")
        service, session_id, _ = await make_session(db, arc)
        await service.start_session(db, session_id)
        ids.append(session_id)
    await db.commit()
    path.unlink()
    db.expunge_all()
    case_seating._restore_case.cache_clear()
    for session_id, title in zip(ids, ("first version", "second version"), strict=True):
        pinned = await case_seating.session_case(db, session_id, arc)
        assert pinned is not None and pinned.title == title


@pytest.mark.asyncio
async def test_legacy_seating_is_immutable_and_first_read_pins_once(
    db: AsyncSession, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from engine.session.phases import session_lock

    raw = valid_raw()
    path = tmp_path / "legacy.json"
    path.write_text(json.dumps(raw), encoding="utf-8")
    arc = fixture_arc(path)
    monkeypatch.setattr("engine.session.service.load_arc_definition", lambda _: arc)
    _, session_id, _ = await make_session(db, arc)
    original = {"case_id": raw["case_id"], "cast": {}}
    db.add(
        Event(
            session_id=session_id, event_type=CAST_SEATED_EVENT, payload=original.copy()
        )
    )
    await db.commit()
    async with session_lock(db, session_id):
        first = await case_seating.session_case(db, session_id, arc)
    await db.commit()
    raw["title"] = "replacement"
    path.write_text(json.dumps(raw), encoding="utf-8")
    db.expunge_all()
    second = await case_seating.session_case(db, session_id, arc)
    assert first is not None and second == first and second.title != raw["title"]
    events = select(Event.payload).where(Event.session_id == session_id)
    assert (
        await db.scalars(events.where(Event.event_type == CAST_SEATED_EVENT))
    ).all() == [original]
    assert (
        len(
            (
                await db.scalars(
                    events.where(Event.event_type == case_seating.SNAPSHOT_PINNED_EVENT)
                )
            ).all()
        )
        == 1
    )


@pytest.mark.parametrize("budget", [0, 1, 2, 4, 8])
@pytest.mark.parametrize("late_prerequisite", [False, True])
def test_pruned_search_matches_all_legal_paths(
    budget: int, late_prerequisite: bool
) -> None:
    raw = valid_raw()
    if late_prerequisite:
        a3_order_makes_it_unsolvable(raw)
    case = parse_authored_case(raw)
    assert rules._min_paid_choices(case, BEATS, budget) == exhaustive_minimum(
        case, BEATS, budget
    )


# Frozen pre-AW-369 implementation, kept independent of search optimizations.
def exhaustive_minimum(
    case: AuthoredCase, beat_order: list[str], budget: int
) -> int | None:
    """Fewest paid choices one player needs to reach a route to every truth and
    hold an accepted answer for every slot. Exact search, no model."""

    def close_free(held: frozenset[str], beat: str) -> frozenset[str]:
        current = set(held)
        changed = True
        while changed:
            changed = False
            for opp in case.opportunities:
                if (
                    opp.cost == 0
                    and beat in opp.beats
                    and set(opp.requires) <= current
                    and not set(opp.gives) <= current
                ):
                    current.update(opp.gives)
                    changed = True
        return frozenset(current)

    layer: dict[frozenset[str], int] = {frozenset(case.opening): 0}
    for beat in beat_order:
        best: dict[frozenset[str], int] = {}
        heap: list[tuple[int, int, frozenset[str]]] = []
        tie = count()
        for held, spent in layer.items():
            closed = close_free(held, beat)
            if spent < best.get(closed, budget + 1):
                best[closed] = spent
                heapq.heappush(heap, (spent, next(tie), closed))
        while heap:
            spent, _, held = heapq.heappop(heap)
            if spent > best[held] or spent >= budget:
                continue
            for opp in case.opportunities:
                if (
                    opp.cost == 0
                    or beat not in opp.beats
                    or not set(opp.requires) <= held
                    or set(opp.gives) <= held
                ):
                    continue
                grown = close_free(held | frozenset(opp.gives), beat)
                if spent + 1 < best.get(grown, budget + 1):
                    best[grown] = spent + 1
                    heapq.heappush(heap, (spent + 1, next(tie), grown))
        layer = best

    done = [
        spent
        for held, spent in layer.items()
        if route_done(case, held) and slots_done(case, held)
    ]
    return min(done) if done else None


def test_seeded_differential_paid_choice_search() -> None:
    rng = random.Random(369)
    template = parse_authored_case(valid_raw())
    decisions = set()
    for index in range(3000):
        concepts = [str(i) for i in range(rng.randint(3, 8))]
        beats = BEATS[: rng.randint(1, 3)]
        ops = []
        for j in range(rng.randint(4, 10)):
            # Include a paid-to-free prerequisite chain and additional random edges.
            needs = [concepts[0]] if j == 1 else rng.sample(concepts, rng.randrange(3))
            gives = [concepts[j]] if j < 2 else rng.sample(concepts, rng.randint(1, 2))
            cost = [2, 0, 1][j] if j < 3 else rng.randrange(4)
            ops.append(
                template.opportunities[0].model_copy(
                    update={
                        "opportunity_id": str(j),
                        "requires": needs,
                        "gives": gives,
                        "cost": cost,
                        "beats": rng.sample(beats, rng.randint(1, len(beats))),
                    }
                )
            )
        truth = template.essential_truths[0]
        routes = [
            truth.routes[0].model_copy(
                update={"concepts": rng.sample(concepts, rng.randint(1, 2))}
            )
            for _ in range(2)
        ]
        slot = template.solution[0]
        answers = [
            slot.accepted[0].model_copy(
                update={
                    "value": rng.choice(concepts),
                    "needs": rng.sample(concepts, rng.randrange(3)),
                }
            )
            for _ in range(2)
        ]
        case = template.model_copy(
            update={
                "concepts": [
                    template.concepts[0].model_copy(update={"concept_id": c})
                    for c in concepts
                ],
                "opening": rng.sample(concepts, rng.randrange(3)),
                "opportunities": ops,
                "essential_truths": [truth.model_copy(update={"routes": routes})],
                "solution": [
                    slot.model_copy(update={"kind": "concept", "accepted": answers})
                ],
            }
        )
        budget = rng.randrange(5)
        minimum = exhaustive_minimum(case, beats, len(ops))
        assert rules._min_paid_choices(case, beats, len(ops)) == minimum, index
        outcome, actual = rules._a3_solvable(case, beats, budget)
        refused = minimum is None or minimum > budget
        assert (outcome.status == "fail") == refused, index
        assert actual == (None if refused else minimum), index
        decisions.add(refused)
    assert decisions == {False, True}


def test_opening_does_not_complete_a_truth_or_answer() -> None:
    raw = valid_raw()
    assert next(o for o in run_check(raw).outcomes if o.rule == "A9").status == "pass"
    raw["opening"].extend(raw["essential_truths"][0]["routes"][0]["concepts"])
    assert next(o for o in run_check(raw).outcomes if o.rule == "A9").status == "fail"


def test_opening_must_not_prove_an_accepted_answer() -> None:
    raw = valid_raw()
    raw["solution"][0]["accepted"][0]["needs"] = list(raw["opening"])
    assert next(o for o in run_check(raw).outcomes if o.rule == "A9").status == "fail"


@pytest.mark.asyncio
async def test_start_checks_the_arc_budget(
    db: AsyncSession, monkeypatch: pytest.MonkeyPatch
) -> None:
    arc = fixture_arc(VALID_CASE)
    arc = arc.model_copy(
        update={"choice_config": arc.choice_config.model_copy(update={"budget": 3})}
    )
    monkeypatch.setattr("engine.session.service.load_arc_definition", lambda _id: arc)
    svc, session_id, _ = await make_session(db, arc)
    with pytest.raises(SessionStateError, match="case_not_solvable_in_budget"):
        await svc.start_session(db, session_id)


def test_a9_ignores_free_choices_and_checks_alternative_answers() -> None:
    raw = valid_raw()
    raw["opportunities"][0]["cost"] = 0
    raw["opportunities"][0]["gives"].extend(
        raw["essential_truths"][0]["routes"][0]["concepts"]
    )
    assert rules._a9_opening(parse_authored_case(raw)).status == "pass"
    raw["solution"][0]["accepted"].append(
        {
            "value": raw["solution"][0]["accepted"][0]["value"],
            "needs": list(raw["opening"]),
        }
    )
    assert rules._a9_opening(parse_authored_case(raw)).status == "fail"


def test_the_cost_for_the_author_is_exact_above_the_budget() -> None:
    case = parse_authored_case(valid_raw())
    paid = sum(1 for opp in case.opportunities if opp.cost > 0)
    cheapest = exhaustive_minimum(case, BEATS, paid)
    assert cheapest is not None and cheapest > 0
    for known_too_small in range(-1, cheapest):
        assert (
            rules._min_paid_choices(case, BEATS, paid, above=known_too_small)
            == cheapest
        )
