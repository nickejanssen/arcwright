"""The room view, the seat, survey answers and hand-over (AW-331, spec 0095).

Route handlers are thin: authenticate, call one engine function, map the
engine's refusal code to a status. No rule lives here.

Endpoints (base path /v1/sessions/{session_id}):
  GET  /room             none          The public room view, for the shared screen
  GET  /me/seat          player JWT    This seat's role: host or player
  GET  /me/survey        player JWT    This player's newest survey answers
  PUT  /me/survey        player JWT    Save (replace) this player's survey answers
  POST /host/hand-over   host control  Give the host seat to another seated player
"""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from datetime import datetime, timezone
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from api.auth import JwtClaims
from api.auth.seat import require_host_control
from api.routers.events import _get_or_create_session_state
from api.routers.lobby import signed_lobby_seat
from api.routers.mini_games import ParticipantContext, require_valid_participant
from api.schemas import ClosingResponse, LobbyJoinResponse
from api.schemas.room import (
    BriefingResponse,
    ClaimSeatRequest,
    HandOverRequest,
    HandOverResponse,
    NextGameResponse,
    PlanCardResponse,
    PlanObjectResponse,
    PlanPlaceResponse,
    PlanResponse,
    PlanSquirmResponse,
    PlanWhereaboutsResponse,
    RetryStartedResponse,
    RetryStateResponse,
    RoomPlayerResponse,
    RoomResponse,
    SeatResponse,
    SurveyRequest,
    SurveyResponse,
)
from engine.db import get_async_session
from engine.db.orm import SessionParticipant
from engine.events.models import ContentEvent
from engine.session import host_seat, phases, survey
from engine.session.phases import RoundError
from engine.session.room_view import room_view
from engine.session.service import (
    RoomCodeAllocationError,
    SessionNotFoundError,
    SessionStateError,
    _session_service,
)

router = APIRouter(prefix="/sessions", tags=["room"])

_NOT_FOUND = {"session_not_found"}
_FORBIDDEN = {"not_a_participant", "not_your_character"}
_UNPROCESSABLE = {"invalid_survey"}


def _now() -> datetime:
    return datetime.now(tz=timezone.utc)


def _publisher(session_id: UUID) -> Callable[[ContentEvent], Awaitable[ContentEvent]]:
    bus, _registry = _get_or_create_session_state(session_id)
    return bus.publish


def _refuse(error: RoundError) -> HTTPException:
    if error.code in _NOT_FOUND:
        status = 404
    elif error.code in _FORBIDDEN:
        status = 403
    elif error.code in _UNPROCESSABLE:
        status = 422
    else:
        status = 409
    return HTTPException(
        status_code=status, detail={"code": error.code, "message": str(error)}
    )


@router.get(
    "/{session_id}/room", response_model=RoomResponse, response_model_exclude_unset=True
)
async def get_room(
    session_id: UUID,
    db: AsyncSession = Depends(get_async_session),
) -> RoomResponse:
    """The public room view. No sign-in: the shared screen holds none, and every
    caller gets the same answer."""
    try:
        view = await room_view(db, session_id, _now())
    except RoundError as error:
        raise _refuse(error)
    return RoomResponse(
        session_status=view.session_status,
        round_title=view.round_title,
        phase=view.phase,
        phase_entry=view.phase_entry,
        deadline_at=view.deadline_at,
        seconds_left=view.seconds_left,
        paused=view.paused,
        paused_by=view.paused_by,
        lines=list(view.lines),
        players=[
            RoomPlayerResponse(
                participant_id=p.participant_id,
                display_name=p.display_name,
                ready=p.ready,
                locked=p.locked,
                answered_survey=p.answered_survey,
                is_host=p.is_host,
                budget=p.budget,
                wins=p.wins,
            )
            for p in view.players
        ],
        ready_count=view.ready_count,
        player_count=view.player_count,
        over=view.over,
        closing=(
            ClosingResponse.model_validate(view.closing)
            if view.closing is not None
            else None
        ),
        notice=view.notice,
        briefing=(
            BriefingResponse.model_validate(view.briefing)
            if view.briefing is not None
            else None
        ),
        host_paced=view.host_paced,
        host_page=view.host_page,
        waiting_for=list(view.waiting_for),
        eligible_to_play=list(view.eligible_to_play),
        next_game=NextGameResponse.model_validate(view.next_game)
        if view.next_game
        else None,
        plan=(
            PlanResponse(
                activity=list(view.plan.activity),
                inactive=view.plan.inactive,
                visit_revision=view.plan.visit_revision,
                places=[
                    PlanPlaceResponse(
                        subject_id=p.subject_id,
                        number=p.number,
                        kind=p.kind,
                        label=p.label,
                        name=p.name,
                        x=p.x,
                        y=p.y,
                        visitors=list(p.visitors),
                        searched=p.searched,
                    )
                    for p in view.plan.places
                ],
                cards=[
                    PlanCardResponse(
                        seq=c.seq,
                        participant_id=c.participant_id,
                        subject_id=c.subject_id,
                        subject_label=c.subject_label,
                        subject_name=c.subject_name,
                        number=c.number,
                        found=[
                            PlanObjectResponse(
                                label=f.label, name=f.name, drawing=f.drawing
                            )
                            for f in c.found
                        ],
                    )
                    for c in view.plan.cards
                ],
                squirms=[
                    PlanSquirmResponse(
                        seq=q.seq,
                        participant_id=q.participant_id,
                        subject_id=q.subject_id,
                        subject_label=q.subject_label,
                        subject_name=q.subject_name,
                    )
                    for q in view.plan.squirms
                ],
                whereabouts=[
                    PlanWhereaboutsResponse(
                        seq=w.seq,
                        participant_id=w.participant_id,
                        subject_id=w.subject_id,
                    )
                    for w in view.plan.whereabouts
                ],
            )
            if view.plan is not None
            else None
        ),
    )


