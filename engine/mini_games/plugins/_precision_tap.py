"""Presses against a common triangular sweep, scored by the engine.

Two shapes, chosen by the rules:

- One press (no ``pins`` rule): a single tap scored by its distance in time
  from the middle of the sweep. The tie-break duel plays this.
- Pins (a ``pins`` list): after a ``lead_ms`` count-in, each pin is live for
  ``live_ms`` and the next starts ``pin_ms`` after the last one did. Each pin
  has its own sweep speed (``period_ms``), gold line (``target``, per mille of
  the track) and drawn gold width (``half_width``). A player taps once per
  pin; a tap scores how far the marker was from the gold line, in per mille of
  the track, and a missed pin scores the whole track. The lowest total ranks
  first. Players who never tap are not ranked, so a lone tapper takes it.
"""

from __future__ import annotations

from datetime import datetime
from itertools import groupby
from typing import Any
from uuid import UUID

from engine.db.orm import MiniGameSubmission
from engine.events.models import AudienceTarget, EventCategory
from engine.mini_games.audience_view import AudienceRule
from engine.mini_games.resolver import ResolvedMiniGameSnapshot
from engine.mini_games.runtime import MechanicEventDirective, MechanicProgress

MECHANIC_TYPE = "precision-tap"
# How far a phone's shared clock may run ahead of the engine's.
CLOCK_SKEW_MS = 1000
# The track, in per mille: a missed pin scores all of it.
TRACK = 1000
MAX_PINS = 5


def _distance(offset: int, period: int) -> int:
    """The two crossings of the middle of a triangular sweep."""
    position = offset % period
    quarter = period // 4
    return min(abs(position - quarter), abs(position - 3 * quarter))


def _is_int(value: Any) -> bool:
    return type(value) is int


