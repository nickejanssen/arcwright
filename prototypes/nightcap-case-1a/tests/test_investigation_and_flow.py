"""Looks, privacy, the case guard, and the whole of M1 through the web routes."""

from __future__ import annotations

import dataclasses
import json
from pathlib import Path

import pytest
from conftest import make_game
from fastapi.testclient import TestClient
from game.case import CaseUnavailable, load_case
from game.flow import PHASES
from game.rounds import Finding
from server import create_app


def case_strings(loaded) -> list[str]:
    """Every free-text value of the case, to prove none of it leaks."""
    c = loaded.case
    out = [o.content for o in c.opportunities] + list(c.opening)
    out += [o.label for o in c.opportunities] + list(c.closing)
    return [s for s in out if len(s) > 8]


def start(game, tokens):
    assert game.act(tokens[0], "start")["ok"]


def to_invest(game, tokens, clock):
    start(game, tokens)
    for _ in range(12):
        if game.phase == "r1_invest":
            return
        game.skip()
    raise AssertionError(game.phase)


def opps_by_subject(game):
    inv = game.inv
    return {
        s.subject_id: inv.loaded.opportunities("round_1", s.subject_id)
        for s in inv.loaded.subjects_in("round_1")
    }


def test_a_look_costs_what_the_case_says_and_looks_run_out(demo_case, clock):
    game, tokens = make_game(demo_case, clock)
    to_invest(game, tokens, clock)
    me = game.by_token(tokens[0])
    assert me.looks_left == 2
    opps = [o for lst in opps_by_subject(game).values() for o in lst]
    r = game.act(tokens[0], "look", opportunity_id=opps[0].opportunity_id)
    assert r["ok"] and me.looks_left == 2 - opps[0].cost
    again = game.act(tokens[0], "look", opportunity_id=opps[0].opportunity_id)
    assert not again["ok"]  # a look cannot be taken twice
    game.act(tokens[0], "look", opportunity_id=opps[1].opportunity_id)
    assert me.looks_left == 0
    third = game.act(tokens[0], "look", opportunity_id=opps[2].opportunity_id)
    assert not third["ok"]  # none left


def test_a_gated_look_needs_the_finding_it_requires(demo_case, clock):
    game, tokens = make_game(demo_case, clock)
    to_invest(game, tokens, clock)
    inv = game.inv
    gated = next(o for o in demo_case.case.opportunities if o.requires)
    me = game.by_token(tokens[0])
    assert gated not in inv.available(me)
    me.concepts.update(gated.requires)
    me.looks_left = 2
    gated_round = gated.model_copy(update={"beats": ["round_1"]})
    inv.loaded = dataclasses.replace(
        demo_case,
        case=demo_case.case.model_copy(
            update={"opportunities": [*demo_case.case.opportunities, gated_round]}
        ),
    )
    assert any(o.opportunity_id == gated.opportunity_id for o in inv.available(me))


def test_a_private_finding_reaches_only_its_own_phone(demo_case, clock):
    game, tokens = make_game(demo_case, clock, players=3)
    to_invest(game, tokens, clock)
    opp = next(
        o for o in demo_case.case.opportunities if "round_1" in o.beats and o.cost == 1
    )
    assert game.act(tokens[0], "look", opportunity_id=opp.opportunity_id)["ok"]
    mine = json.dumps(game.view(tokens[0]))
    assert opp.content in mine
    for other in (tokens[1], tokens[2], None):
        assert opp.content not in json.dumps(game.view(other))
    tv = game.view(None)
    assert any(f["agent"] == "w" for f in tv["feed"])  # the TV says who looked
    assert not tv["shared"]


def test_sharing_puts_the_text_on_the_tv_and_gives_everyone_the_concepts(
    demo_case, clock
):
    game, tokens = make_game(demo_case, clock, players=3)
    to_invest(game, tokens, clock)
    opp = next(o for o in demo_case.case.opportunities if "round_1" in o.beats)
    game.act(tokens[0], "look", opportunity_id=opp.opportunity_id)
    assert game.act(tokens[0], "share", opportunity_id=opp.opportunity_id)["ok"]
    assert opp.content in json.dumps(game.view(None))
    for token in tokens[1:]:
        assert set(opp.gives) <= game.by_token(token).concepts
    assert not game.act(tokens[1], "share", opportunity_id=opp.opportunity_id)["ok"]


