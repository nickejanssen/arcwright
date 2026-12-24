"""Pretend players for every mini-game in the case 1a lineup (AW-450)."""

from __future__ import annotations

import asyncio
import shutil
from pathlib import Path

import pytest

from scripts import mini_game_simulation as simulation

GAMES = Path(__file__).resolve().parents[1] / "nightcap" / "mini_games"


@pytest.fixture(autouse=True)
def one_measured_round(monkeypatch):
    monkeypatch.setattr(simulation, "ROUNDS", 1)


def simulate(game: str, players: int) -> dict:
    return asyncio.run(simulation.simulate(GAMES / game, players))


@pytest.mark.parametrize("players", [2, 3, 4])
@pytest.mark.parametrize(
    "game", ["search-and-find", "alibi-hour", "lock-race", "battle-of-wits"]
)
def test_every_lineup_game_plays_and_can_tie(game, players):
    report = simulate(game, players)
    assert report["simulated"] is True
    assert report["counts_as_playtest"] is False
    assert report["accepted_submissions"] >= players
    bar = report["bar"]
    assert bar["total_time"]["longest_seconds"] > 0
    assert bar["total_time"]["limit_seconds"] == 150
    assert list(bar["idle_players"]["longest_wait_seconds"]) == report["players"]
    assert bar["idle_players"]["never_acted"] == []
    assert sum(bar["winners"].values()) == 1
    assert bar["tie_run"]["tie_for_first"] is True
    assert bar["tie_run"]["status"] in ("completed", "timed_out")


# Captured from main at 4dd4cd62, before AW-450. Ties are sets: their order
# follows random seat IDs.
BEFORE = {
    1: ([{1}], 4, 77),
    2: ([{2}, {1}], 4, 41),
    4: ([{4}, {2}, {1, 3}], 24, 118),
}


@pytest.mark.parametrize("players", sorted(BEFORE))
def test_the_battle_of_wits_report_is_what_it_was(players):
    report = simulate("battle-of-wits", players)
    standings, accepted, seconds = BEFORE[players]
    named = [{f"Pretend player {seat}" for seat in rank} for rank in standings]
    old = {key: value for key, value in report.items() if key != "bar"}
    old["standings"] = [set(rank) for rank in old["standings"]]
    assert old == {
        "minigame": "battle-of-wits",
        "simulated": True,
        "counts_as_playtest": False,
        "status": "completed",
        "players": [f"Pretend player {n}" for n in range(1, players + 1)],
        "standings": named,
        "accepted_submissions": accepted,
        "simulated_seconds": seconds,
    }


def test_a_package_without_a_pretend_player_is_refused(tmp_path):
    package = tmp_path / "lock-race"
    shutil.copytree(GAMES / "lock-race", package)
    (package / "pretend_player.py").unlink()
    with pytest.raises(simulation.room.NotPlayable, match="no pretend_player.py"):
        asyncio.run(simulation.simulate(package, 2))
