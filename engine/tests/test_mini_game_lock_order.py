"""Everything that changes a mini-game run holds the session, then the run
(AW-462, package E4).

SQLite ignores row locks, so these tests read the order the runtime asks for
them in. ``scripts/tap_collision_check.py`` runs the real collision on Postgres.
"""

from __future__ import annotations

from collections.abc import AsyncIterator, Awaitable, Callable
from typing import Any
from uuid import UUID

import pytest
import pytest_asyncio
from sqlalchemy import event
from sqlalchemy.dialects import postgresql
from sqlalchemy.ext.asyncio import AsyncSession

from engine.db.testing import make_sqlite_session_factory
from engine.events.bus import SessionEventBus
from engine.mini_games.resolver import ResolvedMiniGameSnapshot
from engine.mini_games.runtime import MiniGameRuntime
from engine.session.phases import tick
from engine.tests.rounds_support import (
    MINI_GAME_DURATION,
    Seated,
    at,
    phased_arc,
    reach_phase,
    registered,
    seat_session,
    timer_race_registry,
)

__all__ = ["registered"]


@pytest_asyncio.fixture()
async def db() -> AsyncIterator[AsyncSession]:
    engine, factory = await make_sqlite_session_factory()
    async with factory() as session:
        yield session
    await engine.dispose()


def _runtime(db: AsyncSession, seconds: float) -> MiniGameRuntime:
    return MiniGameRuntime(
        db, SessionEventBus(), timer_race_registry(), clock=lambda: at(seconds)
    )


Change = Callable[[AsyncSession, UUID, Seated], Awaitable[Any]]


async def _start(db: AsyncSession, run_id: UUID, seated: Seated) -> Any:
    return await _runtime(db, 101).start_run(run_id)


async def _tap(db: AsyncSession, run_id: UUID, seated: Seated) -> Any:
    return await _runtime(db, 101).submit_action(
        run_id, "tap", seated.characters[0], {"done": True}
    )


async def _timeout(db: AsyncSession, run_id: UUID, seated: Seated) -> Any:
    return await _runtime(db, 101 + MINI_GAME_DURATION).check_timeout(run_id)


async def _cancel(db: AsyncSession, run_id: UUID, seated: Seated) -> Any:
    return await _runtime(db, 101).cancel_run(run_id)


async def _resolve(db: AsyncSession, run_id: UUID, seated: Seated) -> Any:
    return await _runtime(db, 101).resolve_run(run_id)


async def _pause(db: AsyncSession, run_id: UUID, seated: Seated) -> Any:
    return await _runtime(db, 101).pause_run(run_id)


async def _resume(db: AsyncSession, run_id: UUID, seated: Seated) -> Any:
    return await _runtime(db, 102).resume_run(run_id)


async def _release(db: AsyncSession, run_id: UUID, seated: Seated) -> Any:
    return await _runtime(db, 101).override_clue_release(
        run_id, [], host_participant_id=seated.participants[0]
    )


@pytest.mark.parametrize(
    "change", [_start, _tap, _timeout, _cancel, _resolve, _pause, _resume, _release]
)
async def test_a_change_holds_the_session_and_then_the_run(
    db: AsyncSession, registered: Callable[..., None], change: Change
) -> None:
    arc = phased_arc()
    registered(arc)
    seated = await seat_session(db, arc)
    await tick(db, seated.session_id, at(0))
    await reach_phase(db, seated, "beat_one", "mini_game", at(100))
    run = await _runtime(db, 100).get_active_run(seated.session_id)
    assert run is not None
    # The state each change starts from, made before anything is noted.
    if change is _resume:
        await _runtime(db, 101).pause_run(run.run_id)
    if change is _start:
        await _runtime(db, 101).cancel_run(run.run_id)
        snapshot = ResolvedMiniGameSnapshot.model_validate(run.definition_snapshot)
        run = await _runtime(db, 101).create_run(seated.session_id, snapshot)

    asked: list[str] = []

    def note(state: Any) -> None:
        sql = str(state.statement.compile(dialect=postgresql.dialect()))
        for table in ("sessions", "mini_game_runs"):
            if f"FROM {table}" in sql and " FOR " in sql:
                asked.append(f"{table} FOR {sql.rsplit(' FOR ', 1)[1].strip()}")
                return
        if state.is_update:
            asked.append("change")

    event.listen(db.sync_session, "do_orm_execute", note)
    await change(db, run.run_id, seated)

    assert asked[:3] == [
        "sessions FOR NO KEY UPDATE",
        "mini_game_runs FOR UPDATE",
        "change",
    ]