def test_showing_a_finding_catches_only_the_witness_it_matters_to(demo_case, clock):
    extra = next(o for o in demo_case.case.opportunities if o.requires)
    person = next(s for s in demo_case.case.subjects if s.kind == "person")
    aimed = extra.model_copy(
        update={"opportunity_id": "o_aimed", "subject_id": person.subject_id}
    )
    loaded = dataclasses.replace(
        demo_case,
        case=demo_case.case.model_copy(
            update={"opportunities": [*demo_case.case.opportunities, aimed]}
        ),
    )
    game, tokens = make_game(loaded, clock)
    to_invest(game, tokens, clock)
    ledger = next(
        o for o in loaded.case.opportunities if o.gives == list(extra.requires)
    )
    shed = next(o for o in loaded.case.opportunities if o.opportunity_id == "o_shed")
    me = game.by_token(tokens[0])
    me.looks_left = 5
    game.inv.beat = "round_1"
    for o in (ledger, shed):
        me.findings.append(
            Finding(
                o.opportunity_id, o.subject_id, "x", o.label, o.content, list(o.gives)
            )
        )
    hit = game.act(
        tokens[0],
        "show",
        subject_id=person.subject_id,
        opportunity_id=ledger.opportunity_id,
    )
    miss = game.act(
        tokens[0],
        "show",
        subject_id=person.subject_id,
        opportunity_id=shed.opportunity_id,
    )
    assert hit["result"] == "catch" and miss["result"] == "deflect"
    assert game.view(None)["scene"]["line"]
    bad = game.act(
        tokens[0], "show", subject_id="s_shed", opportunity_id=shed.opportunity_id
    )
    assert not bad["ok"]  # only people can be shown a finding


def test_the_round_ends_when_everyone_is_done(demo_case, clock):
    game, tokens = make_game(demo_case, clock, players=3)
    to_invest(game, tokens, clock)
    for token in tokens[:-1]:
        game.act(token, "done")
    assert game.phase == "r1_invest"
    game.act(tokens[-1], "done")
    assert game.phase == "r1_wits"


def test_the_sergeant_clock_appears_after_the_backstop_then_ends_the_round(
    demo_case, clock
):
    game, tokens = make_game(demo_case, clock)
    to_invest(game, tokens, clock)
    assert game.view(None)["clock"] is None
    clock.advance(game.cfg["round_backstop_seconds"] + 1)
    assert 0 < game.view(None)["clock"] <= game.cfg["round_sergeant_seconds"]
    clock.advance(game.cfg["round_sergeant_seconds"])
    game.tick()
    assert game.phase == "r1_wits"


def test_the_guard_refuses_a_case_file_git_would_track(tmp_path: Path):
    stray = tmp_path / "case.json"
    stray.write_text("{}", encoding="utf-8")
    with pytest.raises(CaseUnavailable):
        load_case(path=stray)


def test_the_round_one_case_loads_and_passes_the_fairness_check(demo_case):
    assert demo_case.check.passed


def test_joining_rules(demo_case, clock):
    game, tokens = make_game(demo_case, clock, players=4)
    assert game.join(game.code, "Eve")[0] is None  # table full
    assert game.join("ZZZZ", "Eve")[0] is None  # wrong code
    assert [p.agent for p in game.players.values()] == ["w", "r", "a", "f"]
    assert game.act(tokens[1], "start")["ok"] is False  # only the host starts
    assert game.act(tokens[0], "start")["ok"]
    assert game.join(game.code, "Late")[0] is None  # case under way
    solo, solo_tokens = make_game(demo_case, clock, players=1)
    assert solo.act(solo_tokens[0], "start")["ok"] is False


def test_a_reloaded_phone_gets_its_own_seat_back(demo_case, clock):
    game, tokens = make_game(demo_case, clock)
    assert game.view(tokens[1])["me"]["agent"] == "r"
    assert game.view("nope")["phase"] == "unknown"


