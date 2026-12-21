"""API request and response schemas for the Arcwright REST API.

Architecture: docs/architecture/09-developer-api.md §9.2.
"""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import Annotated, Any, Literal, Optional, Union
from uuid import UUID

from pydantic import BaseModel, Field, TypeAdapter

from engine.session.models import QualityTier, SessionStatus


class CreateSessionRequest(BaseModel):
    arc_id: str
    quality_tier: QualityTier = QualityTier.standard


class CreateSessionResponse(BaseModel):
    session_id: UUID
    join_url: str
    host_token: str
    host_join_token: str


class SessionStateResponse(BaseModel):
    session_id: UUID
    arc_id: str
    status: SessionStatus
    current_beat_id: str
    player_count: int
    quality_tier: QualityTier
    created_at: datetime
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    cost_consumed_usd: float = 0.0


class AddPlayerResponse(BaseModel):
    participant_id: UUID
    join_token: str
    join_url: str


class JoinSessionResponse(BaseModel):
    session_id: UUID
    player_id: UUID
    character_id: UUID
    player_token: str


class CharacterSummaryResponse(BaseModel):
    character_id: UUID
    participant_id: UUID
    surface_type: str
    is_ai_controlled: bool


class CharacterListResponse(BaseModel):
    session_id: UUID
    characters: list[CharacterSummaryResponse]


class CharacterDetailResponse(BaseModel):
    session_id: UUID
    character_id: UUID
    participant_id: UUID
    surface_type: str
    is_ai_controlled: bool


class PlayerInputRequest(BaseModel):
    kind: Literal["action", "dialogue"]
    content: str = Field(min_length=1, max_length=4000)


class PlayerInputResponse(BaseModel):
    input_id: UUID
    session_id: UUID
    character_id: UUID
    participant_id: UUID
    kind: Literal["action", "dialogue"]
    content: str
    submitted_at: datetime


class AddAiCharacterRequest(BaseModel):
    behavior_profile: Optional[dict[str, Any]] = None


class AddAiCharacterResponse(BaseModel):
    participant_id: UUID
    character_id: UUID
    is_ai_controlled: bool


class KnowledgeAssertRequest(BaseModel):
    character_id: UUID
    fact_type: str = Field(min_length=1, max_length=64)
    fact_content: dict[str, Any]
    confidence: float = Field(default=1.0, ge=0.0, le=1.0)
    source_character_id: Optional[UUID] = None


class KnowledgeFactResponse(BaseModel):
    fact_id: UUID
    session_id: UUID
    character_id: UUID
    fact_type: str
    fact_content: dict[str, Any]
    confidence: float
    source_character_id: Optional[UUID] = None
    asserted_at: datetime
    revoked_at: Optional[datetime] = None


class CharacterKnowledgeResponse(BaseModel):
    session_id: UUID
    character_id: UUID
    facts: list[KnowledgeFactResponse]


class StartSessionRequest(BaseModel):
    alternate_opening: bool = False


class EndSessionRequest(BaseModel):
    completion_type: Literal["full_arc", "interrupted", "abandoned"] = "full_arc"
    killer_identified: bool = False


class ReplayIntentRequest(BaseModel):
    intent: Literal["yes", "no", "maybe", "not_asked"]
    collection_method: Literal["host_report", "in_app_prompt"]


class TmstVoteBreakdown(BaseModel):
    truth: int = Field(ge=0)
    lie: int = Field(ge=0)
    abstain: int = Field(ge=0)


class TmstInputActionPayload(BaseModel):
    action: Literal["input"]
    statement_text: str = Field(min_length=1, max_length=4000)
    declared_truth: bool


class TmstVoteActionPayload(BaseModel):
    action: Literal["vote"]
    target_character_id: UUID
    vote: Literal["truth", "lie"]


class TmstPresenceActionPayload(BaseModel):
    action: Literal["presence"]
    connected: bool


