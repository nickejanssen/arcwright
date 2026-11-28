"""What must stay true of the live package, whatever its questions and times are."""

import json
from datetime import timedelta
from pathlib import Path

import pytest

from engine.arc.registry import load_arc_definition
from engine.mini_games.loader import load_mini_game_package
from engine.mini_games.resolver import resolve_mini_game_package_snapshot
from engine.tests.rounds_support import (
    no_model_calls,
    phased_arc,
    registered,
    seat_session,
)
from engine.tests.test_battle_of_wits import START, aware, db, runtime

LIVE = Path(__file__).resolve().parents[1] / "nightcap/mini_games/battle-of-wits"
# Shared fixtures, named here so they count as used.
__all__ = ["db", "no_model_calls", "registered"]


def questions() -> list[dict]:
    definition = load_mini_game_package(LIVE).definition
    path = LIVE / definition.authored_content["server_content_path"]
    return json.loads(path.read_text(encoding="utf-8"))["questions"]


@pytest.mark.asyncio
@pytest.mark.parametrize("players", [1, 2, 4, 8])
async def test_live_package_runs_to_the_end(db, registered, players, no_model_calls):
    arc = phased_arc()
    registered(arc)
    seated = await seat_session(db, arc, players=players, start=False)
    snapshot = await resolve_mini_game_package_snapshot(
        db, session_id=seated.session_id, package_path=LIVE, quality_tier="low"
    )
    game = runtime(db, START)
    run = await game.create_run(seated.session_id, snapshot)
    await game.start_run(run.run_id)
    for _ in range(len(questions()) * 2):
        now = aware(run.deadline) + timedelta(milliseconds=1)
        await runtime(db, now).check_timeout(run.run_id)
    assert run.status == "timed_out"


def test_live_time_limit_covers_every_question():
    definition = load_mini_game_package(LIVE).definition
    needed = sum(
        definition.rules[f"{question['kind']}_seconds"]
        + definition.rules["reveal_seconds"]
        for question in questions()
    )
    assert needed <= definition.duration_seconds


def test_story_phases_are_longer_than_the_live_game():
    definition = load_mini_game_package(LIVE).definition
    arc = load_arc_definition("nightcap-agency-race-1a")
    assert arc is not None
    limits = [
        phase.seconds
        for beat in arc.beats
        if any(b.game_id == definition.game_id for b in beat.mini_games or [])
        for phase in beat.phases or []
        if phase.kind.value == "mini_game"
    ]
    assert limits and min(limits) > definition.duration_seconds
