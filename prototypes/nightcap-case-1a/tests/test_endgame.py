"""Last Call, the verdict, the postmortem, the survey and resume, on the engine's invented case."""

from __future__ import annotations

import io
import json
import pickle
from pathlib import Path

import pytest
from conftest import make_game
from fastapi.testclient import TestClient
from game import snapshot
from game.clock import FakeClock, ResumedClock
from game.endgame import (
    LastCall,
    decide_verdict,
    postmortem_lines,
    postmortem_signals,
)
from game.flow import AGENTS, END_PHASES, Game, load_endgame
from game.rounds import Finding
from server import create_app

RIGHT = {"slot_who": "marlowe", "slot_how": "c_how_true"}
WRONG_WHO = {"slot_who": "pinecone", "slot_how": "c_how_true"}


def give(game: Game, token: str, opp_ids: list[str]) -> None:
    """Hand a detective findings, as looks would: the finding and what it gives."""
    d = game.by_token(token)
    for o in game.loaded.case.opportunities:
        if o.opportunity_id in opp_ids:
            subject = next(
                s for s in game.loaded.case.subjects if s.subject_id == o.subject_id
            )
            d.findings.append(
                Finding(
                    o.opportunity_id,
                    subject.subject_id,
                    subject.label,
                    o.label,
                    o.content,
                    list(o.gives),
                )
            )
            d.concepts.update(o.gives)
            d.taken.add(o.opportunity_id)


class Table:
    def __init__(self, demo_case, clock, players: int, **kw):
        self.game, self.tokens = make_game(demo_case, clock, players=players, **kw)
        self.clock = clock
        self.client = TestClient(create_app(self.game))

    def post(self, i: int, action: str, **data):
        r = self.client.post(
            "/api/act", json={"token": self.tokens[i], "action": action, "data": data}
        )
        assert r.status_code == 200, r.text
        return r.json()

    def tv(self):
        return self.client.get("/api/tv").json()

    def phone(self, i: int):
        return self.client.get("/api/me", params={"token": self.tokens[i]}).json()

    def advance(self, seconds: float):
        self.clock.advance(seconds)
        self.game.tick()


def last_call_table(demo_case, clock, players: int = 3, **kw) -> Table:
    """Everyone holds what the right answer needs, and Last Call is open."""
    t = Table(demo_case, clock, players, start_at="lc_build", **kw)
    assert t.post(0, "start")["ok"]
    for token in t.tokens:
        give(t.game, token, ["o_porter", "o_ledger", "o_gate", "o_bench", "o_cellar"])
    assert t.game.phase == "lc_build"
    return t


def fill(t: Table, i: int, answers: dict[str, str], exhibit: bool = True) -> None:
    for slot, value in answers.items():
        assert t.post(i, "theory", slot=slot, value=value)["ok"]
    if exhibit:
        first = t.phone(i)["lc"]["exhibits"][0]["id"]
        assert t.post(i, "exhibit", opportunity_id=first)["ok"]


def agents_of(game: Game, pids) -> list[str]:
    return [game.players[p].agent for p in pids]


# --- building a report -------------------------------------------------------


def test_the_blanks_offer_only_what_this_detective_may_put_there(demo_case, clock):
    t = last_call_table(demo_case, clock, 2)
    lc = t.phone(0)["lc"]
    who = next(s for s in lc["slots"] if s["id"] == "slot_who")
    how = next(s for s in lc["slots"] if s["id"] == "slot_how")
    assert {o["v"] for o in who["options"]} == {"marlowe", "pinecone", "quillby"}
    held = {c for f in t.game.by_token(t.tokens[0]).findings for c in f.gives}
    assert {o["v"] for o in how["options"]} == held  # true and misleading, unfiltered
    assert "c_how_false1" not in {o["v"] for o in how["options"]}  # never found
    assert not t.post(0, "theory", slot="slot_who", value="storyteller")["ok"]
    assert not t.post(0, "theory", slot="slot_how", value="c_how_false1")["ok"]
    assert not t.post(0, "theory", slot="slot_nope", value="marlowe")["ok"]
    assert not t.post(0, "theory", slot="slot_how", value="marlowe")["ok"]


def test_a_detective_who_found_nothing_has_no_pieces_to_fill_a_concept_blank(
    demo_case, clock
):
    t = Table(demo_case, clock, 2, start_at="lc_build")
    t.post(0, "start")
    how = next(s for s in t.phone(0)["lc"]["slots"] if s["id"] == "slot_how")
    assert how["options"] == []


def test_a_shared_finding_becomes_a_piece_for_everyone(demo_case, clock):
    t = Table(demo_case, clock, 2, start_at="lc_intro")
    t.post(0, "start")
    give(t.game, t.tokens[0], ["o_ledger", "o_bench", "o_cellar"])
    t.game.inv = t.game._new_investigation("round_3", {}, 60.0, 0.0)
    assert t.game.inv.share(t.game.by_token(t.tokens[0]), "o_cellar") is None
    t.game.skip()  # on into Last Call
    how = next(s for s in t.phone(1)["lc"]["slots"] if s["id"] == "slot_how")
    assert "c_how_true" in {o["v"] for o in how["options"]}


