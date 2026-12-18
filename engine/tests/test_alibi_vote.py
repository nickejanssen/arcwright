from datetime import datetime, timezone
from types import SimpleNamespace
from uuid import UUID

import pytest

from engine.db.orm import MiniGameSubmission
from engine.mini_games.plugins import default_registry

NOW = datetime.now(timezone.utc)
GAME = default_registry().get("alibi-vote")
SNAP = SimpleNamespace(
    rules={"write_seconds": 25, "vote_seconds": 10, "min_choices": 3},
    resolved_content={
        "run_seed": "fixture",
        "questions": [
            [str(i), "one", "two", "three", "four", "five", "six", "seven", "eight"]
            for i in range(4)
        ],
    },
)


def tick(s):
    return GAME.on_deadline_expired(
        SNAP, state=s, participants=[], accepted_submissions=[], now=NOW
    ).state


def start(n):
    seats = [(UUID(int=i), UUID(int=i + 10)) for i in range(1, n + 1)]
    progress = GAME.initialize_state(SNAP, participants=seats, now=NOW)
    assert (progress.deadline - NOW).total_seconds() == 3
    return tick(progress.state)


def send(s, p, **payload):
    data = {"turn": s["turn"], **payload}
    GAME.validate_payload(data)
    clean = GAME.stamp_submission(SNAP, payload=data, received_at=NOW, deadline=None)
    sub = MiniGameSubmission(character_id=UUID(p), payload=clean)
    return GAME.on_submission(
        SNAP, state=s, participants=[], submission=sub, accepted_submissions=[], now=NOW
    ).state


def ballot(s, reverse=False):
    for p in s["players"][:: -1 if reverse else 1]:
        s = send(s, p, text="answer " + str(s["players"].index(p)))
    return s


def finish_turn(s):
    while s["phase"] in ("suspense", "reveal"):
        s = tick(s)
    return s


def test_fairness_and_points():
    def play(reverse):
        s = ballot(start(4), reverse)
        a, b, c, d = s["players"]
        ids = {card["author"]: card["id"] for card in s["deck"]}
        for voter in [b, c, d][:: -1 if reverse else 1]:
            s = send(s, voter, card=ids[a if voter == b else b])
        assert s["phase"] == "suspense"
        s = finish_turn(s)
        assert s["scores"] == {a: 1, b: 3, c: 0, d: 0}
        return s

    assert play(False) == play(True)


def test_ballot_privacy_and_guards():
    s = ballot(start(3))
    a, b, c = s["players"]
    own = next(card["id"] for card in s["deck"] if card["author"] == b)
    assert own not in [v["id"] for v in s["private"][b]["choices"]]
    assert a not in s["private"]
    for p, data in [
        (a, {"card": 0}),
        (b, {"card": own}),
        (b, {"card": 0, "turn": -1}),
        (b, {"text": "late"}),
    ]:
        with pytest.raises(ValueError):
            send(s, p, **data)
    choice = s["private"][b]["choices"][0]["id"]
    with pytest.raises(ValueError):
        send(send(s, b, card=choice), b, card=choice)


@pytest.mark.parametrize("text", ["https://example.com", "x" * 41, "  "])
def test_blocked_and_missing_are_worthless(text):
    s = start(2)
    a, b = s["players"]
    s = send(s, a, text=text)
    assert s["answers"][a] is None
    s = tick(s)
    assert s["reasons"][b] == "missing"
    assert len({c["text"] for c in s["deck"]}) == 4
    assert all(c["author"] is None and c["text"] != text for c in s["deck"])
    s = finish_turn(send(s, b, card=0))
    assert sum(s["scores"].values()) == 0


@pytest.mark.parametrize("tie", [False, True])
def test_two_player_win_and_tie(tie):
    s = start(2)
    a, b = s["players"]
    for i in range(2):
        s = ballot(s)
        voter = [b, a][i]
        assert len(s["private"][voter]["choices"]) == 3
        truth = next(c["id"] for c in s["deck"] if c["truth"])
        decoy = next(c["id"] for c in s["deck"] if not c["author"])
        s = finish_turn(send(s, voter, card=truth if not i or tie else decoy))
        if not i:
            assert s["scores"] == {a: 0, b: 1}
            s = tick(s)
    assert s["phase"] == "result" and s["revealed"][-1]["truth"]
    out = GAME.score_saved_state(SNAP, [], s)
    assert out["winners"] == ([] if tie else [b])
    assert GAME.standing(SNAP, [], out) == ([[a, b]] if tie else [[b], [a]])


def test_timeout_abstains_and_deadlines_stay_server_owned():
    s = start(3)
    p = s["players"][0]
    first = send(s, p, text="hello")
    assert first["phase"] == "write"
    vote = GAME.on_deadline_expired(
        SNAP, state=first, participants=[], accepted_submissions=[], now=NOW
    )
    assert (vote.deadline - NOW).total_seconds() == 10
    assert vote.state["phase"] == "vote"
    after = finish_turn(tick(vote.state))
    assert not any(after["scores"].values())
    writing = GAME.on_deadline_expired(
        SNAP, state=after, participants=[], accepted_submissions=[], now=NOW
    )
    assert (writing.deadline - NOW).total_seconds() == 25