def answer_all(game, tokens, right_for: set[str]):
    """Answer the open question: players in ``right_for`` right, others wrong."""
    bow = game.bow
    q = bow.questions[bow.asked - 1]
    for token in tokens:
        p = game.by_token(token)
        if p.pid not in bow.alive:
            continue
        if q["type"] == "sort":
            choice = q["right"] if p.pid in right_for else list(reversed(q["right"]))
        elif p.pid in right_for:
            choice = q["right"]
        else:
            choice = next(
                i
                for i in range(4)
                if i != q["right"] and i not in bow.struck.get(p.pid, [])
            )
        game.act(token, "answer", choice=choice)


@pytest.mark.parametrize("players", [2, 3, 4])
def test_round_1_plays_from_lobby_to_the_next_round_with_a_screen_at_every_step(
    demo_case, clock, players, tmp_path
):
    log = tmp_path / "game.jsonl"
    game, tokens = make_game(demo_case, clock, players=players, log_path=log)
    client = TestClient(create_app(game))
    seen = set()

    def screens():
        tv = client.get("/api/tv").json()
        assert tv["phase"] in PHASES
        seen.add(tv["phase"])
        for token in tokens:
            phone = client.get("/api/me", params={"token": token}).json()
            assert phone["phase"] == tv["phase"] and "me" in phone
        return tv

    assert not client.post("/api/join", json={"code": "ZZZZ", "name": "x"}).json()["ok"]
    screens()
    r = client.post(
        "/api/act", json={"token": tokens[0], "action": "start", "data": {}}
    )
    assert r.json()["ok"]
    for beat in range(6):
        tv = screens()
        assert tv["phase"] == "opening" and tv["beat"] == beat
        clock.advance(game.cfg["opening_beat_seconds"][beat] + 0.1)
    tv = screens()
    assert tv["phase"] == "howto"
    for token in tokens:
        client.post(
            "/api/act",
            json={"token": token, "action": "practice", "data": {"index": 1}},
        )
        client.post("/api/act", json={"token": token, "action": "ready", "data": {}})
    clock.advance(3.1)
    assert screens()["phase"] == "r1_beat"
    clock.advance(game.cfg["round_beat_seconds"] + 0.1)
    assert screens()["phase"] == "r1_invest"
    for token in tokens:
        client.post("/api/act", json={"token": token, "action": "done", "data": {}})
    assert screens()["phase"] == "r1_wits"
    guard = 0
    while game.phase == "r1_wits" and guard < 80:
        guard += 1
        screens()
        bow = game.bow
        if bow.stage == "asking":
            answer_all(game, tokens, {"p1"})
        else:
            clock.advance(bow.deadline - clock.now() + 0.1)
    assert game.standings and game.standings[0][0] == ["p1"]
    assert game.phase == "r1_prize"
    tv = screens()
    assert tv["winners"] == ["w"]
    client.post("/api/act", json={"token": tokens[0], "action": "done", "data": {}})
    assert screens()["phase"] == "r2_beat"  # round 2 follows round 1's prize look
    assert {
        "lobby",
        "opening",
        "howto",
        "r1_beat",
        "r1_invest",
        "r1_wits",
        "r1_prize",
        "r2_beat",
    } <= seen
    text = log.read_text(encoding="utf-8")
    assert all(s not in text for s in case_strings(demo_case))
    assert "wits_done" in text


def test_the_tv_never_holds_case_text_a_player_has_not_shared(demo_case, clock):
    game, tokens = make_game(demo_case, clock, players=3)
    to_invest(game, tokens, clock)
    for o in demo_case.case.opportunities:
        if "round_1" in o.beats and o.cost == 1:
            game.act(tokens[1], "look", opportunity_id=o.opportunity_id)
            break
    tv = json.dumps(game.view(None))
    for s in case_strings(demo_case):
        if s in demo_case.case.opening:
            continue
        assert s not in tv or s in [o.label for o in demo_case.case.opportunities]


def test_the_host_phone_moves_a_stuck_screen_on_but_other_phones_cannot(
    demo_case, clock
):
    game, tokens = make_game(demo_case, clock)
    game.act(tokens[0], "start")
    assert not game.act(tokens[1], "next")["ok"]
    assert game.act(tokens[0], "next")["ok"]
    assert game.beat == 1