def test_a_report_locks_only_when_complete_and_names_an_exhibit_a_it_owns(
    demo_case, clock
):
    t = last_call_table(demo_case, clock, 2)
    assert not t.post(0, "report")["ok"]  # nothing filled
    t.post(0, "theory", slot="slot_who", value="marlowe")
    assert "Fill every blank" in t.post(0, "report")["error"]
    t.post(0, "theory", slot="slot_how", value="c_how_true")
    assert "Exhibit A" in t.post(0, "report")["error"]
    assert not t.post(0, "exhibit", opportunity_id="o_attic")["ok"]  # not theirs
    assert t.post(0, "exhibit", opportunity_id="o_cellar")["ok"]
    assert t.post(0, "report")["ok"]
    assert t.game.last_call.reports[t.game.players["p1"].pid].locked


def test_a_locked_report_cannot_be_changed(demo_case, clock):
    t = last_call_table(demo_case, clock, 3)
    fill(t, 0, RIGHT)
    assert t.post(0, "report")["ok"]
    assert not t.post(0, "theory", slot="slot_who", value="pinecone")["ok"]
    assert not t.post(0, "exhibit", opportunity_id="o_porter")["ok"]
    assert t.game.last_call.reports["p1"].answers == RIGHT


def test_taps_outside_last_call_are_refused(demo_case, clock):
    t = Table(demo_case, clock, 2, start_at="r1_beat")
    t.post(0, "start")
    for action, data in (
        ("theory", {"slot": "slot_who", "value": "marlowe"}),
        ("exhibit", {"opportunity_id": "o_porter"}),
        ("report", {}),
        ("survey", {"q": "fun", "v": 3}),
        ("survey_send", {}),
    ):
        assert t.post(0, action, **data)["ok"] is False, action


@pytest.mark.parametrize(
    "body",
    [
        {"action": "theory", "data": {"slot": 5, "value": "x"}},
        {"action": "theory", "data": {"slot": "s", "value": ["x"]}},
        {"action": "theory", "data": {"slot": "s", "value": "x" * 65}},
        {"action": "theory", "data": {"slot": "s", "value": "x", "extra": 1}},
        {"action": "exhibit", "data": {"opportunity_id": 7}},
        {"action": "report", "data": {"x": 1}},
        {"action": "survey", "data": {"q": "fun", "v": "3"}},
        {"action": "survey", "data": {"q": "fun", "v": True}},
        {"action": "survey", "data": {"q": "fun", "v": 99999}},
        {"action": "survey_send", "data": {"x": 1}},
    ],
)
def test_malformed_endgame_taps_get_a_400(demo_case, clock, body):
    t = last_call_table(demo_case, clock, 2)
    r = t.client.post("/api/act", json={"token": t.tokens[0], **body})
    assert r.status_code == 400 and r.json()["ok"] is False


# --- privacy before the lock -------------------------------------------------


def test_nobody_else_sees_a_draft_or_an_exhibit_before_the_lock(demo_case, clock):
    t = last_call_table(demo_case, clock, 3)
    fill(t, 0, WRONG_WHO)
    mine = t.phone(0)["lc"]
    assert mine["draft"] == WRONG_WHO and mine["exhibit"]
    tv = t.tv()
    for private in ("draft", "exhibit", "exhibits", "account", "options"):
        assert private not in tv["lc"], private
    for view in (t.phone(1), t.phone(2)):  # each phone holds only its own draft
        assert view["lc"]["draft"] == {} and view["lc"]["exhibit"] == ""
    for view in (tv, t.phone(1), t.phone(2)):
        assert not any(k in view for k in ("verdict", "acc", "truth", "post"))
    # a phone that has locked still shows others only "locked", never the answers
    assert t.tv()["lc"]["locked"] == []
    t.post(0, "report")
    assert t.tv()["lc"]["locked"] == ["w"]
    assert "pinecone" not in json.dumps(t.tv())


def test_no_correctness_and_no_accepted_answer_anywhere_before_the_truth(
    demo_case, clock
):
    t = last_call_table(demo_case, clock, 3)
    accepted = "Opened with the spare"
    closing = list(t.game.loaded.case.closing)
    fill(t, 0, RIGHT)
    fill(t, 1, WRONG_WHO)
    fill(t, 2, RIGHT)
    for i in (0, 1):
        t.post(i, "report")
    seen = []
    t.post(2, "report")  # the last lock ends Last Call
    assert t.game.phase == "lc_accused"
    while t.game.phase in ("lc_build", "lc_accused"):
        tv = t.tv()
        seen.append(tv)
        seen.extend(t.phone(i) for i in range(3))
        t.game.skip()
    assert t.game.phase == "truth"
    for view in seen:
        blob = json.dumps(view)
        assert not any(c in blob for c in closing), view["phase"]
        assert "verdict" not in view and "solved" not in blob
        if view["me"] if "me" in view else False:
            continue
    tv_blobs = [json.dumps(v) for v in seen if "me" not in v]
    assert all(accepted not in blob for blob in tv_blobs)


