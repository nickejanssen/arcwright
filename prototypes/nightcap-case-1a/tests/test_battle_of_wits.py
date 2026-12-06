"""Battle of Wits under D-163. Rules, not screens."""

from __future__ import annotations

import itertools
import json
import random
from pathlib import Path

from game.minigames.battle_of_wits import BattleOfWits, prepare_questions

CFG = {
    "lives": 2,
    "answer_seconds": 15,
    "grace_seconds": 1.0,
    "max_questions": 15,
    "intro_seconds": 12,
    "reveal_seconds": 9,
    "standings_seconds": 14,
    "sort_answer_seconds": 20,
    "strike_count": 2,
}
CONTENT = Path(__file__).resolve().parents[1] / "content" / "battle_of_wits.json"


def questions(n: int = 20) -> list[dict]:
    """Right answer is always index 0, so a test can answer without guessing."""
    return [
        {
            "id": f"q{i}",
            "kind": "k",
            "type": "choice",
            "q": "?",
            "a": ["a0", "a1", "a2", "a3"],
            "right": 0,
            "intro": "",
            "why": "",
        }
        for i in range(n)
    ]


def quiz(players: list[str], **over) -> tuple[BattleOfWits, list[float]]:
    cfg = {**CFG, **over}
    bow = BattleOfWits(players, questions(), cfg, random.Random(1))
    now = [100.0]
    bow.start(now[0])
    return bow, now


def open_question(bow: BattleOfWits, now: list[float]) -> None:
    now[0] = bow.deadline
    bow.tick(now[0])
    assert bow.stage == "asking"


def play(bow, now, picks: dict[str, int | None]) -> None:
    """One question: the given players answer, the rest stay silent."""
    open_question(bow, now)
    for player, choice in picks.items():
        if choice is not None:
            bow.submit(player, choice, now[0])
    if bow.stage == "asking":
        now[0] = bow.deadline + CFG["grace_seconds"]
        bow.tick(now[0])
    assert bow.stage == "reveal"
    now[0] = bow.deadline
    bow.tick(now[0])


def test_wrong_and_missing_answers_each_cost_one_life():
    bow, now = quiz(["a", "b", "c"])
    play(bow, now, {"a": 0, "b": 1})  # c says nothing
    assert bow.lives == {"a": 2, "b": 1, "c": 1}


def test_nobody_loses_a_life_when_everyone_left_would_go_out_together():
    bow, now = quiz(["a", "b"])
    play(bow, now, {"a": 1, "b": 1})  # both to one life
    assert bow.lives == {"a": 1, "b": 1}
    play(bow, now, {"a": 1, "b": 1})  # both would go out: nobody loses
    assert bow.lives == {"a": 1, "b": 1}
    assert bow.history[-1]["lost"] == []
    play(bow, now, {"a": 0, "b": 1})
    assert bow.lives == {"a": 1, "b": 0}
    assert bow.alive == ["a"]


def test_a_player_alone_going_out_still_loses_the_life():
    bow, now = quiz(["a", "b", "c"], lives=1)
    play(bow, now, {"a": 0, "b": 0, "c": 1})
    assert bow.lives["c"] == 0


def test_ends_when_one_agent_is_left():
    bow, now = quiz(["a", "b", "c"])
    play(bow, now, {"a": 0, "b": 1, "c": 1})
    play(bow, now, {"a": 0, "b": 1, "c": 1})
    assert bow.alive == ["a"]
    assert bow.stage == "standings"
    assert bow.ended_by == "last_standing"
    assert bow.standing() == [["a"], ["b", "c"]]
    assert bow.winners() == ["a"]
    now[0] = bow.deadline
    bow.tick(now[0])
    assert bow.stage == "done"


def test_ends_after_the_question_limit_with_the_agents_left_ranked_by_lives():
    bow, now = quiz(["a", "b", "c"], max_questions=3)
    play(bow, now, {"a": 0, "b": 0, "c": 1})
    play(bow, now, {"a": 0, "b": 1, "c": 0})
    play(bow, now, {"a": 0, "b": 0, "c": 0})
    assert bow.asked == 3
    assert bow.ended_by == "question_limit"
    assert bow.stage == "standings"
    assert bow.standing() == [["a"], ["b", "c"]]


def test_everyone_tied_on_lives_and_points_at_the_limit_shares_the_win():
    bow, now = quiz(["a", "b"], max_questions=2)
    play(bow, now, {"a": 0, "b": 0})
    play(bow, now, {"a": 0, "b": 0})
    assert bow.standing() == [["a", "b"]]
    assert bow.winners() == ["a", "b"]


