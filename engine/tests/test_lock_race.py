"""The lock race: a race to set every pin, judged by the engine's clock."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from pathlib import Path
from uuid import uuid4

import pytest

from engine.events.bus import SessionEventBus
from engine.mini_games.loader import load_mini_game_package
from engine.mini_games.plugins import default_registry
from engine.mini_games.plugins._lock_race import (
    LockRacePlugin,
    gold_centre,
    is_hit,
)
from engine.mini_games.plugins._precision_tap import CLOCK_SKEW_MS
from engine.mini_games.runtime import MiniGameRuntime
from engine.tests.test_scene_sweep_runtime_integration import (
    PACKAGE_PATH,
    T0,
    _setup_session_with_participants,
    db,  # noqa: F401
)

PLUGIN = LockRacePlugin()
START = T0 if T0.tzinfo else T0.replace(tzinfo=timezone.utc)
PLAYERS = [(uuid4(), uuid4()) for _ in range(4)]
PACKAGE = Path(PACKAGE_PATH).parent / "lock-race"


def snapshot(**rules):
    from engine.tests.test_scene_sweep_runtime_integration import load_snapshot

    definition = load_mini_game_package(PACKAGE).definition
    merged = {**definition.rules, **rules}
    return load_snapshot(run_seed="unused").model_copy(
        update={
            "game_id": definition.game_id,
            "mechanic_type": definition.mechanic_type,
            "min_players": definition.min_players,
            "max_players": definition.max_players,
            "duration_seconds": definition.duration_seconds,
            "rules": merged,
        }
    )


def race(players: int = 2, **rules):
    snap = snapshot(**rules)
    PLUGIN.prepare_run(snap, run_id=uuid4(), participants=PLAYERS[:players])
    state = PLUGIN.initialize_state(snap, participants=PLAYERS[:players], now=START)
    return snap, state.state


def tap(snap, state, who, at_ms, lag=0, claim=None):
    """A tap the phone made at ``at_ms`` on the game clock (or says it did, with
    ``claim``), which the engine received ``lag`` ms later."""
    received = datetime.fromisoformat(state["started_at"]) + timedelta(
        milliseconds=at_ms + lag
    )
    payload = {"tap": True, "at_ms": at_ms if claim is None else claim}
    PLUGIN.validate_payload(payload)
    stamped = PLUGIN.stamp_submission(
        snap, payload=payload, received_at=received, deadline=None
    )
    submission = type("S", (), {"payload": stamped, "character_id": PLAYERS[who][0]})()
    return PLUGIN.on_submission(
        snap,
        state=state,
        participants=[],
        submission=submission,
        accepted_submissions=[],
        now=received,
    )


def find_hit(snap, state, who, after_ms):
    """The first moment at or after `after_ms` that sets the racer's next pin."""
    racer = who if isinstance(who, str) else str(PLAYERS[who][0])
    pin = state["pins"][racer]
    for at in range(after_ms, after_ms + 20000):
        if is_hit(snap.rules, state["seed"], pin, state["since"][racer], at):
            return at
    raise AssertionError("no hit found")


def find_miss(snap, state, who, after_ms):
    racer = str(PLAYERS[who][0])
    pin = state["pins"][racer]
    for at in range(after_ms, after_ms + 20000):
        if not is_hit(snap.rules, state["seed"], pin, state["since"][racer], at):
            return at
    raise AssertionError("no miss found")


def set_pins(snap, state, who, count, begin=3000):
    at = begin
    for _ in range(count):
        at = find_hit(snap, state, who, at)
        state = tap(snap, state, who, at).state
        at += snap.rules["snap_ms"] + 5
    return state, at


def racer(who):
    return str(PLAYERS[who][0])


def test_the_package_has_four_pins_and_a_drifting_gold_line_inside_the_track():
    snap, state = race()
    assert len(snap.rules["pins"]) == 4 == state["total"]
    for pin in range(4):
        centres = {
            gold_centre(snap.rules, state["seed"], pin, t) for t in range(0, 60000, 25)
        }
        assert len(centres) > 30
        half = snap.rules["pins"][pin]["half_width"]
        assert min(centres) >= half and max(centres) <= 1000 - half