def test_the_truth_is_staged_one_beat_at_a_time_and_only_on_the_tv(demo_case, clock):
    t = last_call_table(demo_case, clock, 2)
    for i in range(2):
        fill(t, i, RIGHT)
        t.post(i, "report")
    while t.game.phase != "truth":
        t.game.skip()
    closing = list(t.game.loaded.case.closing)
    shown = []
    for _ in range(12):
        if t.game.phase != "truth":
            break
        tv, phone = t.tv(), t.phone(0)
        assert "text" not in phone["truth"] and "account" not in phone["truth"]
        if "text" in tv["truth"]:
            shown.append(tv["truth"]["text"])
            others = [c for c in closing if c != tv["truth"]["text"]]
            assert not any(c in json.dumps(tv) for c in others)  # one at a time
        if tv["truth"]["kind"] == "account":
            filled = "".join(
                p.get("t", p.get("filled", "")) for p in tv["truth"]["account"]
            )
            assert "Marlowe Finch" in filled and "Opened with the spare" in filled
        t.game.skip()
    assert shown == closing
    assert t.game.phase == "verdict"


# --- time up ----------------------------------------------------------------


def test_at_time_up_a_complete_draft_locks_as_it_stands_and_an_incomplete_one_cannot_solve(
    demo_case, clock
):
    t = last_call_table(demo_case, clock, 3)
    t.post(0, "theory", slot="slot_who", value="marlowe")
    t.post(0, "theory", slot="slot_how", value="c_how_true")  # complete, not locked
    t.post(1, "theory", slot="slot_who", value="marlowe")  # half a report
    # p3 wrote nothing at all
    t.advance(t.game.cfg["endgame"]["last_call_seconds"] + 0.1)
    assert t.game.phase == "lc_accused"
    reports = t.game.last_call.reports
    assert all(r.locked and r.auto for r in reports.values())
    checks = t.game.verdict.checks
    assert checks["p1"].solved is True
    assert checks["p2"].solved is False and dict(checks["p2"].slots)["slot_who"]
    assert dict(checks["p2"].slots)["slot_how"] is False  # blank is wrong
    assert checks["p3"].solved is False
    assert t.game.verdict.winners == ("p1",)
    assert t.game.verdict.decided_by == "only_solver"


def test_last_call_ends_early_when_every_report_is_locked_and_not_before(
    demo_case, clock
):
    t = last_call_table(demo_case, clock, 3)
    for i in range(3):
        fill(t, i, RIGHT)
    t.post(0, "report")
    t.post(1, "report")
    assert t.game.phase == "lc_build"
    t.post(2, "report")
    assert t.game.phase == "lc_accused"


def test_the_host_can_end_last_call_early_and_unfinished_reports_lock_as_they_stand(
    demo_case, clock
):
    t = last_call_table(demo_case, clock, 2)
    fill(t, 0, RIGHT)
    assert t.post(0, "next")["ok"]
    assert t.game.phase == "lc_accused" and t.game.last_call.reports["p1"].auto


# --- the verdict: D-125 and D-152 ---------------------------------------------


def pids(n: int) -> list[str]:
    return [f"p{i + 1}" for i in range(n)]


def tiers(*groups: list[str]) -> list[list[str]]:
    return [list(g) for g in groups]


def verdict(demo_case, clock, solving: list[str], runs, players: int):
    """The engine functions through the game's own path, with these standings."""
    game, _ = make_game(demo_case, clock, players=players)
    theories = {
        p: dict(RIGHT) if p in solving else {"slot_who": "pinecone"}
        for p in pids(players)
    }
    return decide_verdict(game.loaded, theories, runs)


@pytest.mark.parametrize("players", [2, 3, 4])
def test_one_solver_wins_whatever_the_mini_games_say(demo_case, clock, players):
    p = pids(players)
    runs = [tiers([p[0]], p[1:]), tiers([p[0]], p[1:]), tiers(p[:1], p[1:])]
    v = verdict(demo_case, clock, [p[-1]], runs, players)
    assert v.winners == (p[-1],) and v.decided_by == "only_solver"


@pytest.mark.parametrize("players", [2, 3, 4])
def test_several_solvers_are_split_by_mini_games_won_first(demo_case, clock, players):
    p = pids(players)
    rest = lambda *taken: [x for x in p if x not in taken]  # noqa: E731
    runs = [  # p2 wins two runs, p1 wins one, so p2 takes it
        tiers([p[0]], rest(p[0])),
        tiers([p[1]], rest(p[1])),
        tiers([p[1]], rest(p[1])),
    ]
    v = verdict(demo_case, clock, [p[0], p[1]], runs, players)
    assert v.winners == (p[1],) and v.decided_by == "mini_game_wins"


@pytest.mark.parametrize("players", [3, 4])
def test_level_on_wins_the_placings_decide(demo_case, clock, players):
    """A player who did not solve it won both runs, so neither solver has a win;
    the better placings across the evening then split the two solvers."""
    p = pids(players)
    runs = [tiers([p[2]], [p[0]], [p[1]] + p[3:]) for _ in range(2)]
    v = verdict(demo_case, clock, [p[0], p[1]], runs, players)
    assert v.winners == (p[0],) and v.decided_by == "mini_game_placings"


