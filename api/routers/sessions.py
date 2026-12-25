"""Session lifecycle endpoints.

Architecture: docs/architecture/09-developer-api.md §9.2.
Route handlers are thin: validate input, call engine service, return response.
No arc execution logic here.

Endpoint summary (base path /v1/sessions):
  POST   /                      API key          Create session
  POST   /host                   Firebase account Create session (authenticated host)
  GET    /{id}                   API key|host JWT Session state
  POST   /{id}/start             host seat|host JWT   Start arc
  POST   /{id}/pause             seated player|host JWT  Pause arc + snapshot
  POST   /{id}/resume            seated player|host JWT  Resume arc from snapshot
  POST   /{id}/end               host seat|host JWT   End session
  POST   /{id}/superseded-by     API key          Close a session a new one replaced
  POST   /{id}/retry/host-token  host JWT         Host sign-in for its retry session
  POST   /{id}/replay-intent     host JWT         Record post-session replay intent
  GET    /{id}/join              public           Exchange join token for player JWT
  POST   /{id}/join              public           Same as above (nightcap-web sends POST)
"""

from __future__ import annotations

from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, HTTPException, Query
from firebase_admin import auth as firebase_auth
from sqlalchemy.ext.asyncio import AsyncSession

from api.auth import (
    ApiCaller,
    FirebaseAccount,
    JwtClaims,
    _ensure_firebase_app,
    require_api_key,
    require_api_key_or_host_jwt,
    require_firebase_account,
    require_host_jwt,
)
from api.auth.seat import require_host_control, require_seated_or_host
from api.routers.events import _get_or_create_session_state
from api.schemas import (
    AddPlayerResponse,
    CreateSessionRequest,
    CreateSessionResponse,
    EndSessionRequest,
    HostSignInResponse,
    JoinSessionResponse,
    ReplayIntentRequest,
    SessionStateResponse,
    StartSessionRequest,
    SupersedeSessionRequest,
)
from engine.db import get_async_session
from engine.narrator.bridge import generate_narrator_bridge
from engine.session.service import (
    RoomCodeAllocationError,
    SessionCapacityError,
    SessionNotFoundError,
    SessionStateError,
    _session_service,
)
from engine.telemetry.costs import get_cost_summary

router = APIRouter(prefix="/sessions", tags=["sessions"])


@router.post("", response_model=CreateSessionResponse, status_code=201)
async def create_session(
    body: CreateSessionRequest,
    caller: ApiCaller = Depends(require_api_key),
    db: AsyncSession = Depends(get_async_session),
) -> CreateSessionResponse:
    """Create a new session from an arc definition (developer API-key path).

    Returns session_id, a join URL for players, and a host_token (Firebase custom
    token) the host exchanges for an ID token via the Firebase client SDK.
    Each call mints a fresh anonymous host identity; developer tooling has
    no stable Firebase account to attach the session to.
    """
    return await _create_session_response(db, body, host_account_id=uuid4())


@router.post("/host", response_model=CreateSessionResponse, status_code=201)
async def create_host_session(
    body: CreateSessionRequest,
    account: FirebaseAccount = Depends(require_firebase_account),
    db: AsyncSession = Depends(get_async_session),
) -> CreateSessionResponse:
    """Create a new session authenticated by a Firebase host account token.

    Unlike POST / (developer API-key path), this persists the caller's
    stable Firebase account identity as ``host_account_id`` — repeat
    sessions from the same signed-in host reuse the same account row
    instead of minting a new anonymous host identity every time.
    """
    host_account_id = await _session_service.ensure_account_for_firebase_uid(
        db, firebase_uid=account.uid, email=account.email
    )
    return await _create_session_response(db, body, host_account_id=host_account_id)


async def _create_session_response(
    db: AsyncSession, body: CreateSessionRequest, host_account_id: UUID
) -> CreateSessionResponse:
    try:
        session, host_join_token = await _session_service.create_session(
            db,
            arc_id=body.arc_id,
            host_account_id=host_account_id,
            quality_tier=body.quality_tier,
        )
    except RoomCodeAllocationError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc

    host_token = _host_token(session.session_id, host_account_id)

    join_url = f"/v1/sessions/{session.session_id}/join"
    # The dependency's own commit runs after the response has gone, and the
    # caller reads this session straight away (AW-401).
    await db.commit()
    return CreateSessionResponse(
        session_id=session.session_id,
        join_url=join_url,
        host_token=host_token,
        host_join_token=host_join_token,
    )


def _host_token(session_id: UUID, host_account_id: UUID) -> str:
    """A Firebase custom token that makes its holder this session's host."""
    _ensure_firebase_app()
    host_claims = {
        "arcwright_role": "host",
        "arcwright_session_id": str(session_id),
        "arcwright_player_id": str(host_account_id),
    }
    token = firebase_auth.create_custom_token(f"session:{session_id}:host", host_claims)
    return str(token.decode("utf-8"))


