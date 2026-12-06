"""Alibi Hour, "Tell Me Something True". Rules, not screens."""

from __future__ import annotations

import json
import random
from pathlib import Path

import pytest
from game.minigames.alibi_hour import AlibiHour

CFG = {
    "intro_seconds": 12,
    "pick_seconds": 30,
    "vote_seconds": 15,
    "reveal_seconds": 9,
    "result_seconds": 14,
    "offer_truths": 3,
    "offer_lies": 3,
}
CONTENT = json.loads(
    (Path(__file__).resolve().parents[1] / "content" / "alibi_hour.json").read_text(
        encoding="utf-8"
    )
)
AGENTS = ["w", "r", "a", "f"]


def hour(agents: list[str], seed: int = 1) -> AlibiHour:
    return AlibiHour(agents, CONTENT, CFG, random.Random(seed))


def to_pick(game: AlibiHour) -> float:
    game.start(100.0)
    game.tick(112.0)
    assert game.stage == "pick"
    return 112.0


def rigged(cards: dict[str, str]) -> tuple[AlibiHour, float]:
    """A game at the vote stage's door: cards and turn order fixed, everyone picked."""
    game = hour(list(cards))
    game.cards = dict(cards)
    game.order = list(cards)
    now = to_pick(game)
    for agent in cards:
        assert game.pick(agent, "main", 0, now + 1)
    assert game.stage == "vote" and game.turn == 0
    return game, now + 1


def play_turn(game: AlibiHour, now: float, votes: dict[str, int]) -> float:
    for voter, choice in votes.items():
        assert game.vote(voter, choice, now)
    if game.stage == "vote":  # someone abstained: the clock runs out
        now = game.deadline
        game.tick(now)
    assert game.stage == "reveal"
    now = game.deadline
    game.tick(now)
    return now


@pytest.mark.parametrize("players", [3, 4])
def test_every_deal_has_at_least_one_lie_and_one_truth(players):
    for seed in range(300):
        game = hour(AGENTS[:players], seed)
        cards = list(game.cards.values())
        assert "lie" in cards and "truth" in cards, seed


def test_at_two_players_nobody_has_a_card_and_each_gives_one_true_and_one_false():
    game = hour(["w", "r"])
    assert game.two and set(game.cards.values()) == {"both"}
    assert game.slots() == ["true", "lie"]


def test_no_two_agents_are_offered_the_same_lie_and_truths_are_each_agents_own():
    for seed in range(50):
        game = hour(AGENTS, seed)
        lies = [o["text"] for a in AGENTS for o in game.options[a]["lie"]]
        assert len(lies) == len(set(lies)) == 12
        for a in AGENTS:
            own = {t["text"] for t in CONTENT["truths"][a]}
            assert {o["text"] for o in game.options[a]["truth"]} <= own


def test_a_phone_is_offered_only_the_list_that_matches_its_card():
    game = hour(AGENTS, 5)
    now = to_pick(game)
    for a in AGENTS:
        lists = game.private(a, now)["lists"]
        assert list(lists) == ["main"]
        want = [o["text"] for o in game.options[a][game.cards[a]]]
        assert lists["main"] == want


def test_picking_is_final_checked_and_closes_the_stage_when_everyone_has_picked():
    game = hour(AGENTS)
    now = to_pick(game)
    assert not game.pick("w", "main", 3, now)  # only three on the list
    assert not game.pick("w", "main", -1, now)
    assert not game.pick("w", "true", 0, now)  # no such slot at this size
    assert game.pick("w", "main", 0, now)
    assert not game.pick("w", "main", 1, now)  # no changing your mind
    assert game.locked() == ["w"]
    for a in AGENTS[1:]:
        assert game.stage == "pick"
        assert game.pick(a, "main", 1, now + 2)
    assert game.stage == "vote"


def test_someone_who_never_picks_gets_a_random_alibi_when_time_runs_out():
    game = hour(AGENTS)
    now = to_pick(game)
    game.pick("w", "main", 0, now)
    game.tick(now + 31)
    assert game.stage == "vote"
    assert all("main" in game.picks[a] for a in AGENTS)
    assert game.auto == {"r", "a", "f"}


def test_three_players_score_one_per_agent_fooled_and_one_per_lie_caught():
    game, now = rigged({"w": "lie", "r": "truth", "a": "lie"})
    # w's lie: r catches it (+1 r), a believes it (+1 w)
    now = play_turn(game, now, {"r": 1, "a": 0})
    assert game.points == {"w": 1, "r": 1, "a": 0}
    # r's truth: w calls it a lie (+1 r), a believes it (nothing)
    now = play_turn(game, now, {"w": 1, "a": 0})
    assert game.points == {"w": 1, "r": 2, "a": 0}
    # a's lie: w believes it (+1 a), r catches it (+1 r)
    now = play_turn(game, now, {"w": 0, "r": 1})
    assert game.points == {"w": 1, "r": 3, "a": 1}
    assert game.stage == "result"
    assert game.winners() == ["r"]
    assert game.standing() == [["r"], ["w", "a"]]


def test_four_players_a_believed_truth_scores_nothing_for_anyone():
    game, now = rigged({"w": "truth", "r": "lie", "a": "lie", "f": "truth"})
    play_turn(game, now, {"r": 0, "a": 0, "f": 0})  # all believe w's truth
    assert game.points == {"w": 0, "r": 0, "a": 0, "f": 0}
    assert game.reveal is None  # moved on to the next turn
    assert game.history[0]["fooled"] == [] and game.history[0]["caught"] == []


