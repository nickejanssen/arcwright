"""Collision check (AW-462, package E4): players tap as a mini-game is ended.

Four players tap in a Lock Race, one of them sent twice as a phone does when it
retries, while something else ends the race at the same moment, each on its own
Postgres connection:

    move on   the host presses Move on
    clock     the race's own time runs out and the tick ends it
    command   the host's "resolve" command and Move on arrive together
    taps      nothing ends it: the control, which must always pass

The taps and the ending start a few ms apart, a different few each try, so the
tries cover every order. SQLite ignores row locks, so it cannot show this fault.
Every try is its own game, so several run side by side.
It makes its own database on the server in ``DATABASE_URL`` and drops it after:

    DATABASE_URL=postgresql+asyncpg://... python scripts/tap_collision_check.py

It exits 1 on a database error, a tap that was accepted but not saved, a tap
counted twice or not at all, or a race that did not end.
"""

from __future__ import annotations

import argparse
import asyncio
import os
import random
import subprocess
import sys
import time
from collections import Counter
from contextlib import ExitStack
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch
from uuid import UUID, uuid4

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from sqlalchemy import select  # noqa: E402
from sqlalchemy.ext.asyncio import (  # noqa: E402
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from engine.db.orm import Account, MiniGameRun, MiniGameSubmission  # noqa: E402
from engine.events.bus import SessionEventBus  # noqa: E402
from engine.mini_games.plugins import default_registry  # noqa: E402
from engine.mini_games.runtime import (  # noqa: E402
    MiniGameRuntime,
    MiniGameRuntimeError,
)
from engine.session import phases  # noqa: E402
from engine.session.service import SessionService  # noqa: E402
from engine.tests.rounds_support import phased_arc  # noqa: E402
from scripts.lock_race_load_check import admin, percentile  # noqa: E402

PLAYERS = 4
SPREAD_MS = 40
MODES = ("move on", "clock", "command", "taps")
Factory = async_sessionmaker[AsyncSession]


def race_arc():
    """A game that opens on a Lock Race."""
    return phased_arc(
        case_path=None,
        phases={"opening": [{"kind": "mini_game", "seconds": 600}]},
        mini_games={
            "opening": [
                {"binding_id": "race", "game_id": "lock-race", "version": "0.1.0"}
            ]
        },
        mini_game_root="nightcap/mini_games",
    )


def runtime(db: AsyncSession, now: datetime) -> MiniGameRuntime:
    return MiniGameRuntime(db, SessionEventBus(), default_registry(), clock=lambda: now)


async def open_race(
    factory: Factory, arc_id: str, account_id: UUID, now: datetime
) -> tuple[UUID, UUID, datetime, list[tuple[UUID, UUID]]]:
    service = SessionService()
    async with factory() as db:
        created, _ = await service.create_session(
            db, arc_id=arc_id, host_account_id=account_id
        )
        seats = []
        for _ in range(PLAYERS):
            seat, _ = await service.add_player(db, created.session_id)
            seats.append((seat.participant_id, seat.character_id))
        await service.start_session(db, created.session_id)
        await phases.tick(db, created.session_id, now)
        run = await runtime(db, now).get_active_run(created.session_id)
        assert run is not None and run.status == "active", "the race did not start"
        await db.commit()
        return created.session_id, run.run_id, run.deadline, seats


async def one_try(
    factory: Factory, arc_id: str, account_id: UUID, mode: str, rng: random.Random
) -> tuple[Counter, list[str], float]:
    began = datetime.now(timezone.utc)
    session_id, run_id, deadline, seats = await open_race(
        factory, arc_id, account_id, began
    )
    tap_at = began + timedelta(seconds=10)
    end_at = deadline + timedelta(seconds=1) if mode == "clock" else tap_at
    faults: list[str] = []
    seen: Counter = Counter()
    accepted: set[str] = set()

    async def tap(name: str, seat: tuple[UUID, UUID], delay: float) -> None:
        await asyncio.sleep(delay)
        try:
            async with factory() as db:
                # The route reads the run before it hands the tap over.
                await db.execute(
                    select(MiniGameRun).where(MiniGameRun.run_id == run_id)
                )
                saved = await runtime(db, tap_at).submit_action(
                    run_id,
                    name,
                    seat[1],
                    {"tap": True, "at_ms": 10_000},
                    participant_id=seat[0],
                    received_at=tap_at,
                )
                took = saved.is_accepted
                await db.commit()
            seen["accepted" if took else "refused"] += 1
            if took:
                accepted.add(name)
        except MiniGameRuntimeError:
            seen["refused"] += 1  # the race was already over: a clean "no"
        except Exception as exc:
            seen["errors"] += 1
            faults.append(f"tap: {type(exc).__name__}: {str(exc).splitlines()[0]}")

    waited = 0.0

    async def end(delay: float) -> None:
        nonlocal waited
        await asyncio.sleep(delay)
        start = time.perf_counter()
        try:
            async with factory() as db:
                if mode == "clock":
                    await phases.tick(db, session_id, end_at)
                else:
                    await phases.host_move_on(db, session_id, end_at)
                await db.commit()
        except Exception as exc:
            seen["errors"] += 1
            faults.append(f"end: {type(exc).__name__}: {str(exc).splitlines()[0]}")
        waited = (time.perf_counter() - start) * 1000

    async def command(delay: float) -> None:
        await asyncio.sleep(delay)
        try:
            async with factory() as db:
                await db.execute(
                    select(MiniGameRun).where(MiniGameRun.run_id == run_id)
                )
                await runtime(db, tap_at).resolve_run(run_id)
                await db.commit()
        except MiniGameRuntimeError as exc:
            if "revision conflict" in str(exc):
                seen["errors"] += 1
                faults.append(f"command: {exc}")
        except Exception as exc:
            seen["errors"] += 1
            faults.append(f"command: {type(exc).__name__}: {str(exc).splitlines()[0]}")

    def soon() -> float:
        return rng.uniform(0, SPREAD_MS) / 1000

    jobs = [tap(f"tap-{i}", seat, soon()) for i, seat in enumerate(seats)]
    jobs.append(tap("tap-0", seats[0], soon()))
    if mode != "taps":
        jobs.append(end(soon()))
    if mode == "command":
        jobs.append(command(soon()))
    await asyncio.gather(*jobs)

    async with factory() as db:
        run = await db.get(MiniGameRun, run_id)
        assert run is not None
        rows = await db.execute(
            select(MiniGameSubmission.submission_id).where(
                MiniGameSubmission.run_id == run_id,
                MiniGameSubmission.is_accepted.is_(True),
            )
        )
        saved_names = list(rows.scalars())
        state = run.clue_unlock_record["runtime_state"]
        counted = sum(state["hits"].values()) + sum(state["misses"].values())
        phase = await phases.current_phase(db, session_id)
    if sorted(saved_names) != sorted(accepted):
        faults.append(f"told accepted {sorted(accepted)}, saved {sorted(saved_names)}")
    if counted != len(accepted):
        faults.append(f"{len(accepted)} taps accepted, the race counted {counted}")
    if mode == "taps":
        return seen, faults, waited
    if run.status not in ("completed", "timed_out", "cancelled"):
        faults.append(f"the race is still {run.status}")
    if phase is None or (phase.beat_id, phase.entry) == ("opening", 1):
        if phase is None or phase.status == "running":
            faults.append("the game did not move on")
    return seen, faults, waited


async def run_checks(
    database_url: str, modes: list[str], tries: int, seed: int, at_once: int
) -> bool:
    engine = create_async_engine(database_url, pool_size=at_once * 7)
    factory = async_sessionmaker(engine, expire_on_commit=False)
    arc = race_arc()
    account_id = uuid4()
    async with factory() as db:
        db.add(Account(account_id=account_id, firebase_uid=f"check-{account_id}"))
        await db.commit()
    good = True
    rng = random.Random(seed)
    with ExitStack() as stack:
        for module in ("service", "phases", "choices", "closing"):
            stack.enter_context(
                patch(f"engine.session.{module}.load_arc_definition", lambda _id: arc)
            )
        for mode in modes:
            totals: Counter = Counter()
            faults: Counter = Counter()
            bad = 0
            waits = []
            start = time.perf_counter()
            turn = asyncio.Semaphore(at_once)

            async def take_turn():
                async with turn:
                    return await one_try(factory, arc.arc_id, account_id, mode, rng)

            for seen, found, waited in await asyncio.gather(
                *(take_turn() for _ in range(tries))
            ):
                totals += seen
                faults.update(found)
                bad += bool(found)
                waits.append(waited)
            good = good and not bad
            print(
                f"{mode:<8} tries {tries}, bad {bad}, taps accepted "
                f"{totals['accepted']}, refused {totals['refused']}, "
                f"errors {totals['errors']}, "
                f"{time.perf_counter() - start:.0f} s"
            )
            if mode != "taps":
                print(
                    f"    the ending took {percentile(waits, 0.5):.0f} ms (middle), "
                    f"{percentile(waits, 0.95):.0f} (95th), {max(waits):.0f} (worst, "
                    f"try {waits.index(max(waits)) + 1})"
                )
            for text, count in faults.most_common(5):
                print(f"    {count} x {text[:200]}")
    await engine.dispose()
    return good


def main(modes: list[str], tries: int, seed: int, at_once: int) -> int:
    server_url = os.environ["DATABASE_URL"]
    name = f"tap_collision_{os.getpid()}"
    database_url = f"{server_url.rsplit('/', 1)[0]}/{name}"
    asyncio.run(admin(server_url, f'CREATE DATABASE "{name}"'))
    try:
        # Only how soon Postgres reports a deadlock (1 s by default), so that a
        # failing check is quick too. It changes nothing about when one happens.
        asyncio.run(
            admin(server_url, f'ALTER DATABASE "{name}" SET deadlock_timeout = 100')
        )
        subprocess.run(
            [sys.executable, "-m", "alembic", "upgrade", "head"],
            cwd=ROOT,
            env={**os.environ, "DATABASE_URL": database_url},
            check=True,
            capture_output=True,
        )
        return (
            0
            if asyncio.run(run_checks(database_url, modes, tries, seed, at_once))
            else 1
        )
    finally:
        asyncio.run(admin(server_url, f'DROP DATABASE "{name}" WITH (FORCE)'))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--tries", type=int, default=50, help="tries of each kind")
    parser.add_argument("--seed", type=int, default=462)
    parser.add_argument("--mode", nargs="+", choices=MODES, default=list(MODES))
    parser.add_argument(
        "--at-once",
        type=int,
        default=6,
        help="games side by side, seven connections each; use 1 to time an ending",
    )
    args = parser.parse_args()
    sys.exit(main(args.mode, args.tries, args.seed, args.at_once))