TmstSubmissionPayload = Annotated[
    Union[
        TmstInputActionPayload,
        TmstVoteActionPayload,
        TmstPresenceActionPayload,
    ],
    Field(discriminator="action"),
]
TMST_SUBMISSION_PAYLOAD_ADAPTER: TypeAdapter[TmstSubmissionPayload] = TypeAdapter(
    TmstSubmissionPayload
)


class SceneSweepClaimActionPayload(BaseModel):
    action: Literal["claim"]
    object_id: str = Field(min_length=1, max_length=64)


SCENE_SWEEP_SUBMISSION_PAYLOAD_ADAPTER: TypeAdapter[SceneSweepClaimActionPayload] = (
    TypeAdapter(SceneSweepClaimActionPayload)
)


class TmstPhaseStartedPayload(BaseModel):
    phase: Literal["input"]
    deadline: datetime
    participant_count: int = Field(ge=0)


class TmstPrivatePromptReadyPayload(BaseModel):
    phase: Literal["input"]


class TmstInputPhaseState(BaseModel):
    phase: Literal["input"]
    deadline_at: Optional[datetime] = None
    prompt_ready: bool
    submitted: bool


class TmstSpotlightStartedPayload(BaseModel):
    phase: Literal["spotlight"]
    target_character_id: UUID
    eligible_voter_ids: list[UUID]
    deadline: datetime


class TmstSpotlightSkippedPayload(BaseModel):
    target_character_id: UUID
    reason: Literal["disconnected"]


class TmstSpotlightPhaseState(BaseModel):
    phase: Literal["spotlight"]
    deadline_at: Optional[datetime] = None
    target_character_id: UUID
    connected_character_ids: list[UUID]
    eligible_voter_ids: list[UUID]
    is_spotlighted_player: bool
    can_vote: bool
    has_voted: bool


class TmstRevealResolvedPayload(BaseModel):
    phase: Literal["reveal"]
    target_character_id: UUID
    declared_truth: bool
    statement_text: str
    vote_breakdown: TmstVoteBreakdown
    abstaining_character_ids: list[UUID]


class TmstScoreboardReadyPayload(BaseModel):
    phase: Literal["scoreboard"]
    scores: dict[str, int]
    all_truth_round: bool
    all_lie_round: bool
    deflection_tendency: dict[str, dict[str, int]]


class SceneSweepObjectState(BaseModel):
    object_id: str
    archetype: str
    position: dict[str, float]


class SceneSweepBoardStartedPayload(BaseModel):
    phase: Literal["active"]
    objects: list[SceneSweepObjectState]


class SceneSweepObjectClaimedPayload(BaseModel):
    object_id: str
    claimed_count: int = Field(ge=0)


class SceneSweepBoardPhaseState(BaseModel):
    phase: Literal["active"]
    deadline_at: Optional[datetime] = None
    objects: list[SceneSweepObjectState]
    claimed_object_ids: list[str]


MiniGamePhaseState = Annotated[
    Union[
        TmstInputPhaseState,
        TmstSpotlightPhaseState,
        SceneSweepBoardPhaseState,
    ],
    Field(discriminator="phase"),
]
TmstPhaseState = MiniGamePhaseState


class MiniGameSubmissionResponse(BaseModel):
    submission_id: str
    is_accepted: bool
    rejection_reason: Optional[str] = None


class MiniGameRunResponse(BaseModel):
    run_id: UUID
    game_id: str
    definition_version: str
    status: str
    mechanic_type: Optional[str] = None
    deadline_at: Optional[datetime] = None
    phase_state: Optional[MiniGamePhaseState] = None
    runtime_state: dict[str, Any] = Field(default_factory=dict)
    presentation: dict[str, Any] = Field(default_factory=dict)
    my_submissions: list[MiniGameSubmissionResponse]


class MiniGameSubmissionRequest(BaseModel):
    submission_id: str = Field(min_length=1, max_length=256)
    payload: dict[str, Any]


class HostCommandRequest(BaseModel):
    command: Literal["cancel", "resolve", "release_fallback"]
    params: dict[str, Any] = Field(default_factory=dict)


