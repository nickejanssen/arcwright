"""Session lifecycle service — DB-backed.

Architecture: docs/architecture/05-session-persistence.md, §9.2.

Session state lives in Postgres (or SQLite for tests). Each call takes
an ``AsyncSession`` so transactional scope is owned by the caller — the
FastAPI dependency commits per-request, the engine's resume path can
batch multiple writes in one transaction. Nothing in this module holds
in-process session state; cold processes can resume a paused session
purely from the database, which is what AW-220 AC2 requires.

Pause writes an ``arc_beat_states`` snapshot at the current beat
boundary (§5.4 step 4) and records a ``session_interrupted`` event log
entry (§5.4 step 6). Resume reads the most recent ``is_current``
snapshot and rebuilds ``current_beat_id`` from it; the caller is
responsible for materialising the chart via
``engine.session.snapshots.restore_chart_from_snapshot``. When no
snapshot exists the resume falls back to the arc's initial beat — the
documented AC3 exception.
"""

from __future__ import annotations

import re
import secrets
import string
from datetime import datetime, timezone
from hashlib import sha256
from typing import TYPE_CHECKING, Any
from uuid import UUID, uuid4

import structlog
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from engine.arc.registry import load_arc_definition
from engine.db.orm import (
    Account,
    ArcBeatState,
    Character,
    Decision,
    Event,
)
from engine.db.orm import (
    Session as OrmSession,
)
from engine.db.orm import (
    SessionParticipant as OrmParticipant,
)
from engine.safety.player_text import (
    NAME_MAX_LENGTH,
    PlayerTextRefused,
    check_display_name,
)
from engine.session.models import (
    QualityTier,
    Session,
    SessionParticipant,
    SessionStatus,
)
from engine.session.snapshots import load_current_snapshot, write_snapshot
from engine.telemetry.beats import build_beat_transition_payload
from engine.telemetry.session import (
    build_replay_intent_payload,
    build_session_completed_payload,
)

if TYPE_CHECKING:
    from engine.arc.models import ArcDefinition


class SessionNotFoundError(Exception):
    pass


class SessionStateError(Exception):
    pass


class RoomCodeAllocationError(SessionStateError):
    """No unique room code was found within the allocation limit."""


