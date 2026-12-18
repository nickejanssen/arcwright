"""Tests for scripts/economy_simulation.py. Synthetic cases only."""

from __future__ import annotations

import json
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

import pytest

from scripts import economy_simulation as sim

ROOT = Path(__file__).resolve().parents[2]
PRESETS = json.loads(
    (ROOT / "nightcap" / "economy" / "case-1a-presets.json").read_text(encoding="utf-8")
)
BASE = PRESETS["defaults"]


def config(**overrides):
    return sim.with_overrides(
        BASE, {key.replace("__", "."): value for key, value in overrides.items()}
    )


def players(*prizes: int) -> list[sim.Player]:
    return [
        sim.Player(f"p{i}", 0.5, 0.9, 1.0, "spread", received=6 + n, prize=n)
        for i, n in enumerate(prizes)
    ]


def test_same_seed_same_result_and_another_seed_differs():
    first = sim.measure(BASE, 3, 60)
    assert first == sim.measure(BASE, 3, 60)
    assert first != sim.measure(config(run__seed=7), 3, 60)


@pytest.mark.parametrize("count", [2, 3, 4])
def test_sleuths_are_conserved_and_tipoff_looks_are_free(count):
    for i in range(150):
        evening = sim.play(BASE, count, sim.luck_for(1, i))
        for p in evening.players:
            paid = sum(
                BASE["economy"]["prizes"][slot]
                for slot, standing in enumerate(evening.standings)
                if p.name in sim.run_winners(standing)
            )
            assert p.prize == paid
            assert p.received == 6 + paid
            assert p.spent == p.paid_looks <= p.received
            assert len(p.taken) == p.paid_looks + p.free_looks
            assert p.free_looks == sum(
                p.name in names for names in evening.recipients.values()
            )


@pytest.mark.parametrize(
    ("tie_pays", "standing", "expected"),
    [
        ("top_tier", [["a"], ["b"], ["c"]], ["a"]),
        ("top_tier", [["a", "b"], ["c"]], ["a", "b"]),
        ("nobody", [["a", "b"], ["c"]], []),
        ("nobody", [["a"], ["b", "c"]], ["a"]),
        ("top_tier", [["a", "b", "c"]], []),
    ],
)
def test_prize_payout(tie_pays, standing, expected):
    assert sim.payees(config(economy__tie_pays=tie_pays), standing) == expected


@pytest.mark.parametrize(
    ("prizes", "overrides", "hunt", "expected"),
    [
        ((1, 0, 0, 0), {}, 2, ["p1", "p2", "p3"]),
        ((0, 0, 0, 0), {}, 2, ["p0", "p1", "p2", "p3"]),
        ((2, 1, 1), {}, 4, ["p1", "p2"]),
        ((1, 0, 0, 0), {"economy__tipoff__max_recipients": 1}, 2, []),
        ((1, 0), {"economy__tipoff__max_recipients": 1}, 2, ["p1"]),
        ((1, 0), {"economy__tipoff__enabled": False}, 2, []),
        ((1, 0), {"economy__tipoff__before_hunts": [3, 4]}, 2, []),
        ((1, 0), {}, 1, []),
    ],
)
def test_tipoff_recipients(prizes, overrides, hunt, expected):
    got = sim.tipoff_recipients(config(**overrides), players(*prizes), hunt)
    assert [p.name for p in got] == expected


def test_the_finale_prize_counts_at_the_sweep_card():
    cfg = config(rules__partial_tie_probability=0.0, rules__room_tie_probability=0.0)
    for i in range(100):
        evening = sim.play(cfg, 3, sim.luck_for(2, i))
        won = {f"p{n}": 0 for n in range(3)}
        for slot, standing in enumerate(evening.standings):
            won[standing[0][0]] += cfg["economy"]["prizes"][slot]
        low = min(won.values())
        assert evening.recipients[4] == [n for n, v in won.items() if v == low]


A_FIRST = [["p0"], ["p1"]]
B_FIRST = [["p1"], ["p0"]]


