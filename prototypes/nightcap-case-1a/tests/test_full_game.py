"""The whole evening, lobby to survey, through the web routes, with phones played by a small bot."""

from __future__ import annotations

import json

import pytest
from conftest import make_game
from fastapi.testclient import TestClient
from game.flow import PHASES
from server import create_app


class Bot:
    """Plays one phone the way a person would: reads its screen, taps what it offers."""

    def __init__(self, client: TestClient, token: str, index: int, solves: bool):
        self.c, self.token, self.i, self.solves = client, token, index, solves

    def state(self):
        return self.c.get("/api/me", params={"token": self.token}).json()

    def act(self, action: str, **data):
        r = self.c.post(
            "/api/act", json={"token": self.token, "action": action, "data": data}
        )
        assert r.status_code == 200, r.text
        return r.json()

    def play(self, s):
        phase = s["phase"]
        if phase == "lobby" and self.i == 0:
            self.act("start")
        elif phase == "howto":
            self.act("ready")
        elif phase.endswith("_invest") or phase.endswith("_prize"):
            self.invest(s)
        elif phase == "r1_wits":
            self.wits(s["wits"])
        elif phase == "r2_search":
            self.search(s["mg"])
        elif phase == "r3_alibi":
            self.alibi(s["mg"])
        elif phase == "final_lock" and s["mg"]["stage"] == "play":
            self.act("lock")
        elif phase == "lc_build":
            self.report(s["lc"])
        elif phase == "survey":
            self.survey(s["survey"])

    def invest(self, s):
        for subject in s.get("menu", []):
            for o in subject["opps"]:
                if o["state"] == "open" and not s["done"]:
                    if self.act("look", opportunity_id=o["id"])["ok"]:
                        if self.i % 2 == 0:  # half the table shares what they find
                            self.act("share", opportunity_id=o["id"])
                        return
        if not s["done"]:
            self.act("done")

    def wits(self, w):
        if w["stage"] == "asking" and w.get("pick") is None and not w.get("out"):
            q = w["question"]
            self.act("answer", choice=[0, 1, 2, 3] if q["type"] == "sort" else self.i)

    def search(self, mg):
        if mg["stage"] == "play":
            for item in mg["items"]:
                if item["id"] not in mg["claims"]:
                    self.act("tap", item=item["id"])
                    return

    def alibi(self, mg):
        if mg["stage"] == "pick":
            for slot in mg["slots"]:
                self.act("alibi", slot=slot, pick=0)
        elif mg["stage"] == "vote" and not mg["is_teller"]:
            self.act("alibi_vote", vote=0)

    def report(self, lc):
        if lc["locked"]:
            return
        for slot in lc["slots"]:
            options = [o["v"] for o in slot["options"]]
            if not options:
                continue
            want = {"slot_who": "marlowe", "slot_how": "c_how_true"}[slot["id"]]
            if self.solves and want in options:
                pick = want
            elif slot["kind"] == "cast":
                pick = next(o for o in options if o != "marlowe")
            else:
                pick = options[0]
            self.act("theory", slot=slot["id"], value=pick)
        if lc["exhibits"]:
            self.act("exhibit", opportunity_id=lc["exhibits"][0]["id"])
        self.act("report")

    def survey(self, sv):
        if sv["done"]:
            return
        for q in sv["questions"]:
            self.act("survey", q=q["id"], v=4 if q["kind"] == "scale" else 1)
        self.act("survey_send")


def play_out(demo_case, clock, players: int, solvers: set[int], tmp_path):
    game, tokens = make_game(
        demo_case,
        clock,
        players=players,
        survey_path=tmp_path / "survey.json",
        snapshot_path=tmp_path / "snap.pkl",
    )
    client = TestClient(create_app(game))
    bots = [Bot(client, tokens[i], i, i in solvers) for i in range(players)]
    seen: set[str] = set()
    for _ in range(4000):
        tv = client.get("/api/tv").json()
        phones = [b.state() for b in bots]
        seen.add(tv["phase"])
        for s in phones:  # every phone has a screen, for the same step as the TV
            assert s["phase"] == tv["phase"] and "me" in s
            assert "line" in s or s["phase"] == "opening"
        if tv["phase"] == "thanks":
            break
        for bot, s in zip(bots, phones, strict=True):
            bot.play(s)
        clock.advance(3.0)
    else:
        raise AssertionError(f"never finished, stuck in {game.phase}")
    return game, client, seen


@pytest.mark.parametrize("players", [2, 3, 4])
def test_the_whole_case_plays_from_lobby_to_survey_and_reaches_a_verdict(
    demo_case, clock, players, tmp_path
):
    solvers = set(
        range(players)
    )  # everybody names the right answer: the tie-break runs
    game, client, seen = play_out(demo_case, clock, players, solvers, tmp_path)
    prizes = {"r1_prize", "r2_prize", "r3_prize"}  # skipped when a game is level
    assert (set(PHASES) - {"practice_over"} - prizes) <= seen
    v = game.verdict
    assert v is not None and v.solvers == tuple(f"p{i + 1}" for i in range(players))
    assert v.winners and v.decided_by in (
        "mini_game_wins",
        "mini_game_placings",
        "shared",
    )
    assert len(game.standings) == 4  # the four mini-games, the final race included
    assert len(game.post_lines) == players
    saved = json.loads((tmp_path / "survey.json").read_text(encoding="utf-8"))
    assert saved["players"] == players
    assert all(a["sent"] for a in saved["answers"].values())
    tv = client.get("/api/tv").json()
    assert tv["phase"] == "thanks" and tv["verdict"]["winners"]


@pytest.mark.parametrize("players", [2, 4])
def test_one_solver_wins_the_full_game(demo_case, clock, players, tmp_path):
    game, _, _ = play_out(demo_case, clock, players, {players - 1}, tmp_path)
    assert game.verdict.decided_by == "only_solver"
    assert game.verdict.winners == (f"p{players}",)


@pytest.mark.parametrize("players", [3, 4])
def test_when_nobody_solves_it_the_case_wins_and_the_evening_still_finishes(
    demo_case, clock, players, tmp_path
):
    game, client, _ = play_out(demo_case, clock, players, set(), tmp_path)
    assert game.verdict.winners == () and game.verdict.decided_by == "no_solver"
    assert "The case wins" in client.get("/api/tv").json()["verdict"]["line"]
