"""Checks on the quiz package Nightcap ships, as against the engine's fixture."""

import json
from pathlib import Path

PACKAGE = Path(__file__).resolve().parents[1] / "nightcap/mini_games/battle-of-wits"


def read(name: str) -> dict:
    return json.loads((PACKAGE / name).read_text("utf-8"))


def questions() -> list[dict]:
    return read("server/questions-0.1.0.json")["questions"]


def test_every_sorting_question_is_inside_the_questions_a_run_asks():
    """The rules card teaches sorting, so a run has to be able to reach it."""
    limit = read("definitions/0.1.0.json")["rules"]["max_questions"]
    kinds = [question["kind"] for question in questions()]
    assert kinds[:limit].count("sort") == kinds.count("sort") > 0


def test_no_sorting_question_can_be_kept_by_locking_it_untouched():
    """Options are shown in bank order, so that order must not already score."""
    sorts = [question for question in questions() if question["kind"] == "sort"]
    assert sorts
    for question in sorts:
        shown = [option["id"] for option in question["options"]]
        in_place = sum(a == b for a, b in zip(shown, question["answer"], strict=True))
        assert in_place == 0, question["prompt"]


def test_the_rules_card_gives_the_numbers_and_the_prize_rule_in_force():
    rules = read("definitions/0.1.0.json")["rules"]
    briefing = read("client/briefing.json")
    card = " ".join([*briefing["rules"], briefing["prize"]])
    # A limit past the end of the bank would promise questions that never come.
    assert rules["max_questions"] == len(questions())
    for said in (
        f"{rules['choice_seconds']} seconds",
        f"{rules['sort_seconds']} seconds",
        f"{rules['lives']} hearts",
        f"after {len(questions())} questions",
        "Last survivor wins",
        "Most hearts, then most points",
        "One sleuth for the final sweep",
    ):
        assert said in card, said