@pytest.mark.parametrize("players", [2, 3, 4])
def test_level_on_wins_and_placings_the_win_is_shared(demo_case, clock, players):
    p = pids(players)
    rest = p[2:]
    runs = [
        tiers([p[0]], [p[1]], *([rest] if rest else [])),
        tiers([p[1]], [p[0]], *([rest] if rest else [])),
    ]
    v = verdict(demo_case, clock, [p[0], p[1]], runs, players)
    assert set(v.winners) == {p[0], p[1]} and v.decided_by == "shared"


@pytest.mark.parametrize("players", [2, 3, 4])
def test_a_run_that_separated_nobody_is_won_by_nobody(demo_case, clock, players):
    p = pids(players)
    runs = [tiers(p), tiers(p)]
    v = verdict(demo_case, clock, [p[0], p[1]], runs, players)
    assert set(v.winners) == {p[0], p[1]} and v.decided_by == "shared"


@pytest.mark.parametrize("players", [2, 3, 4])
def test_the_final_race_counts_like_any_other_run_and_no_more(
    demo_case, clock, players
):
    """D-152: p1 wins only the final race; p2 wins the two before it. The race gives
    p1 no extra weight, so p2 still takes it on mini-games won."""
    p = pids(players)
    rest = lambda *taken: [x for x in p if x not in taken]  # noqa: E731
    wits = tiers([p[1]], rest(p[1]))
    search = tiers([p[1]], rest(p[1]))
    alibi = tiers(p)  # nobody separated
    lock = tiers([p[0]], rest(p[0]))
    v = verdict(demo_case, clock, [p[0], p[1]], [wits, search, alibi, lock], players)
    assert v.winners == (p[1],) and v.decided_by == "mini_game_wins"
    # and with the race removed from the record, p2 would still win, but a
    # different race result decides it when the earlier runs are level
    level = [tiers([p[1]], rest(p[1])), tiers([p[0]], rest(p[0])), alibi, lock]
    v = verdict(demo_case, clock, [p[0], p[1]], level, players)
    assert v.winners == (p[0],) and v.decided_by == "mini_game_wins"  # 2 runs to 1


def test_speed_of_locking_never_decides_it(demo_case, clock):
    results = []
    for first in (0, 1):  # whoever locks first, the verdict is the same
        c = FakeClock()
        t = last_call_table(demo_case, c, 3)
        t.game.standings = [tiers(["p1", "p2"], ["p3"])]
        order = (0, 1, 2) if first == 0 else (1, 0, 2)
        for i in (0, 1, 2):
            fill(t, i, RIGHT if i < 2 else WRONG_WHO)
        for i in order:
            c.advance(7)
            t.post(i, "report")
        results.append((t.game.verdict.winners, t.game.verdict.decided_by))
    assert results[0] == results[1]


def test_nobody_solving_means_the_case_wins(demo_case, clock):
    t = last_call_table(demo_case, clock, 3)
    for i in range(3):
        fill(t, i, WRONG_WHO)
        t.post(i, "report")
    assert t.game.verdict.winners == () and t.game.verdict.decided_by == "no_solver"
    while t.game.phase != "verdict":
        t.game.skip()
    tv = t.tv()["verdict"]
    assert tv["winners"] == [] and tv["decided_by"] == "no_solver"
    assert "The case wins" in tv["line"]
    mine = t.phone(1)["verdict"]["mine"]
    assert mine["solved"] is False and mine["won"] is False
    states = {s["label"]: s["state"] for s in mine["slots"]}
    assert states == {"Who took it": "wrong", "How it was done": "right"}


def test_the_verdict_phone_shows_each_own_blank_right_or_wrong(demo_case, clock):
    t = last_call_table(demo_case, clock, 2)
    fill(t, 0, RIGHT)
    fill(t, 1, WRONG_WHO)
    t.post(0, "report")
    t.post(1, "report")
    while t.game.phase != "verdict":
        t.game.skip()
    assert t.tv()["verdict"]["winners"] == ["w"]
    assert t.tv()["verdict"]["decided_by"] == "only_solver"
    assert t.phone(0)["verdict"]["mine"]["won"] is True
    assert t.phone(1)["verdict"]["mine"]["won"] is False
    rows = {r["agent"]: r for r in t.tv()["verdict"]["rows"]}
    assert rows["w"]["solved"] and rows["r"]["right"] == 1 and rows["r"]["of"] == 2


def test_the_winner_is_decided_with_the_real_standings_of_the_evening(demo_case, clock):
    t = last_call_table(demo_case, clock, 3)
    t.game.standings = [  # p3 won two runs, p1 one
        tiers(["p1"], ["p2", "p3"]),
        tiers(["p3"], ["p1", "p2"]),
        tiers(["p3"], ["p1"], ["p2"]),
    ]
    for i in range(3):
        fill(t, i, RIGHT)
        t.post(i, "report")
    assert t.game.verdict.winners == ("p3",)
    assert t.game.verdict.decided_by == "mini_game_wins"