def started_client(demo_case, clock, phase: str):
    game, tokens = make_game(demo_case, clock, start_at=phase)
    client = TestClient(create_app(game))
    assert game.act(tokens[0], "start")["ok"]
    assert game.phase == phase
    return game, tokens, client


@pytest.mark.parametrize(
    "body",
    [
        {"action": "answer", "data": {"choice": "x"}},
        {"action": "answer", "data": {"choice": [0, "1", 2, 3]}},
        {"action": "answer", "data": {"choice": True}},
        {"action": "practice", "data": {"index": "one"}},
        {"action": "look", "data": {"opportunity_id": 5}},
        {"action": "look", "data": {"opportunity_id": "x" * 65}},
        {"action": "look", "data": {"opportunity_id": "o", "extra": 1}},
        {"action": "nonsense", "data": {}},
        {"action": "start", "data": {"bogus": 1}},
        {"action": "answer", "data": {"choice": list(range(9))}},
    ],
)
def test_malformed_taps_get_a_400_not_a_500(demo_case, clock, body):
    game, tokens, client = started_client(demo_case, clock, "r1_wits")
    r = client.post("/api/act", json={"token": tokens[0], **body})
    assert r.status_code == 400
    assert r.json()["ok"] is False


@pytest.mark.parametrize(
    "path,body",
    [
        ("/api/act", {"token": "t" * 65, "action": "next", "data": {}}),
        ("/api/act", {"token": "t", "action": "a" * 33, "data": {}}),
        ("/api/act", {"token": "t", "action": "next", "data": "no"}),
        ("/api/act", {"action": "next"}),
        ("/api/join", {"code": "ABCDEFGHIJ", "name": "x"}),
        ("/api/join", {"code": "ABCD", "name": "n" * 41}),
        ("/api/join", {"code": 1, "name": []}),
    ],
)
def test_malformed_requests_get_a_400(demo_case, clock, path, body):
    game, tokens = make_game(demo_case, clock)
    r = TestClient(create_app(game)).post(path, json=body)
    assert r.status_code == 400


def test_an_oversize_body_is_refused_before_it_is_read(demo_case, clock):
    game, tokens = make_game(demo_case, clock)
    client = TestClient(create_app(game))
    big = {"code": "ABCD", "name": "x", "pad": "y" * 5000}
    assert client.post("/api/join", json=big).status_code == 413
    ok = client.post("/api/join", json={"code": "ZZZZ", "name": "x"})
    assert ok.status_code == 200 and ok.json()["ok"] is False


def test_a_good_tap_still_works_through_the_route(demo_case, clock):
    game, tokens, client = started_client(demo_case, clock, "r1_wits")
    r = client.post("/api/act", json={"token": tokens[1], "action": "next", "data": {}})
    assert r.status_code == 200 and r.json()["ok"] is False  # not the host


def test_share_show_and_done_work_only_while_investigating(demo_case, clock):
    game, tokens = make_game(demo_case, clock)
    to_invest(game, tokens, clock)
    opp = next(o for o in demo_case.case.opportunities if "round_1" in o.beats)
    assert game.act(tokens[0], "look", opportunity_id=opp.opportunity_id)["ok"]
    game.skip()  # the host ends the round: now the quiz
    assert game.phase == "r1_wits"
    feed_before = json.dumps(game.view(None)["players"])
    person = next(s for s in demo_case.case.subjects if s.kind == "person")
    for action, data in (
        ("share", {"opportunity_id": opp.opportunity_id}),
        (
            "show",
            {"subject_id": person.subject_id, "opportunity_id": opp.opportunity_id},
        ),
        ("done", {}),
    ):
        r = game.act(tokens[0], action, **data)
        assert r["ok"] is False, action
    assert not game.inv.shared
    assert game.inv.public_scene(clock.now()) is None
    assert not game.by_token(tokens[0]).findings[0].shared
    assert json.dumps(game.view(None)["players"]) == feed_before


