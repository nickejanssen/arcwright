"""Rounds 2 and 3 and the final race, through the web routes, at two, three and four players."""

from __future__ import annotations

import json

import pytest
from conftest import make_game
from fastapi.testclient import TestClient
from game.flow import GAME_PHASE, ONLY, PHASES
from server import create_app

NEW_PHASES = {
    "r2_beat",
    "r2_invest",
    "r2_search",
    "r2_prize",
    "r3_beat",
    "r3_invest",
    "r3_alibi",
    "r3_prize",
    "final_lock",
    "final_prize",
    "lc_intro",
}


class Table:
    """A game, its phones and the routes they use."""

    def __init__(self, demo_case, clock, players: int, **kw):
        self.game, self.tokens = make_game(demo_case, clock, players=players, **kw)
        self.clock = clock
        self.client = TestClient(create_app(self.game))
        self.seen: set[str] = set()

    def post(self, i: int, action: str, **data):
        r = self.client.post(
            "/api/act",
            json={"token": self.tokens[i], "action": action, "data": data},
        )
        assert r.status_code == 200, r.text
        return r.json()

    def tv(self):
        return self.client.get("/api/tv").json()

    def phone(self, i: int):
        return self.client.get("/api/me", params={"token": self.tokens[i]}).json()

    def screens(self):
        """Every phone and the TV have a screen for the same step."""
        tv = self.tv()
        assert tv["phase"] in PHASES
        self.seen.add(tv["phase"])
        for i in range(len(self.tokens)):
            phone = self.phone(i)
            assert phone["phase"] == tv["phase"] and "me" in phone
            assert "line" in phone or phone["phase"] in ("opening",)
        return tv

    def advance(self, seconds: float):
        self.clock.advance(seconds)
        self.game.tick()

    def all_done(self):
        for i in range(len(self.tokens)):
            self.post(i, "done")


def run_search(t: Table):
    g = t.game
    cfg = g.cfg["search_find"]
    assert t.screens()["phase"] == "r2_search"
    assert t.tv()["mg"]["stage"] == "intro"
    t.advance(cfg["intro_seconds"] + 0.1)
    tv = t.screens()
    assert tv["mg"]["stage"] == "play" and tv["mg"]["total"] == (
        8 if len(t.tokens) == 2 else 10
    )
    first, second, third = (i["id"] for i in tv["mg"]["items"][:3])
    assert t.post(0, "tap", item=first)["result"] == "claimed"
    assert t.post(0, "tap", item=second)["result"] == "claimed"
    late = t.post(1, "tap", item=first)  # a moment too late
    assert late["result"] == "taken" and late["by"] == "w"
    assert t.post(1, "tap", item="")["result"] == "freeze"
    assert t.phone(1)["mg"]["frozen"] is True
    assert t.post(1, "tap", item=third)["result"] == "frozen"
    t.advance(cfg["freeze_seconds"] + 0.1)
    assert t.phone(1)["mg"]["frozen"] is False
    assert t.post(1, "tap", item=third)["result"] == "claimed"
    tv = t.tv()
    assert tv["mg"]["counts"]["w"] == 2 and tv["mg"]["claims"][first] == "w"
    t.advance(cfg["broom_seconds"] + 0.1)
    tv = t.screens()
    assert tv["mg"]["stage"] == "reveal"
    assert tv["mg"]["swept"] + sum(tv["mg"]["counts"].values()) == tv["mg"]["total"]
    assert tv["mg"]["winners"] == ["w"]
    assert tv["mg"]["closest"]["loser"] == "r"
    t.advance(cfg["reveal_seconds"] + 0.1)


def run_alibi(t: Table):
    g = t.game
    n = len(t.tokens)
    assert t.screens()["phase"] == "r3_alibi"
    t.advance(g.cfg["alibi_hour"]["intro_seconds"] + 0.1)
    tv = t.screens()
    assert tv["mg"]["stage"] == "pick"
    cards = [t.phone(i)["mg"]["card"] for i in range(n)]
    if n == 2:
        assert cards == ["both", "both"]
    else:
        assert "lie" in cards  # Vesper always deals at least one LIE
    blob = json.dumps(tv)
    for i in range(n):
        mine = t.phone(i)["mg"]["lists"]
        for slot, texts in mine.items():
            assert all(text not in blob for text in texts)  # not on the TV
    for i in range(n):
        slots = t.phone(i)["mg"]["slots"]
        for slot in slots:
            assert t.post(i, "alibi", slot=slot, pick=0)["ok"]
        assert not t.post(i, "alibi", slot=slots[0], pick=1)["ok"]  # final
    for turn in range(n):
        tv = t.screens()
        assert tv["mg"]["stage"] == "vote" and tv["mg"]["turn"] == turn
        teller = tv["mg"]["teller"]
        phones = [t.phone(i) for i in range(n)]  # before the votes end the turn
        for i in range(n):
            ph = phones[i]
            if ph["me"]["agent"] == teller:
                assert (
                    ph["mg"]["is_teller"] and not t.post(i, "alibi_vote", vote=0)["ok"]
                )
            else:
                assert t.post(i, "alibi_vote", vote=0)["ok"]  # everyone says TRUE
        tv = t.screens()
        assert tv["mg"]["stage"] == "reveal"
        assert tv["mg"]["reveal"]["teller"] == teller
        t.advance(g.cfg["alibi_hour"]["reveal_seconds"] + 0.1)
    tv = t.screens()
    assert tv["mg"]["stage"] == "result" and tv["mg"]["winners"]
    t.advance(g.cfg["alibi_hour"]["result_seconds"] + 0.1)
    return tv["mg"]["winners"]


