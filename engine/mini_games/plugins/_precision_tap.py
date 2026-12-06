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
PRECISION_MS = 10
MAX_CLOCK_LEAD_MS = 150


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
                "started_at": now.isoformat(),
                "period_ms": snapshot.rules["period_ms"],
                "target_half_width_ms": snapshot.rules["target_half_width_ms"],
                "contenders": [str(participant) for _, participant in participants],
                "pressed": [],
                "eligible": {str(character): True for character, _ in participants},
            }
        )

    def validate_payload(self, payload: dict[str, Any]) -> None:
        elapsed = payload.get("elapsed_ms")
        if type(elapsed) is not int or elapsed < 0:
            raise ValueError("elapsed_ms must be a nonnegative integer")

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
        elapsed = submission.payload["elapsed_ms"]
        since_start = (
            now - datetime.fromisoformat(state["started_at"])
        ).total_seconds() * 1000
        if (
            elapsed >= snapshot.duration_seconds * 1000
            or elapsed > since_start + MAX_CLOCK_LEAD_MS
        ):
            raise ValueError("press is outside the scoring window")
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
        width = snapshot.rules["target_half_width_ms"]
        marks: dict[str, int] = {}
        scored: dict[str, int] = {}
        for submission in submissions:
            character = str(submission.character_id)
            elapsed = submission.payload["elapsed_ms"]
            marks[character] = elapsed
            distance = _distance(elapsed, period)
            if distance <= width:
                scored[character] = distance // PRECISION_MS
        return {"scores": scored, "marks": marks}

    def standing(
        self,
        snapshot: ResolvedMiniGameSnapshot,
        submissions: list[MiniGameSubmission],
        outcome: dict[str, Any],
    ) -> list[list[str]]:
        scores: dict[str, int] = outcome["scores"]
        by_score = sorted(scores, key=scores.__getitem__)
        return [list(tier) for _, tier in groupby(by_score, key=scores.__getitem__)]
