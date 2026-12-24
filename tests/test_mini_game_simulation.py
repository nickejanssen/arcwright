"""Pretend players for every mini-game in the case 1a lineup (AW-450)."""

from __future__ import annotations

import asyncio
import json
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
    assert len(bar["tie_run"]["standings"][0]) >= 2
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


def test_time_spent_unable_to_press_counts_as_waiting():
    # Frozen for the whole step, then free part way through, then free already.
    assert simulation.wait_through(0, 0, 5000, 1000, 3000) == (2000, 2000)
    assert simulation.wait_through(2000, 2000, 4000, 3000, 9000) == (0, 3000)
    assert simulation.wait_through(0, 3000, 100, 200, 900) == (0, 3000)
    assert simulation.wait_through(400, 400, None, 0, 1000) == (1400, 1400)


@pytest.mark.parametrize("game", ["search-and-find", "lock-race"])
def test_the_count_in_is_a_wait(game):
    waits = simulate(game, 2)["bar"]["idle_players"]["longest_wait_seconds"]
    assert min(waits.values()) >= 3.0


def test_a_freeze_longer_than_the_thinking_time_is_waited_out(tmp_path):
    package = tmp_path / "search-and-find"
    shutil.copytree(GAMES / "search-and-find", package)
    rules = package / "definitions" / "0.2.0.json"
    definition = json.loads(rules.read_text(encoding="utf-8"))
    definition["rules"]["freeze_ms"] = 10000
    rules.write_text(json.dumps(definition), encoding="utf-8")
    # Every tap misses, so every next tap is planned while still frozen.
    driver = package / "pretend_player.py"
    source = driver.read_text(encoding="utf-8")
    assert "MISS_CHANCE = 0.1" in source
    driver.write_text(
        source.replace("MISS_CHANCE = 0.1", "MISS_CHANCE = 1.0"), encoding="utf-8"
    )
    report = asyncio.run(simulation.simulate(package, 2))
    assert report["status"] == "timed_out"
    waits = report["bar"]["idle_players"]["longest_wait_seconds"]
    assert min(waits.values()) >= 10.0


def test_an_empty_result_is_not_a_tie_for_first():
    assert simulation.shared_first([]) is False
    assert simulation.shared_first([["a"], ["b"]]) is False
    assert simulation.shared_first([["a", "b"]]) is True


def test_a_short_run_does_not_prove_the_time_bar():
    total = simulate("lock-race", 2)["bar"]["total_time"]
    assert (total["over_limit"], total["verdict"]) == (False, "unverified")


def test_alibi_hour_says_it_may_run_long():
    assert "D-215" in simulate("alibi-hour", 2)["bar"]["total_time"]["note"]


def test_running_a_packages_own_python_is_said_first(capsys):
    simulate("lock-race", 2)
    assert "only simulate packages you trust" in capsys.readouterr().err


def test_an_older_quiz_package_still_simulates(tmp_path, capsys):
    package = tmp_path / "battle-of-wits"
    shutil.copytree(GAMES / "battle-of-wits", package)
    assert not (package / "pretend_player.py").exists()
    report = asyncio.run(simulation.simulate(package, 2))
    assert report["status"] == "completed"
    assert "trust" not in capsys.readouterr().err


def test_a_package_without_a_pretend_player_is_refused(tmp_path):
    package = tmp_path / "lock-race"
    shutil.copytree(GAMES / "lock-race", package)
    (package / "pretend_player.py").unlink()
    with pytest.raises(simulation.room.NotPlayable, match="no pretend_player.py"):
        asyncio.run(simulation.simulate(package, 2))