def test_a_tap_before_the_count_in_ends_is_refused():
    snap, state = race()
    with pytest.raises(ValueError, match="not open"):
        tap(snap, state, 0, 2999)


def test_a_hit_sets_a_pin_and_a_miss_drops_the_last_one():
    snap, state = race()
    state, at = set_pins(snap, state, 0, 2)
    assert state["pins"][racer(0)] == 2
    at = find_miss(snap, state, 0, at)
    after = tap(snap, state, 0, at).state
    assert after["pins"][racer(0)] == 1
    assert after["last"][racer(0)][1] == "drop"
    assert after["misses"][racer(0)] == 1


def test_a_miss_with_no_pin_set_costs_no_pin_but_still_counts_toward_a_jam():
    snap, state = race()
    at = find_miss(snap, state, 0, 3000)
    after = tap(snap, state, 0, at).state
    assert after["pins"][racer(0)] == 0
    assert after["streak"][racer(0)] == 1
    at2 = find_miss(snap, after, 0, at + snap.rules["snap_ms"] + 1)
    jammed = tap(snap, after, 0, at2).state
    assert jammed["last"][racer(0)][1] == "jam"
    assert jammed["jam_until"][racer(0)] == at2 + snap.rules["jam_ms"]


def test_two_misses_in_a_row_jam_for_two_seconds_and_a_tap_while_jammed_is_refused():
    snap, state = race()
    state, at = set_pins(snap, state, 0, 1)
    at = find_miss(snap, state, 0, at)
    state = tap(snap, state, 0, at).state
    at2 = find_miss(snap, state, 0, at + snap.rules["snap_ms"] + 1)
    state = tap(snap, state, 0, at2).state
    until = state["jam_until"][racer(0)]
    assert until == at2 + 2000
    with pytest.raises(ValueError, match="jammed"):
        tap(snap, state, 0, until - 1)
    # Once the jam is over the racer plays again, from the left edge.
    ok = find_hit(snap, state, 0, until)
    assert tap(snap, state, 0, ok).state["hits"][racer(0)] >= 1


def test_a_hit_clears_the_streak_so_misses_must_be_in_a_row_to_jam():
    snap, state = race()
    at = find_miss(snap, state, 0, 3000)
    state = tap(snap, state, 0, at).state
    at = find_hit(snap, state, 0, at + snap.rules["snap_ms"] + 1)
    state = tap(snap, state, 0, at).state
    assert state["streak"][racer(0)] == 0
    at = find_miss(snap, state, 0, at + snap.rules["snap_ms"] + 1)
    state = tap(snap, state, 0, at).state
    assert not state["jam_until"][racer(0)]


def test_a_tap_needs_a_time_and_a_faked_future_time_is_capped():
    snap, state = race()
    with pytest.raises(ValueError):
        PLUGIN.validate_payload({"tap": True})
    with pytest.raises(ValueError):
        PLUGIN.validate_payload({"tap": True, "at_ms": -5})
    missed = find_miss(snap, state, 0, 3000)
    hit_at = find_hit(snap, state, 0, 3000)
    # The phone claims a moment on the gold, far in the future. It is judged no
    # later than the arrival plus the skew allowance.
    after = tap(snap, state, 0, missed, claim=hit_at + 50000).state
    capped = missed + CLOCK_SKEW_MS
    expect_hit = is_hit(snap.rules, state["seed"], 0, state["since"][racer(0)], capped)
    assert (after["pins"][racer(0)] == 1) is expect_hit