class HostCommandResponse(BaseModel):
    run_id: UUID
    game_id: str
    status: str


class TaskTypeCostRow(BaseModel):
    task_type: str
    generation_count: int
    input_tokens: int
    output_tokens: int
    cost_usd: Decimal


class PlayerCountCostRow(BaseModel):
    player_count: int
    session_count: int
    generation_count: int
    cost_usd: Decimal


class CostSummaryResponse(BaseModel):
    # AC3: only actual logged values from generation_logs.
    # Pricing fields (revenue, margin, price_per_session, profit) are absent because
    # pricing design is deferred — see docs/architecture/13-cost-model.md §13.5.
    total_cost_usd: Decimal
    total_input_tokens: int
    total_output_tokens: int
    total_generation_count: int
    session_id: Optional[UUID] = None
    arc_id: Optional[str] = None
    by_task_type: list[TaskTypeCostRow]
    by_player_count: list[PlayerCountCostRow]


class LobbyPlayerEntry(BaseModel):
    participant_id: UUID
    character_id: UUID
    display_name: Optional[str] = None
    title: str | None = None


class LobbyStateResponse(BaseModel):
    session_id: UUID
    join_code: Optional[str]
    status: str
    current_beat_id: str
    is_terminal: bool
    min_players: int
    player_count: int
    has_alternate_opening: bool = False
    players: list[LobbyPlayerEntry]
    tonight: list[dict[str, str | int]] = Field(default_factory=list)
    successor_join_code: Optional[str] = None
    retry_session_id: UUID | None = None


class SupersedeSessionRequest(BaseModel):
    session_id: UUID
    allow_running: bool = False


class LobbyJoinRequest(BaseModel):
    name: str = Field(min_length=1, max_length=64)
    join_code: str = Field(min_length=1, max_length=8)
    join_attempt_key: str | None = Field(
        default=None, pattern=r"^[0-9a-f]{64}$", repr=False
    )


class LobbyJoinResponse(BaseModel):
    join_token: str
    participant_id: UUID
    session_id: UUID
    display_name: str
    character_id: UUID
    player_token: str


class RoundStateResponse(BaseModel):
    """The current beat, phase and deadline (spec 0093, Part C). Public facts
    only: no choice content, nothing private."""

    session_status: str
    beat_id: str
    beat_name: Optional[str] = None
    phase_entry: Optional[int] = None
    phase: Optional[str] = None
    phase_index: Optional[int] = None
    status: Optional[Literal["running", "paused", "ended"]] = None
    deadline_at: Optional[datetime] = None
    seconds_left: Optional[float] = None
    ready_count: int = 0
    player_count: int = 0
    lines: list[dict[str, Any]] = Field(default_factory=list)


class TimedResponseRequest(BaseModel):
    phase_entry: int = Field(ge=1)
    response_id: str = Field(min_length=1, max_length=100)
    option: str = Field(min_length=1, max_length=100)
    request_id: UUID


class BriefPinRequest(BaseModel):
    cast_id: str = Field(min_length=1, max_length=100)


class ReadyRequest(BaseModel):
    """Names the visit to a phase the player saw (``phase_entry`` from the
    round view). If the round has moved on, the request changes nothing."""

    phase_entry: int = Field(ge=1)


class MoveOnRequest(BaseModel):
    """Optionally names the visit to a phase the host saw. If the round has
    moved on, the request changes nothing."""

    phase_entry: Optional[int] = Field(default=None, ge=1)


class NextPageRequest(BaseModel):
    """The visit to a phase and the page the host saw. If either has moved on,
    the request changes nothing."""

    phase_entry: int = Field(ge=1)
    from_page: int = Field(ge=0, le=500)


class NextPageResponse(BaseModel):
    phase_entry: int
    page: int


class PhaseStateResponse(BaseModel):
    beat_id: str
    phase_entry: int
    phase: str
    status: Literal["running", "paused", "ended"]
    deadline_at: Optional[datetime] = None


class FoundObjectResponse(BaseModel):
    concept_id: str
    label: str
    name: Optional[str] = None
    drawing: Optional[str] = None