@router.post("/{session_id}/retry/host-token", response_model=HostSignInResponse)
async def retry_host_token(
    session_id: UUID,
    claims: JwtClaims = Depends(require_host_jwt),
    db: AsyncSession = Depends(get_async_session),
) -> HostSignInResponse:
    """Give this session's host the sign-in for the session Try again made from
    it, and for no other (D-226)."""
    _require_session_claim_match(session_id, claims)
    if claims.session_id is None:
        raise HTTPException(status_code=403, detail="Token names no session")
    successor = await _session_service.retry_successor(db, session_id)
    if successor is None:
        raise HTTPException(status_code=404, detail="No retry game")
    return HostSignInResponse(
        session_id=successor.session_id,
        host_token=_host_token(successor.session_id, successor.host_account_id),
    )


@router.get("/{session_id}", response_model=SessionStateResponse)
async def get_session(
    session_id: UUID,
    caller: ApiCaller | JwtClaims = Depends(require_api_key_or_host_jwt),
    db: AsyncSession = Depends(get_async_session),
) -> SessionStateResponse:
    """Return current session state (status, beat, player count, cost consumed)."""
    if isinstance(caller, JwtClaims):
        _require_session_claim_match(session_id, caller)
    session = await _session_service.get_session(db, session_id)
    if session is None:
        raise HTTPException(status_code=404, detail="Session not found")
    return await _session_to_state_response(db, session)


@router.post("/{session_id}/start", response_model=SessionStateResponse)
async def start_session(
    session_id: UUID,
    body: StartSessionRequest | None = None,
    claims: JwtClaims = Depends(require_host_control),
    db: AsyncSession = Depends(get_async_session),
) -> SessionStateResponse:
    """Start the session arc; triggers the introduction beat."""
    _require_session_claim_match(session_id, claims)
    try:
        session = await _session_service.start_session(
            db, session_id, alternate_opening=bool(body and body.alternate_opening)
        )
    except SessionNotFoundError:
        raise HTTPException(status_code=404, detail="Session not found")
    except SessionStateError as exc:
        raise HTTPException(status_code=409, detail=str(exc))
    return await _session_to_state_response(db, session)


@router.post("/{session_id}/pause", response_model=SessionStateResponse)
async def pause_session(
    session_id: UUID,
    claims: JwtClaims = Depends(require_seated_or_host),
    db: AsyncSession = Depends(get_async_session),
) -> SessionStateResponse:
    """Pause the arc and snapshot state at the current beat boundary."""
    _require_session_claim_match(session_id, claims)
    try:
        session = await _session_service.pause_session(
            db,
            session_id,
            paused_by=claims.player_id if claims.role == "player" else None,
        )
    except SessionNotFoundError:
        raise HTTPException(status_code=404, detail="Session not found")
    except SessionStateError as exc:
        raise HTTPException(status_code=409, detail=str(exc))
    return await _session_to_state_response(db, session)


@router.post("/{session_id}/resume", response_model=SessionStateResponse)
async def resume_session(
    session_id: UUID,
    claims: JwtClaims = Depends(require_seated_or_host),
    db: AsyncSession = Depends(get_async_session),
) -> SessionStateResponse:
    """Resume the arc from the nearest beat snapshot."""
    _require_session_claim_match(session_id, claims)
    try:
        session, snapshot = await _session_service.resume_session(db, session_id)
    except SessionNotFoundError:
        raise HTTPException(status_code=404, detail="Session not found")
    except SessionStateError as exc:
        raise HTTPException(status_code=409, detail=str(exc))
    bridge_event = await generate_narrator_bridge(
        db, session_id, snapshot, session.quality_tier.value, arc_id=session.arc_id
    )
    bus, _registry = _get_or_create_session_state(session_id)
    await bus.publish(bridge_event)
    return await _session_to_state_response(db, session)


@router.post("/{session_id}/end", response_model=SessionStateResponse)
async def end_session(
    session_id: UUID,
    claims: JwtClaims = Depends(require_host_control),
    db: AsyncSession = Depends(get_async_session),
    body: EndSessionRequest | None = None,
) -> SessionStateResponse:
    """End the session and write the session_completed telemetry event."""
    _require_session_claim_match(session_id, claims)
    completion_type = body.completion_type if body is not None else "full_arc"
    killer_identified = body.killer_identified if body is not None else False
    try:
        session = await _session_service.end_session(
            db,
            session_id,
            completion_type=completion_type,
            killer_identified=killer_identified,
        )
    except SessionNotFoundError:
        raise HTTPException(status_code=404, detail="Session not found")
    except SessionStateError as exc:
        raise HTTPException(status_code=409, detail=str(exc))
    return await _session_to_state_response(db, session)