def test_a_backdated_time_is_limited_to_the_maximum_lag():
    snap, state = race()
    on_gold = find_hit(snap, state, 0, 3000)
    lag = snap.rules["max_lag_ms"] + 4000
    after = tap(snap, state, 0, on_gold, lag=lag).state
    judged = on_gold + lag - snap.rules["max_lag_ms"]
    expect_hit = is_hit(snap.rules, state["seed"], 0, state["since"][racer(0)], judged)
    assert (after["pins"][racer(0)] == 1) is expect_hit
    assert after["reached"][racer(0)] == judged or not expect_hit


def test_a_delayed_tap_that_was_on_gold_is_a_hit():
    snap, state = race()
    on_gold = find_hit(snap, state, 0, 3000)
    after = tap(snap, state, 0, on_gold, lag=snap.rules["max_lag_ms"] - 50).state
    assert after["pins"][racer(0)] == 1 and after["reached"][racer(0)] == on_gold


def test_two_phones_with_different_delays_get_the_same_result_in_either_order():
    snap, state = race()
    a, _ = set_pins(snap, state, 0, 3, 3000)
    both, _ = set_pins(snap, a, 1, 3, 3000)
    at = max(find_hit(snap, both, 0, 20000), find_hit(snap, both, 1, 20000))
    at = find_hit(snap, both, 0, at)
    assert find_hit(snap, both, 1, at) == at
    outcomes = []
    for first, second in ((0, 1), (1, 0)):
        lags = {0: 20, 1: 400}
        state_a = tap(snap, both, first, at, lag=lags[first]).state
        state_b = tap(snap, state_a, second, at, lag=lags[second]).state
        outcomes.append(state_b["finish"])
    assert outcomes[0] == outcomes[1] == {racer(0): at, racer(1): at}
    state = {**both, "finish": outcomes[0]}
    assert standing_of(snap, state) == []


def test_a_tap_made_while_locked_or_jammed_is_refused_even_if_it_arrives_late():
    snap, state = race()
    at = find_miss(snap, state, 0, 3000)
    state = tap(snap, state, 0, at).state
    locked = state["lock_until"][racer(0)]
    with pytest.raises(ValueError, match="jammed"):
        tap(snap, state, 0, locked - 10, lag=300)
    state["jam_until"][racer(0)] = locked + 2000
    with pytest.raises(ValueError, match="jammed"):
        tap(snap, state, 0, locked + 1000, lag=100)


def test_a_pause_moves_the_count_in_and_every_race_time_with_it():
    snap, state = race()
    pause = timedelta(seconds=10)
    moved = PLUGIN.on_resumed(
        snap,
        state=state,
        paused_at=START + timedelta(milliseconds=1000),
        resumed_at=START + timedelta(milliseconds=1000) + pause,
    )
    assert datetime.fromisoformat(moved["started_at"]) == START + pause
    assert datetime.fromisoformat(moved["opens_at"]) == (
        datetime.fromisoformat(state["opens_at"]) + pause
    )
    # Still in the count-in on the game clock, so a tap is refused; after it, fine.
    with pytest.raises(ValueError, match="not open"):
        tap(snap, moved, 0, 2000)
    on_gold = find_hit(snap, moved, 0, 3000)
    assert tap(snap, moved, 0, on_gold).state["pins"][racer(0)] == 1


def test_a_pause_in_a_jam_keeps_the_jam_for_its_full_length():
    snap, state = race()
    state["jam_until"][racer(0)] = 6000
    state["since"][racer(0)] = 6000
    moved = PLUGIN.on_resumed(
        snap,
        state=state,
        paused_at=START + timedelta(milliseconds=5000),
        resumed_at=START + timedelta(milliseconds=65000),
    )
    # A minute passed on the wall clock, but the game clock did not move.
    with pytest.raises(ValueError, match="jammed"):
        tap(snap, moved, 0, 5900)
    on_gold = find_hit(snap, moved, 0, 6000)
    assert tap(snap, moved, 0, on_gold).state["pins"][racer(0)] == 1