class MenuItemResponse(BaseModel):
    opportunity_id: str
    subject_id: str
    subject_kind: str
    subject_label: str
    subject_name: Optional[str] = None
    label: str
    cost: int
    taken: bool
    plan_x: Optional[float] = None
    plan_y: Optional[float] = None
    plan_number: Optional[int] = None
    found: list["FoundObjectResponse"] = Field(default_factory=list)
    shared: bool = False
    talks: bool = False
    visited_by_anyone: bool | None = None
    """True when this item opens a conversation with its subject."""


class RewardGrantResponse(BaseModel):
    """A mini-game reward this player was given. ``grant_id`` is the same ID the
    live ``mini_game_reward_granted`` message carries, so a phone shows each
    reward once. ``run_id`` and ``beat_id`` are for bookkeeping, not display."""

    grant_id: str
    run_id: str
    beat_id: str
    amount: int
    kind: str


class LockedPlaceResponse(BaseModel):
    """A place on this round's plan the player cannot open yet."""

    subject_id: str
    subject_kind: str
    subject_label: str
    subject_name: Optional[str] = None
    plan_x: float
    plan_y: float
    plan_number: int
    opens_round: int | None = None


class MenuResponse(BaseModel):
    open: bool
    remaining_budget: int
    items: list[MenuItemResponse]
    locked_places: list[LockedPlaceResponse] = Field(default_factory=list)
    plan_order: list[str] = Field(default_factory=list)
    rewards: list[RewardGrantResponse] = Field(default_factory=list)


class ChoiceRequest(BaseModel):
    choice_id: str = Field(min_length=1, max_length=128)
    opportunity_id: str = Field(min_length=1, max_length=128)
    phase_entry: int | None = Field(default=None, ge=0)


class ChoiceResponse(BaseModel):
    choice_id: str
    opportunity_id: str
    content: str
    gave: list[str]
    cost: int
    first_time: bool
    replayed: bool
    remaining_budget: int
    found: list[FoundObjectResponse] = Field(default_factory=list)


class ShareRequest(BaseModel):
    opportunity_id: str = Field(min_length=1, max_length=128)


class ShareResponse(BaseModel):
    opportunity_id: str
    found: list[FoundObjectResponse]


class ExchangeResponse(BaseModel):
    kind: Literal["question", "show"]
    prompt: str
    reply: str
    caught: Optional[bool] = None
    drawing: Optional[str] = None
    opportunity_id: Optional[str] = None
    found: list[FoundObjectResponse] = Field(default_factory=list)


class QuestionResponse(BaseModel):
    opportunity_id: str
    label: str


class ConversationResponse(BaseModel):
    """One player's conversation with one subject. Private to that player."""

    open: bool
    subject_id: str
    subject_label: str
    subject_name: Optional[str] = None
    opener_id: str
    opener_label: str
    opener_cost: int
    started: bool
    greeting: Optional[str] = None
    exchanges: list[ExchangeResponse]
    questions: list[QuestionResponse]
    can_show: bool
    show_options: list[FoundObjectResponse]
    remaining_budget: int


class ShowFindingRequest(BaseModel):
    subject_id: str = Field(min_length=1, max_length=128)
    concept_id: str = Field(min_length=1, max_length=128)


class ShowFindingResponse(BaseModel):
    concept_id: str
    caught: bool
    line: str
    found: list[FoundObjectResponse]


class HeldConceptResponse(BaseModel):
    concept_id: str
    label: str
    text: str
    found_from: Optional[str] = None
    found_in_beat: Optional[str] = None
    found_in_round_title: Optional[str] = None
    found_in_round_number: Optional[int] = None
    drawing: Optional[str] = None


class HoldingsResponse(BaseModel):
    concepts: list[HeldConceptResponse]


class TheoryOptionResponse(BaseModel):
    value: str
    label: str
    text: Optional[str] = None


class TheorySlotResponse(BaseModel):
    slot_id: str
    label: str
    kind: Literal["cast", "concept"]
    options: list[TheoryOptionResponse]


