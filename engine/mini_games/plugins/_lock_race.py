"""A race to set every pin of a lock, judged by the engine's clock.

Each racer works through the same row of pins. A pin is set by tapping while
its marker, which sweeps across the track from the left edge, is on the gold
line. The gold line drifts with the run's clock, so every screen shows the
same line. A hit sets the pin and moves to the next, which is faster and has
less gold. A miss drops the last pin that was set, and a second miss in a row
jams the racer for a moment.

The phone sends only that it tapped. The engine stamps the tap with the time it
arrived, so nothing a phone says can move the marker or the gold. The first to
set the last pin wins. At the deadline the most pins wins, and a racer who
reached that count earlier wins a tie on pins. Anything within ``heat_ms`` is
the same moment, and a tie for the lead pays nobody.
"""

from __future__ import annotations

import math
from datetime import datetime, timedelta, timezone
from hashlib import sha256
from typing import Any
from uuid import UUID

from engine.db.orm import MiniGameSubmission
from engine.events.models import AudienceTarget, EventCategory
from engine.mini_games.audience_view import AudienceRule
from engine.mini_games.plugins._precision_tap import (
    CLOCK_SKEW_MS,
    TRACK,
    pin_position,
)
from engine.mini_games.resolver import ResolvedMiniGameSnapshot
from engine.mini_games.runtime import MechanicEventDirective, MechanicProgress

MECHANIC_TYPE = "lock-race"
MAX_PINS = 6


def _aware(moment: datetime) -> datetime:
    return moment if moment.tzinfo else moment.replace(tzinfo=timezone.utc)


def _check(rules: dict[str, Any], duration_ms: int) -> None:
    pins = rules.get("pins")
    if not isinstance(pins, list) or not 1 <= len(pins) <= MAX_PINS:
        raise ValueError("a lock race needs between one and six pins")
    for entry in pins:
        if (
            not isinstance(entry, dict)
            or not all(
                type(entry.get(key)) is int
                for key in ("period_ms", "half_width", "drift", "drift_ms", "phase")
            )
            or entry["period_ms"] <= 0
            or entry["drift_ms"] <= 0
            or not 0 < entry["half_width"] < TRACK // 2
            or not 0 <= entry["drift"] < TRACK // 2
        ):
            raise ValueError("invalid lock race pin")
    for key in (
        "lead_ms",
        "jam_ms",
        "snap_ms",
        "heat_ms",
        "settle_ms",
        "grace",
        "max_lag_ms",
    ):
        if type(rules.get(key)) is not int or rules[key] < 0:
            raise ValueError(f"lock race needs {key}")
    if rules["lead_ms"] >= duration_ms:
        raise ValueError("the lock race count-in runs past the game's clock")


def gold_centre(rules: dict[str, Any], seed: int, pin: int, at_ms: int) -> int:
    """Where pin ``pin``'s gold line is at ``at_ms`` from the start, in per
    mille of the track. It drifts slowly from side to side."""
    entry = rules["pins"][pin]
    half = int(entry["half_width"])
    cycle = at_ms / int(entry["drift_ms"]) + (int(entry["phase"]) + seed) / 1000
    raw = TRACK // 2 + int(entry["drift"]) * math.sin(2 * math.pi * cycle)
    margin = half + 40
    return int(round(max(float(margin), min(float(TRACK - margin), raw))))


def is_hit(rules: dict[str, Any], seed: int, pin: int, since: int, at_ms: int) -> bool:
    entry = rules["pins"][pin]
    marker = pin_position(max(0, at_ms - since), int(entry["period_ms"]))
    gold = gold_centre(rules, seed, pin, at_ms)
    return abs(marker - gold) <= int(entry["half_width"]) + int(rules["grace"])


def _tiers(state: dict[str, Any], heat: int) -> list[list[str]]:
    """Racers in places. Finishers rank by when they set the last pin, then the
    rest by pins and by who reached that count first. Racers within ``heat``
    of the head of a place share it."""
    racers: list[str] = list(state["racers"])
    total = int(state["total"])

    def key(racer: str) -> tuple[int, int, int]:
        finished = state["finish"].get(racer)
        if finished is not None:
            return (0, 0, finished)
        return (1, -state["pins"][racer], state["reached"][racer])

    ordered = sorted(racers, key=key)
    tiers: list[list[str]] = []
    heads: list[tuple[int, int, int]] = []
    for racer in ordered:
        here = key(racer)
        if tiers and here[:2] == heads[-1][:2] and here[2] - heads[-1][2] <= heat:
            tiers[-1].append(racer)
            continue
        tiers.append([racer])
        heads.append(here)
    # A racer who never set a pin has nothing to place: they share the last
    # place unless everyone is in it.
    if total and len(tiers) > 1:
        empty = [
            r for r in racers if state["pins"][r] == 0 and r not in state["finish"]
        ]
        if empty:
            tiers = [[r for r in t if r not in empty] for t in tiers]
            tiers = [t for t in tiers if t]
            tiers.append(empty)
    return tiers