def run_lock(t: Table, winner_index: int = 0):
    g = t.game
    cfg = g.cfg["lock_picking"]
    period = cfg["period_seconds"]
    assert t.screens()["phase"] == "final_lock"
    t.advance(cfg["intro_seconds"] + 0.1)
    assert t.screens()["mg"]["stage"] == "ready"
    t.advance(cfg["countdown_seconds"] + 0.1)
    tv = t.screens()
    assert tv["mg"]["stage"] == "play"
    t0 = tv["mg"]["t0"]
    for i in range(len(t.tokens)):
        if i != winner_index:
            t.clock.t = t0 + 0.05  # the marker is at the top end: a miss
            assert t.post(i, "lock")["result"] == "miss"
    t.clock.t = t0 + period / 4  # mid-track: the centre stripe
    assert t.post(winner_index, "lock")["result"] == "stripe"
    t.clock.t = t0 + 3 * period / 4
    r = t.post(winner_index, "lock")
    assert r["result"] == "stripe" and r["opened"] is True
    tv = t.screens()
    assert (
        tv["mg"]["stage"] == "reveal" and tv["mg"]["opened_by"] == "wrai"[winner_index]
    )
    t.advance(cfg["reveal_seconds"] + 0.1)


@pytest.mark.parametrize("players", [2, 3, 4])
def test_rounds_2_and_3_and_the_final_race_play_through_to_the_last_call_intro(
    demo_case, clock, players
):
    t = Table(demo_case, clock, players, start_at="r2_beat")
    assert t.post(0, "start")["ok"]
    cfg = t.game.cfg
    assert t.screens()["phase"] == "r2_beat"
    t.advance(cfg["round_beat_seconds"] + 0.1)
    assert t.screens()["phase"] == "r2_invest"
    t.all_done()
    run_search(t)
    assert t.screens()["phase"] == "r2_prize"
    assert t.tv()["winners"] == ["w"]
    t.post(0, "done")
    assert t.screens()["phase"] == "r3_beat"
    t.advance(cfg["round_beat_seconds"] + 0.1)
    assert t.screens()["phase"] == "r3_invest"
    t.all_done()
    winners = run_alibi(t)
    assert t.screens()["phase"] == "r3_prize"
    assert sorted(t.tv()["winners"]) == sorted(winners)
    for i, token in enumerate(t.tokens):
        if t.phone(i)["me"]["agent"] in winners:
            t.post(i, "done")
    assert t.screens()["phase"] == "final_lock"
    run_lock(t)
    tv = t.screens()
    assert tv["phase"] == "final_prize" and tv["winners"] == ["w"]
    for i in range(players):
        assert t.phone(i)["phase"] == "final_prize"
    t.post(0, "done")  # the winner is finished, but the others still have notes to read
    assert t.screens()["phase"] == "final_prize"
    t.advance(cfg["final_read_seconds"] - 1)
    assert t.screens()["phase"] == "final_prize"
    t.advance(1.1)
    tv = t.screens()
    assert tv["phase"] == "lc_intro" and "Last Call" in tv["line"]
    assert NEW_PHASES <= t.seen
    assert [len(s) for s in t.game.standings] == [players] * 3 or all(
        sum(len(tier) for tier in s) == players for s in t.game.standings
    )


def test_the_prize_look_after_search_and_find_is_readable_after_the_round_moves_on(
    demo_case, clock
):
    t = Table(demo_case, clock, 3, start_at="r2_prize")
    t.post(0, "start")
    me = t.game.by_token(t.tokens[0])
    opp = next(o for o in t.game.inv.available(me) if o.cost == 1)
    assert t.post(0, "look", opportunity_id=opp.opportunity_id)["ok"]
    t.post(0, "done")  # a free look may remain; the winner is finished when they say so
    assert t.game.phase == "r3_beat"
    assert opp.content in json.dumps(t.phone(0)["notes"])
    assert opp.content not in json.dumps(t.phone(1))
    assert opp.content not in json.dumps(t.tv())