# --- the postmortem ----------------------------------------------------------


def signals_for(t: Table, obs=None) -> dict[str, list[str]]:
    g = t.game
    return postmortem_signals(
        list(g.players.values()), obs or g.obs, g.last_call, g.verdict, g.loaded.case
    )


def test_every_postmortem_line_is_built_from_something_the_game_saw(demo_case, clock):
    t = last_call_table(demo_case, clock, 3)
    for i, token in enumerate(t.tokens):  # p1 shares everything, p2 shares nothing
        d = t.game.by_token(token)
        if i == 0:
            for f in d.findings:
                f.shared = True
    fill(t, 0, RIGHT)
    fill(t, 1, WRONG_WHO)
    fill(t, 2, RIGHT)
    t.post(0, "report")
    t.advance(3)
    t.post(1, "report")
    t.advance(t.game.cfg["endgame"]["last_call_seconds"])
    sig = signals_for(t, {"unused": {"p3": 1}})
    assert "shared_all" in sig["p1"] and "never_shared" not in sig["p1"]
    assert "never_shared" in sig["p2"] and "shared_all" not in sig["p2"]
    assert "solved" in sig["p1"] and "solved" in sig["p3"]
    assert "wrong_person" in sig["p2"] and "solved" not in sig["p2"]
    assert "lock_buzzer" in sig["p3"] and "lock_buzzer" not in sig["p1"]
    assert "lock_early" in sig["p1"]  # two locked by hand, p1 first
    assert "unused_looks" in sig["p3"] and "unused_looks" not in sig["p1"]
    # nothing was observed about any mini-game, so no line about one can exist
    assert not any(
        k.startswith(("wits", "search", "alibi", "lock_o", "lock_n"))
        for keys in sig.values()
        for k in keys
    )


def test_comparisons_need_a_clear_leader(demo_case, clock):
    t = last_call_table(demo_case, clock, 3)
    for i in range(3):
        fill(t, i, RIGHT)
        t.post(i, "report")
    level = {
        "search": {"counts": {"p1": 2, "p2": 2, "p3": 0}},
        "alibi": {
            "fooled": {"p1": 1, "p2": 1, "p3": 0},
            "caught": {"p1": 0, "p2": 0, "p3": 0},
        },
    }
    sig = signals_for(t, level)
    assert not any("search_most" in k for k in sig.values())  # a tie leads nobody
    assert "search_none" in sig["p3"]
    assert not any("alibi_fooled" in k for k in sig.values())
    assert "alibi_unfooled" in sig["p3"]
    clear = {"search": {"counts": {"p1": 3, "p2": 1, "p3": 0}}}
    assert "search_most" in signals_for(t, clear)["p1"]


def test_the_quiz_lines_follow_who_won_and_who_went_out_first(demo_case, clock):
    t = last_call_table(demo_case, clock, 3)
    for i in range(3):
        fill(t, i, RIGHT)
        t.post(i, "report")
    wits = {
        "winners": ["p2"],
        "tiers": 3,
        "first_out": ["p3"],
        "lives": {"p1": 0, "p2": 2, "p3": 0},
        "start_lives": 2,
    }
    sig = signals_for(t, {"wits": wits})
    assert "wits_perfect" in sig["p2"] and "wits_first_out" in sig["p3"]
    hurt = dict(wits, lives={"p1": 0, "p2": 1, "p3": 0})
    assert "wits_winner" in signals_for(t, {"wits": hurt})["p2"]
    together = dict(wits, first_out=["p1", "p3"])  # out together: nobody was first
    assert not any(
        "wits_first_out" in k for k in signals_for(t, {"wits": together}).values()
    )
    tied = dict(wits, winners=["p1", "p2"])
    assert not any(
        "wits" in x
        for k in signals_for(t, {"wits": tied}).values()
        for x in k
        if x != "wits_first_out"
    )


def test_each_detective_gets_one_line_and_a_line_is_not_given_twice(demo_case, clock):
    t = last_call_table(demo_case, clock, 4)
    for i in range(4):
        fill(t, i, RIGHT)
        t.post(i, "report")
    content = load_endgame()["postmortem"]
    sig = signals_for(t)
    # all four are true of everyone: only one agent can have each statement
    lines = postmortem_lines(
        list(t.game.players.values()), sig, content, t.game.rng, lambda a: f"<{a}>"
    )
    assert set(lines) == set(t.game.players)
    assert len(set(lines.values())) == 4
    for pid, line in lines.items():
        assert f"<{t.game.players[pid].agent}>" in line
        assert "{" not in line