@router.post("/{session_id}/superseded-by", status_code=204, response_model=None)
async def supersede_session(
    session_id: UUID,
    body: SupersedeSessionRequest,
    caller: ApiCaller = Depends(require_api_key),
    db: AsyncSession = Depends(get_async_session),
) -> None:
    """Close a session because a newly created session has replaced it."""
    try:
        await _session_service.supersede_session(
            db, session_id, body.session_id, allow_running=body.allow_running
        )
    except SessionNotFoundError:
        raise HTTPException(status_code=404, detail="Session not found")
    except SessionStateError as exc:
        raise HTTPException(status_code=409, detail=str(exc))
    # Phones read the lobby on a poll, so the change is saved before the reply.
    await db.commit()


@router.post("/{session_id}/replay-intent", status_code=204, response_model=None)
async def write_replay_intent(
    session_id: UUID,
    body: ReplayIntentRequest,
    claims: JwtClaims = Depends(require_host_jwt),
    db: AsyncSession = Depends(get_async_session),
) -> None:
    """Write the host-reported replay-intent telemetry signal."""
    _require_session_claim_match(session_id, claims)
    try:
        await _session_service.write_replay_intent(
            db,
            session_id,
            intent=body.intent,
            collection_method=body.collection_method,
        )
    except SessionNotFoundError:
        raise HTTPException(status_code=404, detail="Session not found")


@router.post("/{session_id}/players", response_model=AddPlayerResponse, status_code=201)
async def add_player(
    session_id: UUID,
    caller: ApiCaller = Depends(require_api_key),
    db: AsyncSession = Depends(get_async_session),
) -> AddPlayerResponse:
    """Create a player participant slot and return a join token."""
    try:
        participant, join_token = await _session_service.add_player(db, session_id)
    except SessionNotFoundError:
        raise HTTPException(status_code=404, detail="Session not found")
    except SessionCapacityError as exc:
        raise HTTPException(status_code=409, detail=str(exc))
    except SessionStateError as exc:
        raise HTTPException(status_code=409, detail=str(exc))
    join_url = f"/v1/sessions/{session_id}/join?token={join_token}"
    return AddPlayerResponse(
        participant_id=participant.participant_id,
        join_token=join_token,
        join_url=join_url,
    )


@router.api_route(
    "/{session_id}/join", methods=["GET", "POST"], response_model=JoinSessionResponse
)
async def join_session(
    session_id: UUID,
    token: str = Query(
        ..., description="Per-player join token distributed out of band"
    ),
    db: AsyncSession = Depends(get_async_session),
) -> JoinSessionResponse:
    """Validate a join token and return a Firebase custom token for the player.

    Documented as GET (docs/architecture/09-developer-api.md §9.2,
    specs 0041/0044) and side-effect-free — it looks up an existing
    participant by join token, it doesn't create one. Also accepts POST
    because nightcap-web's Worker sends POST with a JSON body carrying
    personalization_intake, which this handler doesn't read yet — both
    methods hit the same idempotent lookup.
    """
    participant = await _session_service.validate_join_token(db, session_id, token)
    if participant is None:
        raise HTTPException(status_code=403, detail="Invalid join token")

    _ensure_firebase_app()
    player_uid = f"session:{session_id}:player:{participant.participant_id}"
    player_claims = {
        "arcwright_role": participant.surface_type,
        "arcwright_session_id": str(session_id),
        "arcwright_player_id": str(participant.participant_id),
    }
    player_token_bytes = firebase_auth.create_custom_token(player_uid, player_claims)
    player_token = player_token_bytes.decode("utf-8")

    return JoinSessionResponse(
        session_id=session_id,
        player_id=participant.participant_id,
        character_id=participant.character_id,
        player_token=player_token,
    )


def _require_session_claim_match(session_id: UUID, claims: JwtClaims) -> None:
    """Reject requests where the JWT's session claim does not match the path."""
    if claims.session_id is not None and claims.session_id != session_id:
        raise HTTPException(
            status_code=403,
            detail="Token session_id does not match requested session",
        )


async def _session_to_state_response(db: AsyncSession, session) -> SessionStateResponse:  # type: ignore[no-untyped-def]
    cost_summary = await get_cost_summary(db, session_id=session.session_id)
    return SessionStateResponse(
        session_id=session.session_id,
        arc_id=session.arc_id,
        status=session.status,
        current_beat_id=session.current_beat_id,
        player_count=session.player_count,
        quality_tier=session.quality_tier,
        created_at=session.created_at,
        started_at=session.started_at,
        completed_at=session.completed_at,
        cost_consumed_usd=float(cost_summary.total_cost_usd),
    )