def test_equal_lives_are_split_by_points_at_the_limit():
    # Only a sort can give two agents the same lives and different points.
    bow, now = sort_quiz(["a", "b"], max_questions=1)
    play(bow, now, {"a": [0, 1, 2, 3], "b": [0, 1, 3, 2]})
    assert bow.lives == {"a": 2, "b": 2}
    assert bow.points == {"a": 4, "b": 2}
    assert bow.standing() == [["a"], ["b"]]
    assert bow.winners() == ["a"]


def test_equal_lives_and_equal_points_at_the_limit_share_the_win():
    bow, now = sort_quiz(["a", "b", "c"], max_questions=1)
    play(bow, now, {"a": [0, 1, 2, 3], "b": [0, 1, 2, 3], "c": [0, 1, 3, 2]})
    assert bow.standing() == [["a", "b"], ["c"]]
    assert bow.winners() == ["a", "b"]


def test_lives_outrank_points_at_the_limit():
    bow, now = sort_quiz(["a", "b"], max_questions=4)
    bow.questions = [*sort_questions(3), *questions(1)]
    for _ in range(3):
        play(bow, now, {"a": [0, 1, 2, 3], "b": [0, 1, 3, 2]})
    play(bow, now, {"a": 1, "b": 0})
    assert bow.points == {"a": 12, "b": 10}
    assert bow.lives == {"a": 1, "b": 2}
    assert bow.standing() == [["b"], ["a"]]
    assert bow.winners() == ["b"]


def test_a_tie_on_lives_and_points_between_a_pair_is_a_shared_win():
    bow, now = quiz(["a", "b"], max_questions=3)
    play(bow, now, {"a": 0, "b": 1})
    play(bow, now, {"a": 1, "b": 0})
    play(bow, now, {"a": 0, "b": 0})
    assert bow.lives == {"a": 1, "b": 1}
    assert bow.points == {"a": 8, "b": 8}
    assert bow.winners() == ["a", "b"]


def test_a_question_ends_early_when_all_have_locked():
    bow, now = quiz(["a", "b"])
    open_question(bow, now)
    assert bow.submit("a", 0, now[0])
    assert bow.stage == "asking"
    assert bow.submit("b", 1, now[0])
    assert bow.stage == "reveal"


def test_an_answer_locks_and_cannot_be_changed():
    bow, now = quiz(["a", "b"])
    open_question(bow, now)
    assert bow.submit("a", 1, now[0])
    assert not bow.submit("a", 0, now[0])
    assert bow.answers["a"] == 1


def test_speed_never_changes_the_result():
    results = []
    for delay in (0.0, 7.0, 15.9):
        bow, now = quiz(["a", "b", "c"])
        open_question(bow, now)
        started = now[0]
        now[0] = started + delay
        bow.submit("a", 0, now[0])
        bow.submit("b", 1, started)
        bow.submit("c", 0, started + 14)
        results.append((dict(bow.lives), bow.standing()))
    assert results[0] == results[1] == results[2]


def test_a_short_grace_after_the_deadline_then_the_door_shuts():
    bow, now = quiz(["a", "b"])
    open_question(bow, now)
    assert bow.submit("a", 0, bow.deadline + 0.9)
    assert not bow.submit("b", 0, bow.deadline + 1.1)


def test_only_a_lone_last_place_gets_wrong_answers_struck():
    bow, now = quiz(["a", "b", "c"])
    play(bow, now, {"a": 0, "b": 0})  # c loses a life: alone in last
    open_question(bow, now)
    assert list(bow.struck) == ["c"]
    assert len(bow.struck["c"]) == 2
    assert 0 not in bow.struck["c"]  # never the right answer
    assert not bow.submit("c", bow.struck["c"][0], now[0])
    assert bow.private("c")["struck"] == bow.struck["c"]
    assert bow.private("a")["struck"] == []


def test_no_help_when_last_place_is_tied_or_everyone_is_level():
    bow, now = quiz(["a", "b", "c"])
    open_question(bow, now)
    assert bow.struck == {}
    bow.submit("a", 0, now[0])
    bow.submit("b", 1, now[0])
    bow.submit("c", 1, now[0])  # b and c tie for last
    now[0] = bow.deadline
    bow.tick(now[0])
    open_question(bow, now)
    assert bow.struck == {}


def test_agents_who_go_out_together_share_a_rank_and_later_exits_rank_higher():
    bow, now = quiz(["a", "b", "c", "d"], lives=1)
    play(bow, now, {"a": 0, "b": 0, "c": 0, "d": 1})
    play(bow, now, {"a": 0, "b": 1, "c": 1})
    assert bow.standing() == [["a"], ["b", "c"], ["d"]]


