"""Play many pretend sessions of an investigation economy and measure who wins.

The model: each player has a budget of looks, spends them over a series of hunts,
and a mini-game after each hunt (the last two back to back) pays extra looks to
its winners. At the end everyone answers four cards, and the winner is decided by
the rules in ``engine/session/winner.py``, which is loaded by file path so that
only the Python standard library is needed.

Every economy number comes from a presets file, optionally overridden by an arc
file. Nothing here calls a model. The same seed gives the same output.

    python scripts/economy_simulation.py --presets <presets.json> --grid
"""

from __future__ import annotations

import argparse
import copy
import hashlib
import importlib.util
import itertools
import json
import math
import random
import statistics
import sys
import time
from collections import Counter, defaultdict
from collections.abc import Iterable, Mapping, Sequence
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
from pathlib import Path
from typing import Any


def _load_winner_rules():
    """Load the engine's winner rule on its own. Importing it as a package member
    would run ``engine/session/__init__.py``, which needs third-party packages."""
    path = Path(__file__).resolve().parents[1] / "engine" / "session" / "winner.py"
    spec = importlib.util.spec_from_file_location("_economy_winner_rules", path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


_rules = _load_winner_rules()
WinnerResult = _rules.WinnerResult
decide_closest = _rules.decide_closest
decide_winners = _rules.decide_winners
run_winners = _rules.run_winners

Config = dict[str, Any]
Standing = list[list[str]]

CARDS = 4
MAX_PLAYERS = 4
MAX_PLACES = 64


def with_overrides(config: Config, overrides: Mapping[str, Any]) -> Config:
    out = copy.deepcopy(config)
    for dotted, value in overrides.items():
        node = out
        *path, leaf = dotted.split(".")
        for key in path:
            node = node[key]
        if leaf not in node:
            raise KeyError(f"unknown setting: {dotted}")
        node[leaf] = value
    return out


def with_arc(config: Config, arc_path: Path) -> Config:
    """Take the starting budget and any reward amounts the arc already has.

    Rewards fill the prize slots in the order they appear in the file. Nothing
    checks which mini-game is which, so an arc whose running order differs from
    the presets' slot order needs its prizes checked by hand.
    """
    arc = json.loads(arc_path.read_text(encoding="utf-8"))
    out = copy.deepcopy(config)
    out["economy"]["starting_budget"] = arc["choice_config"]["budget"]
    amounts = [
        game["reward"]["amount"]
        for beat in arc["beats"]
        for game in beat.get("mini_games") or ()
        if game.get("reward")
    ]
    for slot, amount in enumerate(amounts[: len(out["economy"]["prizes"])]):
        out["economy"]["prizes"][slot] = amount
    return out


def check_config(config: Config) -> None:
    case, economy = config["case"], config["economy"]
    affordable = economy["starting_budget"] // economy["lookup_cost"]
    if case["proof_looks"] > affordable:
        raise ValueError(
            f"not a fair case: the proof takes {case['proof_looks']} looks and the "
            f"starting budget buys {affordable}"
        )
    if not case["proof_looks"] <= case["places"] <= MAX_PLACES:
        raise ValueError(f"places must be between proof_looks and {MAX_PLACES}")
    if len(economy["prizes"]) != 4:
        raise ValueError("the model has four mini-game slots")


def card_needs(proof_looks: int) -> list[frozenset[int]]:
    """Which proof looks each card needs. Neighbouring cards overlap."""
    last = proof_looks - 1
    return [
        frozenset(
            range(
                c * proof_looks // CARDS, min((c + 1) * proof_looks // CARDS, last) + 1
            )
        )
        for c in range(CARDS)
    ]


@dataclass(frozen=True)
class Luck:
    """Every random draw one evening can need, made up front.

    Two runs of the same evening under different rules read the same draws, so a
    difference between them comes from the rules.
    """

    gumbel: list[list[float]]
    tie: list[tuple[float, float]]
    looks: list[list[tuple[float, float]]]
    free: list[list[tuple[float, float]]]
    share: list[list[float]]
    credit: list[list[float]]
    cards: list[list[float]]
    styles: list[float]
    seats: list[float]
    duel: tuple[float, float]
    faceoff_gumbel: list[list[float]]
    faceoff_tie: list[float]


def luck_for(seed: int, evening: int) -> Luck:
    digest = hashlib.sha256(f"{seed}:{evening}".encode()).digest()
    r = random.Random(int.from_bytes(digest[:16], "big")).random

    def pairs(n: int) -> list[tuple[float, float]]:
        return [(r(), r()) for _ in range(n)]

    return Luck(
        gumbel=[
            [-math.log(-math.log(r() or 1e-12)) for _ in range(MAX_PLAYERS)]
            for _ in range(4)
        ],
        tie=pairs(4),
        looks=[pairs(MAX_PLACES) for _ in range(MAX_PLAYERS)],
        free=[pairs(8) for _ in range(MAX_PLAYERS)],
        share=[[r() for _ in range(MAX_PLACES)] for _ in range(MAX_PLAYERS)],
        credit=[[r() for _ in range(MAX_PLACES)] for _ in range(MAX_PLAYERS)],
        cards=[[r() for _ in range(CARDS)] for _ in range(MAX_PLAYERS)],
        styles=[r() for _ in range(MAX_PLAYERS)],
        seats=[r() for _ in range(MAX_PLAYERS)],
        duel=(r(), r()),
        faceoff_gumbel=[
            [-math.log(-math.log(r() or 1e-12)) for _ in range(MAX_PLAYERS)]
            for _ in range(2)
        ],
        faceoff_tie=[r(), r()],
    )


@dataclass
class Player:
    name: str
    aim: float
    read: float
    weight: float
    style: str
    received: int
    spent: int = 0
    paid_looks: int = 0
    free_looks: int = 0
    prize: int = 0
    looks_to_proof: int | None = None
    taken: set[int] = None  # type: ignore[assignment]
    known: set[int] = None  # type: ignore[assignment]

    def __post_init__(self) -> None:
        self.taken = set()
        self.known = set()


def seat_players(config: Config, count: int, luck: Luck) -> list[Player]:
    p = config["players"]
    aims = [p["aim"]] * count
    reads = [p["read"]] * count
    weights = [1.0] * count
    profile = p["profile"]
    if profile == "ace_detective":
        aims[0] += p["ace_aim_bonus"]
        reads[0] += p["ace_read_bonus"]
    elif profile == "ace_gamer":
        weights[0] = p["ace_game_weight"]
    elif profile == "ladder":
        aims = [p["aim"] + d for d in p["ladder_aim"][:count]]
        reads = [p["read"] + d for d in p["ladder_read"][:count]]
        weights = list(p["ladder_game_weight"][:count])
        if luck.styles[0] >= p["skill_correlation"]:
            order = sorted(range(count), key=lambda i: luck.seats[i])
            weights = [weights[i] for i in order]
    elif profile != "equal":
        raise ValueError(f"unknown profile: {profile}")
    styles = p["styles"]
    return [
        Player(
            name=f"p{i}",
            aim=min(aims[i], 0.99),
            read=min(reads[i], 0.995),
            weight=weights[i],
            style=styles[int(luck.seats[-1 - i] * len(styles))],
            received=config["economy"]["starting_budget"],
        )
        for i in range(count)
    ]


def to_spend(style: str, remaining: int, hunt: int, hunts: int = 4) -> int:
    if hunt == hunts:
        return remaining
    if style == "hoard":
        return min(1, remaining)
    return math.ceil(remaining / (hunts - hunt + 1))


def draw_standing(
    config: Config,
    players: Sequence[Player],
    slot: int,
    luck: Luck,
    force: str | None,
) -> Standing:
    """A finishing order, best tier first. ``force`` is "first" or "last" for seat 0."""
    rules = config["rules"]
    weights = [p.weight for p in players]
    if slot == 3:
        low = min(p.prize for p in players)
        weights = [
            w * rules["lifeline_boost"] if p.prize == low else w
            for w, p in zip(weights, players)
        ]
    score = [math.log(w) + luck.gumbel[slot][i] for i, w in enumerate(weights)]
    order = [
        players[i].name for i in sorted(range(len(players)), key=lambda i: -score[i])
    ]
    room, partial = luck.tie[slot]
    if room < rules["room_tie_probability"]:
        standing = [order]
    elif partial < rules["partial_tie_probability"]:
        standing = [order[:2]] + [[name] for name in order[2:]]
    else:
        standing = [[name] for name in order]
    if force is None:
        return standing
    # Only seat 0 moves. The others keep the ties they would have had.
    others = [[name for name in tier if name != "p0"] for tier in standing]
    others = [tier for tier in others if tier]
    return [["p0"], *others] if force == "first" else [*others, ["p0"]]


def payees(config: Config, standing: Standing) -> list[str]:
    winners = run_winners(standing)
    if len(winners) > 1 and config["economy"]["tie_pays"] == "nobody":
        return []
    return winners


def tipoff_recipients(
    config: Config, players: Sequence[Player], hunt: int
) -> list[Player]:
    rule = config["economy"]["tipoff"]
    if not rule["enabled"] or hunt not in rule["before_hunts"]:
        return []
    low = min(p.prize for p in players)
    out = [p for p in players if p.prize == low]
    if rule["max_recipients"] is not None and len(out) > rule["max_recipients"]:
        return []
    return out


def pick_place(
    config: Config,
    player: Player,
    draw: tuple[float, float],
    aim: float,
    pool: Sequence[int],
    wanted_from: Sequence[int] | None = None,
) -> int:
    proof = config["case"]["proof_looks"]
    source = pool if wanted_from is None else wanted_from
    wanted = [x for x in range(proof) if x not in player.known and x in source]
    if wanted and draw[0] < aim:
        return wanted[int(draw[1] * len(wanted))]
    return pool[int(draw[1] * len(pool))]


@dataclass
class Evening:
    players: list[Player]
    standings: list[Standing]
    recipients: dict[int, list[str]]
    # Per checkpoint and player: known proof, looks left, prize won, paid looks
    # so far, and paid looks it took to hold the whole proof (None if not yet).
    snapshots: dict[str, dict[str, tuple[frozenset[int], int, int, int, int | None]]]
    correct: dict[str, int]
    outcome: WinnerResult
    winners: tuple[str, ...]


def play(
    config: Config,
    count: int,
    luck: Luck,
    force_first_game: str | None = None,
) -> Evening:
    economy, p_cfg = config["economy"], config["players"]
    places = config["case"]["places"]
    proof = config["case"]["proof_looks"]
    cost = economy["lookup_cost"]
    players = seat_players(config, count, luck)
    proof_set = frozenset(range(proof))
    visited: set[int] = set()
    board: set[int] = set()
    standings: list[Standing] = []
    recipients: dict[int, list[str]] = {}
    snapshots: dict[
        str, dict[str, tuple[frozenset[int], int, int, int, int | None]]
    ] = {}

    def snapshot(label: str) -> None:
        snapshots[label] = {
            p.name: (
                frozenset(p.known),
                p.received - p.spent,
                p.prize,
                p.paid_looks,
                p.looks_to_proof,
            )
            for p in players
        }

    def mini_game(slot: int) -> None:
        standing = draw_standing(
            config, players, slot, luck, force_first_game if slot == 0 else None
        )
        standings.append(standing)
        paid = payees(config, standing)
        for p in players:
            if p.name in paid:
                p.received += economy["prizes"][slot]
                p.prize += economy["prizes"][slot]

    for hunt in range(1, 5):
        found: list[tuple[int, int]] = []
        given = tipoff_recipients(config, players, hunt)
        recipients[hunt] = [p.name for p in given]
        if hunt == 4:
            snapshot("sweep")
        for seat, p in enumerate(players):
            if p in given:
                for _ in range(economy["tipoff"]["looks"]):
                    pool = [x for x in range(places) if x not in visited]
                    pool = pool or [x for x in range(places) if x not in p.taken]
                    if not pool:
                        break
                    place = pick_place(
                        config,
                        p,
                        luck.free[seat][p.free_looks],
                        economy["tipoff"]["hit_rate"],
                        pool,
                        [x for x in range(places) if x not in p.taken],
                    )
                    p.free_looks += 1
                    p.taken.add(place)
                    visited.add(place)
                    if place in proof_set:
                        p.known.add(place)
                        found.append((seat, place))
                if p.looks_to_proof is None and p.known >= proof_set:
                    p.looks_to_proof = p.paid_looks
            bonus = (
                p_cfg["follow_board_bonus"]
                if p.style == "follow"
                else p_cfg["board_bonus"]
            )
            aim = min(0.99, p.aim + bonus * len(board))
            for _ in range(to_spend(p.style, (p.received - p.spent) // cost, hunt)):
                pool = [x for x in range(places) if x not in p.taken]
                if not pool:
                    break
                if (
                    config["rules"]["solver_tie_break"] == "fewest_looks"
                    and p.looks_to_proof is not None
                ):
                    break
                place = pick_place(config, p, luck.looks[seat][p.paid_looks], aim, pool)
                p.paid_looks += 1
                p.spent += cost
                p.taken.add(place)
                visited.add(place)
                if place in proof_set:
                    p.known.add(place)
                    found.append((seat, place))
                if p.looks_to_proof is None and p.known >= proof_set:
                    p.looks_to_proof = p.paid_looks
        for seat, place in found:
            if luck.share[seat][place] < p_cfg["share_probability"]:
                board.add(place)
        for seat, p in enumerate(players):
            for place in board:
                if luck.credit[seat][place] < p_cfg["share_credit"]:
                    p.known.add(place)
            if p.looks_to_proof is None and p.known >= proof_set:
                p.looks_to_proof = p.paid_looks
        if hunt <= 3:
            mini_game(hunt - 1)
            if hunt == 2:
                snapshot("halfway")
            if hunt == 3:
                mini_game(3)

    needs = card_needs(proof)
    blind = 1 / config["case"]["options_per_card"]
    correct: dict[str, int] = {}
    for seat, p in enumerate(players):
        right = 0
        for c, need in enumerate(needs):
            held = len(need & p.known) / len(need)
            chance = p.read if held == 1 else blind + (p.read - blind) * 0.5 * held
            right += luck.cards[seat][c] < chance
        correct[p.name] = right
    outcome = decide(config, players, correct, standings)
    winners = outcome.winners
    if outcome.decided_by == "closest_tie":
        winners = duel(config, players, outcome.contenders, luck)
    elif outcome.decided_by == "faceoff":
        winners = faceoff(config, players, outcome.contenders, luck)
    return Evening(players, standings, recipients, snapshots, correct, outcome, winners)


def decide(
    config: Config,
    players: Sequence[Player],
    correct: Mapping[str, int],
    standings: Sequence[Standing],
) -> WinnerResult:
    solvers = [name for name, right in correct.items() if right == CARDS]
    if not solvers:
        return decide_closest(correct)
    rule = config["rules"]["solver_tie_break"]
    if len(solvers) == 1 or rule == "mini_games":
        return decide_winners(solvers, standings)
    if rule == "shared":
        return WinnerResult(tuple(sorted(solvers)), "shared")
    if rule == "sudden_death":
        return WinnerResult((), "faceoff", contenders=tuple(sorted(solvers)))
    if rule == "fewest_looks":
        used = {
            p.name: p.looks_to_proof
            if p.looks_to_proof is not None
            else p.paid_looks + 1
            for p in players
            if p.name in solvers
        }
        best = min(used.values())
        return decide_winners([n for n in solvers if used[n] == best], standings)
    raise ValueError(f"unknown solver_tie_break: {rule}")


def duel(
    config: Config, players: Sequence[Player], contenders: Sequence[str], luck: Luck
) -> tuple[str, ...]:
    shared, pick = luck.duel
    if shared < config["rules"]["duel_shared_probability"]:
        return tuple(contenders)
    field = [p for p in players if p.name in contenders]
    mark = pick * sum(p.weight for p in field)
    for p in field:
        mark -= p.weight
        if mark < 0:
            return (p.name,)
    return (field[-1].name,)


def faceoff(
    config: Config, players: Sequence[Player], contenders: Sequence[str], luck: Luck
) -> tuple[str, ...]:
    """Sudden death between the players who solved. Only they take part.

    One attempt draws a finishing order by mini-game weight. It has a winner unless
    the top two tie, which happens with ``faceoff_tie_probability``; those two then
    play a second and last attempt. If that ties too, the two share the win.
    """
    tie = config["rules"]["faceoff_tie_probability"]
    field = [i for i, p in enumerate(players) if p.name in contenders]
    for attempt in range(2):
        draw = luck.faceoff_gumbel[attempt]
        field.sort(key=lambda i: -(math.log(players[i].weight) + draw[i]))
        if luck.faceoff_tie[attempt] >= tie:
            return (players[field[0]].name,)
        field = sorted(field[:2])
    return tuple(players[i].name for i in field)


def credit(winners: Sequence[str], name: str) -> float:
    return 1 / len(winners) if name in winners else 0.0


def best_cards(
    known: frozenset[int], looks: int, needs: Sequence[frozenset[int]]
) -> int:
    """The most cards whose proof could be completed with ``looks`` more looks."""
    best = 0
    for mask in range(1 << CARDS):
        chosen = [needs[c] for c in range(CARDS) if mask >> c & 1]
        missing = frozenset().union(*chosen) - known
        if len(missing) <= looks:
            best = max(best, len(chosen))
    return best


def remaining_games(
    config: Config, evening: Evening, checkpoint: str, name: str
) -> Iterable[tuple[list[Standing], int, int]]:
    """Each way the rest of the evening's mini-games could go, as the standings, the
    looks they pay ``name`` and the free looks ``name`` then gets.

    Free looks depend on who is behind on prizes when they are handed out, so a player
    who wins the remaining games can lose the last one.
    """
    looks = config["economy"]["tipoff"]["looks"]
    if checkpoint == "sweep":
        yield evening.standings, 0, looks if name in evening.recipients[4] else 0
        return
    played = 2
    names = [p.name for p in evening.players]
    firsts = [[n] for n in names]
    firsts += [list(pair) for pair in itertools.combinations(names, 2)]
    if len(names) > 2:
        firsts.append(names)
    options = [
        [first, *[[n] for n in order]]
        for first in firsts
        for order in itertools.permutations([n for n in names if n not in first])
    ]
    snaps = evening.snapshots[checkpoint]
    for rest in itertools.product(options, repeat=len(evening.standings) - played):
        prize = {n: snaps[n][2] for n in names}
        for slot, standing in enumerate(rest, start=played):
            for winner in payees(config, standing):
                prize[winner] += config["economy"]["prizes"][slot]
        projected = [copy.copy(p) for p in evening.players]
        for p in projected:
            p.prize = prize[p.name]
        free = looks if name in evening.recipients[3] else 0
        if any(p.name == name for p in tipoff_recipients(config, projected, 4)):
            free += looks
        standings = [*evening.standings[:played], *rest]
        yield standings, prize[name] - snaps[name][2], free


def can_win(config: Config, evening: Evening, name: str, checkpoint: str) -> bool:
    """Could this player still win or share, with the best possible rest of the
    evening for them and every rival's cards left as they ended up?

    Reaching a sudden death they take part in counts as yes, because they can win it.
    Only the player's own remaining looks count. Finds that others might share after
    the checkpoint are left out, so this is a lower bound on reachability.
    """
    known, left, _, paid, proof_at = evening.snapshots[checkpoint][name]
    needs = card_needs(config["case"]["proof_looks"])
    missing = len(frozenset(range(config["case"]["proof_looks"])) - known)
    for standings, won, free in remaining_games(config, evening, checkpoint, name):
        correct = dict(evening.correct)
        correct[name] = best_cards(
            known, (left + won + free) // config["economy"]["lookup_cost"], needs
        )
        players = evening.players
        if config["rules"]["solver_tie_break"] == "fewest_looks":
            players = [copy.copy(p) for p in players]
            for p in players:
                if p.name == name:
                    p.looks_to_proof = (
                        proof_at
                        if proof_at is not None
                        else paid + max(0, missing - free)
                    )
        outcome = decide(config, players, correct, standings)
        if name in outcome.winners or name in outcome.contenders:
            return True
    return False


def trailing(evening: Evening, checkpoint: str) -> list[str]:
    """Players with the fewest prize looks won. Nobody trails if all are level."""
    prizes = {name: snap[2] for name, snap in evening.snapshots[checkpoint].items()}
    low = min(prizes.values())
    if low == max(prizes.values()):
        return []
    return [name for name, value in prizes.items() if value == low]


def game_leader(standings: Sequence[Standing], names: Iterable[str]) -> str | None:
    """The one player with the most mini-games won, or None.

    A shared first place counts as a win for each player in it, as it does in the
    engine's tie-break, whether or not ``tie_pays`` paid anything for it.
    """
    wins = dict.fromkeys(names, 0)
    for standing in standings:
        for name in run_winners(standing):
            wins[name] += 1
    most = max(wins.values())
    leaders = [name for name, n in wins.items() if n == most]
    return leaders[0] if most > 0 and len(leaders) == 1 else None


class Tally:
    """A running mean with a 95% interval."""

    def __init__(self) -> None:
        self.n = 0
        self.total = 0.0
        self.squares = 0.0

    def add(self, value: float) -> None:
        self.n += 1
        self.total += value
        self.squares += value * value

    def summary(self) -> dict[str, float | int | None]:
        if not self.n:
            return {"value": None, "ci": None, "n": 0}
        mean = self.total / self.n
        variance = max(self.squares / self.n - mean * mean, 0.0)
        return {
            "value": mean,
            "ci": 1.96 * math.sqrt(variance / self.n),
            "n": self.n,
        }


def observe(
    config: Config, evening: Evening, tallies: defaultdict[str, Tally], counts: Counter
) -> None:
    """Add one normally played evening to the measures that need no second run."""
    names = [p.name for p in evening.players]
    leader = game_leader(evening.standings, names)
    if leader is not None:
        tallies["leader_wins"].add(credit(evening.winners, leader))
    for checkpoint, suffix in (("sweep", ""), ("halfway", "_halfway")):
        for name in trailing(evening, checkpoint):
            tallies[f"trailing_can{suffix}"].add(
                can_win(config, evening, name, checkpoint)
            )
            tallies[f"trailing_wins{suffix}"].add(credit(evening.winners, name))
    live = sum(can_win(config, evening, name, "sweep") for name in names)
    tallies["decided_before_sweep"].add(live <= 1)
    solvers = [n for n, right in evening.correct.items() if right == CARDS]
    tallies["several_solve"].add(len(solvers) >= 2)
    tallies["ends_shared"].add(len(evening.winners) > 1)
    tallies["leader_and_other_solve"].add(
        leader is not None and len(solvers) >= 2 and leader in solvers
    )
    if leader is not None and len(solvers) >= 2 and leader in solvers:
        tallies["leader_wins_when_solving_with_others"].add(
            credit(evening.winners, leader)
        )
    for p in evening.players:
        tallies["solves"].add(evening.correct[p.name] == CARDS)
        if not any(p.name in run_winners(s) for s in evening.standings):
            tallies["zero_win_solves"].add(evening.correct[p.name] == CARDS)
    for hunt in (2, 3, 4):
        tallies[f"tipoffs_hunt_{hunt}"].add(len(evening.recipients[hunt]))
    tallies["partial_tie_games"].add(
        sum(len(run_winners(s)) > 1 for s in evening.standings) / 4
    )
    counts[evening.outcome.decided_by] += 1


def perfect_player_solves(config: Config) -> bool:
    """A player who never misses, with no prizes and no free looks, holds every proof."""
    looks = config["economy"]["starting_budget"] // config["economy"]["lookup_cost"]
    needs = card_needs(config["case"]["proof_looks"])
    return best_cards(frozenset(), looks, needs) == CARDS


def measure(
    config: Config, count: int, evenings: int, detail: bool = True
) -> dict[str, Any]:
    check_config(config)
    seed = config["run"]["seed"]
    no_finale = with_overrides(
        config, {"economy.prizes": [*config["economy"]["prizes"][:3], 0]}
    )
    no_tipoffs = with_overrides(config, {"economy.tipoff.enabled": False})
    ace = with_overrides(config, {"players.profile": "ace_detective"})
    ace_plain = with_overrides(no_tipoffs, {"players.profile": "ace_detective"})
    tallies: defaultdict[str, Tally] = defaultdict(Tally)
    counts: Counter = Counter()
    gaps: list[int] = []
    for i in range(evenings):
        luck = luck_for(seed, i)
        base = play(config, count, luck)
        if detail:
            observe(config, base, tallies, counts)
        else:
            names = [p.name for p in base.players]
            leader = game_leader(base.standings, names)
            if leader is not None:
                tallies["leader_wins"].add(credit(base.winners, leader))
            for name in trailing(base, "sweep"):
                tallies["trailing_can"].add(can_win(config, base, name, "sweep"))
                tallies["trailing_wins"].add(credit(base.winners, name))
        received = [p.received for p in base.players]
        gaps.append(max(received) - min(received))

        won = credit(base.winners, "p0")
        first = credit(play(config, count, luck, "first").winners, "p0")
        last = credit(play(config, count, luck, "last").winners, "p0")
        tallies["throw_gain"].add(last - won)
        tallies["win_first_gain"].add(first - last)
        tallies["finale_changes"].add(
            set(play(no_finale, count, luck).winners) != set(base.winners)
        )
        tallies["ace_wins"].add(credit(play(ace, count, luck).winners, "p0"))
        if detail:
            tallies["ace_wins_no_tipoffs"].add(
                credit(play(ace_plain, count, luck).winners, "p0")
            )
            tallies["tipoffs_change_winner"].add(
                set(play(no_tipoffs, count, luck).winners) != set(base.winners)
            )
    out: dict[str, Any] = {key: t.summary() for key, t in tallies.items()}
    out["solvable"] = {
        "value": 1.0 if perfect_player_solves(config) else 0.0,
        "ci": 0.0,
        "n": 1,
    }
    gaps.sort()
    out["budget_gap"] = {
        "median": statistics.median(gaps),
        "p95": gaps[int(0.95 * (len(gaps) - 1))],
        "max": gaps[-1],
    }
    if detail:
        out["decided_by"] = {k: v / evenings for k, v in sorted(counts.items())}
    return out


def judge(bar: Mapping[str, Any], count: int, result: Mapping[str, Any]) -> bool | None:
    value = (result.get(bar["metric"]) or {}).get("value")
    if value is None:
        return None
    limit = bar["by_players"][str(count)]
    op = bar["op"]
    if op == "<":
        return value <= limit if count in bar.get("inclusive_at", ()) else value < limit
    return value <= limit if op == "<=" else value >= limit


def _job(args: tuple[Config, int, int, bool]) -> dict[str, Any]:
    return measure(*args)


def run_jobs(
    jobs: Mapping[Any, tuple[Config, int, int, bool]], workers: int
) -> dict[Any, dict[str, Any]]:
    keys = list(jobs)
    if workers <= 1:
        return {key: _job(jobs[key]) for key in keys}
    with ProcessPoolExecutor(max_workers=workers) as pool:
        return dict(zip(keys, pool.map(_job, [jobs[key] for key in keys])))


def grid_configs(
    base: Config, grid: Mapping[str, Any]
) -> tuple[list[tuple[str, Config]], list[Config]]:
    """One-at-a-time variants, and random combinations of every guess."""
    singles = [
        (f"{field}={value}", with_overrides(base, {field: value}))
        for field, values in grid["one_at_a_time"].items()
        for value in values
    ]
    rng = random.Random(base["run"]["seed"])
    combos = []
    while len(combos) < grid["combinations"]:
        overrides: dict[str, Any] = {}
        for field, (low, high) in grid["random"].items():
            if isinstance(low, bool):
                overrides[field] = rng.random() < 0.5
            elif isinstance(low, int) and isinstance(high, int):
                overrides[field] = rng.randint(low, high)
            else:
                overrides[field] = round(rng.uniform(low, high), 3)
        combos.append(with_overrides(base, overrides))
    return singles, combos


def pct(summary: Mapping[str, Any] | None, signed: bool = False) -> str:
    if not summary or summary.get("value") is None:
        return "n/a"
    value, ci = 100 * summary["value"], 100 * summary["ci"]
    sign = "+" if signed and value >= 0 else ""
    return f"{sign}{value:.1f} ±{ci:.1f}"


def render(results: Mapping[str, Any], presets: Mapping[str, Any]) -> str:
    bars = presets["bars"]
    signed = {"throw_gain", "win_first_gain"}
    lines = ["## Options against the bars (middle case)", ""]
    header = ["Option", "Players", *[f"{b['id']}. {b['label']}" for b in bars]]
    lines.append("| " + " | ".join(header) + " |")
    lines.append("|" + "---|" * len(header))
    for row in results["options"]:
        cells = [f"{row['id']} {row['label']}", str(row["players"])]
        for bar in bars:
            verdict = judge(bar, row["players"], row["result"])
            mark = {True: "pass", False: "FAIL", None: "n/a"}[verdict]
            text = pct(row["result"].get(bar["metric"]), bar["metric"] in signed)
            cells.append(f"{text} {mark}")
        lines.append("| " + " | ".join(cells) + " |")
    lines += ["", "## Other measures (middle case)", ""]
    extras = [
        ("solves", "Player solves"),
        ("several_solve", "Two or more solve"),
        ("leader_and_other_solve", "Leader and another both solve"),
        ("ends_shared", "Ends with a shared win"),
        ("zero_win_solves", "No-win player solves"),
        (
            "leader_wins_when_solving_with_others",
            "Leader wins if they and another solve",
        ),
        ("trailing_can_halfway", "Last can win, halfway"),
        ("trailing_wins_halfway", "Last wins, halfway"),
        ("decided_before_sweep", "Decided before sweep"),
        ("tipoffs_hunt_2", "Free looks given before hunt 2 (players x100)"),
        ("tipoffs_hunt_3", "Free looks given before hunt 3 (players x100)"),
        ("tipoffs_hunt_4", "Free looks given before the last hunt (players x100)"),
        ("tipoffs_change_winner", "Catch-up changes the winner"),
        ("ace_wins_no_tipoffs", "Best detective wins, no catch-up"),
        ("partial_tie_games", "Games with a partial tie for first"),
    ]
    for row in results["options"]:
        result = row["result"]
        parts = [f"{label} {pct(result.get(key))}" for key, label in extras]
        gap = result["budget_gap"]
        parts.append(
            f"budget gap at the last hunt: median {gap['median']}, p95 {gap['p95']}, max {gap['max']}"
        )
        decided = ", ".join(
            f"{k} {100 * v:.1f}" for k, v in result["decided_by"].items()
        )
        lines.append(
            f"- {row['id']} at {row['players']}: {'; '.join(parts)}; decided by: {decided}"
        )
    lines += ["", "## Mini-game leader wins the case, by difficulty", ""]
    lines.append(
        "| Option | Case | Players | Player solves | Leader wins | Last wins | Best detective wins |"
    )
    lines.append("|---|---|---|---|---|---|---|")
    for row in results["curve"]:
        r = row["result"]
        lines.append(
            f"| {row['id']} | {row['difficulty']} | {row['players']} | {pct(r.get('solves'))} "
            f"| {pct(r.get('leader_wins'))} | {pct(r.get('trailing_wins'))} | {pct(r.get('ace_wins'))} |"
        )
    for grid in results.get("grid", []):
        lines += [
            "",
            f"## Sensitivity, option {grid['id']}, {grid['players']} players",
            "",
        ]
        lines.append(
            f"Share of {grid['combinations']} random combinations where each bar passes:"
        )
        for bar_id, share in grid["pass_share"].items():
            lines.append(f"- bar {bar_id}: {100 * share:.0f}%")
        lines.append("One guess at a time:")
        for label, failed in grid["singles"].items():
            lines.append(f"- {label}: fails {failed if failed else 'none'}")
    return "\n".join(lines) + "\n"


def run_all(
    presets: Mapping[str, Any],
    base: Config,
    evenings: int,
    workers: int,
    with_grid: bool,
) -> dict[str, Any]:
    counts = presets["player_counts"]
    options = {o["id"]: o for o in presets["options"]}
    configs = {key: with_overrides(base, o["set"]) for key, o in options.items()}
    jobs: dict[Any, tuple[Config, int, int, bool]] = {}
    for key, config in configs.items():
        for n in counts:
            jobs["option", key, n] = (config, n, evenings, True)
    for key in presets["curve_options"]:
        for difficulty in presets["difficulties"]:
            if not difficulty["set"]:
                continue
            config = with_overrides(configs[key], difficulty["set"])
            for n in counts:
                jobs["curve", key, difficulty["label"], n] = (config, n, evenings, True)
    grid = presets["grid"]
    grid_plan: dict[str, tuple[list[tuple[str, Config]], list[Config]]] = {}
    if with_grid:
        for key in grid["options"]:
            grid_plan[key] = grid_configs(configs[key], grid)
            singles, combos = grid_plan[key]
            for n in counts:
                for i, (_, config) in enumerate(singles):
                    jobs["single", key, n, i] = (config, n, grid["evenings"], False)
                for i, config in enumerate(combos):
                    jobs["combo", key, n, i] = (config, n, grid["evenings"], False)
    done = run_jobs(jobs, workers)

    results: dict[str, Any] = {
        "evenings": evenings,
        "options": [],
        "curve": [],
        "grid": [],
    }
    for key, option in options.items():
        for n in counts:
            results["options"].append(
                {
                    "id": key,
                    "label": option["label"],
                    "players": n,
                    "result": done["option", key, n],
                }
            )
    for key in presets["curve_options"]:
        for difficulty in presets["difficulties"]:
            for n in counts:
                job = (
                    ("curve", key, difficulty["label"], n)
                    if difficulty["set"]
                    else ("option", key, n)
                )
                results["curve"].append(
                    {
                        "id": key,
                        "difficulty": difficulty["label"],
                        "players": n,
                        "result": done[job],
                    }
                )
    bars = presets["bars"]
    for key, (singles, combos) in grid_plan.items():
        for n in counts:
            passed = {str(b["id"]): 0 for b in bars}
            for i in range(len(combos)):
                for bar in bars:
                    passed[str(bar["id"])] += bool(
                        judge(bar, n, done["combo", key, n, i])
                    )
            results["grid"].append(
                {
                    "id": key,
                    "players": n,
                    "combinations": len(combos),
                    "pass_share": {k: v / len(combos) for k, v in passed.items()},
                    "singles": {
                        label: [
                            b["id"]
                            for b in bars
                            if judge(b, n, done["single", key, n, i]) is False
                        ]
                        for i, (label, _) in enumerate(singles)
                    },
                }
            )
    return results


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--presets", type=Path, required=True)
    parser.add_argument(
        "--arc", type=Path, help="read the budget and reward amounts from this arc file"
    )
    parser.add_argument(
        "--evenings", type=int, help="evenings per option and player count"
    )
    parser.add_argument(
        "--grid", action="store_true", help="also run the sensitivity grid"
    )
    parser.add_argument("--jobs", type=int, default=8, help="worker processes")
    parser.add_argument("--json", type=Path, help="also write the full results here")
    args = parser.parse_args(argv)

    presets = json.loads(args.presets.read_text(encoding="utf-8"))
    base = presets["defaults"]
    if args.arc:
        base = with_arc(base, args.arc)
    started = time.perf_counter()
    results = run_all(
        presets, base, args.evenings or base["run"]["evenings"], args.jobs, args.grid
    )
    if args.json:
        args.json.write_text(json.dumps(results, indent=1), encoding="utf-8")
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    print(render(results, presets))
    print(f"Runtime: {time.perf_counter() - started:.0f} s with {args.jobs} workers")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
