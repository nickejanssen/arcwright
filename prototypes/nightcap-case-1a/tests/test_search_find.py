"""Search and Find, "Before the Broom". Rules, not screens."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from game.minigames.search_find import SearchAndFind, choose_items, region

CFG = {
    "intro_seconds": 12,
    "broom_seconds": 30,
    "freeze_seconds": 1.5,
    "reveal_seconds": 18,
}
CONTENT = json.loads(
    (Path(__file__).resolve().parents[1] / "content" / "search_find.json").read_text(
        encoding="utf-8"
    )
)


def items(n: int = 4) -> list[dict]:
    return [
        {"id": f"i{k}", "n": f"Thing {k}", "x": 50 + k * 60, "y": 100 + k * 90}
        for k in range(n)
    ]


def race(agents=("w", "r", "a"), n_items: int = 4) -> tuple[SearchAndFind, float]:
    """A game in play. Returns it and the time the broom started."""
    game = SearchAndFind(list(agents), items(n_items), CFG)
    game.start(100.0)
    game.tick(112.0)
    assert game.stage == "play"
    return game, game.t0


def test_two_players_get_the_short_list_and_three_or_four_get_all_ten():
    assert len(choose_items(CONTENT["items"], 2)) == 8
    assert len(choose_items(CONTENT["items"], 3)) == 10
    assert len(choose_items(CONTENT["items"], 4)) == 10
    assert len({i["id"] for i in CONTENT["items"]}) == 10


def test_the_first_tap_to_arrive_claims_an_item_and_nobody_can_take_it_after():
    game, t0 = race()
    assert game.tap("w", "i0", t0 + 3.0) == {"result": "claimed", "item": "Thing 0"}
    assert game.tap("r", "i0", t0 + 3.2) == {"result": "taken", "by": "w"}
    assert game.claims["i0"]["by"] == "w"
    assert game.counts() == {"w": 1, "r": 0, "a": 0}


def test_two_taps_in_the_same_instant_go_to_whichever_arrived_first():
    game, t0 = race()
    assert game.tap("r", "i1", t0 + 5.0)["result"] == "claimed"
    assert game.tap("w", "i1", t0 + 5.0)["result"] == "taken"
    assert game.claims["i1"]["by"] == "r"


def test_a_tap_on_empty_floor_freezes_that_phone_for_one_and_a_half_seconds():
    game, t0 = race()
    assert game.tap("w", "", t0 + 2.0) == {"result": "freeze"}
    assert game.frozen_left("w", t0 + 2.0) == pytest.approx(1.5)
    assert game.tap("w", "i0", t0 + 3.0) == {"result": "frozen"}  # still frozen
    assert "i0" not in game.claims
    assert game.tap("w", "i0", t0 + 3.49)["result"] == "frozen"
    assert game.tap("w", "i0", t0 + 3.5)["result"] == "claimed"  # freeze is over


def test_a_tap_during_a_freeze_does_not_extend_it_and_others_are_not_frozen():
    game, t0 = race()
    game.tap("w", "", t0 + 2.0)
    game.tap("w", "", t0 + 3.0)  # ignored: already frozen
    assert game.frozen_until["w"] == pytest.approx(t0 + 3.5)
    assert game.tap("r", "i0", t0 + 2.5)["result"] == "claimed"


def test_a_tap_on_a_claimed_item_does_not_freeze_the_late_phone():
    game, t0 = race()
    game.tap("w", "i0", t0 + 1.0)
    game.tap("r", "i0", t0 + 1.1)
    assert game.frozen_left("r", t0 + 1.1) == 0
    assert game.tap("r", "i1", t0 + 1.2)["result"] == "claimed"


def test_an_unknown_item_is_an_error_and_costs_nothing():
    game, t0 = race()
    assert "error" in game.tap("w", "nope", t0 + 1.0)
    assert game.frozen_left("w", t0 + 1.0) == 0


def test_standings_add_up_to_the_item_count_with_the_swept_items():
    game, t0 = race(n_items=4)
    game.tap("w", "i0", t0 + 1)
    game.tap("r", "i1", t0 + 2)
    game.tap("w", "i2", t0 + 3)
    game.tick(t0 + 31)  # the broom arrives with one item left
    assert game.stage == "reveal" and game.ended_by == "broom"
    assert sum(game.counts().values()) + game.swept() == 4
    assert game.swept() == 1
    assert game.standing() == [["w"], ["r"], ["a"]]
    assert game.winners() == ["w"]


def test_the_race_ends_early_when_every_item_is_claimed():
    game, t0 = race(n_items=2)
    game.tap("w", "i0", t0 + 1)
    assert game.stage == "play"
    game.tap("r", "i1", t0 + 2)
    assert game.stage == "reveal" and game.ended_by == "all_claimed"
    assert game.swept() == 0
    assert game.tap("a", "i0", t0 + 2.5) == {"result": "late"}


def test_taps_before_the_broom_starts_and_after_it_arrives_are_late():
    game = SearchAndFind(["w", "r"], items(2), CFG)
    game.start(100.0)
    assert game.tap("w", "i0", 105.0) == {"result": "late"}  # still in the how-to
    game.tick(112.0)
    game.tick(142.1)
    assert game.tap("w", "i0", 142.2) == {"result": "late"}
    assert not game.claims


def test_a_tap_that_arrives_after_the_deadline_is_late_even_with_no_tick():
    game, t0 = race()
    assert game.tap("w", "i0", t0 + 30.01) == {"result": "late"}


def test_ties_share_the_win_and_claiming_nothing_wins_nothing():
    game, t0 = race(n_items=4)
    game.tap("w", "i0", t0 + 1)
    game.tap("r", "i1", t0 + 2)
    game.tick(t0 + 31)
    assert game.winners() == ["w", "r"]
    assert game.standing() == [["w", "r"], ["a"]]
    empty, e0 = race()
    empty.tick(e0 + 31)
    assert empty.winners() == []


def test_the_closest_claim_is_the_losing_tap_that_came_nearest_after_the_winner():
    game, t0 = race(n_items=4)
    game.tap("w", "i0", t0 + 4.00)
    game.tap("r", "i0", t0 + 4.60)  # 0.6 s behind
    game.tap("a", "i1", t0 + 8.00)
    game.tap("w", "i1", t0 + 8.08)  # 0.08 s behind: the closest
    closest = game.closest()
    assert closest["item"] == "Thing 1" and closest["item_id"] == "i1"
    assert (closest["winner"], closest["loser"]) == ("a", "w")
    assert closest["gap"] == pytest.approx(0.08)
    assert closest["win_t"] == pytest.approx(8.0) and closest[
        "lose_t"
    ] == pytest.approx(8.08)


def test_there_is_no_closest_claim_when_nobody_contested_anything():
    game, t0 = race()
    game.tap("w", "i0", t0 + 1)
    game.tap("r", "i1", t0 + 2)
    game.tap("w", "i0", t0 + 3)  # your own item again is not a contest
    assert game.closest() is None


def test_half_time_hints_are_the_same_for_everyone_and_name_only_unclaimed_items():
    game, t0 = race(n_items=5)
    game.tap("w", "i0", t0 + 5)
    assert game.public(t0 + 14)["hints"] == []  # before half time
    game.tick(t0 + 15)
    hints = game.public(t0 + 15)["hints"]
    assert [h["n"] for h in hints] == ["Thing 1", "Thing 2", "Thing 3"]
    assert game.private("w", t0 + 15).keys() == game.private("r", t0 + 15).keys()
    game.tap("r", "i1", t0 + 16)
    assert game.public(t0 + 17)["hints"] == hints  # fixed at half time, not redrawn


def test_ten_seconds_left_is_called_once_the_clock_gets_there():
    game, t0 = race()
    assert not game.public(t0 + 19.9)["ten_left"]
    assert game.public(t0 + 20.0)["ten_left"]


def test_the_public_view_names_no_tapper_before_a_claim_and_leaks_nothing_private():
    game, t0 = race()
    game.tap("w", "", t0 + 1)
    pub = game.public(t0 + 1.2)
    assert pub["claims"] == {}
    blob = json.dumps(pub)
    assert "frozen" not in blob  # a freeze is that phone's own business
    assert game.private("w", t0 + 1.2)["frozen"] is True
    assert game.private("r", t0 + 1.2)["frozen"] is False


def test_item_positions_are_not_sent_until_the_race_starts():
    game = SearchAndFind(["w", "r"], items(3), CFG)
    game.start(100.0)
    before = game.public(101.0)["items"]
    assert [i["n"] for i in before] == ["Thing 0", "Thing 1", "Thing 2"]
    assert all("x" not in i and "y" not in i for i in before)
    game.tick(112.0)
    after = game.public(112.5)["items"]
    assert all("x" in i and "y" in i for i in after)


def test_the_region_words_match_where_an_item_sits():
    assert region({"x": 66, "y": 112}) == "top left"
    assert region({"x": 168, "y": 196}) == "middle"
    assert region({"x": 312, "y": 410}) == "bottom right"