@pytest.mark.parametrize(
    ("correct", "standings", "winners", "decided_by"),
    [
        ({"p0": 4, "p1": 3}, [B_FIRST] * 4, ("p0",), "only_solver"),
        ({"p0": 4, "p1": 4}, [A_FIRST] * 3 + [B_FIRST], ("p0",), "mini_game_wins"),
        (
            {"p0": 4, "p1": 4, "p2": 0},
            [[["p0"], ["p1"], ["p2"]], [["p1"], ["p2"], ["p0"]]],
            ("p1",),
            "mini_game_placings",
        ),
        ({"p0": 4, "p1": 4}, [A_FIRST, B_FIRST], ("p0", "p1"), "shared"),
        ({"p0": 3, "p1": 2}, [B_FIRST], ("p0",), "closest"),
        ({"p0": 3, "p1": 3}, [B_FIRST], (), "closest_tie"),
        ({"p0": 1, "p1": 0}, [B_FIRST], (), "no_solver"),
    ],
)
def test_the_winner_comes_from_the_engine_rule(correct, standings, winners, decided_by):
    seats = players(*[0] * len(correct))
    result = sim.decide(BASE, seats, correct, standings)
    assert (result.winners, result.decided_by) == (winners, decided_by)


def test_alternative_solver_tie_breaks():
    correct = {"p0": 4, "p1": 4}
    seats = players(0, 0)
    seats[0].looks_to_proof, seats[1].looks_to_proof = 7, 5
    shared = sim.decide(
        config(rules__solver_tie_break="shared"), seats, correct, [A_FIRST]
    )
    fewest = sim.decide(
        config(rules__solver_tie_break="fewest_looks"), seats, correct, [A_FIRST]
    )
    assert shared.winners == ("p0", "p1")
    assert fewest.winners == ("p1",)


def evening_at_sweep(
    known, remaining, rival_correct, standings, recipients=(), paid=0, proof_at=None
):
    seats = players(0, 3)
    return sim.Evening(
        players=seats,
        standings=standings,
        recipients={4: list(recipients)},
        snapshots={"sweep": {"p0": (frozenset(known), remaining, 0, paid, proof_at)}},
        correct={"p0": 0, "p1": rival_correct},
        outcome=sim.WinnerResult((), "no_solver"),
        winners=(),
    )


def test_can_win_when_they_can_still_solve_alone():
    assert sim.can_win(
        BASE, evening_at_sweep({0, 1}, 3, 3, [B_FIRST] * 4), "p0", "sweep"
    )


def test_cannot_win_when_a_rival_solved_and_beats_them_on_the_tie_break():
    evening = evening_at_sweep({0, 1, 2, 3, 4}, 6, 4, [B_FIRST] * 4)
    assert not sim.can_win(BASE, evening, "p0", "sweep")
    assert sim.can_win(config(rules__solver_tie_break="shared"), evening, "p0", "sweep")


def test_cannot_win_without_the_looks_to_reach_the_proof():
    evening = evening_at_sweep(set(), 0, 2, [B_FIRST] * 4)
    assert not sim.can_win(BASE, evening, "p0", "sweep")


@pytest.mark.parametrize("final_cost", [6, None])
def test_fewest_looks_is_costed_from_the_checkpoint_not_the_evening_as_played(
    final_cost,
):
    # Four of five finds in hand after three paid looks: one aimed look completes
    # the proof at four, which beats a rival who needed six. How the player
    # actually spent the rest of the evening must not matter.
    evening = evening_at_sweep({0, 1, 2, 3}, 3, 4, [B_FIRST] * 4, paid=3)
    evening.players[0].paid_looks = 6
    evening.players[0].looks_to_proof = final_cost
    evening.players[1].looks_to_proof = 6
    cfg = config(rules__solver_tie_break="fewest_looks")
    assert sim.can_win(cfg, evening, "p0", "sweep")
    evening.players[1].looks_to_proof = 3
    assert not sim.can_win(cfg, evening, "p0", "sweep")


def test_a_proof_completed_by_a_free_look_is_costed_before_any_more_paid_looks(
    monkeypatch,
):
    # Four paid looks find four of the five, and the free look before the second
    # hunt finds the last one. The proof cost four.
    monkeypatch.setattr(
        sim,
        "pick_place",
        lambda config, player, draw, aim, pool, wanted_from=None: min(
            x for x in pool if x not in player.known
        ),
    )
    monkeypatch.setattr(
        sim, "to_spend", lambda style, remaining, hunt: {1: 4, 2: 1}.get(hunt, 0)
    )
    monkeypatch.setattr(
        sim,
        "tipoff_recipients",
        lambda config, players, hunt: players[:1] if hunt == 2 else [],
    )
    cfg = config(
        case__places=6,
        players__share_probability=0.0,
        rules__solver_tie_break="fewest_looks",
    )
    player = sim.play(cfg, 2, sim.luck_for(1, 0)).players[0]
    assert (player.looks_to_proof, player.paid_looks) == (4, 4)


SUDDEN = config(rules__solver_tie_break="sudden_death")


