"""One press against a common triangular sweep, scored by the engine."""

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


def _distance(offset: int, period: int) -> int:
    """The two crossings of the middle of a triangular sweep."""
    position = offset % period
    quarter = period // 4
    return min(abs(position - quarter), abs(position - 3 * quarter))


class PrecisionTapPlugin:
    mechanic_type = MECHANIC_TYPE
    audience_rule = AudienceRule(
        public_state=("period_ms", "target_half_width_ms", "contenders", "pressed"),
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
        return MechanicProgress(
            state={
                "period_ms": snapshot.rules["period_ms"],
                "target_half_width_ms": snapshot.rules["target_half_width_ms"],
                "contenders": [str(participant) for _, participant in participants],
                "pressed": [],
                "eligible": {str(character): True for character, _ in participants},
            }
        )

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
        return {"elapsed_ms": min(max(offset, 0), duration - 1)}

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
        period = snapshot.rules["period_ms"]
        marks: dict[str, int] = {}
        scored: dict[str, int] = {}
        for submission in submissions:
            character = str(submission.character_id)
            elapsed = submission.payload["elapsed_ms"]
            marks[character] = elapsed
            scored[character] = _distance(elapsed, period)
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