def test_a_finish_after_a_pause_closes_the_race_by_the_moved_end_not_early():
    snap, state = race()
    state, at = set_pins(snap, state, 0, 3, 3000)
    pause = timedelta(seconds=30)
    moved = PLUGIN.on_resumed(
        snap,
        state=state,
        paused_at=START + timedelta(milliseconds=at),
        resumed_at=START + timedelta(milliseconds=at) + pause,
    )
    at = find_hit(snap, moved, 0, at)
    progress = tap(snap, moved, 0, at)
    started = datetime.fromisoformat(moved["started_at"])
    received = started + timedelta(milliseconds=at)
    assert progress.deadline == min(
        received + timedelta(milliseconds=snap.rules["settle_ms"]),
        started + timedelta(seconds=snap.duration_seconds),
    )
    assert progress.deadline > START + pause + timedelta(milliseconds=at)


def test_two_racers_who_both_fail_to_finish_are_ranked_by_pins_then_by_who_got_there():
    snap, state = race()
    state, _ = set_pins(snap, state, 0, 2, 3000)
    state, _ = set_pins(snap, state, 1, 2, 3000)
    state["reached"] = {racer(0): 9000, racer(1): 9000 + snap.rules["heat_ms"] + 100}
    assert standing_of(snap, state) == [[racer(0)], [racer(1)]]
    state["reached"] = {racer(0): 9000, racer(1): 9000 + snap.rules["heat_ms"]}
    assert standing_of(snap, state) == []


def run_to_finish(snap, state, who, begin=3000):
    state, at = set_pins(snap, state, who, 3, begin)
    at = find_hit(snap, state, who, at)
    return tap(snap, state, who, at), at


def standing_of(snap, state):
    outcome = PLUGIN.score_saved_state(snap, [], state)
    return PLUGIN.standing(snap, [], outcome)


def test_the_first_to_set_the_last_pin_wins_and_the_race_closes_after_the_settle():
    snap, state = race()
    progress, at = run_to_finish(snap, state, 0)
    assert progress.state["finish"] == {racer(0): at}
    assert progress.deadline == START + timedelta(
        milliseconds=at + snap.rules["settle_ms"]
    )
    assert progress.finalize_status is None
    state = progress.state
    # The other racer is still racing, and then the race closes.
    state, _ = set_pins(snap, state, 1, 2)
    assert standing_of(snap, state) == [[racer(0)], [racer(1)]]
    assert (
        PLUGIN.on_deadline_expired(
            snap, state=state, participants=[], accepted_submissions=[], now=START
        ).finalize_status
        == "timed_out"
    )


def test_a_late_first_finish_cannot_stretch_the_run():
    snap, state = race()
    end = snap.duration_seconds * 1000
    state["pins"][racer(0)] = 3
    state["since"][racer(0)] = end - 1600
    at = find_hit(snap, state, 0, end - 1600)
    assert end - snap.rules["settle_ms"] < at < end
    progress = tap(snap, state, 0, at)
    assert progress.deadline == START + timedelta(seconds=snap.duration_seconds)


def test_a_finish_inside_the_heat_of_the_first_is_a_dead_heat_that_pays_nobody():
    snap, state = race()
    progress, at = run_to_finish(snap, state, 0)
    # The second racer finishes a few ms after, inside the heat.
    other, begin = set_pins(snap, progress.state, 1, 3, 3000)
    state = {
        **other,
        "finish": {racer(0): at, racer(1): at + snap.rules["heat_ms"]},
    }
    assert standing_of(snap, state) == []
    late = {**state, "finish": {racer(0): at, racer(1): at + snap.rules["heat_ms"] + 1}}
    assert standing_of(snap, late) == [[racer(0)], [racer(1)]]


def test_finish_order_is_by_the_clock_not_by_which_message_arrived_first():
    snap, state = race()
    fast, slow = 1000, 1400
    state = {**state, "pins": {racer(0): 4, racer(1): 4}}
    # B's message was processed first, but A set the pin sooner.
    state = {**state, "finish": {racer(1): 30000 + slow, racer(0): 30000 + fast}}
    assert standing_of(snap, state) == [[racer(0)], [racer(1)]]


