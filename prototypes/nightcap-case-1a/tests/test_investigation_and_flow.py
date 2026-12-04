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
        wrong = next(
            i
            for i in range(4)
            if i != q["right"] and i not in bow.struck.get(p.pid, [])
        )
        if p.pid in bow.alive:
            game.act(
                token, "answer", choice=q["right"] if p.pid in right_for else wrong
            )


@pytest.mark.parametrize("players", [2, 3, 4])
def test_m1_plays_from_lobby_to_the_end_with_a_screen_at_every_step(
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
    assert screens()["phase"] == "tbc"
    assert {
        "lobby",
        "opening",
        "howto",
        "r1_beat",
        "r1_invest",
        "r1_wits",
        "r1_prize",
        "tbc",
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