def test_the_tv_names_who_is_questioning_whom_but_never_the_question(demo_case, clock):
    game, tokens = make_game(demo_case, clock)
    to_invest(game, tokens, clock)
    ask = next(
        o
        for o in demo_case.case.opportunities
        if "round_1" in o.beats
        and any(
            s.subject_id == o.subject_id and s.kind == "person"
            for s in demo_case.case.subjects
        )
    )
    assert game.act(tokens[0], "look", opportunity_id=ask.opportunity_id)["ok"]
    tv = game.view(None)
    assert tv["scene"]["kind"] == "ask" and tv["scene"]["agent"] == "w"
    assert set(tv["scene"]) == {"kind", "agent", "subject_id", "subject"}
    blob = json.dumps(tv)
    assert ask.label not in blob and ask.content not in blob
    assert ask.content in json.dumps(game.view(tokens[0]))  # the asker sees the answer
    assert ask.content not in json.dumps(game.view(tokens[1]))


def test_a_sort_question_runs_through_the_routes_to_the_phone_and_back(
    demo_case, clock
):
    game, tokens, client = started_client(demo_case, clock, "r1_wits")
    from game.minigames.battle_of_wits import prepare_questions

    sort = [q for q in game.wits_content["questions"] if q.get("type") == "sort"]
    game.bow.questions = prepare_questions(sort, game.rng, len(sort))
    clock.advance(13)
    game.tick()
    view = client.get("/api/me", params={"token": tokens[0]}).json()
    assert view["wits"]["question"]["type"] == "sort"
    assert view["wits"]["left"] == pytest.approx(20, abs=0.01)
    assert '"right"' not in json.dumps(view["wits"]["question"])
    q = game.bow.questions[0]
    r = client.post(
        "/api/act",
        json={"token": tokens[0], "action": "answer", "data": {"choice": q["right"]}},
    )
    assert r.json()["ok"]
    r = client.post(
        "/api/act",
        json={
            "token": tokens[1],
            "action": "answer",
            "data": {"choice": list(reversed(q["right"]))},
        },
    )
    assert r.json()["ok"]
    tv = client.get("/api/tv").json()["wits"]
    assert tv["stage"] == "reveal"
    assert tv["reveal"]["points"] == {"w": 4, "r": 0}
    assert tv["lives"] == {"w": 2, "r": 1}


def test_a_finding_shared_before_the_quiz_is_still_on_the_board_after_it(
    demo_case, clock
):
    game, tokens = make_game(demo_case, clock)
    to_invest(game, tokens, clock)
    opp = next(o for o in demo_case.case.opportunities if "round_1" in o.beats)
    game.act(tokens[1], "look", opportunity_id=opp.opportunity_id)
    assert game.act(tokens[1], "share", opportunity_id=opp.opportunity_id)["ok"]
    game.skip()
    assert game.phase == "r1_wits"
    game.bow.lives = {"p1": 2, "p2": 0}
    game.bow.out_groups = [["p2"]]
    game.bow.stage = "standings"
    game.bow.deadline = clock.now()
    game.tick()
    assert game.phase == "r1_prize"
    assert opp.content in json.dumps(game.view(None)["shared"])
    assert opp.content in json.dumps(game.view(tokens[0])["shared"])


def test_the_prize_finding_is_still_readable_on_the_winners_phone_after_the_round(
    demo_case, clock
):
    game, tokens = make_game(demo_case, clock)
    to_invest(game, tokens, clock)
    game.skip()
    game.bow.lives = {"p1": 2, "p2": 0}
    game.bow.out_groups = [["p2"]]
    game.bow.stage = "standings"
    game.bow.deadline = clock.now()
    game.tick()
    assert game.phase == "r1_prize" and game.prize_to == ["p1"]
    me = game.by_token(tokens[0])
    opp = next(o for o in game.inv.available(me))
    assert game.act(tokens[0], "look", opportunity_id=opp.opportunity_id)["ok"]
    assert game.phase == "r2_beat"  # the round is over for everyone
    view = game.view(tokens[0])
    assert opp.content in json.dumps(view["notes"])
    assert opp.content not in json.dumps(game.view(tokens[1]))
    assert opp.content not in json.dumps(game.view(None))
