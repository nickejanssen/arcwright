"""ContentEvent and presentation-hint models for the multi-surface event system.

Schema source of truth: docs/architecture/08-event-system.md S8.2.
Layered classification rationale: docs/decisions/0008-content-event-type-layering.md.
"""

from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Any, Optional
from uuid import UUID, uuid4

from pydantic import BaseModel, Field, model_validator


class AudienceTarget(str, Enum):
    all = "all"
    host_only = "host_only"
    specific_player = "specific_player"
    shared_display = "shared_display"


class EventCategory(str, Enum):
    narrative = "narrative"
    character_dialogue = "character_dialogue"
    private_delivery = "private_delivery"
    acknowledgement = "acknowledgement"
    state_transition = "state_transition"
    input_request = "input_request"
    system = "system"


class PresentationHints(BaseModel):
    emotion: Optional[str] = None
    urgency: Optional[str] = None
    voice_hint: Optional[str] = None
    animation_hint: Optional[str] = None
    lighting_hint: Optional[str] = None
    pause_before_ms: int = 0
    scene_id: Optional[str] = None
    """Names how a surface may stage this line as one step of a sequence. The
    engine does not read what the names mean."""
    scene_data: Optional[dict[str, Any]] = None
    """What that staging shows. Opaque to the engine."""
    duration_ms: Optional[int] = Field(default=None, gt=0)
    """How long a staged line holds the screen before the next one."""
    voice_ms: Optional[int] = Field(default=None, gt=0)
    """How long the line's recorded voice lasts, so the hold outlasts it. A
    surface may play it, starting after ``pause_before_ms``."""
    voice_rate: float = Field(default=1.0, ge=0.75, le=1.5)
    """Authored pitch-preserving playback rate for the recorded line."""


class ContentEvent(BaseModel):
    event_id: UUID = Field(default_factory=uuid4)
    session_id: UUID
    timestamp: datetime
    category: EventCategory
    event_type: str = Field(min_length=1)
    actor_id: Optional[UUID] = None
    target_audience: AudienceTarget
    target_player_id: Optional[UUID] = None
    payload: dict[str, Any] = Field(default_factory=dict)
    presentation_hints: PresentationHints = Field(default_factory=PresentationHints)
    sequence_number: int = 0

    @model_validator(mode="after")
    def _check_specific_player_target(self) -> "ContentEvent":
        if (
            self.target_audience is AudienceTarget.specific_player
            and self.target_player_id is None
        ):
            raise ValueError(
                "target_player_id is required when target_audience is specific_player"
            )
        if (
            self.target_audience is not AudienceTarget.specific_player
            and self.target_player_id is not None
        ):
            raise ValueError(
                "target_player_id may only be set when target_audience is specific_player"
            )
        return self
