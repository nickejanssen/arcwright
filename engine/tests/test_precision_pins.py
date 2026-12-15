"""Steady Hands: three pins after a count-in, each faster with a narrower gold.

Uses the Steady Hands package's own rules, so a change to them is played here.
"""

from __future__ import annotations

import json
from collections.abc import AsyncIterator
from datetime import timedelta
from pathlib import Path
from typing import Any
from uuid import uuid4

import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import AsyncSession

from engine.db.testing import make_sqlite_session_factory
from engine.events.bus import SessionEventBus
from engine.mini_games.plugins import default_registry
from engine.mini_games.plugins._precision_tap import (
    PrecisionTapPlugin,
    pin_miss,
    pin_position,
    pin_windows,
)
from engine.mini_games.runtime import MiniGameRuntime, RunStateError
from engine.session.phases import _landing_mark
from engine.session.winner import run_winners
from engine.tests.rounds_support import at, phased_arc, seat_session
from engine.tests.test_mini_game_runtime import make_snapshot

DEFINITION = json.loads(
    (
        Path(__file__).parents[2]
        / "nightcap/mini_games/steady-hands/definitions/0.1.0.json"
    ).read_text()
)
RULES: dict[str, Any] = DEFINITION["rules"]
WINDOWS = pin_windows(RULES)


def on_gold(pin: int) -> int:
    """The first moment pin ``pin``'s marker is on its gold line."""
    entry = RULES["pins"][pin]
    start = WINDOWS[pin][0]
    return start + entry["period_ms"] * entry["target"] // 2000


@pytest_asyncio.fixture
async def db() -> AsyncIterator[AsyncSession]:
    engine, factory = await make_sqlite_session_factory()
    async with factory() as session:
        yield session
    await engine.dispose()


def snapshot(**rules: Any):
    return make_snapshot(
        mechanic_type="precision-tap",
        duration_seconds=DEFINITION["duration_seconds"],
        behavioral_outputs=[],
    ).model_copy(
        update={"min_players": 2, "max_players": 4, "rules": {**RULES, **rules}}
    )


async def pins_run(db, registered, players=2):
    arc = phased_arc()
    registered(arc)
    room = await seat_session(db, arc, players=players)
    clock = [at(0)]
    runtime = MiniGameRuntime(
        db, SessionEventBus(), default_registry(), clock=lambda: clock[0]
    )
    run = await runtime.create_run(room.session_id, snapshot())
    await runtime.start_run(run.run_id)

    async def tap(seat: int, offset: int, arrives: int | None = None):
        clock[0] = at(0) + timedelta(
            milliseconds=offset if arrives is None else arrives
        )
        return await runtime.submit_action(
            run.run_id,
            str(uuid4()),
            room.characters[seat],
            {"tap": True, "offset_ms": offset},
            participant_id=room.participants[seat],
        )

    return room, run, runtime, tap


def test_the_package_plays_three_pins_inside_its_clock_and_under_45_seconds():
    assert len(RULES["pins"]) == 3
    assert WINDOWS[-1][1] <= DEFINITION["duration_seconds"] * 1000 <= 45_000
    periods = [pin["period_ms"] for pin in RULES["pins"]]
    widths = [pin["half_width"] for pin in RULES["pins"]]
    assert periods == sorted(periods, reverse=True), "each pin sweeps faster"
    assert widths == sorted(widths, reverse=True), "each gold is narrower"
    assert len({pin["target"] for pin in RULES["pins"]}) == 3, "the gold moves"
    PrecisionTapPlugin().prepare_run(
        snapshot(), run_id=uuid4(), participants=[(uuid4(), uuid4())] * 2
    )


def test_the_marker_sweeps_across_and_back_and_the_gold_line_scores_nothing():
    assert pin_position(0, 2000) == 0
    assert pin_position(500, 2000) == 500
    assert pin_position(1000, 2000) == 1000
    assert pin_position(1500, 2000) == 500
    for pin in range(3):
        assert pin_miss(RULES, pin, on_gold(pin)) <= 1
    # A tap on the far edge misses by the far side of the track.
    assert pin_miss(RULES, 0, WINDOWS[0][0]) == RULES["pins"][0]["target"]


@pytest.mark.parametrize(
    "rules",
    [
        {"live_ms": 9000},
        {"lead_ms": -1},
        {"pins": []},
        {"pins": [{"period_ms": 1000, "target": 1001, "half_width": 50}]},
        {"pins": [{"period_ms": 1000, "target": 500, "half_width": 500}]},
        {"pin_ms": 12_000},
    ],
)
def test_a_pin_set_that_cannot_be_played_is_refused(rules):
    with pytest.raises(ValueError):
        PrecisionTapPlugin().prepare_run(
            snapshot(**rules), run_id=uuid4(), participants=[(uuid4(), uuid4())] * 2
        )


