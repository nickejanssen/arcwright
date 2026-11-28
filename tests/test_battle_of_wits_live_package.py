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
from scripts.play_battle_of_wits import PACKAGE as ROOM_PACKAGE

REPO = Path(__file__).resolve().parents[1]
LIVE = REPO / "nightcap/mini_games/battle-of-wits"
# The server changes stage on its next clock check, so every question can run late.
SPARE_SECONDS_PER_QUESTION = 2
# Shared fixtures, named here so they count as used.
__all__ = ["db", "no_model_calls", "registered"]


def questions() -> list[dict]:
    definition = load_mini_game_package(LIVE).definition
    path = LIVE / definition.authored_content["server_content_path"]
    return json.loads(path.read_text(encoding="utf-8"))["questions"]


def stage_seconds() -> int:
    """Answer and reveal time for every question, added up."""
    rules = load_mini_game_package(LIVE).definition.rules
    return sum(
        rules[f"{question['kind']}_seconds"] + rules["reveal_seconds"]
        for question in questions()
    )


def story_limit() -> int:
    """The shortest time the 1a story gives this game."""
    game_id = load_mini_game_package(LIVE).definition.game_id
    arc = load_arc_definition("nightcap-agency-race-1a")
    assert arc is not None
    limits = [
        phase.seconds
        for beat in arc.beats
        if any(binding.game_id == game_id for binding in beat.mini_games or [])
        for phase in beat.phases or []
        if phase.kind.value == "mini_game"
    ]
    assert limits
    return min(limits)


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
    now = START
    for index, question in enumerate(questions()):
        answer = question["answer"]
        payload = {"action": question["kind"], "question_index": index}
        if question["kind"] == "choice":
            payload["option_id"] = answer[0]
        else:
            payload["order"] = answer
        for seat, character in enumerate(seated.characters):
            result = await runtime(db, now).submit_action(
                run.run_id, f"{index}-{seat}", character, payload
            )
            assert result.is_accepted
        for _ in ("question", "reveal"):
            now = aware(run.deadline) + timedelta(milliseconds=1)
            await runtime(db, now).check_timeout(run.run_id)
    assert run.status == "completed"
    full_marks = 4 * len(questions())
    assert run.outcome["scores"] == dict.fromkeys(
        map(str, seated.characters), full_marks
    )


def test_live_time_limit_covers_every_question():
    definition = load_mini_game_package(LIVE).definition
    assert stage_seconds() <= definition.duration_seconds


def test_story_phases_are_longer_than_the_live_game():
    definition = load_mini_game_package(LIVE).definition
    assert story_limit() > definition.duration_seconds


def test_live_game_leaves_spare_time_under_the_story_limit():
    # The story cancels a game that reaches its limit: no winner and no reward.
    spare = SPARE_SECONDS_PER_QUESTION * len(questions())
    assert stage_seconds() + spare < story_limit(), (
        f"{stage_seconds()} s of questions and reveals plus {spare} s spare "
        f"must be under the story's {story_limit()} s"
    )


def test_story_and_wifi_room_point_at_the_live_package():
    # Other tests swap in the fixed copy, so only this one checks the real paths.
    definition = load_mini_game_package(LIVE).definition
    arc = load_arc_definition("nightcap-agency-race-1a")
    assert arc is not None and arc.mini_game_root
    assert REPO / arc.mini_game_root / definition.game_id == LIVE
    assert {
        binding.version
        for beat in arc.beats
        for binding in beat.mini_games or []
        if binding.game_id == definition.game_id
    } == {definition.version}
    assert ROOM_PACKAGE == LIVE