def test_four_agents_play_to_one_winner_through_the_shared_rules():
    bow, now = quiz(["a", "b", "c", "d"])
    rng = random.Random(3)
    guard = 0
    while bow.stage != "standings" and guard < 40:
        guard += 1
        picks = {p: (0 if p == "a" else rng.choice([0, 1, 2, 3])) for p in bow.alive}
        open_question(bow, now)
        for p, c in picks.items():
            if c not in bow.struck.get(p, []):
                bow.submit(p, c, now[0])
        if bow.stage == "asking":
            now[0] = bow.deadline + 2
            bow.tick(now[0])
        now[0] = bow.deadline
        bow.tick(now[0])
    assert bow.stage == "standings"
    assert bow.winners() == ["a"]


def test_a_question_left_open_for_twice_its_answer_time_ends_the_quiz():
    bow, now = quiz(["a", "b", "c"])
    open_question(bow, now)
    asked = now[0]
    now[0] = asked + 29
    bow.tick(now[0])
    assert bow.stage != "asking"  # resolved on time, at 16 s
    bow, now = quiz(["a", "b", "c"])
    open_question(bow, now)
    asked = now[0]
    bow.tick(asked + 30)  # nothing ticked it for twice the answer time
    assert bow.ended_by == "stalled"
    assert bow.stage == "standings"
    assert bow.reveal is None


def test_a_sort_question_gets_twenty_seconds_so_the_catch_is_forty():
    bow, now = quiz(["a", "b"])
    bow.questions = sort_questions()
    open_question(bow, now)
    assert bow.deadline - now[0] == 20
    bow.tick(now[0] + 39)
    assert bow.stage == "reveal"
    bow, now = quiz(["a", "b"])
    bow.questions = sort_questions()
    open_question(bow, now)
    bow.tick(now[0] + 40)
    assert bow.ended_by == "stalled"


def test_the_right_answer_is_not_in_the_public_view_until_the_reveal():
    bow, now = quiz(["a", "b"])
    open_question(bow, now)
    pub = json.dumps(bow.public(now[0]))
    assert '"right":' not in pub and '"why":' not in pub
    bow.submit("a", 0, now[0])
    bow.submit("b", 1, now[0])
    assert bow.public(now[0])["reveal"]["right"] == 0


def test_the_host_can_move_a_waiting_screen_but_not_cut_a_question_short():
    bow, now = quiz(["a", "b"])
    bow.skip(now[0])
    assert bow.stage == "asking"
    deadline = bow.deadline
    bow.skip(now[0])
    assert bow.stage == "asking" and bow.deadline == deadline


# --- the starter question set -------------------------------------------------


def load_questions() -> list[dict]:
    return json.loads(CONTENT.read_text(encoding="utf-8"))["questions"]


def test_the_starter_set_has_fifteen_or_more_well_formed_themed_questions():
    qs = load_questions()
    assert len(qs) >= 15
    assert len({q["id"] for q in qs}) == len(qs)
    kinds = {q["kind"] for q in qs}
    assert {"The era", "Crime lore", "The setting", "Logic"} <= kinds
    for q in qs:
        assert len(q["a"]) == 4 and len(set(q["a"])) == 4
        if q.get("type") != "sort":
            assert 0 <= q["right"] < 4
        assert q["q"] and q["intro"] and q["why"]
    assert sum(1 for q in qs if q.get("opener")) >= 2
    assert sum(1 for q in qs if q.get("type") == "sort") >= 2
    assert all(q.get("type", "choice") in ("choice", "sort") for q in qs)


def test_preparing_questions_shuffles_answers_and_keeps_the_right_one_right():
    qs = load_questions()
    qs = [q for q in qs if q.get("type") != "sort"]
    source = {q["id"]: q["a"][q["right"]] for q in qs}
    prepared = prepare_questions(qs, random.Random(5), 18)
    assert len(prepared) == 18
    assert prepared[0]["id"] in {q["id"] for q in qs if q.get("opener")}
    for q in prepared:
        assert q["a"][q["right"]] == source[q["id"]]
    positions = {q["right"] for q in prepare_questions(qs, random.Random(9), 21)}
    assert len(positions) > 1