def test_a_detective_with_nothing_to_report_gets_an_honest_plain_line(demo_case, clock):
    t = last_call_table(demo_case, clock, 2)
    t.game.skip()  # time is up for everyone: nothing written
    sig = signals_for(t)
    assert set(sig["p1"]) <= {"lock_buzzer", "never_shared"}
    content = load_endgame()["postmortem"]
    lines = postmortem_lines(
        list(t.game.players.values()), {"p1": [], "p2": []}, content, t.game.rng, str
    )
    plain = {f.format(n=str(a)) for f in content["fallback"] for a in ("w", "r")}
    assert set(lines.values()) <= plain  # only the plain lines, nothing invented
    assert lines["p1"] != lines["p2"]


def test_the_postmortem_screen_reveals_one_line_per_agent_in_turn(demo_case, clock):
    t = last_call_table(demo_case, clock, 3)
    for i in range(3):
        fill(t, i, RIGHT)
        t.post(i, "report")
    while t.game.phase != "post":
        t.game.skip()
    assert t.tv()["post"]["rows"] == []
    seen = 0
    for _ in range(6):
        if t.game.phase != "post":
            break
        rows = t.tv()["post"]["rows"]
        assert len(rows) >= seen and len(rows) <= 3
        seen = len(rows)
        t.game.skip()
    assert t.game.phase == "survey" and seen == 3


# --- the survey ---------------------------------------------------------------


def survey_table(demo_case, clock, tmp_path: Path, players: int = 2) -> Table:
    t = last_call_table(demo_case, clock, players, survey_path=tmp_path / "survey.json")
    t.game.skip()
    while t.game.phase != "survey":
        t.game.skip()
    return t


def answer_all(t: Table, i: int, scale: int = 4, yesno: int = 1) -> None:
    for q in t.phone(i)["survey"]["questions"]:
        v = scale if q["kind"] == "scale" else yesno
        assert t.post(i, "survey", q=q["id"], v=v)["ok"]


def test_the_survey_asks_what_the_plan_says_and_each_game_gets_a_rating_and_a_replay(
    demo_case, clock, tmp_path
):
    t = survey_table(demo_case, clock, tmp_path)
    ids = {q["id"] for q in t.phone(0)["survey"]["questions"]}
    assert {"fun", "detective", "again", "beat", "host", "case"} <= ids
    for game in ("wits", "search", "alibi", "lock"):
        assert {f"{game}_rating", f"{game}_again"} <= ids
    assert t.phone(0)["survey"]["change"]["id"] == "change"


def test_survey_answers_are_checked_and_stored_locally_only_when_sent(
    demo_case, clock, tmp_path
):
    t = survey_table(demo_case, clock, tmp_path)
    path = tmp_path / "survey.json"
    assert not t.post(0, "survey", q="nope", v=1)["ok"]
    assert not t.post(0, "survey", q="fun", v=0)["ok"]  # a scale is 1 to 5
    assert not t.post(0, "survey", q="fun", v=6)["ok"]
    assert not t.post(0, "survey", q="again", v=2)["ok"]  # yes or no
    assert not t.post(0, "survey", q="change", v=99)["ok"]
    assert "Answer every question" in t.post(0, "survey_send")["error"]
    assert not path.exists()
    answer_all(t, 0, scale=5, yesno=0)
    assert t.post(0, "survey", q="change", v=2)["ok"]
    assert t.post(0, "survey_send")["ok"]
    saved = json.loads(path.read_text(encoding="utf-8"))
    assert saved["players"] == 2 and saved["case_id"] == t.game.loaded.case.case_id
    mine = saved["answers"]["w"]
    assert mine["fun"] == 5 and mine["again"] == 0 and mine["change"] == 2
    assert mine["sent"] is True and saved["answers"]["r"]["sent"] is False
    assert not t.post(0, "survey", q="fun", v=1)["ok"]  # sent answers are final


def test_the_change_question_is_optional(demo_case, clock, tmp_path):
    t = survey_table(demo_case, clock, tmp_path)
    answer_all(t, 0)
    assert t.post(0, "survey_send")["ok"]
    assert (
        "change"
        not in json.loads((tmp_path / "survey.json").read_text())["answers"]["w"]
    )


def test_the_survey_ends_when_everyone_has_sent_it_or_the_host_moves_on(
    demo_case, clock, tmp_path
):
    t = survey_table(demo_case, clock, tmp_path, 3)
    for i in range(2):
        answer_all(t, i)
        t.post(i, "survey_send")
    assert t.tv()["survey"]["sent"] == ["w", "r"] and t.game.phase == "survey"
    assert [p["done"] for p in t.tv()["players"]] == [True, True, False]
    answer_all(t, 2)
    t.post(2, "survey_send")
    assert t.game.phase == "thanks"
    assert t.phone(0)["phase"] == "thanks" and "verdict" in t.tv()
    t2 = survey_table(demo_case, FakeClock(), tmp_path, 2)
    assert t2.post(0, "next")["ok"] and t2.game.phase == "thanks"


def test_the_survey_file_holds_no_case_text(demo_case, clock, tmp_path):
    t = survey_table(demo_case, clock, tmp_path)
    answer_all(t, 0)
    t.post(0, "survey_send")
    blob = (tmp_path / "survey.json").read_text(encoding="utf-8")
    case = t.game.loaded.case
    for text in [o.content for o in case.opportunities] + list(case.closing):
        assert text not in blob
    assert t.game.loaded.case.title not in blob


