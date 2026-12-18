"""The lock race: a race to set every pin, judged by the engine's clock."""

from __future__ import annotations

from datetime import timedelta, timezone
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


def tap(snap, state, who, at_ms):
    submission = type(
        "S", (), {"payload": {"tap": True}, "character_id": PLAYERS[who][0]}
    )()
    return PLUGIN.on_submission(
        snap,
        state=state,
        participants=[],
        submission=submission,
        accepted_submissions=[],
        now=START + timedelta(milliseconds=at_ms),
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


def test_the_phone_cannot_move_the_marker_or_the_gold():
    """Only that a tap happened is read; anything else the phone adds is ignored."""
    snap, state = race()
    at = find_miss(snap, state, 0, 3000)
    cheat = type(
        "S",
        (),
        {
            "payload": {"tap": True, "offset_ms": find_hit(snap, state, 0, 3000)},
            "character_id": PLAYERS[0][0],
        },
    )()
    after = PLUGIN.on_submission(
        snap,
        state=state,
        participants=[],
        submission=cheat,
        accepted_submissions=[],
        now=START + timedelta(milliseconds=at),
    ).state
    assert after["pins"][racer(0)] == 0 and after["misses"][racer(0)] == 1
    with pytest.raises(ValueError):
        PLUGIN.validate_payload({"offset_ms": 100})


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
    state, at = set_pins(snap, state, 0, 3, 60300)
    at = find_hit(snap, state, 0, at)
    assert at + snap.rules["settle_ms"] > snap.duration_seconds * 1000
    progress = tap(snap, state, 0, at)
    assert progress.deadline <= START + timedelta(seconds=snap.duration_seconds)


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
        await runtime.submit_action(run_id, f"s{count}", chars[0], {"tap": True})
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