def test_logic_questions_have_the_answer_their_text_forces():
    """Solve the puzzles by brute force and compare with the written answer."""
    by_id = {q["id"]: q for q in load_questions()}

    def written(qid: str) -> str:
        q = by_id[qid]
        return q["a"][q["right"]]

    lanes = [
        p
        for p in itertools.permutations(["Ada", "Bea", "Cy"])
        if abs(p.index("Ada") - p.index("Cy")) != 1
    ]
    assert {p[1] for p in lanes} == {written("logic-lanes")}

    queue = [
        p
        for p in itertools.permutations(["swan", "duck", "goose"])
        if p[0] != "goose" and p.index("duck") == p.index("swan") + 1
    ]
    assert {p[0] for p in queue} == {"swan"} and written("logic-queue") == "The swan"

    people = ["vicar", "milk", "post", "ice"]
    ages = [
        p
        for p in itertools.permutations(people)  # oldest first
        if p.index("vicar") < p.index("milk")
        and p.index("post") > p.index("milk")
        and p.index("ice") < p.index("vicar")
    ]
    assert {p[-1] for p in ages} == {"post"}
    assert written("logic-age") == "The postman"

    spoons = 12
    for _ in range(4):  # Monday, Tuesday, Wednesday, Thursday
        spoons = spoons - 3 + 2
    assert written("logic-teaspoons") == str(spoons)

    visits = [3, 7, 11]  # Monday, Wednesday, Friday: next is Sunday
    assert written("logic-gnome") == f"Number {visits[-1] + 4}"
    assert written("logic-depth") == f"{(3 + 9) // 2} feet"
    assert written("logic-closing") == "10:10"
    assert written("set-lengths") == "40"


# --- sort questions -----------------------------------------------------------


def sort_questions(n: int = 10) -> list[dict]:
    """Four items; the correct order, in shown positions, is 0, 1, 2, 3."""
    return [
        {
            "id": f"s{i}",
            "kind": "k",
            "type": "sort",
            "q": "order",
            "a": ["i0", "i1", "i2", "i3"],
            "right": [0, 1, 2, 3],
            "intro": "",
            "why": "",
        }
        for i in range(n)
    ]


def sort_quiz(players: list[str], **over) -> tuple[BattleOfWits, list[float]]:
    bow = BattleOfWits(players, sort_questions(), {**CFG, **over}, random.Random(1))
    now = [100.0]
    bow.start(now[0])
    return bow, now


def test_a_sort_keeps_the_life_with_two_items_in_place_and_loses_it_with_one():
    bow, now = sort_quiz(["a", "b", "c", "d"])
    open_question(bow, now)
    bow.submit("a", [0, 1, 2, 3], now[0])  # 4 in place
    bow.submit("b", [0, 1, 3, 2], now[0])  # 2 in place: keeps the life
    bow.submit("c", [0, 2, 3, 1], now[0])  # 1 in place: loses it
    bow.submit("d", [3, 2, 1, 0], now[0])  # 0 in place: loses it
    assert bow.lives == {"a": 2, "b": 2, "c": 1, "d": 1}
    assert bow.points == {"a": 4, "b": 2, "c": 1, "d": 0}


def test_a_missing_sort_answer_costs_a_life():
    bow, now = sort_quiz(["a", "b"])
    play(bow, now, {"a": [0, 1, 2, 3]})
    assert bow.lives == {"a": 2, "b": 1}


def test_a_sort_answer_must_be_each_item_exactly_once():
    bow, now = sort_quiz(["a", "b"])
    open_question(bow, now)
    for bad in ([0, 1, 2], [0, 1, 2, 2], [0, 1, 2, 4], 1, "0123", [0, 1, 2, True]):
        assert not bow.submit("a", bad, now[0])
    assert bow.submit("a", [3, 2, 1, 0], now[0])


def test_no_wrong_answers_are_struck_on_a_sort_even_for_a_lone_last_place():
    bow, now = sort_quiz(["a", "b", "c"])
    play(bow, now, {"a": [0, 1, 2, 3], "b": [0, 1, 2, 3]})  # c loses a life
    open_question(bow, now)
    assert bow.struck == {}


def test_the_life_rule_for_sorts_still_protects_a_room_that_would_all_go_out():
    bow, now = sort_quiz(["a", "b"])
    play(bow, now, {"a": [3, 2, 1, 0], "b": [3, 2, 1, 0]})
    play(bow, now, {"a": [3, 2, 1, 0], "b": [3, 2, 1, 0]})
    assert bow.lives == {"a": 1, "b": 1}


def test_a_sort_is_prepared_with_the_right_order_in_shown_positions():
    raw = [
        {
            "id": "x",
            "kind": "k",
            "type": "sort",
            "q": "?",
            "a": ["first", "second", "third", "fourth"],
            "intro": "",
            "why": "",
        }
    ]
    prepared = prepare_questions(raw, random.Random(2), 1)[0]
    assert prepared["type"] == "sort"
    ordered = [prepared["a"][i] for i in prepared["right"]]
    assert ordered == ["first", "second", "third", "fourth"]