class SeatClosedError(SessionStateError):
    """No new seat can be taken. ``code`` is stable so a screen can read it:
    ``game_started``, ``game_over`` or ``room_full``."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code


class NameTakenError(SessionStateError):
    """Someone already seated has this name. ``suggestion`` is a free name that
    passes the name check, or None when there is none to offer."""

    code = "name_taken"

    def __init__(self, suggestion: str | None) -> None:
        super().__init__(self.code)
        self.suggestion = suggestion


class SessionCapacityError(Exception):
    pass


def _free_name(name: str, taken: set[str]) -> str | None:
    """``name`` with the first letter from B that makes it free, inside the cap."""
    # "Sam B" taken is offered "Sam C", not "Sam B B".
    name = re.sub(r" [^\W\d_]$", "", name)
    for letter in string.ascii_uppercase[1:]:
        suffix = f" {letter}"
        candidate = name[: NAME_MAX_LENGTH - len(suffix)].rstrip() + suffix
        if candidate.casefold() in taken:
            continue
        try:
            return check_display_name(candidate)
        except PlayerTextRefused:
            continue
    return None


_OVER_STATUSES = (SessionStatus.completed.value, SessionStatus.abandoned.value)


def _api_key_host_uid(account_id: UUID) -> str:
    """The identity given to the host account of a session made with the API key."""
    return f"session-host:{account_id}"


def _generate_join_code() -> str:
    return "".join(
        secrets.choice(string.ascii_uppercase + string.digits) for _ in range(6)
    )


class SessionService:
    """Stateless facade over the ORM session lifecycle tables.

    Methods are async and take an ``AsyncSession`` parameter; the caller
    owns commit/rollback. The class is kept as a facade (rather than
    module-level functions) so tests can monkeypatch a fresh instance
    into routers, mirroring the AW-217/AW-218 fixture pattern.
    """

    async def create_session(
        self,
        db: AsyncSession,
        *,
        arc_id: str,
        host_account_id: UUID,
        quality_tier: QualityTier = QualityTier.standard,
    ) -> tuple[Session, str]:
        """Create a new session row, a host participant slot, and the host
        ``accounts`` row if it does not already exist.

        Returns ``(session, host_join_token)``. The host token is the same
        out-of-band token format used for player joins (§9.2 GET /join).
        """
        orm_session = await self._create_room(db, arc_id, host_account_id, quality_tier)
        host_join_token = secrets.token_urlsafe(32)
        host_character = Character(behavior_profile={})
        db.add(host_character)
        await db.flush()
        host_participant = OrmParticipant(
            participant_id=uuid4(),
            session_id=orm_session.session_id,
            character_id=host_character.character_id,
            account_id=host_account_id,
            join_token=host_join_token,
            surface_type="host",
            is_ai_controlled=False,
        )
        db.add(host_participant)
        await db.flush()
        return _orm_session_to_pydantic(orm_session), host_join_token

    async def _create_room(
        self,
        db: AsyncSession,
        arc_id: str,
        host_account_id: UUID,
        quality_tier: QualityTier,
    ) -> OrmSession:
        arc_def = load_arc_definition(arc_id)
        if arc_def is None:
            raise SessionStateError(f"Unknown arc: {arc_id!r}")
        initial_beat_id = arc_def.beats[0].beat_id
        await self._ensure_account_row(db, host_account_id)
        for attempt in range(5):
            try:
                async with db.begin_nested():
                    orm_session = OrmSession(
                        session_id=uuid4(),
                        arc_id=arc_id,
                        status=SessionStatus.created.value,
                        host_account_id=host_account_id,
                        created_at=datetime.now(tz=timezone.utc),
                        current_beat_id=initial_beat_id,
                        quality_tier=quality_tier.value,
                        player_count=0,
                        join_code=_generate_join_code(),
                    )
                    db.add(orm_session)
                    await db.flush()
                break
            except IntegrityError as error:
                # Only a join-code collision is recoverable; preserve other failures.
                constraint = getattr(
                    getattr(error.orig, "diag", None), "constraint_name", None
                )
                if (
                    constraint
                    not in ("sessions_join_code_key", "uq_sessions_join_code")
                    and getattr(
                        getattr(error.orig, "__cause__", None), "constraint_name", None
                    )
                    not in ("sessions_join_code_key", "uq_sessions_join_code")
                    and "sessions.join_code" not in str(error.orig)
                ):
                    raise
                if attempt == 4:
                    raise RoomCodeAllocationError(
                        "Unable to allocate a unique room code after 5 attempts"
                    ) from error
        return orm_session

    async def get_session(self, db: AsyncSession, session_id: UUID) -> Session | None:
        orm = await db.get(OrmSession, session_id)
        return _orm_session_to_pydantic(orm) if orm is not None else None

    def is_terminal_beat(self, arc_id: str, beat_id: str) -> bool:
        """Return whether the registered arc has no outgoing beat transition."""
        from engine.arc import is_terminal_beat

        arc_definition = load_arc_definition(arc_id)
        return arc_definition is not None and is_terminal_beat(arc_definition, beat_id)

    async def start_session(
        self, db: AsyncSession, session_id: UUID, *, alternate_opening: bool = False
    ) -> Session:
        # The same lock as ``lobby_join``, so a join in flight cannot add a seat
        # after the start (AW-331, choice H).
        from engine.session.phases import session_lock

        async with session_lock(db, session_id) as orm:
            if orm is None:
                raise SessionNotFoundError(session_id)
            return await self._start_locked(db, session_id, orm, alternate_opening)

    async def _start_locked(
        self,
        db: AsyncSession,
        session_id: UUID,
        orm: OrmSession,
        alternate_opening: bool = False,
    ) -> Session:
        if orm.status != SessionStatus.created.value:
            raise SessionStateError(f"Cannot start session in status {orm.status!r}")
        arc_definition = load_arc_definition(orm.arc_id)
        if alternate_opening:
            if arc_definition is None or not arc_definition.has_alternate_opening:
                raise SessionStateError("This arc has no alternative opening")
            db.add(
                Decision(
                    session_id=session_id,
                    decision_type="alternate_opening",
                    context={},
                    outcome={},
                )
            )
        if arc_definition is not None:
            from engine.session.case_seating import (
                CaseRefusedAtStartError,
                cached_arc_case,
                seat_authored_case,
            )
            from engine.session.obligations import register_authored_obligations

            try:
                authored_case = await cached_arc_case(arc_definition)
            except CaseRefusedAtStartError as exc:
                raise SessionStateError(str(exc)) from exc

            await register_authored_obligations(
                db,
                session_id,
                arc_definition,
                created_beat=orm.current_beat_id,
            )
            if authored_case is not None:
                await seat_authored_case(db, session_id=session_id, case=authored_case)
        orm.status = SessionStatus.active.value
        orm.started_at = datetime.now(tz=timezone.utc)
        await db.flush()
        return _orm_session_to_pydantic(orm)

    async def pause_session(
        self,
        db: AsyncSession,
        session_id: UUID,
        *,
        beat_id: str | None = None,
        statemachine_config: dict[str, Any] | None = None,
        transition_history: list[Any] | None = None,
        now: datetime | None = None,
        paused_by: UUID | None = None,
    ) -> Session:
        """Pause the arc and snapshot state at the current beat boundary.

        ``paused_by`` is the seat that paused, kept in the saved record so the
        shared screen can say who (AW-331). None when the host key paused.

        AC1: writes an ``arc_beat_states`` row carrying the statemachine
        configuration (the active state set + ``session_context``) so a
        cold resume can deserialize it.

        ``beat_id`` / ``statemachine_config`` / ``transition_history`` are
        optional. When omitted the session's current ``current_beat_id``
        is used and the chart's runtime context is empty — the right
        default at the HTTP layer where no live chart is held. Engine
        callers that own a live chart should pass
        ``snapshots.capture_chart_config(chart)``.
        """
        orm = await self._require_session(db, session_id)
        if orm.status != SessionStatus.active.value:
            raise SessionStateError(f"Cannot pause session in status {orm.status!r}")
        from engine.session.phases import freeze_phase

        # A phased game keeps the time left in its current phase (spec 0093, C).
        await freeze_phase(db, session_id, now or datetime.now(tz=timezone.utc))
        snapshot_beat = beat_id or orm.current_beat_id
        config = statemachine_config or {
            "beat_id": snapshot_beat,
            "configuration_values": [snapshot_beat],
            "session_context": {},
        }
        await write_snapshot(
            db,
            session_id=session_id,
            beat_id=snapshot_beat,
            statemachine_config=config,
            transition_history=transition_history,
        )
        orm.status = SessionStatus.paused.value
        orm.current_beat_id = snapshot_beat
        db.add(
            Event(
                session_id=session_id,
                event_type="session_interrupted",
                payload={"beat_id": snapshot_beat}
                | ({"paused_by": str(paused_by)} if paused_by is not None else {}),
            )
        )
        await db.flush()
        return _orm_session_to_pydantic(orm)

    async def resume_session(
        self,
        db: AsyncSession,
        session_id: UUID,
        *,
        now: datetime | None = None,
    ) -> tuple[Session, ArcBeatState | None]:
        """Resume the arc from the nearest beat snapshot.

        Returns ``(session, snapshot)``. ``snapshot`` is the
        ``arc_beat_states`` row used to seed the resume — the caller
        rebuilds the runtime chart via
        ``snapshots.restore_chart_from_snapshot``. When ``snapshot`` is
        ``None`` the session has no prior state and falls back to the
        arc's initial beat — the documented AC3 exception (§5.3).
        """
        orm = await self._require_session(db, session_id)
        if orm.status != SessionStatus.paused.value:
            raise SessionStateError(f"Cannot resume session in status {orm.status!r}")
        snapshot = await load_current_snapshot(db, session_id=session_id)
        if snapshot is not None:
            orm.current_beat_id = snapshot.beat_id
        # else: no snapshot — current_beat_id stays at its existing value
        # (the initial beat derived from beats[0] at session creation). AC3 exception.
        orm.status = SessionStatus.active.value
        await db.flush()
        from engine.session.phases import thaw_phase

        await thaw_phase(db, session_id, now or datetime.now(tz=timezone.utc))
        return _orm_session_to_pydantic(orm), snapshot

    async def end_session(
        self,
        db: AsyncSession,
        session_id: UUID,
        *,
        completion_type: str = "full_arc",
        killer_identified: bool = False,
        status: SessionStatus = SessionStatus.completed,
    ) -> Session:
        """Move an open session to a final status and log how it ended."""
        orm = await self._require_session(db, session_id)
        if orm.status in _OVER_STATUSES:
            raise SessionStateError(f"Session already ended with status {orm.status!r}")
        orm.status = status.value
        orm.completed_at = datetime.now(tz=timezone.utc)
        from engine.session.obligations import expire_open_obligations

        # Spec 0065 default: unresolved obligations expire at completion so
        # lifecycle telemetry can distinguish delivered from dropped payoffs.
        await expire_open_obligations(db, orm.session_id)
        await db.flush()
        total_duration_seconds = 0
        if orm.started_at is not None:
            completed_at = orm.completed_at
            started_at = orm.started_at
            # SQLite strips tz info on readback; normalize both sides.
            if started_at.tzinfo is None and completed_at.tzinfo is not None:
                completed_at = completed_at.replace(tzinfo=None)
            total_duration_seconds = int((completed_at - started_at).total_seconds())
        db.add(
            Event(
                session_id=orm.session_id,
                event_type="session_completed",
                payload=build_session_completed_payload(
                    completion_type=completion_type,
                    final_beat_reached=orm.current_beat_id,
                    killer_identified=killer_identified,
                    total_duration_seconds=total_duration_seconds,
                    player_count=orm.player_count,
                ),
            )
        )
        await db.flush()
        await self._log_session_cost(db, session_id)
        return _orm_session_to_pydantic(orm)

    async def _log_session_cost(self, db: AsyncSession, session_id: UUID) -> None:
        """One content-free line with what the session's model calls cost.

        Counts the calls that succeeded, which are the ones with a row. Never
        raises: the session has ended whether or not this can be written.
        """
        try:
            from engine.telemetry.costs import get_cost_summary

            # A savepoint, so a failed read does not undo the session ending.
            async with db.begin_nested():
                summary = await get_cost_summary(db, session_id=session_id)
            structlog.get_logger().info(
                "session_cost",
                session=str(session_id),
                calls=summary.total_generation_count,
                tokens_in=summary.total_input_tokens,
                tokens_out=summary.total_output_tokens,
                est_cost_usd=float(summary.total_cost_usd),
            )
        except Exception:
            pass

    async def supersede_session(
        self,
        db: AsyncSession,
        session_id: UUID,
        successor_id: UUID,
        *,
        allow_running: bool = False,
    ) -> None:
        """Close ``session_id`` because ``successor_id`` has replaced it, and keep
        which session that was. A session that is already over is left alone.
        Only an explicitly confirmed replacement may close a running session.

        Both sessions must have been made on the developer API-key path. One
        owned by a signed-in host answers as if it did not exist, so holding
        the key cannot close that host's session or point its players elsewhere.
        """
        from engine.session.phases import session_lock

        successor = await db.get(OrmSession, successor_id)
        if successor is None or not await self._made_with_api_key(db, successor):
            raise SessionNotFoundError(successor_id)
        # The same lock as ``lobby_join`` and ``start_session``.
        async with session_lock(db, session_id) as orm:
            if orm is None or not await self._made_with_api_key(db, orm):
                raise SessionNotFoundError(session_id)
            if orm.status in _OVER_STATUSES:
                return
            if orm.status != SessionStatus.created.value and not allow_running:
                raise SessionStateError("The old game is already running")
            if (
                successor_id == session_id
                or successor.arc_id != orm.arc_id
                or successor.status != SessionStatus.created.value
            ):
                raise SessionStateError(
                    "A session can only be replaced by another session of the "
                    "same arc that has not started"
                )
            if orm.started_at is None:
                # A room nobody started is closed without a completion signal:
                # it was never a game, and would count against completion rate.
                orm.status = SessionStatus.abandoned.value
                orm.completed_at = datetime.now(tz=timezone.utc)
            else:
                await self.end_session(
                    db,
                    session_id,
                    completion_type="abandoned",
                    status=SessionStatus.abandoned,
                )
            db.add(
                Event(
                    session_id=session_id,
                    event_type="session_superseded",
                    payload={"successor_session_id": str(successor_id)},
                )
            )
            await db.flush()

    async def carried_lobby_order(
        self, db: AsyncSession, session_id: UUID, participants: list[OrmParticipant]
    ) -> tuple[list[OrmParticipant], dict[str, str | None]]:
        rows: list[dict[str, Any]] = list(
            await db.scalars(
                select(Event.payload).where(
                    Event.session_id == session_id, Event.event_type == "carried_seat"
                )
            )
        )
        carried_order = {row["participant_id"]: row["seat_order"] for row in rows}
        titles = {row["participant_id"]: row["title"] for row in rows}
        joins: list[dict[str, Any]] = list(
            await db.scalars(
                select(Event.payload).where(
                    Event.session_id == session_id,
                    Event.event_type == "lobby_seat_joined",
                )
            )
        )
        join_order = {row["participant_id"]: row["seat_order"] for row in joins}

        def order(participant: OrmParticipant) -> tuple[int, int, str]:
            who = str(participant.participant_id)
            if who in carried_order:
                return (0, carried_order[who], who)
            return (1, join_order.get(who, -1), who)

        return sorted(participants, key=order), titles

    async def retry_successor(
        self, db: AsyncSession, session_id: UUID
    ) -> Session | None:
        payload = await db.scalar(
            select(Event.payload).where(
                Event.session_id == session_id, Event.event_type == "session_superseded"
            )
        )
        if not payload or not payload.get("retry"):
            return None
        return await self.get_session(db, UUID(payload["successor_session_id"]))

    async def retry_allowed(self, db: AsyncSession, session_id: UUID) -> bool:
        from engine.session.closing import RESULT_DECISION, _saved

        session = await self.get_session(db, session_id)
        if session is None:
            return False
        if session.status != SessionStatus.completed:
            from engine.session.phases import current_phase

            if session.status != SessionStatus.active:
                return False
            phase = await current_phase(db, session_id)
            if (
                phase is None
                or phase.phase != "recap"
                or phase.status != "ended"
                or phase.beat_id != session.current_beat_id
                or not self.is_terminal_beat(session.arc_id, phase.beat_id)
            ):
                return False
        result = await _saved(db, session_id, RESULT_DECISION)
        return bool(result and result.outcome["public"].get("solution_sealed"))

    async def create_successor(
        self, db: AsyncSession, old_session_id: UUID, host: UUID | None
    ) -> Session:
        from engine.session import host_seat
        from engine.session.phases import session_lock

        async with session_lock(db, old_session_id) as old:
            if old is None or not await host_seat.is_host_seat(
                db, old_session_id, host
            ):
                raise SessionNotFoundError(old_session_id)
            if not await self.retry_allowed(db, old_session_id):
                raise SessionStateError("Retry is unavailable")
            existing = await self.retry_successor(db, old_session_id)
            if existing is not None:
                return existing
            # A naturally ended recap is eligible while the session is still
            # active. Close it before exposing any successor or seat claim.
            if old.status == SessionStatus.active.value:
                await self.end_session(db, old_session_id)
            new = await self._create_room(
                db, old.arc_id, old.host_account_id, QualityTier(old.quality_tier)
            )
            arc = load_arc_definition(old.arc_id)
            assert arc is not None
            roster = list(
                await db.scalars(
                    select(OrmParticipant).where(
                        OrmParticipant.session_id == old_session_id
                    )
                )
            )
            roster, _ = await self.carried_lobby_order(db, old_session_id, roster)
            for _ in range(
                min(sum(p.is_ai_controlled for p in roster), arc.max_players)
            ):
                await self.add_ai_character(
                    db, new.session_id, max_seats=arc.max_players
                )
            db.add(
                Event(
                    session_id=old_session_id,
                    event_type="session_superseded",
                    payload={
                        "successor_session_id": str(new.session_id),
                        "retry": True,
                        "seat_order": [
                            str(p.participant_id)
                            for p in roster
                            if p.surface_type == "player"
                        ],
                    },
                )
            )
            await db.flush()
            return _orm_session_to_pydantic(new)

    async def create_successor_and_claim_host(
        self,
        db: AsyncSession,
        old_session_id: UUID,
        host: UUID | None,
        old_join_token: str,
        join_attempt_key: str,
    ) -> tuple[Session, SessionParticipant | None]:
        from engine.session.phases import session_lock

        # The host's tap is also their phone's explicit claim. Publish the
        # successor only after the host seat has been saved in the same transaction.
        async with session_lock(db, old_session_id):
            old_seat = await self.validate_join_token(
                db, old_session_id, old_join_token
            )
            if old_seat is None or old_seat.participant_id != host:
                raise SessionNotFoundError(old_session_id)
            existing = await self.retry_successor(db, old_session_id)
            successor = await self.create_successor(db, old_session_id, host)
            if existing is not None:
                return successor, None
            participant = await self.claim_carried_seat(
                db,
                old_session_id,
                old_join_token,
                join_attempt_key=join_attempt_key,
            )
            return successor, participant

    async def claim_carried_seat(
        self,
        db: AsyncSession,
        old_session_id: UUID,
        old_join_token: str,
        *,
        join_attempt_key: str | None = None,
    ) -> SessionParticipant:
        from engine.session import host_seat
        from engine.session.closing import RESULT_DECISION, WINNER_DECISION, _saved
        from engine.session.phases import session_lock

        async with session_lock(db, old_session_id) as old:
            participant = await self.validate_join_token(
                db, old_session_id, old_join_token
            )
            successor = await self.retry_successor(db, old_session_id)
            if (
                old is None
                or participant is None
                or participant.is_ai_controlled
                or participant.surface_type != "player"
            ):
                raise SessionNotFoundError(old_session_id)
            if old.status != SessionStatus.completed.value or successor is None:
                raise SessionStateError("Retry is unavailable")
            claims: list[dict[str, Any]] = list(
                await db.scalars(
                    select(Event.payload).where(
                        Event.session_id == old_session_id,
                        Event.event_type == "carried_seat_claimed",
                    )
                )
            )
            if any(
                p["participant_id"] == str(participant.participant_id) for p in claims
            ):
                raise SessionStateError("Seat already claimed")
            async with session_lock(db, successor.session_id) as new:
                if (
                    new is None
                    or new.status != SessionStatus.created.value
                    or new.join_code is None
                ):
                    raise SessionStateError("The new room is closed")
                if join_attempt_key is not None:
                    attempt_digest = sha256(join_attempt_key.encode()).hexdigest()
                    existing_seat = await db.scalar(
                        select(OrmParticipant.participant_id).where(
                            OrmParticipant.session_id == successor.session_id,
                            OrmParticipant.lobby_join_attempt_digest == attempt_digest,
                        )
                    )
                    if existing_seat is not None:
                        raise SessionStateError("Join attempt already used")
                seat = await self.lobby_join(
                    db,
                    join_code=new.join_code,
                    display_name=participant.display_name or "Player",
                    join_attempt_key=join_attempt_key,
                )
                result = await _saved(
                    db, old_session_id, WINNER_DECISION
                ) or await _saved(db, old_session_id, RESULT_DECISION)
                public = result.outcome.get("public", result.outcome) if result else {}
                old_title = await db.scalar(
                    select(Event.payload).where(
                        Event.session_id == old_session_id,
                        Event.event_type == "carried_seat",
                        Event.payload["participant_id"].as_string()
                        == str(participant.participant_id),
                    )
                )
                winner = any(
                    w["participant_id"] == str(participant.participant_id)
                    for w in public.get("winners", [])
                )
                db.add(
                    Event(
                        session_id=old_session_id,
                        event_type="carried_seat_claimed",
                        payload={
                            "participant_id": str(participant.participant_id),
                            "new_participant_id": str(seat.participant_id),
                        },
                    )
                )
                link = await db.scalar(
                    select(Event.payload).where(
                        Event.session_id == old_session_id,
                        Event.event_type == "session_superseded",
                    )
                )
                if link is None:
                    raise SessionStateError("Retry is unavailable")
                db.add(
                    Event(
                        session_id=new.session_id,
                        event_type="carried_seat",
                        payload={
                            "participant_id": str(seat.participant_id),
                            "source_participant_id": str(participant.participant_id),
                            "seat_order": link["seat_order"].index(
                                str(participant.participant_id)
                            ),
                            "title": "closest"
                            if winner
                            else (old_title or {}).get("title"),
                        },
                    )
                )
                if await host_seat.is_host_seat(
                    db, old_session_id, participant.participant_id
                ) and not await host_seat.is_host_seat(
                    db, new.session_id, seat.participant_id
                ):
                    await host_seat.hand_over(
                        db,
                        new.session_id,
                        seat.participant_id,
                        datetime.now(tz=timezone.utc),
                    )
                await db.flush()
                return seat

    async def successor_join_code(
        self, db: AsyncSession, session_id: UUID
    ) -> str | None:
        """The join code of the open session that replaced ``session_id``,
        following later replacements, or None."""
        current = session_id
        seen = {session_id}
        while True:
            payload = await db.scalar(
                select(Event.payload).where(
                    Event.session_id == current,
                    Event.event_type == "session_superseded",
                )
            )
            if payload is None:
                break
            current = UUID(str(payload["successor_session_id"]))
            if current in seen:
                return None
            seen.add(current)
        if current == session_id:
            return None
        newest = await db.get(OrmSession, current)
        if newest is None or newest.status in _OVER_STATUSES:
            return None
        return newest.join_code

    async def _made_with_api_key(self, db: AsyncSession, orm: OrmSession) -> bool:
        account = await db.get(Account, orm.host_account_id)
        return account is not None and account.firebase_uid == _api_key_host_uid(
            account.account_id
        )

    async def record_beat_transition(
        self,
        db: AsyncSession,
        session_id: UUID,
        *,
        from_beat: str,
        to_beat: str,
        duration_seconds: int,
        player_action_count: int,
    ) -> None:
        db.add(
            Event(
                session_id=session_id,
                event_type="beat_transition",
                payload=build_beat_transition_payload(
                    from_beat=from_beat,
                    to_beat=to_beat,
                    duration_seconds=duration_seconds,
                    player_action_count=player_action_count,
                ),
            )
        )
        await db.flush()

    async def write_replay_intent(
        self,
        db: AsyncSession,
        session_id: UUID,
        *,
        intent: str,
        collection_method: str,
    ) -> None:
        db.add(
            Event(
                session_id=session_id,
                event_type="replay_intent",
                payload=build_replay_intent_payload(
                    intent=intent,
                    collection_method=collection_method,
                ),
            )
        )
        await db.flush()

    async def advance_live_session_on_input(
        self,
        db: AsyncSession,
        session_id: UUID,
        *,
        player_action_count: int = 1,
        transition_cause: str = "normal_completion",
        ready_to_advance: bool = True,
        by_rule: bool = False,
    ) -> Session:
        """Advance arc beat state after validated REST player input.

        The progression is deterministic and service-owned so REST handlers
        stay thin. When the session is not active, or its arc is not in the
        arc registry, the method is a no-op and returns the current session
        state.

        An arc whose beats have phases moves only by rule (spec 0093, Part C):
        typed input never advances it. ``by_rule=True`` is passed only by
        ``engine.session.phases`` when a rule has ended a beat's last phase.
        """
        orm = await self._require_session(db, session_id)
        if orm.status != SessionStatus.active.value or not ready_to_advance:
            return _orm_session_to_pydantic(orm)

        arc_definition = load_arc_definition(orm.arc_id)
        if arc_definition is None:
            return _orm_session_to_pydantic(orm)
        if arc_definition.is_phased and not by_rule:
            return _orm_session_to_pydantic(orm)

        from engine.arc.arc_state import ArcStateChart, transition_name_for
        from engine.session.obligations import (
            REVEAL_READINESS_CONTEXT_KEY,
            all_mandatory_obligations_resolved,
            resolve_obligations_on_beat_entry,
        )

        current_beat_id = orm.current_beat_id
        next_beat_id = _next_beat_id(
            arc_definition,
            current_beat_id,
            transition_cause=transition_cause,
        )
        if next_beat_id is None:
            return _orm_session_to_pydantic(orm)

        chart = ArcStateChart(arc_definition, start_value=current_beat_id)
        # Platform-computed context keys carry their real values into the
        # chart; every other authored condition is satisfied by the REST
        # loop's simplified deterministic progression.
        computed_conditions = {
            REVEAL_READINESS_CONTEXT_KEY: await all_mandatory_obligations_resolved(
                db, session_id
            ),
        }
        _satisfy_transition_conditions(
            chart,
            arc_definition,
            current_beat_id,
            next_beat_id,
            computed_conditions=computed_conditions,
        )

        transition_name = transition_name_for(current_beat_id, next_beat_id)
        transition = getattr(chart, transition_name, None)
        if not callable(transition):
            raise SessionStateError(
                f"Transition {transition_name!r} is not available from beat {current_beat_id!r}"
            )
        transition()
        if next_beat_id not in chart.configuration_values:
            # The StateChart ignores events whose guard fails rather than
            # raising. A platform-computed exit condition (e.g. reveal
            # readiness) is not satisfied: the gate holds and the session
            # stays at the current beat. Deterministic no-op, not an error.
            return _orm_session_to_pydantic(orm)

        # Beat exit: summarize realized-versus-intended tension for the beat
        # being left, when the arc author declared a target for it (spec 0064).
        await self._record_intent_fidelity_on_beat_exit(
            db,
            session_id,
            arc_definition=arc_definition,
            exited_beat_id=current_beat_id,
        )

        orm.current_beat_id = next_beat_id
        # Deterministic beat-entry resolution trigger for authored
        # obligations configured with resolve_on_beat_entry (spec 0065).
        await resolve_obligations_on_beat_entry(
            db, session_id, entered_beat_id=next_beat_id
        )
        await self.record_beat_transition(
            db,
            session_id,
            from_beat=current_beat_id,
            to_beat=next_beat_id,
            duration_seconds=max(1, player_action_count),
            player_action_count=player_action_count,
        )
        await self._record_live_pacing_telemetry(
            db,
            session_id,
            arc_definition=arc_definition,
            beat_id=next_beat_id,
            player_action_count=player_action_count,
            player_count=orm.player_count,
        )
        await db.flush()
        return _orm_session_to_pydantic(orm)

    async def add_player(
        self,
        db: AsyncSession,
        session_id: UUID,
        max_players: int = 10,
        surface_type: str = "player",
    ) -> tuple[SessionParticipant, str]:
        """Seat a human player. Shares one seat envelope with
        add_ai_character: capacity is checked against all non-host
        participants (human and AI combined), so AI seats reduce the
        number of humans who can still join."""
        orm = await self._require_session(db, session_id)
        if orm.status in (
            SessionStatus.completed.value,
            SessionStatus.abandoned.value,
        ):
            raise SessionStateError(
                f"Cannot add player to session in status {orm.status!r}"
            )
        participants = await self.list_participants(db, session_id)
        occupied_seats = sum(1 for p in participants if p.surface_type != "host")
        if occupied_seats >= max_players:
            raise SessionCapacityError(
                f"Session is at capacity ({max_players} players)"
            )
        join_token = secrets.token_urlsafe(32)
        character = Character(behavior_profile={})
        db.add(character)
        await db.flush()
        participant = OrmParticipant(
            participant_id=uuid4(),
            session_id=session_id,
            character_id=character.character_id,
            join_token=join_token,
            surface_type=surface_type,
            is_ai_controlled=False,
        )
        db.add(participant)
        orm.player_count += 1
        await db.flush()
        return _orm_participant_to_pydantic(participant), join_token

    async def add_ai_character(
        self,
        db: AsyncSession,
        session_id: UUID,
        *,
        behavior_profile: dict[str, Any] | None = None,
        max_seats: int = 10,
    ) -> SessionParticipant:
        """Seat an AI-controlled character into the session (spec 0071).

        AI seats do not increment ``player_count`` — that metric tracks
        supported human players (M5-B) — and need no join flow, so no
        join token is returned. Capacity is enforced over all non-host
        seats (human and AI combined), so AI seats cannot exceed the
        session's supported seat and cost envelope.
        """
        orm = await self._require_session(db, session_id)
        if orm.status in (
            SessionStatus.completed.value,
            SessionStatus.abandoned.value,
        ):
            raise SessionStateError(
                f"Cannot add AI character to session in status {orm.status!r}"
            )
        participants = await self.list_participants(db, session_id)
        occupied_seats = sum(1 for p in participants if p.surface_type != "host")
        if occupied_seats >= max_seats:
            raise SessionCapacityError(f"Session is at capacity ({max_seats} seats)")
        character = Character(behavior_profile=behavior_profile or {})
        db.add(character)
        await db.flush()
        participant = OrmParticipant(
            participant_id=uuid4(),
            session_id=session_id,
            character_id=character.character_id,
            join_token=secrets.token_urlsafe(32),
            surface_type="ai",
            is_ai_controlled=True,
        )
        db.add(participant)
        await db.flush()
        return _orm_participant_to_pydantic(participant)

    async def list_participants(
        self, db: AsyncSession, session_id: UUID
    ) -> list[SessionParticipant]:
        """Return every participant in ``session_id`` in creation order.

        Backs ``CharacterService.list_characters``. The query orders by
        join token to give a stable ordering across drivers; tests rely
        only on set membership.
        """
        result = await db.execute(
            select(OrmParticipant)
            .where(OrmParticipant.session_id == session_id)
            .order_by(OrmParticipant.join_token)
        )
        return [_orm_participant_to_pydantic(p) for p in result.scalars().all()]

    async def find_participant_by_character(
        self, db: AsyncSession, session_id: UUID, character_id: UUID
    ) -> SessionParticipant | None:
        result = await db.execute(
            select(OrmParticipant).where(
                OrmParticipant.session_id == session_id,
                OrmParticipant.character_id == character_id,
            )
        )
        orm = result.scalars().first()
        return _orm_participant_to_pydantic(orm) if orm is not None else None

    async def validate_join_token(
        self, db: AsyncSession, session_id: UUID, join_token: str
    ) -> SessionParticipant | None:
        result = await db.execute(
            select(OrmParticipant).where(
                OrmParticipant.session_id == session_id,
                OrmParticipant.join_token == join_token,
            )
        )
        orm = result.scalars().first()
        return _orm_participant_to_pydantic(orm) if orm is not None else None

    async def lobby_join(
        self,
        db: AsyncSession,
        *,
        join_code: str,
        display_name: str,
        join_attempt_key: str | None = None,
    ) -> SessionParticipant:
        """Find a session by join_code and add a named player.

        The typed name is checked and tidied here, so no join path can put an
        unchecked name on a screen. Raises PlayerTextRefused if it is refused.
        Raises SessionNotFoundError if no session matches the code.
        An attempt may recover its existing seat in a live session. New seats
        require a lobby with capacity. Replay, status, capacity, and seating
        checks share the session lock with start and first-host assignment.
        """
        from engine.session import host_seat
        from engine.session.phases import session_lock

        display_name = check_display_name(display_name)
        result = await db.execute(
            select(OrmSession.session_id).where(OrmSession.join_code == join_code)
        )
        session_id = result.scalars().first()
        if session_id is None:
            raise SessionNotFoundError(f"No session with join_code {join_code!r}")
        attempt_digest = (
            sha256(join_attempt_key.encode()).hexdigest()
            if join_attempt_key is not None
            else None
        )
        async with session_lock(db, session_id) as orm:
            if orm is None:
                raise SessionNotFoundError(f"No session with join_code {join_code!r}")
            if orm.status in (
                SessionStatus.completed.value,
                SessionStatus.abandoned.value,
            ):
                raise SeatClosedError(
                    "game_over", f"Cannot join session in status {orm.status!r}"
                )
            if attempt_digest is not None:
                previous = await db.scalar(
                    select(OrmParticipant).where(
                        OrmParticipant.session_id == session_id,
                        OrmParticipant.lobby_join_attempt_digest == attempt_digest,
                    )
                )
                if previous is not None:
                    return _orm_participant_to_pydantic(previous)
            if orm.status != SessionStatus.created.value:
                raise SeatClosedError(
                    "game_started",
                    f"Cannot join session in status {orm.status!r}",
                )

            arc = load_arc_definition(orm.arc_id)
            if arc is None:
                raise SessionStateError(f"Unknown arc: {orm.arc_id!r}")
            participants = await self.list_participants(db, session_id)
            occupied_seats = sum(p.surface_type != "host" for p in participants)
            if occupied_seats >= arc.max_players:
                raise SeatClosedError(
                    "room_full", f"Session is at capacity ({arc.max_players} players)"
                )
            # After the retry check above, so a phone repeating its own join is
            # not told that its own name is taken.
            taken = {
                p.display_name.casefold()
                for p in participants
                if p.surface_type == "player" and p.display_name
            }
            if display_name.casefold() in taken:
                raise NameTakenError(_free_name(display_name, taken))

            character = Character(behavior_profile={})
            db.add(character)
            await db.flush()

            participant = OrmParticipant(
                participant_id=uuid4(),
                session_id=orm.session_id,
                character_id=character.character_id,
                join_token=secrets.token_urlsafe(32),
                lobby_join_attempt_digest=attempt_digest,
                surface_type="player",
                is_ai_controlled=False,
                display_name=display_name,
            )
            db.add(participant)
            orm.player_count += 1
            await db.flush()
            db.add(
                Event(
                    session_id=orm.session_id,
                    event_type="lobby_seat_joined",
                    payload={
                        "participant_id": str(participant.participant_id),
                        "seat_order": orm.player_count - 1,
                    },
                )
            )
            await host_seat.assign_first(db, orm.session_id, participant.participant_id)
            return _orm_participant_to_pydantic(participant)

    async def ensure_account_for_firebase_uid(
        self, db: AsyncSession, *, firebase_uid: str, email: str | None = None
    ) -> UUID:
        """Look up or create the stable ``accounts`` row for a Firebase identity.

        Authenticated hosts reuse the same ``account_id`` across every
        session they create instead of minting a fresh anonymous host
        identity per session (AW-269 host identity bridge). Unlike
        ``_ensure_account_row`` (keyed by ``account_id`` for the
        developer API-key path), this looks up by the unique
        ``firebase_uid`` column first.
        """
        result = await db.execute(
            select(Account).where(Account.firebase_uid == firebase_uid)
        )
        existing = result.scalars().first()
        if existing is not None:
            return existing.account_id
        account = Account(account_id=uuid4(), firebase_uid=firebase_uid, email=email)
        db.add(account)
        await db.flush()
        return account.account_id

    async def _require_session(self, db: AsyncSession, session_id: UUID) -> OrmSession:
        orm = await db.get(OrmSession, session_id)
        if orm is None:
            raise SessionNotFoundError(session_id)
        return orm

    async def _record_intent_fidelity_on_beat_exit(
        self,
        db: AsyncSession,
        session_id: UUID,
        *,
        arc_definition: ArcDefinition,
        exited_beat_id: str,
    ) -> None:
        intent = arc_definition.authorial_intent
        if intent is None:
            return
        target_score = intent.target_tension_for(exited_beat_id)
        if target_score is None:
            return
        from engine.telemetry.pacing import record_intent_fidelity_summary

        result = await db.execute(
            select(Event).where(
                Event.session_id == session_id,
                Event.event_type == "tension_update",
            )
        )
        scores = [
            row.payload["score"]
            for row in result.scalars()
            if row.payload.get("beat_id") == exited_beat_id
        ]
        await record_intent_fidelity_summary(
            db,
            session_id,
            beat_id=exited_beat_id,
            target_score=target_score,
            scores=scores,
        )

    async def _ensure_account_row(self, db: AsyncSession, account_id: UUID) -> None:
        existing = await db.get(Account, account_id)
        if existing is not None:
            return
        db.add(
            Account(
                account_id=account_id,
                firebase_uid=_api_key_host_uid(account_id),
            )
        )
        await db.flush()

    async def _record_live_pacing_telemetry(
        self,
        db: AsyncSession,
        session_id: UUID,
        *,
        arc_definition: ArcDefinition,
        beat_id: str,
        player_action_count: int,
        player_count: int,
    ) -> None:
        snapshot = _build_live_pacing_snapshot(
            arc_definition,
            beat_id=beat_id,
            player_action_count=player_action_count,
            player_count=player_count,
        )
        from engine.arc.pacing import (
            compute_dramatic_tension_score,
            evaluate_pacing_interventions,
        )
        from engine.telemetry.pacing import (
            record_pacing_intervention,
            record_pacing_intervention_outcome,
            record_tension_update,
        )

        target_score = (
            arc_definition.authorial_intent.target_tension_for(beat_id)
            if arc_definition.authorial_intent is not None
            else None
        )
        score = compute_dramatic_tension_score(snapshot, arc_definition.pacing_config)
        await record_tension_update(
            db, session_id, score=score, beat_id=beat_id, target_score=target_score
        )

        from engine.arc.pacing import PacingInterventionType
        from engine.session.obligations import create_misdirection_obligation

        interventions = evaluate_pacing_interventions(
            snapshot,
            arc_definition.pacing_config,
        )
        for intervention in interventions:
            await record_pacing_intervention(db, session_id, intervention)
            if intervention.intervention_type is PacingInterventionType.misdirection:
                # ADR-0012: every misdirection injection becomes durable
                # obligation state so it cannot dangle unacknowledged.
                await create_misdirection_obligation(
                    db,
                    session_id,
                    intervention,
                    mandatory=(
                        arc_definition.pacing_config.misdirection_obligation_mandatory
                    ),
                )
            await record_pacing_intervention_outcome(
                db,
                session_id,
                intervention,
                outcome_resumed_within_60s=True,
            )


def _orm_session_to_pydantic(orm: OrmSession) -> Session:
    return Session(
        session_id=orm.session_id,
        arc_id=orm.arc_id,
        status=SessionStatus(orm.status),
        host_account_id=orm.host_account_id,
        created_at=orm.created_at,
        started_at=orm.started_at,
        completed_at=orm.completed_at,
        current_beat_id=orm.current_beat_id,
        quality_tier=QualityTier(orm.quality_tier),
        player_count=orm.player_count,
        join_code=orm.join_code,
    )


def _orm_participant_to_pydantic(orm: OrmParticipant) -> SessionParticipant:
    return SessionParticipant(
        participant_id=orm.participant_id,
        session_id=orm.session_id,
        character_id=orm.character_id,
        account_id=orm.account_id,
        join_token=orm.join_token,
        surface_type=orm.surface_type,
        is_ai_controlled=orm.is_ai_controlled,
        display_name=orm.display_name,
    )


def _next_beat_id(
    arc_definition: ArcDefinition,
    current_beat_id: str,
    *,
    transition_cause: str = "normal_completion",
) -> str | None:
    if current_beat_id not in arc_definition.beat_graph:
        raise SessionStateError(f"Unknown beat {current_beat_id!r}")
    targets = arc_definition.beat_graph[current_beat_id]
    if not targets:
        return None
    if transition_cause == "normal_completion":
        return targets[0]
    if transition_cause == "first_correct_accusation":
        return targets[-1] if len(targets) > 1 else targets[0]
    raise SessionStateError(f"Unknown transition cause: {transition_cause!r}")


def _satisfy_transition_conditions(
    chart: Any,
    arc_definition: ArcDefinition,
    source_beat_id: str,
    target_beat_id: str,
    *,
    computed_conditions: dict[str, bool] | None = None,
) -> None:
    """Seed chart context for the REST loop's simplified progression.

    Authored conditions are satisfied unconditionally (the REST loop owns
    deterministic advancement); platform-computed keys supplied via
    ``computed_conditions`` carry their real values so they can gate the
    transition.
    """
    computed = computed_conditions or {}
    beats_by_id = {beat.beat_id: beat for beat in arc_definition.beats}
    source_beat = beats_by_id[source_beat_id]
    target_beat = beats_by_id[target_beat_id]
    for condition in {
        *source_beat.exit_conditions,
        *target_beat.entry_conditions,
    }:
        chart.update_context(condition, computed.get(condition, True))


def _build_live_pacing_snapshot(
    arc_definition: ArcDefinition,
    *,
    beat_id: str,
    player_action_count: int,
    player_count: int,
) -> Any:
    from engine.arc.pacing import PacingSignalSnapshot

    beat_index = next(
        index
        for index, beat in enumerate(arc_definition.beats)
        if beat.beat_id == beat_id
    )
    total_beats = max(1, len(arc_definition.beats) - 1)
    time_pressure = min(1.0, beat_index / total_beats)
    action_rate = min(1.0, player_action_count / max(1, player_count))
    suspicion = min(1.0, 0.2 + (beat_index / max(1, len(arc_definition.beats))) * 0.6)
    clue_coverage = min(1.0, (beat_index + 1) / max(1, len(arc_definition.beats)))
    return PacingSignalSnapshot(
        beat_id=beat_id,
        time_pressure=time_pressure,
        action_rate=action_rate,
        suspicion=suspicion,
        clue_coverage=clue_coverage,
    )


_session_service = SessionService()