class LockRacePlugin:
    mechanic_type: str = MECHANIC_TYPE
    players_only = True
    audience_rule = AudienceRule(
        public_state=(
            "racers",
            "seats",
            "total",
            "seed",
            "opens_at",
            "pins",
            "since",
            "jam_until",
            "lock_until",
            "finish",
            "reached",
            "hits",
            "misses",
            "last",
        ),
    )

    def prepare_run(
        self,
        snapshot: ResolvedMiniGameSnapshot,
        *,
        run_id: UUID,
        participants: list[tuple[UUID, UUID]],
    ) -> ResolvedMiniGameSnapshot:
        _check(snapshot.rules, snapshot.duration_seconds * 1000)
        if not snapshot.min_players <= len(participants) <= snapshot.max_players:
            raise ValueError("the lock race has an invalid player count")
        return snapshot

    def initialize_state(
        self,
        snapshot: ResolvedMiniGameSnapshot,
        *,
        participants: list[tuple[UUID, UUID]],
        now: datetime,
    ) -> MechanicProgress:
        racers = [str(character) for character, _ in participants]
        lead = snapshot.rules["lead_ms"]
        zero = {racer: 0 for racer in racers}
        seed = int(sha256(f"{now.isoformat()}:lock".encode()).hexdigest()[:6], 16)
        return MechanicProgress(
            state={
                "racers": racers,
                # The standing names seats; the race names racers.
                "seats": {
                    str(participant): str(character)
                    for character, participant in participants
                },
                "total": len(snapshot.rules["pins"]),
                "seed": seed % 1000,
                "started_at": now.isoformat(),
                "opens_at": (now + timedelta(milliseconds=lead)).isoformat(),
                "pins": dict(zero),
                "since": {racer: lead for racer in racers},
                "jam_until": dict(zero),
                "lock_until": dict(zero),
                "streak": dict(zero),
                "reached": {racer: lead for racer in racers},
                "finish": {},
                "hits": dict(zero),
                "misses": dict(zero),
                "last": {racer: [0, ""] for racer in racers},
            }
        )

    def validate_payload(self, payload: dict[str, Any]) -> None:
        if not isinstance(payload, dict) or payload.get("tap") is not True:
            raise ValueError("a tap is required")
        if type(payload.get("at_ms")) is not int or payload["at_ms"] < 0:
            raise ValueError("the time of the tap is required")

    def stamp_submission(
        self,
        snapshot: ResolvedMiniGameSnapshot,
        *,
        payload: dict[str, Any],
        received_at: datetime,
        deadline: datetime | None,
    ) -> dict[str, Any]:
        """Keep the phone's tap time (on the clock it drew the needle by) with
        the moment the engine received it. ``on_submission`` caps one by the
        other, so neither network delay nor a faked time decides a tap."""
        return {
            "tap": True,
            "at_ms": int(payload["at_ms"]),
            "received_at": _aware(received_at).isoformat(),
        }

    def on_resumed(
        self,
        snapshot: ResolvedMiniGameSnapshot,
        *,
        state: dict[str, Any],
        paused_at: datetime,
        resumed_at: datetime,
    ) -> dict[str, Any]:
        """Every time in the race counts from the start, so moving the start
        forward by the pause moves the count-in, pin timing, jams and the
        finish deadline together."""
        pause = _aware(resumed_at) - _aware(paused_at)
        moved = dict(state)
        for key in ("started_at", "opens_at"):
            if isinstance(state.get(key), str):
                moved[key] = (
                    _aware(datetime.fromisoformat(state[key])) + pause
                ).isoformat()
        return moved

    def is_threshold_met(
        self, snapshot: ResolvedMiniGameSnapshot, submissions: list[MiniGameSubmission]
    ) -> bool:
        return False

    def on_submission(
        self,
        snapshot: ResolvedMiniGameSnapshot,
        *,
        state: dict[str, Any],
        participants: list[tuple[UUID, UUID]],
        submission: MiniGameSubmission,
        accepted_submissions: list[MiniGameSubmission],
        now: datetime,
    ) -> MechanicProgress:
        rules = snapshot.rules
        racer = str(submission.character_id)
        if racer not in state["racers"]:
            raise ValueError("player is not in this race")
        started = _aware(datetime.fromisoformat(state["started_at"]))
        payload = submission.payload
        received = _aware(datetime.fromisoformat(payload["received_at"]))
        arrived = round((received - started).total_seconds() * 1000)
        if arrived < rules["lead_ms"]:
            raise ValueError("the lock is not open yet")
        if racer in state["finish"]:
            raise ValueError("this lock is already open")
        # The phone's own tap time, on the clock it drew the needle by. It
        # cannot be later than the tap could have been seen to happen (arrival
        # plus the skew allowance) or further back than ``max_lag_ms``. So a
        # slow link does not cost a tap, and neither a faked time nor the wait
        # for the run lock decides anything.
        at = min(int(payload["at_ms"]), arrived + CLOCK_SKEW_MS)
        at = max(at, arrived - rules["max_lag_ms"])
        if at >= snapshot.duration_seconds * 1000:
            raise ValueError("the race is over")
        # A tap made before the count-in ended, or while this racer's pick was
        # locked or jammed, was never a tap: refused, with no penalty.
        if at < rules["lead_ms"]:
            raise ValueError("the lock is not open yet")
        if at < state["jam_until"][racer] or at < state["lock_until"][racer]:
            raise ValueError("your pick is jammed")
        # After the first finish the race stays open for ``settle_ms``, so every
        # screen sees the finish and a later finisher still ranks. The deadline
        # then closes it, and a tap arriving later is refused.
        copy = {
            key: (dict(value) if isinstance(value, dict) else value)
            for key, value in state.items()
        }
        pin = copy["pins"][racer]
        hit = is_hit(
            rules, int(state["seed"]), int(pin), int(state["since"][racer]), at
        )
        seq = copy["last"][racer][0] + 1
        deadline: datetime | None = None
        if hit:
            copy["pins"][racer] = pin + 1
            copy["hits"][racer] += 1
            copy["streak"][racer] = 0
            copy["reached"][racer] = at
            copy["lock_until"][racer] = at + rules["snap_ms"]
            copy["since"][racer] = at + rules["snap_ms"]
            kind = "hit"
            if pin + 1 == copy["total"]:
                copy["finish"][racer] = at
                kind = "open"
                if len(copy["finish"]) == 1:
                    # Counted from now, not from the tap, so a stalled engine still
                    # hears a dead heat. Never later than the run's own end: a late
                    # finish must not stretch it.
                    run_end = started + timedelta(seconds=snapshot.duration_seconds)
                    deadline = min(
                        _aware(now) + timedelta(milliseconds=rules["settle_ms"]),
                        run_end,
                    )
        else:
            copy["misses"][racer] += 1
            copy["streak"][racer] += 1
            kind = "miss"
            if pin > 0:
                copy["pins"][racer] = pin - 1
                copy["reached"][racer] = at
                kind = "drop"
            copy["lock_until"][racer] = at + rules["snap_ms"]
            copy["since"][racer] = at + rules["snap_ms"]
            if copy["streak"][racer] >= 2:
                copy["streak"][racer] = 0
                copy["jam_until"][racer] = at + rules["jam_ms"]
                copy["since"][racer] = at + rules["jam_ms"]
                kind = "jam"
        copy["last"][racer] = [seq, kind]
        done = len(copy["finish"]) == len(copy["racers"])
        return MechanicProgress(
            state=copy,
            deadline=deadline,
            finalize_status="completed" if done else None,
            events=(
                MechanicEventDirective(
                    category=EventCategory.state_transition,
                    event_type="mini_game_lock_tap",
                    target_audience=AudienceTarget.all,
                    payload={},
                ),
            ),
        )

    def on_deadline_expired(
        self,
        snapshot: ResolvedMiniGameSnapshot,
        *,
        state: dict[str, Any],
        participants: list[tuple[UUID, UUID]],
        accepted_submissions: list[MiniGameSubmission],
        now: datetime,
    ) -> MechanicProgress:
        return MechanicProgress(state=dict(state), finalize_status="timed_out")

    def score(
        self, snapshot: ResolvedMiniGameSnapshot, submissions: list[MiniGameSubmission]
    ) -> dict[str, Any]:
        return {"pins": {}, "finish": {}}

    def score_saved_state(
        self,
        snapshot: ResolvedMiniGameSnapshot,
        submissions: list[MiniGameSubmission],
        state: dict[str, Any],
    ) -> dict[str, Any]:
        return {
            # The seats' pin counts, in the field the result screens read.
            "claim-counts": dict(state["pins"]),
            "pins": dict(state["pins"]),
            "finish": dict(state["finish"]),
            "reached": dict(state["reached"]),
            "hits": dict(state["hits"]),
            "misses": dict(state["misses"]),
            "racers": list(state["racers"]),
            "total": state["total"],
            "heat_ms": snapshot.rules["heat_ms"],
        }

    def standing(
        self,
        snapshot: ResolvedMiniGameSnapshot,
        submissions: list[MiniGameSubmission],
        outcome: dict[str, Any],
    ) -> list[list[str]]:
        """Places, best first. A shared lead pays nobody, so it returns none."""
        if not outcome.get("racers"):
            return []
        tiers = _tiers(outcome, int(outcome["heat_ms"]))
        top = tiers[0]
        if len(top) > 1:
            return []
        return tiers