def test_the_final_race_hand_back_gives_the_others_a_timed_read_your_notes(
    demo_case, clock
):
    t = Table(demo_case, clock, 4, start_at="final_prize")
    t.post(0, "start")
    assert t.tv()["t"]["left"] == pytest.approx(t.game.cfg["final_read_seconds"])
    assert t.tv()["read_total"] == t.game.cfg["final_read_seconds"]
    assert t.phone(1)["winners"] == ["w"]
    t.advance(31)
    assert t.game.phase == "lc_intro"


def test_the_host_can_move_the_final_read_your_notes_on(demo_case, clock):
    t = Table(demo_case, clock, 2, start_at="final_prize")
    t.post(0, "start")
    assert not t.post(1, "next")["ok"]
    assert t.post(0, "next")["ok"]
    assert t.game.phase == "lc_intro"


def test_a_board_entry_shared_in_round_2_is_not_new_in_round_3(demo_case, clock):
    t = Table(demo_case, clock, 2, start_at="r2_invest")
    t.post(0, "start")
    me = t.game.by_token(t.tokens[0])
    opp = t.game.inv.available(me)[0]
    t.post(0, "look", opportunity_id=opp.opportunity_id)
    t.post(0, "share", opportunity_id=opp.opportunity_id)
    assert t.tv()["shared"][0]["new"] is True
    t.game.skip()  # on to the search
    t.game._enter_invest(3)
    shared = t.tv()["shared"]
    assert opp.content in json.dumps(shared) and shared[0]["new"] is False


def test_a_round_with_no_prize_winner_goes_straight_to_the_next_round(demo_case, clock):
    t = Table(demo_case, clock, 3, start_at="r2_search")
    t.post(0, "start")
    t.advance(t.game.cfg["search_find"]["intro_seconds"] + 0.1)
    t.advance(t.game.cfg["search_find"]["broom_seconds"] + 0.1)  # nobody tapped
    t.advance(t.game.cfg["search_find"]["reveal_seconds"] + 0.1)
    assert t.game.prize_to == [] and t.game.phase == "r3_beat"


@pytest.mark.parametrize("phase", sorted(NEW_PHASES))
def test_every_new_step_can_be_started_at_and_every_phone_has_a_screen(
    demo_case, clock, phase
):
    t = Table(demo_case, clock, 3, start_at=phase)
    assert t.post(0, "start")["ok"]
    assert t.game.phase == phase
    t.screens()


@pytest.mark.parametrize("only", ["search-find", "alibi", "lock"])
def test_practice_mode_plays_one_mini_game_again_and_again_with_no_prize(
    demo_case, clock, only
):
    t = Table(demo_case, clock, 3, only=only)
    phase = ONLY[only]
    assert t.post(0, "start")["ok"]
    assert t.game.phase == phase and t.game.inv is None
    for _ in range(40):  # run the clock until the game is over
        if t.game.phase != phase:
            break
        t.advance(t.game.mg.deadline - clock.now() + 0.01)
    assert t.screens()["phase"] == "practice_over"
    assert t.tv()["only"] == only
    assert not t.post(1, "again")["ok"]  # only the host starts it again
    assert t.post(0, "again")["ok"]
    assert t.screens()["phase"] == phase
    assert t.game.standings  # the first game was recorded, then a fresh one began


def test_practice_mode_for_the_quiz_starts_the_quiz(demo_case, clock):
    t = Table(demo_case, clock, 2, only="wits")
    t.post(0, "start")
    assert t.game.phase == GAME_PHASE[1] and t.screens()["wits"]["stage"] == "intro"


def test_a_tap_for_the_wrong_game_or_the_wrong_moment_is_refused_not_a_crash(
    demo_case, clock
):
    t = Table(demo_case, clock, 2, start_at="r3_alibi")
    t.post(0, "start")
    for action, data in (
        ("tap", {"item": "x"}),
        ("lock", {}),
        ("answer", {"choice": 0}),
        ("alibi", {"slot": "true", "pick": 0}),  # intro stage: not picking yet
        ("alibi_vote", {"vote": 0}),
    ):
        assert t.post(0, action, **data)["ok"] is False, action


@pytest.mark.parametrize(
    "body",
    [
        {"action": "tap", "data": {"item": 5}},
        {"action": "tap", "data": {"item": "x" * 65}},
        {"action": "alibi", "data": {"slot": "main", "pick": "0"}},
        {"action": "alibi", "data": {"slot": "main", "pick": True}},
        {"action": "alibi", "data": {"slot": "main", "pick": 5000}},
        {"action": "alibi_vote", "data": {"vote": [1]}},
        {"action": "lock", "data": {"speed": 9}},
        {"action": "again", "data": {"x": 1}},
    ],
)
def test_malformed_game_taps_get_a_400(demo_case, clock, body):
    t = Table(demo_case, clock, 2, start_at="r2_search")
    t.post(0, "start")
    r = t.client.post("/api/act", json={"token": t.tokens[0], **body})
    assert r.status_code == 400 and r.json()["ok"] is False