def test_when_nobody_finishes_most_pins_wins_and_the_earlier_to_get_there_takes_a_tie():
    snap, state = race(3)
    state = {
        **state,
        "pins": {racer(0): 3, racer(1): 3, racer(2): 1},
        "reached": {racer(0): 40000, racer(1): 38000, racer(2): 10000},
    }
    assert standing_of(snap, state) == [[racer(1)], [racer(0)], [racer(2)]]


def test_a_true_tie_on_pins_and_time_pays_nobody_and_so_does_an_empty_race():
    snap, state = race(3)
    tied = {
        **state,
        "pins": {racer(0): 2, racer(1): 2, racer(2): 0},
        "reached": {racer(0): 40000, racer(1): 40010, racer(2): 3000},
    }
    assert standing_of(snap, tied) == []
    empty = {**state, "reached": {racer(i): 3000 for i in range(3)}}
    assert standing_of(snap, empty) == []


def test_racers_with_no_pin_share_last_place():
    snap, state = race(4)
    state = {
        **state,
        "pins": {racer(0): 2, racer(1): 1, racer(2): 0, racer(3): 0},
        "reached": {
            racer(0): 20000,
            racer(1): 25000,
            racer(2): 3000,
            racer(3): 9000,
        },
    }
    assert standing_of(snap, state) == [[racer(0)], [racer(1)], [racer(2), racer(3)]]


def test_the_race_ends_at_once_when_everyone_has_finished():
    snap, state = race()
    first, _ = run_to_finish(snap, state, 0)
    second, _ = run_to_finish(snap, first.state, 1, 3000)
    assert second.finalize_status == "completed"


def test_the_public_state_never_carries_anything_secret_and_names_no_game():
    snap, state = race()
    public = set(PLUGIN.audience_rule.public_state)
    assert "started_at" not in public and "streak" not in public
    assert set(state) - public == {"started_at", "streak"}


async def test_through_the_runtime_a_finish_closes_the_race_and_pays_the_winner(db):  # noqa: F811
    from sqlalchemy import select

    from engine.db.orm import MiniGameRun

    session_id, chars = await _setup_session_with_participants(db, 2)
    clock = {"now": START}
    runtime = MiniGameRuntime(
        db, SessionEventBus(), default_registry(), clock=lambda: clock["now"]
    )
    run = await runtime.create_run(session_id, snapshot())
    run = await runtime.start_run(run.run_id)
    run_id = run.run_id
    snap = snapshot()
    at, count = 3000, 0
    while True:
        state = runtime._mechanic_state(await runtime._load_run(run_id))
        if state["finish"]:
            break
        at = find_hit(snap, state, str(chars[0]), at)
        clock["now"] = START + timedelta(milliseconds=at)
        count += 1
        await runtime.submit_action(
            run_id, f"s{count}", chars[0], {"tap": True, "at_ms": at}
        )
        at += snap.rules["snap_ms"] + 5
    assert count == 4
    # Still open while the settle runs; then the deadline closes it.
    assert (await runtime.get_active_run(session_id)) is not None
    state = runtime._mechanic_state(await runtime._load_run(run_id))
    clock["now"] = clock["now"] + timedelta(milliseconds=snap.rules["settle_ms"] + 1)
    await runtime.check_timeout(run_id)
    finished = (
        await db.execute(
            select(MiniGameRun).where(MiniGameRun.session_id == session_id)
        )
    ).scalar_one()
    assert finished.status in {"completed", "timed_out"}
    seat = {character: seat for seat, character in state["seats"].items()}
    assert finished.outcome["standing"] == [
        [seat[str(chars[0])]],
        [seat[str(chars[1])]],
    ]


async def _started_race(db, players: int):  # noqa: F811
    session_id, chars = await _setup_session_with_participants(db, players)
    clock = {"now": START}
    runtime = MiniGameRuntime(
        db, SessionEventBus(), default_registry(), clock=lambda: clock["now"]
    )
    run = await runtime.create_run(session_id, snapshot())
    run = await runtime.start_run(run.run_id)
    return runtime, run.run_id, [str(c) for c in chars], chars, clock