@router.get("/{session_id}/me/seat", response_model=SeatResponse)
async def get_my_seat(
    session_id: UUID,
    who: ParticipantContext = Depends(require_valid_participant),
    db: AsyncSession = Depends(get_async_session),
) -> SeatResponse:
    """Whether this phone's seat is the host seat, so it knows which menu to show."""
    assert who.claims.player_id is not None
    name = await db.scalar(
        select(SessionParticipant.display_name).where(
            SessionParticipant.participant_id == who.claims.player_id
        )
    )
    is_host = await host_seat.is_host_seat(db, session_id, who.claims.player_id)
    return SeatResponse(
        participant_id=who.claims.player_id,
        display_name=name,
        role="host" if is_host else "player",
    )


@router.get("/{session_id}/me/survey", response_model=SurveyResponse)
async def get_my_survey(
    session_id: UUID,
    who: ParticipantContext = Depends(require_valid_participant),
    db: AsyncSession = Depends(get_async_session),
) -> SurveyResponse:
    """This player's newest answers. Nobody else can read them."""
    assert who.claims.player_id is not None
    try:
        saved = await survey.read_survey(db, session_id, who.claims.player_id)
    except RoundError as error:
        raise _refuse(error)
    if saved is None:
        return SurveyResponse(answered=False)
    return SurveyResponse(answered=True, answers=saved.answers, comment=saved.comment)


@router.put("/{session_id}/me/survey", response_model=SurveyResponse)
async def save_my_survey(
    session_id: UUID,
    body: SurveyRequest,
    who: ParticipantContext = Depends(require_valid_participant),
    db: AsyncSession = Depends(get_async_session),
) -> SurveyResponse:
    """Save this player's answers, replacing any earlier set."""
    assert who.claims.player_id is not None
    try:
        saved = await survey.save_survey(
            db,
            session_id,
            who.claims.player_id,
            dict(body.answers),
            body.comment,
            _now(),
        )
    except RoundError as error:
        raise _refuse(error)
    return SurveyResponse(answered=True, answers=saved.answers, comment=saved.comment)


@router.post("/{session_id}/host/hand-over", response_model=HandOverResponse)
async def hand_over(
    session_id: UUID,
    body: HandOverRequest,
    claims: JwtClaims = Depends(require_host_control),
    db: AsyncSession = Depends(get_async_session),
) -> HandOverResponse:
    """The host seat (or the operator key) gives the role to another seated
    player. The old host loses host controls at once."""
    outbox = phases.Outbox(session_id)
    async with phases.delivery_lock(session_id):
        try:
            new_host = await host_seat.hand_over(
                db, session_id, body.to_participant_id, _now(), outbox
            )
        except RoundError as error:
            raise _refuse(error)
        await db.commit()
        await outbox.flush(_publisher(session_id))
    return HandOverResponse(host_participant_id=new_host)


@router.get("/{session_id}/me/retry", response_model=RetryStateResponse)
async def retry_state(
    session_id: UUID,
    who: ParticipantContext = Depends(require_valid_participant),
    db: AsyncSession = Depends(get_async_session),
) -> RetryStateResponse:
    successor = await _session_service.retry_successor(db, session_id)
    return RetryStateResponse(
        available=await _session_service.retry_allowed(db, session_id),
        session_id=successor.session_id if successor else None,
        join_code=successor.join_code if successor else None,
    )


@router.post("/{session_id}/host/retry", response_model=RetryStartedResponse)
async def start_retry(
    session_id: UUID,
    body: ClaimSeatRequest,
    who: ParticipantContext = Depends(require_valid_participant),
    db: AsyncSession = Depends(get_async_session),
) -> RetryStartedResponse:
    async with phases.delivery_lock(session_id):
        try:
            (
                successor,
                participant,
            ) = await _session_service.create_successor_and_claim_host(
                db,
                session_id,
                who.claims.player_id,
                body.join_token,
                body.join_attempt_key,
            )
        except SessionNotFoundError as exc:
            raise HTTPException(status_code=403, detail="Host seat required") from exc
        except RoomCodeAllocationError as exc:
            raise HTTPException(status_code=503, detail=str(exc)) from exc
        except SessionStateError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc
        claim = await signed_lobby_seat(db, participant) if participant else None
        if participant is None:
            await db.commit()
    return RetryStartedResponse(
        available=True,
        session_id=successor.session_id,
        join_code=successor.join_code,
        claim=claim,
    )


@router.post("/{session_id}/me/claim-seat", response_model=LobbyJoinResponse)
async def claim_seat(
    session_id: UUID,
    body: ClaimSeatRequest,
    db: AsyncSession = Depends(get_async_session),
) -> LobbyJoinResponse:
    async with phases.delivery_lock(session_id):
        try:
            participant = await _session_service.claim_carried_seat(
                db,
                session_id,
                body.join_token,
                join_attempt_key=body.join_attempt_key,
            )
        except SessionNotFoundError as exc:
            raise HTTPException(status_code=403, detail="Invalid sign-in") from exc
        except SessionStateError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc
        return await signed_lobby_seat(db, participant)