def test_audience_views_do_not_leak_drafts_votes_or_card_owners():
    from engine.mini_games.audience_view import Audience, Viewer, build_run_view

    s = start(3)
    a, b, c = s["players"]

    def view(state, player=None):
        run = SimpleNamespace(
            definition_snapshot={"mechanic_type": "alibi-vote"},
            clue_unlock_record={"runtime_state": state},
        )
        return build_run_view(
            default_registry(),
            run,
            Viewer(Audience.player, player)
            if player
            else Viewer(Audience.shared_display),
        ).runtime_state

    assert "secret" not in str(view(send(s, a, text="secret"), b))
    s = ballot(s)
    s = send(s, b, card=s["private"][b]["choices"][0]["id"])
    assert set(view(s, c)["private"]) == {c}
    assert "private" not in view(s)
    for audience in [view(s), view(s, a), view(s, b), view(s, c)]:
        assert (
            not {"votes", "answers", "deck", "bank", "seed", "reasons"}
            & audience.keys()
        )
        assert "author" not in str(audience)


def test_truth_survives_duplicate_lies_regardless_of_arrival_order():
    initial = start(4)
    a, b, c, d = initial["players"]
    answers = {a: "Pizza", b: "  PIZZA ", c: "Fish   pie", d: "fish pie"}

    def play(order):
        s = initial
        for player in order:
            s = send(s, player, text=answers[player])
        assert s["reasons"] == dict.fromkeys([b, c, d], "duplicate")
        assert len({card["text"].casefold() for card in s["deck"]}) == 4
        truth = next(card for card in s["deck"] if card["truth"])
        assert truth["author"] == a and truth["text"] == "Pizza"
        assert all(card["author"] is None or card["truth"] for card in s["deck"])
        decoy = next(card for card in s["deck"] if not card["truth"])
        for player in [b, c, d]:
            s = send(s, player, card=decoy["id"])
        assert sum(finish_turn(s)["scores"].values()) == 0
        return s["deck"]

    assert play(list(answers)) == play(list(reversed(answers)))


def test_two_matching_answers_leave_a_real_choice():
    s = start(2)
    a, b = s["players"]
    s = send(send(s, b, text="one"), a, text="One")
    assert len({card["text"].casefold() for card in s["deck"]}) == 4
    truth = next(card for card in s["deck"] if card["truth"])
    assert finish_turn(send(s, b, card=truth["id"]))["scores"] == {a: 0, b: 1}


@pytest.mark.parametrize("n", [2, 3, 4])
def test_choice_floor_and_shuffled_truth(n):
    positions = set()
    decoys = set()
    for seed in range(48):
        initial = start(n)
        initial["seed"] = str(seed)
        s = ballot(initial)
        assert len(s["deck"]) == 4
        truth = next(c for c in s["deck"] if c["truth"])
        decoys.update(c["text"] for c in s["deck"] if c["author"] is None)
        for voter, private in s["private"].items():
            choices = private["choices"]
            assert len(choices) == 3
            assert all(s["deck"][c["id"]]["author"] != voter for c in choices)
            positions.add([c["id"] for c in choices].index(truth["id"]))
    assert positions == {0, 1, 2}
    if n < 4:
        assert len(decoys) > 2


@pytest.mark.parametrize(
    "lie", ["pizza", "pizza.", "THE pizza!", "a   pizza", "Pizza…"]
)
def test_duplicate_comparison_preserves_truth_spelling(lie):
    s = start(3)
    a, b, c = s["players"]
    s = send(send(send(s, b, text=lie), a, text="A pizza"), c, text="Noodles")
    assert s["reasons"] == {b: "duplicate"}
    assert next(card["text"] for card in s["deck"] if card["truth"]) == "A pizza"


def test_duplicate_pool_hits_and_misses_cannot_exhaust_spares():
    s = start(4)
    a, b, c, d = s["players"]
    s["min_choices"] = 5
    s = send(
        send(send(s, b, text="one."), c, text="the ONE"), d, text="https://example.com"
    )
    s = tick(s)
    assert s["reasons"] == {a: "missing", b: "duplicate", c: "duplicate", d: "link"}
    assert len({card["text"] for card in s["deck"]}) == 6
    assert all(card["author"] is None and card["text"] != "one" for card in s["deck"])


@pytest.mark.parametrize("minimum", [True, 1, 6, 3.5, None])
def test_rejects_unsafe_choice_floor(minimum):
    snapshot = SimpleNamespace(
        rules={**SNAP.rules, "min_choices": minimum},
        resolved_content=SNAP.resolved_content,
    )
    with pytest.raises(ValueError):
        GAME.prepare_run(
            snapshot,
            run_id=UUID(int=5),
            participants=[(UUID(int=i), UUID(int=i + 10)) for i in range(4)],
        )


def test_rejects_equivalent_pool_entries_before_start():
    row = ["Prompt", "one", "two", "three", "four", "five", "six", "seven", "the ONE."]
    snapshot = SimpleNamespace(
        rules=SNAP.rules, resolved_content={"questions": [row] * 4}
    )
    with pytest.raises(ValueError):
        GAME.prepare_run(
            snapshot,
            run_id=UUID(int=5),
            participants=[(UUID(int=i), UUID(int=i + 10)) for i in range(4)],
        )