def test_four_players_a_lie_that_fools_everyone_scores_three_for_the_teller():
    game, now = rigged({"w": "lie", "r": "truth", "a": "truth", "f": "truth"})
    play_turn(game, now, {"r": 0, "a": 0, "f": 0})
    assert game.points["w"] == 3
    assert sum(game.points.values()) == 3


def test_four_players_a_true_alibi_called_a_lie_fools_the_voter_in_the_tellers_favour():
    game, now = rigged({"w": "truth", "r": "lie", "a": "lie", "f": "lie"})
    play_turn(game, now, {"r": 1, "a": 1, "f": 0})
    assert game.points["w"] == 2  # r and a doubted the truth
    assert game.points["r"] == game.points["a"] == game.points["f"] == 0


def test_a_missing_vote_scores_nothing_and_the_turn_ends_at_the_deadline():
    game, now = rigged({"w": "lie", "r": "truth", "a": "truth", "f": "truth"})
    assert game.vote("r", 1, now)  # catches the lie
    assert game.stage == "vote"  # a and f have not voted
    game.tick(game.deadline)
    assert game.stage == "reveal"
    assert game.reveal["abstained"] == ["a", "f"]
    assert game.points == {"w": 0, "r": 1, "a": 0, "f": 0}


def test_the_teller_cannot_vote_and_nobody_votes_twice_or_with_a_bad_choice():
    game, now = rigged({"w": "lie", "r": "truth", "a": "truth", "f": "truth"})
    assert not game.vote("w", 1, now)
    assert not game.vote("r", 2, now)
    assert not game.vote("r", -1, now)
    assert game.vote("r", 1, now)
    assert not game.vote("r", 0, now)
    assert game.votes == {"r": 1}


def test_a_vote_after_the_deadline_is_refused():
    game, now = rigged({"w": "lie", "r": "truth", "a": "truth"})
    assert not game.vote("r", 1, game.deadline + 0.5)


def test_two_players_each_gives_one_true_and_one_false_and_the_other_picks_the_lie():
    game = hour(["w", "r"])
    game.order = ["w", "r"]
    now = to_pick(game)
    for a in ("w", "r"):
        assert game.pick(a, "true", 0, now)
        assert game.stage == "pick" or a == "r"
        assert game.pick(a, "lie", 0, now)
    assert game.stage == "vote" and game.voters() == ["r"]
    shown = game.statements
    lie_at = next(i for i, s in enumerate(shown) if s["lie"])
    # r picks the lie: caught, +1 for r
    assert game.vote("r", lie_at, now)
    assert game.points == {"w": 0, "r": 1}
    now = game.deadline
    game.tick(now)
    assert game.stage == "vote" and game.voters() == ["w"]
    shown = game.statements
    truth_at = next(i for i, s in enumerate(shown) if not s["lie"])
    # w calls r's true alibi a lie: fooled, +1 for r
    assert game.vote("w", truth_at, now)
    assert game.points == {"w": 0, "r": 2}
    game.tick(game.deadline)
    assert game.stage == "result" and game.winners() == ["r"]


def test_two_players_both_statements_are_shown_without_saying_which_is_the_lie():
    game = hour(["w", "r"])
    game.order = ["w", "r"]
    now = to_pick(game)
    for a in ("w", "r"):
        game.pick(a, "true", 0, now)
        game.pick(a, "lie", 0, now)
    pub = game.public(now)
    assert len(pub["statements"]) == 2
    assert all(set(s) == {"text"} for s in pub["statements"])
    assert game.private("r", now)["can_vote"] is True
    assert game.private("w", now)["is_teller"] is True


def test_the_card_and_the_proof_stay_off_the_public_view_until_the_reveal():
    game, now = rigged({"w": "lie", "r": "truth", "a": "lie"})
    pre = json.dumps(game.public(now))
    notes = [s["note"] for s in game.statements]
    assert all(n not in pre for n in notes)
    assert '"lie"' not in pre and '"card"' not in pre
    assert game.private("r", now)["card"] == "truth"  # a phone sees only its own card
    game.vote("r", 1, now)
    game.vote("a", 1, now)
    assert game.stage == "reveal"
    post = game.public(now)
    assert post["reveal"]["card"] == "lie"
    assert post["reveal"]["statements"][0]["note"] in notes


def test_the_pick_stage_hides_who_has_which_alibi_and_another_phones_list():
    game = hour(AGENTS, 9)
    now = to_pick(game)
    pub = json.dumps(game.public(now))
    for a in AGENTS:
        for kind in ("truth", "lie"):
            for o in game.options[a][kind]:
                assert o["text"] not in pub
    mine = json.dumps(game.private("w", now))
    for other in ("r", "a", "f"):
        for o in game.options[other][game.cards[other]]:
            assert o["text"] not in mine


def test_everyone_tied_on_nothing_wins_nothing_and_ties_on_points_share():
    game = hour(AGENTS)
    assert game.winners() == []
    game.points = {"w": 2, "r": 2, "a": 1, "f": 0}
    assert game.winners() == ["w", "r"]
    assert game.standing() == [["w", "r"], ["a"], ["f"]]


def test_a_full_game_runs_to_done_on_the_clock_alone():
    game = hour(AGENTS, 3)
    now = to_pick(game)
    for _ in range(40):
        now = game.deadline
        game.tick(now)
        if game.stage == "done":
            break
    assert game.stage == "done"
    assert len(game.history) == 4