async def test_a_burst_from_four_racers_is_judged_by_the_tap_not_by_a_busy_engine(db):  # noqa: F811
    """Four good taps reach the engine at once and it takes five seconds to get
    to them, in any order. Each is still a hit at the moment it was made."""
    runtime, run_id, names, chars, clock = await _started_race(db, 4)
    snap = snapshot()
    state = runtime._mechanic_state(await runtime._load_run(run_id))
    at = find_hit(snap, state, names[0], 3000)
    for turn, who in enumerate((2, 0, 3, 1)):
        clock["now"] = START + timedelta(milliseconds=at + 5000 + 300 * turn)
        await runtime.submit_action(
            run_id,
            f"burst-{who}",
            chars[who],
            {"tap": True, "at_ms": at},
            received_at=START + timedelta(milliseconds=at + 80),
        )
    state = runtime._mechanic_state(await runtime._load_run(run_id))
    assert [state["pins"][n] for n in names] == [1, 1, 1, 1]
    assert {state["reached"][n] for n in names} == {at}
    assert set(state["misses"].values()) == {0}


async def test_a_stall_at_the_finish_does_not_shut_out_a_dead_heat(db):  # noqa: F811
    """Two racers open the lock with the same tap while the engine is stalled.
    The race stays open long enough to hear the second, and nobody is paid."""
    runtime, run_id, names, chars, clock = await _started_race(db, 2)
    snap = snapshot()
    at = 3000
    for pin in range(4):
        state = runtime._mechanic_state(await runtime._load_run(run_id))
        at = find_hit(snap, state, names[0], at)
        assert find_hit(snap, state, names[1], at) == at
        stall = (1000, 1700) if pin == 3 else (80, 80)
        for who in (0, 1):
            clock["now"] = START + timedelta(milliseconds=at + stall[who])
            await runtime.submit_action(
                run_id,
                f"pin{pin}-{who}",
                chars[who],
                {"tap": True, "at_ms": at},
                received_at=START + timedelta(milliseconds=at + 80),
            )
        at += snap.rules["snap_ms"] + 5
    state = runtime._mechanic_state(await runtime._load_run(run_id))
    assert state["finish"][names[0]] == state["finish"][names[1]]
    assert standing_of(snap, state) == []


async def test_each_timed_tap_writes_one_log_line_and_so_does_a_refused_one(db):  # noqa: F811
    import structlog

    from engine.mini_games.runtime import RunStateError

    runtime, run_id, names, chars, clock = await _started_race(db, 2)
    state = runtime._mechanic_state(await runtime._load_run(run_id))
    at = find_hit(snapshot(), state, names[0], 3000)
    door = START + timedelta(milliseconds=at + 80)
    clock["now"] = START + timedelta(milliseconds=at + 200)
    with structlog.testing.capture_logs() as logs:
        await runtime.submit_action(
            run_id, "one", chars[0], {"tap": True, "at_ms": at}, received_at=door
        )
        with pytest.raises(RunStateError, match="jammed"):
            await runtime.submit_action(
                run_id,
                "two",
                chars[0],
                {"tap": True, "at_ms": at + 1},
                received_at=door,
            )
        clock["now"] += timedelta(milliseconds=5000)
        # No arrival time given, as when pretend players call the engine.
        late = {"tap": True, "at_ms": at + 5000}
        await runtime.submit_action(run_id, "three", chars[1], late)
    timed = [line for line in logs if line["event"] == "timed_submission"]
    assert [line["result"] for line in timed] == ["accepted", "your pick is jammed"]
    first = timed[0]
    assert (first["at_ms"], first["door_ms"], first["held_ms"]) == (
        at,
        at + 80,
        at + 200,
    )
    assert str(chars[0]) not in str(timed)