def test_the_survey_times_out_if_nobody_finishes(demo_case, clock, tmp_path):
    t = survey_table(demo_case, clock, tmp_path)
    t.advance(t.game.cfg["endgame"]["survey_backstop_seconds"] + 1)
    assert t.game.phase == "thanks"


# --- start at, and the screens --------------------------------------------------


@pytest.mark.parametrize("phase", END_PHASES + ("thanks",))
def test_every_endgame_step_can_be_started_at_and_every_phone_has_a_screen(
    demo_case, clock, phase
):
    t = Table(demo_case, clock, 3, start_at=phase)
    assert t.post(0, "start")["ok"]
    assert t.game.phase == phase
    tv = t.tv()
    assert tv["phase"] == phase and "line" in tv
    for i in range(3):
        phone = t.phone(i)
        assert phone["phase"] == phase and "me" in phone and "line" in phone


# --- resume after a restart -------------------------------------------------------


def snap_game(demo_case, clock, tmp_path, players=3):
    path = tmp_path / "snap.pkl"
    t = last_call_table(demo_case, clock, players, snapshot_path=path)
    return t, path


def resumed(demo_case, path: Path, tmp_path: Path):
    saved = snapshot.read(path, demo_case)
    assert saved is not None
    c2 = FakeClock(saved.saved_now)
    game = Game(demo_case, c2, seed=99, snapshot_path=path)
    game.restore(saved)
    return game, c2


def test_the_game_is_saved_as_it_goes_and_a_restart_carries_on_where_it_was(
    demo_case, clock, tmp_path
):
    t, path = snap_game(demo_case, clock, tmp_path)
    fill(t, 0, RIGHT)
    t.post(0, "report")
    fill(t, 1, WRONG_WHO)  # a draft that is not locked yet
    clock.advance(40)
    t.game.tick()
    assert t.game.save(force=True) and path.exists()
    before = t.tv()
    game2, _ = resumed(demo_case, path, tmp_path)
    assert game2.code == t.game.code and game2.phase == "lc_build"
    assert game2.tick() is None
    assert game2.view(None)["lc"]["locked"] == ["w"]
    assert game2.view(None)["t"]["left"] == pytest.approx(before["t"]["left"], abs=0.5)
    # the same seats, drafts and findings: a phone's token still works
    mine = game2.view(t.tokens[1])
    assert mine["lc"]["draft"] == WRONG_WHO and mine["notes"]
    # and the evening can be finished from there
    assert game2.act(t.tokens[1], "report")["ok"]
    game2.act(t.tokens[2], "theory", slot="slot_who", value="marlowe")
    game2.skip()
    assert game2.phase == "lc_accused" and game2.verdict is not None


def test_the_time_the_program_was_stopped_does_not_count(demo_case, clock, tmp_path):
    t, path = snap_game(demo_case, clock, tmp_path)
    clock.advance(30)
    t.game.tick()
    t.game.save(force=True)
    saved = snapshot.read(path, demo_case)
    resumed_clock = ResumedClock(saved.saved_now)
    assert saved.saved_now <= resumed_clock.now() < saved.saved_now + 1


def test_a_resume_works_from_every_stage_of_the_evening(demo_case, clock, tmp_path):
    path = tmp_path / "snap.pkl"
    for phase in (
        "lobby",
        "r1_invest",
        "r2_search",
        "lc_accused",
        "truth",
        "verdict",
        "post",
        "survey",
    ):
        c = FakeClock()
        t = Table(demo_case, c, 3, start_at=phase, snapshot_path=path)
        if phase != "lobby":
            t.post(0, "start")
        assert t.game.save(force=True), phase
        game2, c2 = resumed(demo_case, path, tmp_path)
        assert game2.phase == t.game.phase, phase
        c2.advance(1)
        game2.tick()
        view = game2.view(t.tokens[0])
        assert view["phase"] != "unknown", phase


def test_a_saved_game_for_another_case_or_a_damaged_file_is_not_resumed(
    demo_case, clock, tmp_path
):
    t, path = snap_game(demo_case, clock, tmp_path)
    t.game.save(force=True)
    other = pickle.loads(pickle.dumps(demo_case))  # a copy with another id
    object.__setattr__(other.case, "case_id", "some-other-case")
    assert snapshot.read(path, other) is None
    path.write_bytes(b"not a game")
    assert snapshot.read(path, demo_case) is None
    assert snapshot.read(tmp_path / "missing.pkl", demo_case) is None


def test_a_saved_file_cannot_run_code_when_it_is_read(demo_case, tmp_path):
    class Boom:
        def __reduce__(self):
            return (eval, ("1+1",))

    path = tmp_path / "evil.pkl"
    path.write_bytes(
        pickle.dumps(
            {
                "format": snapshot.FORMAT,
                "case_id": demo_case.case.case_id,
                "now": 1.0,
                "state": {"x": Boom()},
            }
        )
    )
    assert snapshot.read(path, demo_case) is None


