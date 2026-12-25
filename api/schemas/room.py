"""Reply and request shapes for the room view, seat, survey and hand-over
routes (AW-331, spec 0095 M1, M3 and M6)."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Literal, Optional
from uuid import UUID

from pydantic import BaseModel, Field

from api.schemas import ClosingResponse, LobbyJoinResponse


class RoomPlayerResponse(BaseModel):
    participant_id: str
    display_name: Optional[str] = None
    ready: bool
    locked: bool
    answered_survey: bool
    is_host: bool
    budget: int | None = None
    wins: int | None = None


class NextGameResponse(BaseModel):
    game_id: str
    prize: int


class BriefingResponse(BaseModel):
    """The rules now showing. Both are None before a theory phase."""

    game_id: Optional[str] = None
    definition_version: Optional[str] = None
    tie_break_attempt: Optional[int] = None


class PlanObjectResponse(BaseModel):
    """A found object a player chose to show: its name and drawing key only."""

    label: str
    name: Optional[str] = None
    drawing: Optional[str] = None


class PlanCardResponse(BaseModel):
    """One find a player chose to show, newest last by ``seq``."""

    seq: int
    participant_id: str
    subject_id: str
    subject_label: str
    subject_name: Optional[str] = None
    number: Optional[int] = None
    found: list[PlanObjectResponse]


class PlanPlaceResponse(BaseModel):
    subject_id: str
    number: int
    kind: str
    label: str
    name: Optional[str] = None
    x: float
    y: float
    visitors: list[str]
    searched: bool = False


class PlanSquirmResponse(BaseModel):
    """A subject reacted to a finding a player showed: who, and which subject.
    Nothing about what was said or shown."""

    seq: int
    participant_id: str
    subject_id: str
    subject_label: str
    subject_name: Optional[str] = None


class PlanWhereaboutsResponse(BaseModel):
    """The place on the plan a player searched last. Never what they found."""

    seq: int
    participant_id: str
    subject_id: str


class PlanResponse(BaseModel):
    places: list[PlanPlaceResponse]
    cards: list[PlanCardResponse]
    squirms: list[PlanSquirmResponse] = Field(default_factory=list)
    activity: list[dict[str, str | int]] = Field(default_factory=list)
    inactive: bool = False
    visit_revision: int = 0
    whereabouts: list[PlanWhereaboutsResponse] = Field(default_factory=list)


class RoomResponse(BaseModel):
    """What the shared screen rebuilds itself from. Public only: nothing here is
    private to a player, and it needs no sign-in."""

    session_status: str
    round_title: Optional[str] = None
    phase: Optional[str] = None
    phase_entry: Optional[int] = None
    deadline_at: Optional[datetime] = None
    seconds_left: Optional[float] = None
    paused: bool
    paused_by: Optional[str] = None
    lines: list[dict[str, Any]] = Field(default_factory=list)
    players: list[RoomPlayerResponse]
    ready_count: int
    player_count: int
    over: bool
    closing: Optional[ClosingResponse] = None
    """Typed so a field the engine adds reaches the room only once it is
    declared here: anything else is dropped."""
    notice: Optional[str] = None
    briefing: Optional[BriefingResponse] = None
    host_paced: bool = False
    host_page: int = 0
    waiting_for: list[str] = Field(default_factory=list)
    eligible_to_play: list[str] = Field(default_factory=list)
    plan: Optional[PlanResponse] = None
    next_game: NextGameResponse | None = None


class SeatResponse(BaseModel):
    participant_id: UUID
    display_name: Optional[str] = None
    role: Literal["host", "player"]


class SurveyRequest(BaseModel):
    answers: dict[str, int | str]
    comment: Optional[str] = None


class SurveyResponse(BaseModel):
    answered: bool
    answers: dict[str, int | str] = Field(default_factory=dict)
    comment: Optional[str] = None


class HandOverRequest(BaseModel):
    to_participant_id: UUID


class HandOverResponse(BaseModel):
    host_participant_id: UUID


class RetryStateResponse(BaseModel):
    available: bool
    session_id: UUID | None = None
    join_code: str | None = None


class ClaimSeatRequest(BaseModel):
    join_token: str = Field(min_length=1, max_length=256, repr=False)
    join_attempt_key: str = Field(pattern=r"^[0-9a-f]{64}$", repr=False)


class RetryStartedResponse(RetryStateResponse):
    claim: LobbyJoinResponse | None = None
