"""A run that stops moving is cancelled after twice its step's time (#536).

The founder's rule, 28 November 2026: a quiz that does not complete means
something is wrong, caught at twice the time given to a question.
"""

from collections.abc import Callable
from datetime import timedelta

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from engine.arc.models import ArcDefinition
from engine.mini_games.plugins._battle_of_wits import BattleOfWitsPlugin
from engine.mini_games.resolver import resolve_mini_game_package_snapshot
from engine.mini_games.runtime import MechanicProgress, MechanicStep
from engine.tests.rounds_support import phased_arc, seat_session
from engine.tests.test_battle_of_wits import PACKAGE, START, aware, db, runtime

# Shared fixtures, named here so they count as used.
__all__ = ["db"]

# The fixture's first question gives 12 seconds to answer.
ANSWER_SECONDS = 12
LIMIT = 2 * ANSWER_SECONDS


def after(seconds: float):
    return START + timedelta(seconds=seconds)


@pytest.fixture()
def frozen(monkeypatch):
    """The quiz stops moving: its deadline passes and nothing changes."""

    def nothing(self, snapshot, **_):
        return MechanicProgress()

    monkeypatch.setattr(BattleOfWitsPlugin, "on_deadline_expired", nothing)


async def started(db: AsyncSession, registered: Callable[[ArcDefinition], None]):
    arc = phased_arc()
    registered(arc)
    seated = await seat_session(db, arc, players=2, start=False)
    snapshot = await resolve_mini_game_package_snapshot(
        db, session_id=seated.session_id, package_path=PACKAGE, quality_tier="low"
    )
    run = await runtime(db, START).create_run(seated.session_id, snapshot)
    await runtime(db, START).start_run(run.run_id)
    return run


async def check(db: AsyncSession, run, seconds: float) -> None:
    await runtime(db, after(seconds)).check_timeout(run.run_id)


@pytest.mark.asyncio
async def test_a_frozen_step_is_cancelled_just_after_twice_the_answer_time(
    db, registered, no_model_calls, frozen
):
    run = await started(db, registered)
    await check(db, run, LIMIT)
    assert run.status == "active"
    await check(db, run, LIMIT + 0.1)
    assert run.status == "cancelled"
    assert runtime(db, START).stalled(run)
    assert run.outcome is None


@pytest.mark.asyncio
async def test_a_game_that_only_pushes_its_deadline_forward_is_caught(
    db, registered, no_model_calls, monkeypatch
):
    def postpone(self, snapshot, *, now, **_):
        return MechanicProgress(deadline=now + timedelta(hours=1))

    monkeypatch.setattr(BattleOfWitsPlugin, "on_deadline_expired", postpone)
    run = await started(db, registered)
    await check(db, run, ANSWER_SECONDS + 1)
    assert run.status == "active"
    await check(db, run, LIMIT + 1)
    assert run.status == "cancelled"


@pytest.mark.asyncio
async def test_saving_the_same_step_again_does_not_restart_its_clock(
    db, registered, no_model_calls, monkeypatch
):
    def repeat(self, snapshot, *, now, **_):
        return MechanicProgress(
            deadline=now + timedelta(seconds=1),
            step=MechanicStep("0:question", ANSWER_SECONDS),
        )

    monkeypatch.setattr(BattleOfWitsPlugin, "on_deadline_expired", repeat)
    run = await started(db, registered)
    for seconds in range(ANSWER_SECONDS + 1, LIMIT, 2):
        await check(db, run, seconds)
    assert run.status == "active"
    await check(db, run, LIMIT + 1)
    assert run.status == "cancelled"


@pytest.mark.asyncio
async def test_a_very_late_check_moves_the_game_on_instead(
    db, registered, no_model_calls
):
    run = await started(db, registered)
    await check(db, run, 10_000)
    assert run.status == "active"
    assert not runtime(db, START).stalled(run)


@pytest.mark.asyncio
async def test_a_healthy_quiz_is_never_called_stuck(db, registered, no_model_calls):
    run = await started(db, registered)
    while run.status == "active":
        now = aware(run.deadline) + timedelta(seconds=1)
        await runtime(db, now).check_timeout(run.run_id)
    assert run.status == "timed_out"
    assert not runtime(db, START).stalled(run)


@pytest.mark.asyncio
async def test_paused_time_does_not_count(db, registered, no_model_calls, frozen):
    run = await started(db, registered)
    await runtime(db, after(5)).pause_run(run.run_id)
    await runtime(db, after(1000)).resume_run(run.run_id)
    # 5 seconds of the limit were used before the pause.
    await check(db, run, 1000 + LIMIT - 5)
    assert run.status == "active"
    await check(db, run, 1000 + LIMIT - 5 + 0.1)
    assert run.status == "cancelled"


@pytest.mark.asyncio
async def test_a_game_that_reports_no_step_is_left_alone(
    db, registered, no_model_calls, frozen
):
    run = await started(db, registered)
    run.clue_unlock_record = {
        key: value for key, value in run.clue_unlock_record.items() if key != "step"
    }
    await db.flush()
    await check(db, run, 10_000)
    assert run.status == "active"
