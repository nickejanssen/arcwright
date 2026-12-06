"""Lock Picking, "The Locked Hut". Rules, not screens."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from game.minigames.lock_picking import LockPicking

CFG = json.loads(
    (Path(__file__).resolve().parents[1] / "content" / "settings.json").read_text(
        encoding="utf-8"
    )
)["lock_picking"]
T = CFG["period_seconds"]  # 2.4
CENTRE_UP = T / 4  # the marker is mid-track on the way up
CENTRE_DOWN = 3 * T / 4  # and on the way down


def lock(agents=("w", "r", "a")) -> tuple[LockPicking, float]:
    """A race in play. Returns it and the moment the marker started."""
    game = LockPicking(list(agents), CFG)
    game.start(100.0)
    game.tick(100.0 + CFG["intro_seconds"])
    assert game.stage == "ready"
    game.tick(game.deadline)
    assert game.stage == "play"
    return game, game.t0


def at_gold_edge(pins: int, inside: bool) -> float:
    """A time just inside (or just outside) the gold band at this many pins, on the way up."""
    half = CFG["band"][pins] / 2
    track = 0.5 - half if inside else 0.5 - half - 0.02
    return (track + (0.01 if inside else 0)) * T / 2


def test_the_marker_runs_up_and_down_at_one_constant_speed():
    game, _ = lock()
    assert game.position(0) == 0
    assert game.position(T / 4) == pytest.approx(0.5)
    assert game.position(T / 2) == pytest.approx(1.0)
    assert game.position(3 * T / 4) == pytest.approx(0.5)
    assert game.position(T) == pytest.approx(0.0, abs=1e-9)
    # equal steps in time make equal steps along the track
    steps = [game.position((k + 1) * 0.1) - game.position(k * 0.1) for k in range(10)]
    assert steps == pytest.approx([steps[0]] * 10)
    assert game.position(T + 0.7) == pytest.approx(game.position(0.7))


def test_the_gold_and_stripe_windows_follow_from_the_schedule():
    game, _ = lock()
    gold = [w for w in game.windows(0) if w[2] == 1]
    stripe = [w for w in game.windows(0) if w[2] == 2]
    half = T / 2
    assert gold[0][:2] == pytest.approx(((0.5 - 0.16) * half, (0.5 + 0.16) * half))
    assert gold[1][:2] == pytest.approx(
        (T - (0.5 + 0.16) * half, T - (0.5 - 0.16) * half)
    )
    assert stripe[0][:2] == pytest.approx(((0.5 - 0.05) * half, (0.5 + 0.05) * half))
    # every window is wider than the network wobble it must survive
    assert all(hi - lo >= 0.1 for lo, hi, _ in game.windows(3))


def test_a_tap_in_the_gold_sets_one_pin_and_the_centre_stripe_sets_two():
    game, t0 = lock()
    r = game.tap("w", t0 + at_gold_edge(0, True))
    assert r["result"] == "gold" and game.pins["w"] == 1
    r = game.tap("r", t0 + CENTRE_UP)
    assert r["result"] == "stripe" and game.pins["r"] == 2


def test_a_miss_drops_a_pin_and_never_below_zero():
    game, t0 = lock()
    assert game.tap("w", t0 + 0.05)["result"] == "miss"  # marker near the top end
    assert game.pins["w"] == 0  # nothing to drop
    game.tap("w", t0 + CENTRE_UP)
    assert game.pins["w"] == 2
    assert game.tap("w", t0 + T - 0.05)["result"] == "miss"  # back at the top end
    assert game.pins["w"] == 1


def test_the_band_shrinks_with_each_pin_so_a_tap_that_was_gold_becomes_a_miss():
    game, t0 = lock()
    edge = (
        at_gold_edge(3, False) + 0.015
    )  # just outside the 3-pin band, inside the 0-pin band
    gold_now = game.judge(edge, 0)
    gold_later = game.judge(edge, 3)
    assert gold_now == 1 and gold_later == 0
    bands = [game.band(p) for p in range(4)]
    assert bands == sorted(bands, reverse=True) and len(set(bands)) == 4


def test_the_perfect_stripe_is_two_pins_at_every_pin_count_and_never_more_than_the_lock_holds():
    game, t0 = lock()
    for pins in range(4):
        assert game.judge(CENTRE_UP, pins) == 2
        assert game.judge(CENTRE_DOWN, pins) == 2
    game.tap("w", t0 + CENTRE_UP)
    game.tap("w", t0 + CENTRE_UP + T)  # 4 pins
    assert game.pins["w"] == 4


def test_the_first_to_four_pins_opens_the_lock_and_the_race_ends():
    game, t0 = lock()
    game.tap("r", t0 + CENTRE_UP)  # 2
    assert game.tap("w", t0 + CENTRE_UP)["result"] == "stripe"
    game.tap("w", t0 + CENTRE_DOWN)  # 4: opens
    assert (
        game.opened_by == "w" and game.stage == "reveal" and game.ended_by == "opened"
    )
    assert game.winners() == ["w"]
    assert game.standing() == [["w"], ["r"], ["a"]]
    # the loser who was still tapping is told it is over, and changes nothing
    assert game.tap("r", t0 + CENTRE_DOWN + 1) == {"result": "late"}
    assert game.pins["r"] == 2


def test_taps_too_close_together_are_ignored_so_one_pass_cannot_be_counted_twice():
    game, t0 = lock()
    game.tap("w", t0 + CENTRE_UP)
    assert game.tap("w", t0 + CENTRE_UP + 0.1) == {"result": "ignored"}
    assert game.pins["w"] == 2
    assert (
        game.tap("r", t0 + CENTRE_UP + 0.1)["result"] == "gold"
    )  # someone else is fine


def test_the_host_cannot_skip_the_countdown_so_everyone_sees_the_same_start():
    game = LockPicking(["w", "r"], CFG)
    game.start(100.0)
    game.skip(100.5)  # the how-to can be skipped
    assert game.stage == "ready"
    start = game.deadline
    game.skip(start - 1.0)  # the countdown cannot
    assert game.stage == "ready" and game.deadline == start


def test_nobody_taps_before_the_marker_starts():
    game = LockPicking(["w", "r"], CFG)
    game.start(100.0)
    assert game.tap("w", 105.0) == {"result": "late"}
    game.tick(100.0 + CFG["intro_seconds"])
    assert game.tap("w", 100.0 + CFG["intro_seconds"] + 1) == {
        "result": "late"
    }  # countdown
    assert game.pins["w"] == 0


def test_at_the_cap_most_pins_wins_and_a_tie_shares_it():
    game, t0 = lock()
    game.tap("w", t0 + CENTRE_UP)  # 2
    game.tap("r", t0 + CENTRE_UP)  # 2
    game.tap("a", t0 + at_gold_edge(0, True))  # 1
    game.tick(t0 + 45.0)
    assert game.stage == "reveal" and game.ended_by == "cap" and not game.opened_by
    assert game.winners() == ["w", "r"]
    assert game.standing() == [["w", "r"], ["a"]]


def test_a_cap_with_no_pins_set_has_no_winner():
    game, t0 = lock()
    game.tick(t0 + 45.0)
    assert game.winners() == []


def test_a_tap_arriving_after_the_cap_is_late_even_with_no_tick():
    game, t0 = lock()
    assert game.tap("w", t0 + 45.5) == {"result": "late"}
    assert game.pins["w"] == 0


def test_the_result_depends_only_on_the_server_time_a_tap_arrives():
    """Two phones with different speeds that tap at the same server moment get the same
    answer, and an earlier tap by someone else changes nothing for them."""
    a, a0 = lock(("w", "r"))
    b, b0 = lock(("w", "r"))
    b.tap("r", b0 + 0.05)  # someone else misses first
    for game, zero in ((a, a0), (b, b0)):
        assert game.tap("w", zero + CENTRE_UP)["result"] == "stripe"
    assert a.pins["w"] == b.pins["w"] == 2


def test_every_phone_is_given_the_same_schedule():
    """One period and one start time for everyone; the only per-phone value is the band."""
    game, t0 = lock()
    pub = game.public(t0 + 1)
    assert pub["period"] == T and pub["t0"] == pytest.approx(t0)
    assert set(game.private("w", t0)) == {"band"}


def test_a_phone_is_told_the_band_for_its_own_pin_count():
    game, t0 = lock()
    assert game.private("w", t0)["band"] == CFG["band"][0]
    game.tap("w", t0 + CENTRE_UP)
    assert game.private("w", t0 + 1)["band"] == CFG["band"][2]
    assert game.private("r", t0 + 1)["band"] == CFG["band"][0]


def test_a_full_race_with_no_taps_runs_to_done_on_the_clock_alone():
    game = LockPicking(["w", "r"], CFG)
    game.start(0.0)
    for _ in range(10):
        game.tick(game.deadline)
        if game.stage == "done":
            break
    assert game.stage == "done" and game.winners() == []