def test_sudden_death_is_between_the_solvers_only():
    seats = players(0, 0, 0)
    result = sim.decide(SUDDEN, seats, {"p0": 4, "p1": 2, "p2": 4}, [A_FIRST])
    assert (result.decided_by, result.contenders) == ("faceoff", ("p0", "p2"))
    for i in range(300):
        winners = sim.faceoff(SUDDEN, seats, result.contenders, sim.luck_for(5, i))
        assert set(winners) <= {"p0", "p2"}


def test_a_lone_solver_needs_no_sudden_death():
    result = sim.decide(SUDDEN, players(0, 0), {"p0": 4, "p1": 2}, [B_FIRST])
    assert (result.winners, result.decided_by) == (("p0",), "only_solver")


@pytest.mark.parametrize(("tie", "size"), [(0.0, 1), (1.0, 2)])
def test_sudden_death_has_two_attempts_then_shares(tie, size):
    cfg = config(
        rules__solver_tie_break="sudden_death", rules__faceoff_tie_probability=tie
    )
    seats = players(0, 0, 0, 0)
    for i in range(200):
        winners = sim.faceoff(cfg, seats, ["p0", "p1", "p2", "p3"], sim.luck_for(6, i))
        assert len(winners) == size


def test_sudden_death_follows_mini_game_skill():
    seats = players(0, 0)
    seats[0].weight = 3.0
    wins = sum(
        sim.faceoff(SUDDEN, seats, ["p0", "p1"], sim.luck_for(7, i)) == ("p0",)
        for i in range(4000)
    )
    assert 0.68 < wins / 4000 < 0.78


def test_reaching_a_sudden_death_counts_as_able_to_win():
    evening = evening_at_sweep({0, 1, 2, 3, 4}, 0, 4, [B_FIRST] * 4)
    assert sim.can_win(SUDDEN, evening, "p0", "sweep")


@pytest.mark.parametrize("count", [2, 3, 4])
def test_turning_tipoffs_off_leaves_every_mini_game_unchanged(count):
    off = config(economy__tipoff__enabled=False)
    for i in range(200):
        luck = sim.luck_for(3, i)
        assert (
            sim.play(BASE, count, luck).standings
            == sim.play(off, count, luck).standings
        )


@pytest.mark.parametrize("proof", [3, 4, 5, 6])
def test_a_fair_case_is_solvable_on_the_starting_budget(proof):
    cfg = config(case__proof_looks=proof)
    sim.check_config(cfg)
    assert sim.perfect_player_solves(cfg)
    assert frozenset().union(*sim.card_needs(proof)) == frozenset(range(proof))


def test_a_proof_bigger_than_the_budget_is_refused():
    with pytest.raises(ValueError, match="not a fair case"):
        sim.check_config(config(case__proof_looks=7))


def test_spending_styles():
    def evening(style):
        left, spent = 6, []
        for hunt in range(1, 5):
            spent.append(sim.to_spend(style, left, hunt))
            left -= spent[-1]
        assert left == 0
        return spent

    assert evening("hoard") == [1, 1, 1, 3]
    assert evening("spread") == evening("follow") == [2, 2, 1, 1]
    assert sim.to_spend("hoard", 0, 2) == 0


def test_measures_use_the_right_denominators(monkeypatch):
    def evening(standings, winners, correct):
        seats = players(0, 0, 0)
        prizes = dict.fromkeys(("p0", "p1", "p2"), 0)
        for standing in standings:
            for name in sim.run_winners(standing):
                prizes[name] += 1
        snap = {n: (frozenset(), 0, v, 0, None) for n, v in prizes.items()}
        return sim.Evening(
            seats,
            standings,
            {2: [], 3: [], 4: []},
            {"sweep": snap, "halfway": snap},
            correct,
            sim.WinnerResult(winners, "shared"),
            winners,
        )

    first = [["p0"], ["p1"], ["p2"]]
    second = [["p1"], ["p0"], ["p2"]]
    level = [["p0", "p1", "p2"]]
    none = {"p0": 0, "p1": 0, "p2": 0}
    evenings = [
        evening([first] * 4, ("p0",), {**none, "p0": 4}),
        evening([first] * 4, ("p2",), {**none, "p2": 4}),
        evening([first] * 4, ("p0", "p1"), {**none, "p0": 4, "p1": 4}),
        evening([first, first, second, second], ("p0",), none),
        evening([level] * 4, ("p1",), none),
    ]
    tallies = defaultdict(sim.Tally)
    counts = sim.Counter()
    monkeypatch.setattr(sim, "can_win", lambda *args: True)
    for item in evenings:
        sim.observe(BASE, item, tallies, counts)

    leader = tallies["leader_wins"].summary()
    assert leader["n"] == 3  # no single leader in the last two evenings
    assert leader["value"] == pytest.approx((1 + 0 + 0.5) / 3)
    # Trailing: p1 and p2 three times, p2 alone once, nobody when all are level.
    trailing = tallies["trailing_wins"].summary()
    assert trailing["n"] == 7
    assert trailing["value"] == pytest.approx((1 + 0.5) / 7)
    assert tallies["several_solve"].summary()["value"] == pytest.approx(1 / 5)