def pin_position(since_live: int, period: int) -> int:
    """Where a pin's marker is, in per mille of the track. It is at the left
    edge when the pin goes live and sweeps across and back once a period."""
    phase = since_live % period
    return TRACK - abs((2 * TRACK * phase) // period - TRACK)


def pin_windows(rules: dict[str, Any]) -> list[tuple[int, int]]:
    """Each pin's live window, [start, end) in ms from the run's start."""
    lead, pin, live = rules["lead_ms"], rules["pin_ms"], rules["live_ms"]
    return [
        (lead + index * pin, lead + index * pin + live)
        for index in range(len(rules["pins"]))
    ]


def _check_pins(rules: dict[str, Any], duration_ms: int) -> None:
    pins = rules.get("pins")
    lead, pin, live = rules.get("lead_ms"), rules.get("pin_ms"), rules.get("live_ms")
    if (
        not isinstance(pins, list)
        or not 1 <= len(pins) <= MAX_PINS
        or type(lead) is not int
        or type(pin) is not int
        or type(live) is not int
        or lead < 0
        or not 0 < live <= pin
    ):
        raise ValueError("invalid precision tap pins")
    for entry in pins:
        if (
            not isinstance(entry, dict)
            or not all(
                _is_int(entry.get(key)) for key in ("period_ms", "target", "half_width")
            )
            or entry["period_ms"] <= 0
            or not 0 <= entry["target"] <= TRACK
            or not 0 < entry["half_width"] < TRACK // 2
        ):
            raise ValueError("invalid precision tap pin")
    if pin_windows(rules)[-1][1] > duration_ms:
        raise ValueError("precision tap pins run past the game's clock")


def _pin_of(rules: dict[str, Any], offset: int) -> tuple[int, int] | None:
    """The pin a tap at ``offset`` counts for, and the moment it is judged at.

    A tap in a pin's live window counts as it is. One between pins counts for
    the pin just gone, at its last live moment: only a phone clock running
    ahead puts it there, and that phone was showing the pin. One in the
    count-in counts for nothing."""
    for index, (start, end) in reversed(list(enumerate(pin_windows(rules)))):
        if offset >= start:
            return index, min(offset, end - 1)
    return None


def pin_miss(rules: dict[str, Any], index: int, offset: int) -> int:
    """How far a tap on pin ``index`` at ``offset`` was from its gold line."""
    entry = rules["pins"][index]
    start = pin_windows(rules)[index][0]
    target: int = entry["target"]
    return abs(pin_position(offset - start, entry["period_ms"]) - target)


class PrecisionTapPlugin:
    mechanic_type = MECHANIC_TYPE
    audience_rule = AudienceRule(
        public_state=(
            "period_ms",
            "target_half_width_ms",
            "contenders",
            "pressed",
            "taps",
        ),
        own_state=("eligible",),
    )

    def prepare_run(
        self,
        snapshot: ResolvedMiniGameSnapshot,
        *,
        run_id: UUID,
        participants: list[tuple[UUID, UUID]],
    ) -> ResolvedMiniGameSnapshot:
        period = snapshot.rules.get("period_ms")
        width = snapshot.rules.get("target_half_width_ms")
        if (
            type(period) is not int
            or not period
            or period % 4 != 0
            or type(width) is not int
            or not 0 < width < period // 4
        ):
            raise ValueError("invalid precision tap window")
        if "pins" in snapshot.rules:
            _check_pins(snapshot.rules, snapshot.duration_seconds * 1000)
        if not snapshot.min_players <= len(participants) <= snapshot.max_players:
            raise ValueError("precision tap has an invalid player count")
        return snapshot

    def initialize_state(
        self,
        snapshot: ResolvedMiniGameSnapshot,
        *,
        participants: list[tuple[UUID, UUID]],
        now: datetime,
    ) -> MechanicProgress:
        state: dict[str, Any] = {
            "period_ms": snapshot.rules["period_ms"],
            "target_half_width_ms": snapshot.rules["target_half_width_ms"],
            "contenders": [str(participant) for _, participant in participants],
            "pressed": [],
            "eligible": {str(character): True for character, _ in participants},
        }
        if "pins" in snapshot.rules:
            # Each contender's tap on each pin, public as it lands: the room
            # watches the taps go in, and a tap shown cannot help anyone aim.
            count = len(snapshot.rules["pins"])
            state["taps"] = {
                str(participant): [None] * count for _, participant in participants
            }
        return MechanicProgress(state=state)

    def validate_payload(self, payload: dict[str, Any]) -> None:
        if payload.get("tap") is not True:
            raise ValueError("a tap is required")
        if type(payload.get("offset_ms")) is not int:
            raise ValueError("the marker offset at the tap is required")

    def stamp_submission(
        self,
        snapshot: ResolvedMiniGameSnapshot,
        *,
        payload: dict[str, Any],
        received_at: datetime,
        deadline: datetime | None,
    ) -> dict[str, Any]:
        if deadline is None:
            raise ValueError("press is outside the scoring window")
        duration = snapshot.duration_seconds * 1000
        arrived = round(duration - (deadline - received_at).total_seconds() * 1000)
        if not 0 <= arrived < duration:
            raise ValueError("press is outside the scoring window")
        # The phone's reported time is trusted, so network delay cannot decide
        # the result. Arrival caps it: no tap can have seen a later marker. A cap,
        # not a refusal, so a phone with a fast clock still gets its tap in.
        offset = min(payload["offset_ms"], arrived + CLOCK_SKEW_MS)
        offset = min(max(offset, 0), duration - 1)
        if "pins" not in snapshot.rules:
            return {"elapsed_ms": offset}
        found = _pin_of(snapshot.rules, offset)
        if found is None:
            raise ValueError("press is before the first pin")
        pin, judged = found
        return {"elapsed_ms": judged, "pin": pin}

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
        by_character = {
            character: participant for character, participant in participants
        }
        participant = by_character.get(submission.character_id)
        if participant is None:
            raise ValueError("player is not eligible for this run")
        pressed = state["pressed"]
        if str(participant) in pressed:
            raise ValueError("press is already locked")
        if "pins" in snapshot.rules:
            taps = {key: list(row) for key, row in state["taps"].items()}
            row = taps[str(participant)]
            pin = submission.payload["pin"]
            if row[pin] is not None:
                raise ValueError("this pin is already locked")
            row[pin] = submission.payload["elapsed_ms"]
            if all(mark is not None for mark in row):
                pressed = [*pressed, str(participant)]
            state = {**state, "taps": taps}
        else:
            pressed = [*pressed, str(participant)]
        return MechanicProgress(
            state={**state, "pressed": pressed},
            finalize_status="completed" if len(pressed) == len(participants) else None,
            events=(
                MechanicEventDirective(
                    category=EventCategory.state_transition,
                    event_type="mini_game_precision_press",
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
        return MechanicProgress(finalize_status="timed_out")

    def score(
        self, snapshot: ResolvedMiniGameSnapshot, submissions: list[MiniGameSubmission]
    ) -> dict[str, Any]:
        if "pins" in snapshot.rules:
            return self._score_pins(snapshot.rules, submissions)
        period = snapshot.rules["period_ms"]
        marks: dict[str, int] = {}
        scored: dict[str, int] = {}
        for submission in submissions:
            character = str(submission.character_id)
            elapsed = submission.payload["elapsed_ms"]
            marks[character] = elapsed
            scored[character] = _distance(elapsed, period)
        return {"scores": scored, "landing_marks": marks}

    @staticmethod
    def _score_pins(
        rules: dict[str, Any], submissions: list[MiniGameSubmission]
    ) -> dict[str, Any]:
        count = len(rules["pins"])
        marks: dict[str, list[int | None]] = {}
        for submission in submissions:
            row = marks.setdefault(str(submission.character_id), [None] * count)
            pin = submission.payload["pin"]
            if row[pin] is None:
                row[pin] = submission.payload["elapsed_ms"]
        scored = {
            character: sum(
                TRACK if mark is None else pin_miss(rules, pin, mark)
                for pin, mark in enumerate(row)
            )
            for character, row in marks.items()
        }
        return {"scores": scored, "landing_marks": marks}

    def standing(
        self,
        snapshot: ResolvedMiniGameSnapshot,
        submissions: list[MiniGameSubmission],
        outcome: dict[str, Any],
    ) -> list[list[str]]:
        scores: dict[str, int] = outcome["scores"]
        by_score = sorted(scores, key=scores.__getitem__)
        return [list(tier) for _, tier in groupby(by_score, key=scores.__getitem__)]