class AccountPartResponse(BaseModel):
    text: str
    slot_id: Optional[str] = None
    """None for written text; the slot's ID for a blank."""


class TheoryResponse(BaseModel):
    """A player's own saved theory. Carries no verdict."""

    state: Literal["none", "drafting", "locked", "no_theory"]
    answers: dict[str, str]
    proof: Optional[str] = None
    revision: int


class TheoryFormResponse(BaseModel):
    open: bool
    phase_entry: Optional[int] = None
    deadline_at: Optional[datetime] = None
    seconds_left: Optional[float] = None
    slots: list[TheorySlotResponse]
    account: list[AccountPartResponse]
    proof_options: list[TheoryOptionResponse]
    theory: TheoryResponse
    four_card_report: bool = False


class TheoryDraftRequest(BaseModel):
    answers: dict[str, str] = Field(default_factory=dict, max_length=64)
    proof: Optional[str] = Field(default=None, max_length=128)


class TheoryLockRequest(BaseModel):
    phase_entry: int = Field(ge=1)


class RevealAnswerResponse(BaseModel):
    value: str
    label: str


class RevealPlayerResponse(BaseModel):
    participant_id: str
    answer: Optional[RevealAnswerResponse] = None
    """None when the player had no theory."""


class RevealResponse(BaseModel):
    """The one answer each player gave in the slot the case shows first, and
    nothing else from any theory. No sign of right or wrong."""

    slot_id: str
    slot_label: str
    players: list[RevealPlayerResponse]


class ProofResponse(BaseModel):
    concept_id: str
    label: str
    text: str


class WinnerResponse(BaseModel):
    participant_id: str
    proof: Optional[ProofResponse] = None


class ResultPlayerResponse(BaseModel):
    participant_id: str
    solved: bool
    correct_count: int | None = None


class ResultResponse(BaseModel):
    """Who won (nobody, when ``winners`` is empty) and which rule decided it."""

    decided_by: Literal[
        "no_solver",
        "only_solver",
        "mini_game_wins",
        "mini_game_placings",
        "shared",
        "closest",
        "closest_tie",
        "duel",
        "duel_shared",
        "duel_unavailable",
    ]
    winners: list[WinnerResponse]
    players: list[ResultPlayerResponse]
    contenders: list[str] = Field(default_factory=list)
    winner_deferred: bool = False
    solution_sealed: bool = False
    """Nobody named the culprit: no payload says which answer was right."""
    report_size: int | None = None
    """How many cards a report has. None on a result saved before it was sent."""
    closest_wins: bool = False
    """With nobody solving it, the most cards right (two or more) still wins."""


class RecapLineResponse(BaseModel):
    participant_id: str
    text: str
    hints: dict[str, Any] = Field(default_factory=dict)


class RecapAwardResponse(BaseModel):
    kind: Literal["investigations_used", "subjects_looked_into", "investigations_left"]
    participants: list[str]


class RecapResponse(BaseModel):
    lines: list[RecapLineResponse]
    awards: list[RecapAwardResponse] = Field(default_factory=list)


class ClosingResponse(BaseModel):
    """What the closing sequence has reached. A part is null until its phase
    has begun; before the result phase there is no right or wrong in it."""

    reveal: Optional[RevealResponse] = None
    result: Optional[ResultResponse] = None
    recap: Optional[RecapResponse] = None


class PrivateSlotResponse(BaseModel):
    slot_id: str
    label: str
    right: bool | None = None
    """None when the solution is sealed."""


class LooseEndResponse(BaseModel):
    concept: str
    exposed_by: list[str]
    found: bool


class PrivateResultResponse(BaseModel):
    """A player's own result. Reaches only that player."""

    participant_id: str
    state: Literal["locked", "no_theory"]
    solved: bool
    slots: list[PrivateSlotResponse] = Field(default_factory=list)
    correct_count: int | None = None
    sealed: bool = False
    loose_ends: list[LooseEndResponse] = Field(default_factory=list)