@pytest.mark.asyncio
async def test_the_closest_over_three_pins_wins_and_the_room_sees_each_tap(
    db, registered
):
    room, run, runtime, tap = await pins_run(db, registered)
    first, second = room.participants
    # The first player is on the gold every time.
    for pin in range(3):
        reply = await tap(0, on_gold(pin))
        assert reply.is_accepted
        assert reply.payload == {"elapsed_ms": on_gold(pin), "pin": pin}
    state = runtime._mechanic_state(run)
    assert state["taps"][str(first)] == [on_gold(pin) for pin in range(3)]
    assert state["taps"][str(second)] == [None, None, None]
    assert state["pressed"] == [str(first)]
    # The second is a little late every time; the run ends with the last tap.
    for pin in range(3):
        assert (await tap(1, on_gold(pin) + 60)).is_accepted
    await db.refresh(run)
    assert run.status == "completed"
    assert run.outcome["standing"] == [[str(first)], [str(second)]]
    assert run.outcome["scores"][str(room.characters[0])] <= 3
    assert run.outcome["landing_marks"][str(room.characters[1])] == [
        on_gold(pin) + 60 for pin in range(3)
    ]
    assert all(_landing_mark(m) for m in run.outcome["landing_marks"].values())
    assert run_winners(run.outcome["standing"]) == [str(first)]


@pytest.mark.asyncio
async def test_a_lone_tapper_takes_the_prize(db, registered):
    room, run, runtime, tap = await pins_run(db, registered, players=3)
    # One wide tap on one pin, and nobody else taps at all.
    assert (await tap(1, WINDOWS[1][0] + 5)).is_accepted
    past = at(0) + timedelta(seconds=DEFINITION["duration_seconds"], milliseconds=1)
    runtime._clock = lambda: past
    await runtime.check_timeout(run.run_id)
    await db.refresh(run)
    assert run.status == "timed_out"
    standing = run.outcome["standing"]
    assert standing[0] == [str(room.participants[1])]
    assert run_winners(standing) == [str(room.participants[1])]


@pytest.mark.asyncio
async def test_each_pin_takes_one_tap_and_the_count_in_takes_none(db, registered):
    _, _, _, tap = await pins_run(db, registered)
    early = await tap(0, RULES["lead_ms"] - 1)
    assert not early.is_accepted
    assert (await tap(0, on_gold(0))).is_accepted
    with pytest.raises(RunStateError, match="locked"):
        await tap(0, on_gold(0) + 100)
    # The next pin is still open to the same player.
    assert (await tap(0, on_gold(1))).is_accepted


@pytest.mark.asyncio
async def test_a_tap_between_pins_counts_for_the_pin_just_gone(db, registered):
    _, _, _, tap = await pins_run(db, registered)
    between = WINDOWS[0][1] + 500
    reply = await tap(0, between)
    assert reply.is_accepted
    assert reply.payload == {"elapsed_ms": WINDOWS[0][1] - 1, "pin": 0}


@pytest.mark.asyncio
async def test_a_late_arrival_is_judged_at_the_time_the_phone_saw(db, registered):
    room, run, _, tap = await pins_run(db, registered)
    # Pin one's gold, delivered during pin two.
    reply = await tap(0, on_gold(0), arrives=WINDOWS[1][0] + 1000)
    assert reply.payload == {"elapsed_ms": on_gold(0), "pin": 0}
    # A phone cannot claim a moment that had not come.
    ahead = await tap(1, on_gold(2), arrives=WINDOWS[0][0] + 100)
    assert ahead.payload["pin"] == 0


PAUSE_MS = 30_000


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "paused_at",
    [1500, on_gold(0) - 500, WINDOWS[0][1] + 500],
    ids=["count-in", "a pin", "a gap"],
)
async def test_a_host_pause_freezes_the_count_in_pins_and_gaps(
    db, registered, paused_at
):
    """Every pin time comes from the deadline, which a resume moves on by the
    pause; nothing else is stored to fall out of step."""
    _, run, runtime, tap = await pins_run(db, registered)
    taps_clock = runtime._clock
    runtime._clock = lambda: at(0) + timedelta(milliseconds=paused_at)
    await runtime.pause_run(run.run_id)
    runtime._clock = lambda: at(0) + timedelta(milliseconds=paused_at + PAUSE_MS)
    await runtime.resume_run(run.run_id)
    runtime._clock = taps_clock

    # The count-in still holds after the pause: a tap is still too early.
    if paused_at < WINDOWS[0][0]:
        early = await tap(0, paused_at + 100, arrives=paused_at + PAUSE_MS + 100)
        assert not early.is_accepted
    # Pin two's gold, reported by the phone in game time and arriving that much
    # later in real time, is judged on the gold, not capped by the pause.
    reply = await tap(1, on_gold(1), arrives=on_gold(1) + PAUSE_MS + 50)
    assert reply.is_accepted
    assert reply.payload == {"elapsed_ms": on_gold(1), "pin": 1}
    assert pin_miss(RULES, 1, reply.payload["elapsed_ms"]) == 0