def test_saving_is_throttled_and_a_failed_save_does_not_stop_the_game(
    demo_case, clock, tmp_path
):
    t, path = snap_game(demo_case, clock, tmp_path)
    t.game.save(force=True)
    first = path.stat().st_mtime_ns
    t.post(0, "theory", slot="slot_who", value="marlowe")  # dirty, but a moment ago
    t.game.save()
    assert path.stat().st_mtime_ns == first
    clock.advance(1.5)
    t.game.tick()
    assert path.stat().st_mtime_ns != first
    t.game.snapshot_path = tmp_path / "a-file" / "x.pkl"
    (tmp_path / "a-file").write_text("a file where a folder should be")
    assert t.game.save(force=True) is False
    assert t.post(0, "theory", slot="slot_how", value="c_how_true")["ok"]


def test_practice_mode_is_never_saved(demo_case, clock, tmp_path):
    path = tmp_path / "snap.pkl"
    t = Table(demo_case, clock, 2, only="lock", snapshot_path=path)
    t.post(0, "start")
    assert t.game.save(force=True) is False and not path.exists()


def test_logs_hold_no_case_text(demo_case, clock, tmp_path):
    log = tmp_path / "log.jsonl"
    t = last_call_table(demo_case, clock, 2, log_path=log)
    fill(t, 0, RIGHT)
    t.post(0, "report")
    t.game.skip()
    text = log.read_text(encoding="utf-8")
    case = t.game.loaded.case
    for s in (
        [o.content for o in case.opportunities] + list(case.closing) + [case.title]
    ):
        assert s not in text
    assert "verdict" in text and "locked" in text


def test_a_lone_last_call_unit_orders_locks_and_counts_changes(demo_case, clock):
    t = last_call_table(demo_case, clock, 2)
    lc: LastCall = t.game.last_call
    d = t.game.players["p1"]
    assert lc.set_answer(d, "slot_who", "marlowe") is None
    assert lc.set_answer(d, "slot_who", "marlowe") is None  # the same again: no change
    assert lc.set_answer(d, "slot_who", "pinecone") is None
    assert lc.set_answer(d, "slot_who", "quillby") is None
    assert lc.reports["p1"].changes == 2
    assert lc.set_answer(d, "slot_who", "") is None
    assert "slot_who" not in lc.reports["p1"].answers
    assert AGENTS[0] == "w"


def test_an_untouched_countdown_and_automatic_steps_are_still_saved(
    demo_case, clock, tmp_path
):
    t, path = snap_game(demo_case, clock, tmp_path)
    t.game.save(force=True)
    clock.advance(60)  # nobody taps for a minute of Last Call
    t.game.tick()
    game2, _ = resumed(demo_case, path, tmp_path)
    left = game2.view(None)["t"]["left"]
    assert left <= t.game.cfg["endgame"]["last_call_seconds"] - 60 + 6
    # a step that advances by itself is saved without any tap
    for _ in range(3):
        t.game.skip()
    assert t.game.phase == "lc_accused"
    t.game.save(force=True)
    step = t.game.step
    clock.advance(t.game.steps[step]["s"] + 0.1)
    t.game.tick()
    assert t.game.step == step + 1
    clock.advance(1.1)
    t.game.tick()
    game3, _ = resumed(demo_case, path, tmp_path)
    assert game3.step == step + 1


def _crafted(tmp_path: Path, demo_case, module: str, name: str) -> Path:
    """A hand-built protocol-4 file that tries to call ``module.name`` when read."""

    def text(value: str) -> bytes:
        return pickle.SHORT_BINUNICODE + bytes([len(value)]) + value.encode()

    body = (
        pickle.PROTO
        + bytes([4])
        + text(module)
        + text(name)
        + pickle.STACK_GLOBAL
        + pickle.EMPTY_TUPLE
        + pickle.REDUCE
        + pickle.STOP
    )
    path = tmp_path / "crafted.pkl"
    path.write_bytes(body)
    return path


def test_a_dotted_name_cannot_reach_past_the_allowed_classes(demo_case, tmp_path):
    allowed = snapshot._Unpickler(io.BytesIO(b""), demo_case)
    with pytest.raises(pickle.UnpicklingError):
        allowed.find_class("game.endgame", "os.getcwd")
    with pytest.raises(pickle.UnpicklingError):
        allowed.find_class("game.flow", "os.getcwd")
    path = _crafted(tmp_path, demo_case, "game.flow", "os.getcwd")
    with pytest.raises(pickle.UnpicklingError):
        snapshot._Unpickler(path.open("rb"), demo_case).load()
    assert snapshot.read(path, demo_case) is None


def test_a_global_outside_the_allowed_list_is_refused(demo_case, tmp_path):
    for module, name in (
        ("os", "getcwd"),
        ("builtins", "eval"),
        ("game.flow", "Game"),
        ("game.case", "load_case"),
    ):
        path = _crafted(tmp_path, demo_case, module, name)
        with pytest.raises(pickle.UnpicklingError):
            snapshot._Unpickler(path.open("rb"), demo_case).load()
        assert snapshot.read(path, demo_case) is None
