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
from engine.tests.test_battle_of_wits import START, aware, db, runtime, view
from scripts.play_battle_of_wits import PACKAGE as ROOM_PACKAGE

REPO = Path(__file__).resolve().parents[1]
LIVE = REPO / "nightcap/mini_games/battle-of-wits"
# Shared fixtures, named here so they count as used.
__all__ = ["db", "no_model_calls", "registered"]


def questions() -> list[dict]:
    definition = load_mini_game_package(LIVE).definition
    path = LIVE / definition.authored_content["server_content_path"]
    return json.loads(path.read_text(encoding="utf-8"))["questions"]


def longest_quiz_seconds() -> int:
    rules = load_mini_game_package(LIVE).definition.rules
    stage = max(rules["choice_seconds"], rules["sort_seconds"])
    return rules["max_questions"] * (
        rules["countdown_seconds"] + stage + rules["reveal_seconds"]
    )


async def play_to_the_end(db, seated, game_number: int = 0):
    """Seat 0 always answers right and nobody else answers."""
    snapshot = await resolve_mini_game_package_snapshot(
        db, session_id=seated.session_id, package_path=LIVE, quality_tier="low"
    )
    now = START + timedelta(hours=game_number)
    run = await runtime(db, now).create_run(seated.session_id, snapshot)
    await runtime(db, now).start_run(run.run_id)
    shown = []
    while run.status == "active":
        stage = view(run)["stage"]
        if stage["phase"] == "question":
            shown.append(stage["prompt"])
            question = next(q for q in questions() if q["prompt"] == stage["prompt"])
            payload = {"action": question["kind"], "question_index": stage["index"]}
            if question["kind"] == "choice":
                payload["option_id"] = question["answer"][0]
            else:
                payload["order"] = question["answer"]
            # Answers open when the countdown ends.
            countdown = load_mini_game_package(LIVE).definition.rules
            now += timedelta(seconds=countdown["countdown_seconds"])
            result = await runtime(db, now).submit_action(
                run.run_id,
                f"{game_number}-{stage['index']}",
                seated.characters[0],
                payload,
            )
            assert result.is_accepted
        now = aware(run.deadline) + timedelta(milliseconds=1)
        await runtime(db, now).check_timeout(run.run_id)
    return run, shown


@pytest.mark.asyncio
@pytest.mark.parametrize("players", [1, 2, 4, 8])
async def test_live_package_reaches_a_winner(db, registered, players, no_model_calls):
    arc = phased_arc()
    registered(arc)
    seated = await seat_session(db, arc, players=players, start=False)
    run, shown = await play_to_the_end(db, seated)
    assert run.status == "completed"
    assert run.outcome["standing"][0] == [str(seated.participants[0])]
    rules = load_mini_game_package(LIVE).definition.rules
    limit = min(rules["max_questions"], len(questions()))
    # Alone there is nobody to outlast; otherwise the others run out of lives.
    assert len(shown) == (limit if players == 1 else min(rules["lives"], limit))


@pytest.mark.asyncio
async def test_a_second_live_quiz_starts_with_unasked_questions(
    db, registered, no_model_calls
):
    arc = phased_arc()
    registered(arc)
    seated = await seat_session(db, arc, players=2, start=False)
    _, first = await play_to_the_end(db, seated)
    _, second = await play_to_the_end(db, seated, game_number=1)
    unasked = [q["prompt"] for q in questions() if q["prompt"] not in first]
    assert second[: len(unasked)] == unasked[: len(second)]


def test_live_prompts_are_all_different():
    # A repeat is recognised by its kind and prompt.
    seen = [(q["kind"], q["prompt"]) for q in questions()]
    assert len(seen) == len(set(seen))


def test_live_time_limit_covers_the_longest_quiz():
    definition = load_mini_game_package(LIVE).definition
    assert longest_quiz_seconds() <= definition.duration_seconds


def test_story_cap_is_far_above_the_longest_live_quiz():
    # The story's limit is a last resort. A stuck quiz is caught by the stall
    # backstop, so the limit must never be what ends a healthy one.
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
    assert limits and min(limits) >= 1.5 * longest_quiz_seconds()


def test_story_holds_the_live_result_on_screen():
    definition = load_mini_game_package(LIVE).definition
    arc = load_arc_definition("nightcap-agency-race-1a")
    assert arc is not None
    phases = [
        phase
        for beat in arc.beats
        if any(b.game_id == definition.game_id for b in beat.mini_games or [])
        for phase in beat.phases or []
        if phase.kind.value == "mini_game"
    ]
    assert phases and all(
        phase.result_public and phase.result_hold_seconds for phase in phases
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