def test_arc_supplies_the_budget_and_existing_reward_amounts(tmp_path):
    game = {"reward": {"amount": 3}}
    arc = tmp_path / "fixture.arc.json"
    arc.write_text(
        json.dumps(
            {
                "choice_config": {"budget": 9},
                "beats": [
                    {"mini_games": [game, {"reward": None}]},
                    {},
                    {"mini_games": [game]},
                ],
            }
        ),
        encoding="utf-8",
    )
    merged = sim.with_arc(BASE, arc)
    assert merged["economy"]["starting_budget"] == 9
    assert merged["economy"]["prizes"] == [3, 3, 1, 2]


def test_every_option_in_the_presets_is_a_valid_configuration():
    for option in PRESETS["options"]:
        sim.check_config(sim.with_overrides(BASE, option["set"]))


def test_the_script_runs_without_any_installed_package():
    run = subprocess.run(
        [sys.executable, "-I", "-S", sim.__file__, "--help"],
        capture_output=True,
        text=True,
    )
    assert run.returncode == 0, run.stderr


def test_the_script_names_no_game():
    source = Path(sim.__file__).read_text(encoding="utf-8").lower()
    for word in ("nightcap", "murder", "vesper", "battle of wits"):
        assert word not in source


def test_forcing_seat_zero_keeps_the_opponents_ties():
    seen_tie = False
    for i in range(300):
        luck = sim.luck_for(442, i)
        players = sim.seat_players(BASE, 4, luck)
        normal = sim.draw_standing(BASE, players, 0, luck, None)
        others = [[n for n in tier if n != "p0"] for tier in normal]
        others = [tier for tier in others if tier]
        seen_tie = seen_tie or any(len(tier) > 1 for tier in others)
        first = sim.draw_standing(BASE, players, 0, luck, "first")
        last = sim.draw_standing(BASE, players, 0, luck, "last")
        assert first == [["p0"], *others]
        assert last == [*others, ["p0"]]
    assert seen_tie


def test_halfway_projection_drops_the_tipoff_that_winning_would_cost():
    cfg = config(rules__solver_tie_break="fewest_looks")
    evening = sim.play(cfg, 2, sim.luck_for(442, 176))
    assert not sim.can_win(cfg, evening, "p1", "halfway")
    paths = list(sim.remaining_games(cfg, evening, "halfway", "p1"))
    win_both = [p for p in paths if all(s == [["p1"], ["p0"]] for s in p[0][2:])]
    lose_both = [p for p in paths if all(s == [["p0"], ["p1"]] for s in p[0][2:])]
    assert win_both[0][2] < lose_both[0][2]


@pytest.mark.parametrize(
    ("overrides", "expected"),
    [
        ({"economy__tipoff__enabled": False}, 0),
        ({"economy__tipoff__before_hunts": [2]}, 0),
        ({"economy__tipoff__before_hunts": [4]}, 1),
    ],
)
def test_halfway_projection_follows_the_tipoff_rule(overrides, expected):
    cfg = config(**overrides)
    evening = sim.play(cfg, 2, sim.luck_for(442, 176))
    free = [f for _, _, f in sim.remaining_games(cfg, evening, "halfway", "p1")]
    assert max(free) == expected


def test_halfway_projection_tries_every_placing_of_the_other_players():
    evening = sim.play(BASE, 4, sim.luck_for(442, 0))
    paths = sim.remaining_games(BASE, evening, "halfway", "p0")
    orders = {tuple(map(tuple, s[2])) for s, _, _ in paths if s[2][0] == ["p0"]}
    assert len(orders) == 6
    assert sim.can_win(BASE, evening, "p0", "halfway")


def test_a_free_look_is_a_whole_look_whatever_a_paid_one_costs():
    cfg = config(economy__starting_budget=10, economy__lookup_cost=2)
    rival_solved = [[["p0"], ["p1"]]] * 4
    with_tipoff = evening_at_sweep({0, 1, 2, 3}, 0, 4, rival_solved, recipients=["p0"])
    without = evening_at_sweep({0, 1, 2, 3}, 0, 4, rival_solved)
    assert sim.can_win(cfg, with_tipoff, "p0", "sweep")
    assert not sim.can_win(cfg, without, "p0", "sweep")
