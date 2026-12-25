"""Rounds that move by rule (spec 0093, Part C).

A beat may be divided into ordered phases (``scene``, ``choices``,
``mini_game``, ``bridge``). This module moves a session from phase to phase,
and from the last phase to the next beat, by rule only:

  - every player has marked ready (scene, choices, bridge, and a briefing),
    unless the arc says the host paces the phase,
  - the authored time is up,
  - the host moves on,
  - the mini-game's run ends, or the phase's time limit passes (see
    ``engine.session.mini_game_phase``).

Typed input and model calls never decide when a round moves on.

State is saved, not held in memory, so a restart loses nothing: each change of
phase is one ``events`` row (``phase_state``) carrying a counter, and the
newest counter is the current state. Readiness is a ``decisions`` row. All
changes to one session run under one lock (an in-process lock plus a row lock
on Postgres), and every change re-reads saved state first, so a second call at
the same moment finds nothing left to do.
"""

from __future__ import annotations

import asyncio
import logging
import weakref
from collections import deque
from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import asynccontextmanager
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from itertools import zip_longest
from math import ceil
from typing import Any, Literal
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from engine.arc.models import (
    VOICE_TAIL_MS,
    ArcDefinition,
    BeatDefinition,
    PhaseDefinition,
    PhaseKind,
    PhaseLine,
    reading_ms,
)
from engine.arc.registry import load_arc_definition
from engine.case.authored import AuthoredCase
from engine.db.orm import Decision, Event, MiniGameRun, SessionParticipant
from engine.db.orm import Session as OrmSession
from engine.events.models import (
    AudienceTarget,
    ContentEvent,
    EventCategory,
    PresentationHints,
)
from engine.mini_games.models import MiniGameBinding
from engine.session import commit_phase, mini_game_phase
from engine.session.case_seating import session_case
from engine.session.models import SessionStatus

logger = logging.getLogger(__name__)

PHASE_EVENT = "phase_state"
READY_DECISION = "ready"
HOST_PAGE_DECISION = "host_page"
HOST_PAGE_EVENT = "host_page_changed"
PHASE_CHANGED_EVENT = "phase_changed"
PHASE_LINE_EVENT = "phase_line"

Publish = Callable[[ContentEvent], Awaitable[Any]] | None
"""Where engine functions send events. They publish as they go, inside the
caller's open transaction, so a caller that commits afterwards must pass an
``Outbox`` and flush it after the commit (AW-338). A plain publisher gets each
event at once, which is only safe where nothing can fail after the call."""
Status = Literal["running", "paused", "ended"]

_READY_PHASES = frozenset(
    {
        PhaseKind.scene,
        PhaseKind.choices,
        PhaseKind.bridge,
        PhaseKind.reveal,
        PhaseKind.result,
        PhaseKind.winner,
        PhaseKind.recap,
    }
)
_CLOSING_PHASES = frozenset(
    {PhaseKind.reveal, PhaseKind.result, PhaseKind.winner, PhaseKind.recap}
)
_PUBLIC_AUDIENCES = frozenset({AudienceTarget.all, AudienceTarget.shared_display})
_MAX_STEPS = 8
# Sessions already reported as saved against a changed arc.
_STALE: set[UUID] = set()


MAX_PUBLISH_ATTEMPTS = 10
_PENDING: dict[UUID, deque[list[Any]]] = {}
_DELIVERY_LOCKS: weakref.WeakValueDictionary[tuple[int, UUID], asyncio.Lock] = (
    weakref.WeakValueDictionary()
)


@asynccontextmanager
async def delivery_lock(session_id: UUID) -> AsyncIterator[None]:
    """One change-and-delivery at a time per session.

    Take it before calling an engine function, and release it after the commit
    and the flush. The database lock ends at commit, so without this a later
    change could commit and publish while an earlier one is between its commit
    and its flush, and screens would see the phases out of order. Taken before
    ``session_lock``, never inside it. In-process only, like ``session_lock``.
    """
    key = (id(asyncio.get_running_loop()), session_id)
    lock = _DELIVERY_LOCKS.get(key)
    if lock is None:
        lock = asyncio.Lock()
        _DELIVERY_LOCKS[key] = lock
    async with lock:
        yield


async def drain_pending(session_id: UUID, publish: Publish) -> None:
    """Send the session's saved-but-unsent events, oldest first. Call it with
    the delivery lock held.

    An event that fails stays at the front with everything behind it, so order
    is kept and the next call retries it: the tick loop calls this every pass.
    After ``MAX_PUBLISH_ATTEMPTS`` failures it is dropped and logged as an
    error, so one bad event cannot block the session for good."""
    queue = _PENDING.get(session_id)
    if queue is None or publish is None:
        return
    while queue:
        item = queue[0]
        event: ContentEvent = item[0]
        try:
            await publish(event)
        except Exception:
            item[1] += 1
            if item[1] < MAX_PUBLISH_ATTEMPTS:
                logger.warning(
                    "publishing %s for session %s failed (attempt %d); will retry",
                    event.event_type,
                    session_id,
                    item[1],
                    exc_info=True,
                )
                return
            logger.error(
                "dropping %s for session %s after %d failed attempts",
                event.event_type,
                session_id,
                item[1],
                exc_info=True,
            )
        queue.popleft()
    del _PENDING[session_id]


class Outbox:
    """Holds a session's events until the caller's transaction has committed.

    Pass it as ``publish``; hold ``delivery_lock`` around the engine call, the
    commit and ``flush``. After a successful commit ``flush`` queues the events
    behind any still waiting from an earlier failure and sends them in order. A
    rollback calls ``discard``, so a rolled-back change tells nobody anything
    and the next tick sends its lines exactly once. A send that fails is kept
    and retried (see ``drain_pending``) rather than lost.
    """

    def __init__(self, session_id: UUID) -> None:
        self._session_id = session_id
        self._held: list[ContentEvent] = []

    async def __call__(self, event: ContentEvent) -> ContentEvent:
        self._held.append(event)
        return event

    def __len__(self) -> int:
        return len(self._held)

    def discard(self) -> None:
        self._held.clear()

    async def flush(self, publish: Publish) -> None:
        held, self._held = self._held, []
        if publish is not None and held:
            queue = _PENDING.setdefault(self._session_id, deque())
            queue.extend([event, 0] for event in held)
        await drain_pending(self._session_id, publish)


class RoundError(Exception):
    """A request the rules refuse. ``code`` is stable; routes map it to a status."""

    def __init__(self, code: str, message: str | None = None) -> None:
        super().__init__(message or code)
        self.code = code


@dataclass(frozen=True)
class PhaseState:
    seq: int
    entry: int
    status: Status
    beat_id: str
    phase_index: int
    phase: str
    deadline_at: datetime | None
    remaining_seconds: float | None
    reason: str | None
    result_run_id: str | None = None
    result_eligible: tuple[str, ...] = ()
    briefing: bool = False
    """The rules are showing; the phase's own timer has not started."""


@dataclass(frozen=True)
class Briefing:
    """What is being briefed. Both are None for a commit phase."""

    game_id: str | None = None
    definition_version: str | None = None
    tie_break_attempt: int | None = None


@dataclass(frozen=True)
class RoundView:
    """What a screen needs to rebuild itself after a reconnect. No choice
    content, and no private information, is ever in here."""

    session_status: str
    beat_id: str
    beat_name: str | None
    phase_entry: int | None
    phase: str | None
    phase_index: int | None
    status: Status | None
    deadline_at: datetime | None
    seconds_left: float | None
    ready_count: int
    player_count: int
    lines: tuple[dict[str, Any], ...]
    briefing: Briefing | None = None
    host_paced: bool = False
    host_page: int = 0
    """In a host-paced phase, the page the host has turned to, from 0."""
    waiting_ids: tuple[str, ...] = ()
    """The players this phase is still waiting for, by participant ID: not yet
    ready, or not yet locked in a commit phase. Empty when the phase waits for
    no named player (a running mini-game, or one the host paces)."""
    eligible_to_play: tuple[str, ...] = ()


# --- locking --------------------------------------------------------------------

_LOCKS: weakref.WeakValueDictionary[tuple[int, UUID], asyncio.Lock] = (
    weakref.WeakValueDictionary()
)


@asynccontextmanager
async def session_lock(
    db: AsyncSession, session_id: UUID
) -> AsyncIterator[OrmSession | None]:
    """One writer at a time per session.

    The in-process lock covers one API process and SQLite tests. The row lock
    (``FOR UPDATE``, ignored by SQLite) covers two connections on Postgres. It
    is held until the caller's transaction ends. Yields the session row, freshly
    read, or None when there is no such session.
    """
    # A play-time read can need a legacy snapshot while its caller already
    # holds this lock. Only the same task and DB session may reuse the row.
    owner_key = ("session_lock", session_id, asyncio.current_task())
    if owner_key in db.info:
        yield db.info[owner_key]
        return
    key = (id(asyncio.get_running_loop()), session_id)
    lock = _LOCKS.get(key)
    if lock is None:
        lock = asyncio.Lock()
        _LOCKS[key] = lock
    async with lock:
        result = await db.execute(
            select(OrmSession)
            .where(OrmSession.session_id == session_id)
            .with_for_update()
            .execution_options(populate_existing=True)
        )
        row = result.scalars().first()
        db.info[owner_key] = row
        try:
            yield row
        finally:
            del db.info[owner_key]


# --- reading saved state --------------------------------------------------------


def _parse_time(raw: str | None) -> datetime | None:
    if raw is None:
        return None
    parsed = datetime.fromisoformat(raw)
    return parsed if parsed.tzinfo else parsed.replace(tzinfo=timezone.utc)


def _state_from(payload: dict[str, Any]) -> PhaseState:
    return PhaseState(
        seq=int(payload["seq"]),
        entry=int(payload["entry"]),
        status=payload["status"],
        beat_id=payload["beat_id"],
        phase_index=int(payload["phase_index"]),
        phase=payload["phase"],
        deadline_at=_parse_time(payload.get("deadline_at")),
        remaining_seconds=payload.get("remaining_seconds"),
        reason=payload.get("reason"),
        result_run_id=payload.get("result_run_id"),
        result_eligible=tuple(payload.get("result_eligible") or ()),
        briefing=bool(payload.get("briefing")),
    )


async def current_phase(db: AsyncSession, session_id: UUID) -> PhaseState | None:
    """The newest saved phase state, or None if the session has none yet."""
    result = await db.execute(
        select(Event.payload).where(
            Event.session_id == session_id, Event.event_type == PHASE_EVENT
        )
    )
    payloads: list[dict[str, Any]] = list(result.scalars().all())
    if not payloads:
        return None
    return _state_from(max(payloads, key=lambda p: int(p["seq"])))


async def _save(
    db: AsyncSession,
    session_id: UUID,
    previous: PhaseState | None,
    now: datetime,
    *,
    status: Status,
    beat_id: str,
    phase_index: int,
    phase: str,
    deadline_at: datetime | None = None,
    remaining_seconds: float | None = None,
    reason: str | None = None,
    new_entry: bool = False,
    result_run_id: str | None = None,
    result_eligible: tuple[str, ...] = (),
    briefing: bool = False,
) -> PhaseState:
    """Save the next state. ``entry`` names one visit to a phase: a new
    visit (``new_entry``) takes the next number; ending, pausing and resuming
    the same visit carry it forward, so readiness survives a pause and a late
    request can tell which visit it was meant for."""
    if previous is None:
        entry = 1
    else:
        entry = previous.entry + 1 if new_entry else previous.entry
    payload: dict[str, Any] = {
        "seq": (previous.seq + 1) if previous else 1,
        "entry": entry,
        "status": status,
        "beat_id": beat_id,
        "phase_index": phase_index,
        "phase": phase,
        "deadline_at": deadline_at.isoformat() if deadline_at else None,
        "remaining_seconds": remaining_seconds,
        "reason": reason,
        "result_run_id": result_run_id,
        "result_eligible": list(result_eligible),
        "briefing": briefing,
    }
    db.add(
        Event(
            session_id=session_id,
            timestamp=now,
            event_type=PHASE_EVENT,
            payload=payload,
        )
    )
    await db.flush()
    return _state_from(payload)


# --- participants and readiness -------------------------------------------------


async def human_player_ids(db: AsyncSession, session_id: UUID) -> list[UUID]:
    """The participants a round waits for: not the host, not an AI seat."""
    result = await db.execute(
        select(SessionParticipant.participant_id).where(
            SessionParticipant.session_id == session_id,
            SessionParticipant.surface_type != "host",
            SessionParticipant.is_ai_controlled.is_(False),
        )
    )
    return list(result.scalars().all())


async def _ready_ids(db: AsyncSession, session_id: UUID, phase_entry: int) -> set[str]:
    result = await db.execute(
        select(Decision.context).where(
            Decision.session_id == session_id,
            Decision.decision_type == READY_DECISION,
        )
    )
    contexts: list[dict[str, Any]] = list(result.scalars().all())
    return {
        str(ctx["participant_id"])
        for ctx in contexts
        if ctx.get("phase_entry") == phase_entry
    }


async def ready_ids(db: AsyncSession, session_id: UUID, phase_entry: int) -> set[str]:
    """Who has marked ready in this visit to a phase, for a read that is not
    part of the rounds code (the room view)."""
    return await _ready_ids(db, session_id, phase_entry)


async def _everyone_ready(
    db: AsyncSession, session_id: UUID, state: PhaseState
) -> bool:
    humans = (
        set(state.result_eligible)
        if state.result_eligible
        else {str(pid) for pid in await human_player_ids(db, session_id)}
    )
    if not humans:
        return False
    return humans <= await _ready_ids(db, session_id, state.entry)


def _whole_number(mark: Any) -> bool:
    return type(mark) is int


def _landing_mark(mark: Any) -> bool:
    """One tap's time, or one per round of taps with a gap for a miss."""
    if type(mark) is int:
        return True
    return (
        isinstance(mark, list)
        and 0 < len(mark) <= 5
        and all(type(entry) is int or entry is None for entry in mark)
    )


def valid_result_standing(standing: Any, eligible: set[str]) -> bool:
    if not eligible or not isinstance(standing, list) or not standing:
        return False
    members: list[str] = []
    for tier in standing:
        if not isinstance(tier, list) or not tier:
            return False
        if any(not isinstance(member, str) for member in tier):
            return False
        members.extend(tier)
    return len(members) == len(set(members)) and set(members) == eligible


# --- publishing -----------------------------------------------------------------


async def emit(publish: Publish, event: ContentEvent) -> None:
    if publish is not None:
        await publish(event)


def content_event(
    session_id: UUID,
    now: datetime,
    *,
    category: EventCategory,
    event_type: str,
    audience: AudienceTarget,
    payload: dict[str, Any],
    target_player_id: UUID | None = None,
    hints: PresentationHints | None = None,
) -> ContentEvent:
    return ContentEvent(
        session_id=session_id,
        timestamp=now,
        category=category,
        event_type=event_type,
        target_audience=audience,
        target_player_id=target_player_id,
        payload=payload,
        presentation_hints=hints or PresentationHints(),
    )


# --- the rules ------------------------------------------------------------------


def _beat(arc: ArcDefinition, beat_id: str) -> BeatDefinition:
    for beat in arc.beats:
        if beat.beat_id == beat_id:
            return beat
    raise RoundError("unknown_beat", f"unknown beat {beat_id!r}")


def _phases(beat: BeatDefinition) -> list[PhaseDefinition]:
    if not beat.phases:
        raise RoundError("not_phased", f"beat {beat.beat_id!r} has no phases")
    return beat.phases


def _still_in_arc(arc: ArcDefinition, session_id: UUID, state: PhaseState) -> bool:
    """Whether the saved beat and phase still exist. A session saved before its
    arc changed cannot be moved: it is left as it is and reported once."""
    for beat in arc.beats:
        if beat.beat_id == state.beat_id:
            if state.phase_index < len(beat.phases or ()):
                _STALE.discard(session_id)
                return True
            break
    if session_id not in _STALE:
        _STALE.add(session_id)
        logger.warning(
            "session %s is saved at %s phase %s, which arc %s no longer has; "
            "not ticking it",
            session_id,
            state.beat_id,
            state.phase_index,
            arc.arc_id,
        )
    return False


def _mini_game_slot(beat: BeatDefinition, index: int) -> int:
    """Which mini-game slot of the beat the phase at ``index`` is, from 0."""
    return sum(1 for p in _phases(beat)[:index] if p.kind is PhaseKind.mini_game)


async def _enter(
    db: AsyncSession,
    orm: OrmSession,
    arc: ArcDefinition,
    previous: PhaseState | None,
    beat_id: str,
    index: int,
    now: datetime,
    publish: Publish,
    *,
    brief: bool = True,
) -> PhaseState:
    """Start a visit to a phase. A phase with ``briefing_seconds`` is visited
    twice: first the briefing, then (``brief`` False) the phase itself."""
    session_id = orm.session_id
    beat = _beat(arc, beat_id)
    definition = _phases(beat)[index]
    briefing = brief and await _needs_briefing(db, session_id, arc, beat_id, index)
    eligible: tuple[str, ...] = ()
    if definition.kind is PhaseKind.mini_game and any(
        game.tie_break_attempt is not None for game in beat.mini_games or ()
    ):
        from engine.session.closing import tie_break_players

        binding = await _briefed_binding(db, session_id, arc, beat, index)
        if binding is not None and binding.tie_break_attempt is not None:
            eligible = await tie_break_players(
                db, session_id, binding.tie_break_attempt
            )
    lines = await phase_lines(db, session_id, arc, definition)
    seconds = _phase_seconds(definition, lines)
    if briefing:
        assert definition.briefing_seconds is not None
        seconds = definition.briefing_seconds
    deadline = (
        None
        if definition.advance == "host_only"
        and definition.kind is not PhaseKind.mini_game
        else now + timedelta(seconds=seconds)
    )
    state = await _save(
        db,
        session_id,
        previous,
        now,
        status="running",
        beat_id=beat_id,
        phase_index=index,
        phase=definition.kind.value,
        deadline_at=deadline,
        new_entry=True,
        briefing=briefing,
        result_eligible=eligible,
    )
    await emit(
        publish,
        content_event(
            session_id,
            now,
            category=EventCategory.state_transition,
            event_type=PHASE_CHANGED_EVENT,
            audience=AudienceTarget.all,
            payload={
                "beat_id": beat_id,
                "phase": definition.kind.value,
                "phase_index": index,
                "phase_entry": state.entry,
                "seconds": seconds,
                "briefing": briefing,
                "deadline_at": state.deadline_at.isoformat()
                if state.deadline_at
                else None,
            },
        ),
    )
    for line_index, line in enumerate(lines):
        await emit(
            publish,
            content_event(
                session_id,
                now,
                category=EventCategory.narrative,
                event_type=PHASE_LINE_EVENT,
                audience=definition.audience,
                payload={
                    "beat_id": beat_id,
                    "phase": definition.kind.value,
                    "line_index": line_index,
                    "line_count": len(lines),
                    "text": line.text,
                    "speaker": line.speaker,
                },
                hints=line.hints,
            ),
        )
    if briefing:
        return state
    if (
        definition.kind is PhaseKind.choices
        and beat_id in arc.choice_config.free_look_beats
    ):
        from engine.session.choices import grant_free_looks

        await grant_free_looks(db, orm, arc, state, now, publish)
    if definition.kind is PhaseKind.commit:
        await _begin_commit(db, orm, arc)
    if definition.kind in _CLOSING_PHASES:
        from engine.session import closing

        await closing.enter(
            db, arc, session_id, definition.kind, state, now, publish, index
        )
    if definition.kind is PhaseKind.mini_game:
        ending = await mini_game_phase.begin(
            db,
            orm,
            arc,
            beat_id,
            state.entry,
            now,
            publish,
            slot=_mini_game_slot(beat, index),
            player_count=len(await human_player_ids(db, session_id)),
            eligible_players=frozenset(UUID(player) for player in eligible)
            if eligible
            else None,
        )
        if ending is not None:
            return await _end(db, orm, arc, state, ending, now, publish)
    return state


async def _needs_briefing(
    db: AsyncSession,
    session_id: UUID,
    arc: ArcDefinition,
    beat_id: str,
    index: int,
) -> bool:
    """Whether this phase shows its rules first. A mini-game phase with nothing
    to run is not briefed: it is skipped at once."""
    beat = _beat(arc, beat_id)
    definition = _phases(beat)[index]
    if definition.briefing_seconds is None:
        return False
    if definition.kind is not PhaseKind.mini_game:
        return True
    return await _briefed_binding(db, session_id, arc, beat, index) is not None


async def _briefed_binding(
    db: AsyncSession,
    session_id: UUID,
    arc: ArcDefinition,
    beat: BeatDefinition,
    index: int,
) -> MiniGameBinding | None:
    return await mini_game_phase.choose_binding(
        db,
        arc,
        beat,
        session_id,
        _mini_game_slot(beat, index),
        len(await human_player_ids(db, session_id)),
    )


async def _commit_case(
    db: AsyncSession, session_id: UUID, arc: ArcDefinition
) -> AuthoredCase:
    case = await session_case(db, session_id, arc)
    if case is None:
        raise RoundError("no_written_case", "this game has no written case")
    return case


async def phase_lines(
    db: AsyncSession, session_id: UUID, arc: ArcDefinition, definition: PhaseDefinition
) -> list[PhaseLine]:
    """The written lines of a phase: its own, or for a scene that says so, the
    case's written ``closing`` or ``briefing``. A staged line in timed narration
    is given the time it holds the screen."""
    if definition.source == "case_closing":
        written = await _commit_case(db, session_id, arc)
        from engine.session.endgame import solution_sealed

        if not await solution_sealed(db, session_id, arc, written):
            return [PhaseLine(text=text) for text in written.closing if text]
        lines = definition.unsolved_lines
    else:
        lines = definition.lines
    if definition.alternate_opening_lines:
        selected = await db.scalar(
            select(Decision.decision_id)
            .where(
                Decision.session_id == session_id,
                Decision.decision_type == "alternate_opening",
            )
            .limit(1)
        )
        if selected is not None:
            lines = definition.alternate_opening_lines
    if definition.source == "case_briefing":
        case = await session_case(db, session_id, arc)
        if case is not None and case.briefing:
            staged_as = definition.lines[0]
            lines = [
                staged_as.model_copy(
                    update={
                        "text": text,
                        "hints": staged_as.hints.model_copy(
                            update={"voice_ms": voice_ms}
                        ),
                    }
                )
                for text, voice_ms in zip_longest(case.briefing, case.briefing_voice_ms)
            ]
    if any(line.caption and "{seat_name}" in line.caption for line in lines):
        name = await db.scalar(
            select(SessionParticipant.display_name)
            .where(
                SessionParticipant.session_id == session_id,
                SessionParticipant.surface_type == "player",
                SessionParticipant.is_ai_controlled.is_(False),
                SessionParticipant.display_name.is_not(None),
            )
            .order_by(SessionParticipant.participant_id)
            .limit(1)
        )
        lines = [
            line.model_copy(
                update={
                    "caption": line.caption.replace(
                        "{seat_name}", name or "some of you"
                    )
                }
            )
            if line.caption
            else line
            for line in lines
        ]
    if definition.advance != "timed":
        return lines
    return [_with_duration(line) for line in lines]


def _with_duration(line: PhaseLine) -> PhaseLine:
    if line.hints.scene_id is None:
        return line
    hold = line.hints.duration_ms or reading_ms(line.text)
    if line.hints.voice_ms is not None:
        spoken = line.hints.pause_before_ms + ceil(
            line.hints.voice_ms / line.hints.voice_rate
        )
        hold = max(hold, spoken + VOICE_TAIL_MS)
    hints = line.hints.model_copy(update={"duration_ms": hold})
    return line.model_copy(update={"hints": hints})


def _phase_seconds(definition: PhaseDefinition, lines: list[PhaseLine]) -> int:
    """The authored time, stretched when staged lines need longer to all play.

    The authored time is set for the phase's usual lines. A shorter opening, or
    the few lines of an unsolved case, ends when its own lines do."""
    staged = sum(line.hints.duration_ms or 0 for line in lines)
    if alternate_opening_lines(definition, lines) or _staged_unsolved(
        definition, lines
    ):
        return ceil(staged / 1000)
    return max(definition.seconds, ceil(staged / 1000))


def alternate_opening_lines(
    definition: PhaseDefinition, lines: list[PhaseLine]
) -> bool:
    return bool(definition.alternate_opening_lines) and [
        line.text for line in lines
    ] == [line.text for line in definition.alternate_opening_lines]


def _staged_unsolved(definition: PhaseDefinition, lines: list[PhaseLine]) -> bool:
    return (
        bool(definition.unsolved_lines)
        and [line.text for line in lines]
        == [line.text for line in definition.unsolved_lines]
        and all(line.hints.duration_ms for line in lines)
    )


async def _begin_commit(db: AsyncSession, orm: OrmSession, arc: ArcDefinition) -> None:
    await commit_phase.begin(
        db,
        orm.session_id,
        await _commit_case(db, orm.session_id, arc),
        await human_player_ids(db, orm.session_id),
    )


async def _close_commit(
    db: AsyncSession,
    orm: OrmSession,
    arc: ArcDefinition,
    state: PhaseState,
    now: datetime,
    publish: Publish,
) -> None:
    await commit_phase.close(
        db,
        orm.session_id,
        await _commit_case(db, orm.session_id, arc),
        entry=state.entry,
        beat_id=state.beat_id,
        humans=await human_player_ids(db, orm.session_id),
        now=now,
        publish=publish,
    )


async def _advance_beat(
    db: AsyncSession,
    orm: OrmSession,
    arc: ArcDefinition,
    state: PhaseState,
    now: datetime,
    publish: Publish,
) -> PhaseState | None:
    """Move to the next beat, then read the session back to see whether it
    moved: a guarded transition that is refused is ignored, not raised. Returns
    the first phase of the new beat, or None when the session stayed where it
    was (the final beat, or an exit condition that is not met)."""
    from engine.session.service import _session_service

    left = orm.current_beat_id
    await _session_service.advance_live_session_on_input(
        db,
        orm.session_id,
        player_action_count=max(1, await _count_choices(db, orm.session_id, left)),
        by_rule=True,
    )
    await db.refresh(orm)
    if orm.current_beat_id == left:
        return None
    return await _enter(db, orm, arc, state, orm.current_beat_id, 0, now, publish)


async def _count_choices(db: AsyncSession, session_id: UUID, beat_id: str) -> int:
    result = await db.execute(
        select(Decision.context).where(
            Decision.session_id == session_id, Decision.decision_type == "choice"
        )
    )
    contexts: list[dict[str, Any]] = list(result.scalars().all())
    return len([ctx for ctx in contexts if ctx.get("beat_id") == beat_id])


async def _end(
    db: AsyncSession,
    orm: OrmSession,
    arc: ArcDefinition,
    state: PhaseState,
    reason: str,
    now: datetime,
    publish: Publish,
) -> PhaseState:
    if state.briefing:
        closed = await _save(
            db,
            orm.session_id,
            state,
            now,
            status="ended",
            beat_id=state.beat_id,
            phase_index=state.phase_index,
            phase=state.phase,
            reason=reason,
            briefing=True,
        )
        return await _enter(
            db,
            orm,
            arc,
            closed,
            state.beat_id,
            state.phase_index,
            now,
            publish,
            brief=False,
        )
    if state.phase == PhaseKind.mini_game.value:
        await mini_game_phase.stop_open_run(
            db, orm.session_id, state.beat_id, state.entry, now, publish
        )
    if state.phase == PhaseKind.commit.value:
        await _close_commit(db, orm, arc, state, now, publish)
    ended = await _save(
        db,
        orm.session_id,
        state,
        now,
        status="ended",
        beat_id=state.beat_id,
        phase_index=state.phase_index,
        phase=state.phase,
        reason=reason,
    )
    phases = _phases(_beat(arc, state.beat_id))
    if state.phase_index + 1 < len(phases):
        return await _enter(
            db,
            orm,
            arc,
            ended,
            state.beat_id,
            state.phase_index + 1,
            now,
            publish,
        )
    return await _advance_beat(db, orm, arc, ended, now, publish) or ended


def _host_paced(arc: ArcDefinition, state: PhaseState) -> bool:
    definition = _phases(_beat(arc, state.beat_id))[state.phase_index]
    if definition.advance == "timed":
        # An open visit entered under the old host-only rule has no clock.
        return state.deadline_at is None and state.remaining_seconds is None
    return definition.advance in ("host", "host_only") and (
        definition.kind is not PhaseKind.mini_game or state.result_run_id is not None
    )


def _timed_narration(arc: ArcDefinition, state: PhaseState) -> bool:
    return _phases(_beat(arc, state.beat_id))[state.phase_index].advance == "timed"


async def _due_reason(
    db: AsyncSession,
    session_id: UUID,
    arc: ArcDefinition,
    state: PhaseState,
    now: datetime,
    publish: Publish,
) -> str | None:
    if state.phase == PhaseKind.mini_game.value and not state.briefing:
        if state.result_run_id:
            if _host_paced(arc, state):
                return None
            if state.deadline_at is not None and now >= state.deadline_at:
                return "time"
            if await _everyone_ready(db, session_id, state):
                return "ready"
            return None
        return await mini_game_phase.advance(
            db,
            session_id,
            state.beat_id,
            state.entry,
            state.deadline_at,
            now,
            publish,
        )
    if (
        state.phase == PhaseKind.commit.value
        and not state.briefing
        and await commit_phase.everyone_locked(
            db, session_id, state.entry, await human_player_ids(db, session_id)
        )
    ):
        return "locked"
    ready_ends_it = state.briefing or (
        PhaseKind(state.phase) in _READY_PHASES
        and not _host_paced(arc, state)
        and not _timed_narration(arc, state)
    )
    if ready_ends_it and await _everyone_ready(db, session_id, state):
        return "ready"
    if state.deadline_at is not None and now >= state.deadline_at:
        return "time"
    return None


async def _start_result_hold(
    db: AsyncSession,
    orm: OrmSession,
    arc: ArcDefinition,
    state: PhaseState,
    now: datetime,
    publish: Publish,
) -> bool:
    definition = _phases(_beat(arc, state.beat_id))[state.phase_index]
    if definition.result_hold_seconds is None or state.result_run_id:
        return False
    run = await _unique_bound_run(db, orm.session_id, state)
    if run is None or run.status not in ("completed", "timed_out"):
        return False
    eligible = state.result_eligible or tuple(
        sorted(str(p) for p in await human_player_ids(db, orm.session_id))
    )
    outcome = run.outcome if isinstance(run.outcome, dict) else {}
    if not valid_result_standing(outcome.get("standing"), set(eligible)):
        await mini_game_phase._tell_host_unavailable(
            publish, orm.session_id, now, state.beat_id, "invalid_result_standing"
        )
        return False
    await mini_game_phase.stop_open_run(
        db, orm.session_id, state.beat_id, state.entry, now, publish
    )
    deadline = (
        None
        if definition.advance == "host_only"
        else now + timedelta(seconds=definition.result_hold_seconds)
    )
    await _save(
        db,
        orm.session_id,
        state,
        now,
        status="running",
        beat_id=state.beat_id,
        phase_index=state.phase_index,
        phase=state.phase,
        deadline_at=deadline,
        result_run_id=str(run.run_id),
        result_eligible=eligible,
    )
    await emit(
        publish,
        content_event(
            orm.session_id,
            now,
            category=EventCategory.state_transition,
            event_type="mini_game_result_hold",
            audience=AudienceTarget.all,
            payload={
                "phase_entry": state.entry,
                "deadline_at": deadline.isoformat() if deadline else None,
            },
        ),
    )
    return True


async def _unique_bound_run(
    db: AsyncSession, session_id: UUID, state: PhaseState
) -> MiniGameRun | None:
    rows = await db.execute(
        select(MiniGameRun).where(MiniGameRun.session_id == session_id)
    )
    matching = []
    for run in rows.scalars().all():
        snapshot = run.definition_snapshot
        binding = snapshot.get("binding") if isinstance(snapshot, dict) else None
        if (
            isinstance(binding, dict)
            and binding.get("beat_id") == state.beat_id
            and binding.get("phase_entry") == state.entry
        ):
            matching.append(run)
    return matching[0] if len(matching) == 1 else None


async def public_mini_game_result(
    db: AsyncSession, session_id: UUID
) -> dict[str, Any] | None:
    """Read only the public result of the current explicitly opted-in visit."""
    async with session_lock(db, session_id) as orm:
        if orm is None or orm.status not in ("active", "paused"):
            return None
        state = await current_phase(db, session_id)
        if (
            state is None
            or state.status not in ("running", "paused")
            or state.phase != PhaseKind.mini_game.value
            or not state.result_run_id
            or orm.current_beat_id != state.beat_id
        ):
            return None
        arc = load_arc_definition(orm.arc_id)
        if arc is None or not arc.is_phased:
            return None
        if state.phase_index < 0:
            return None
        try:
            definition = _phases(_beat(arc, state.beat_id))[state.phase_index]
        except (RoundError, IndexError):
            return None
        if (
            definition.kind is not PhaseKind.mini_game
            or not definition.result_public
            or definition.result_hold_seconds is None
        ):
            return None
        run = await _unique_bound_run(db, session_id, state)
        if (
            run is None
            or str(run.run_id) != state.result_run_id
            or run.status not in ("completed", "timed_out")
        ):
            return None
        outcome = run.outcome if isinstance(run.outcome, dict) else {}
        standing = outcome.get("standing")
        eligible = set(state.result_eligible)
        seated = {str(pid) for pid in await human_player_ids(db, session_id)}
        if (
            len(eligible) != len(state.result_eligible)
            or not eligible <= seated
            or not valid_result_standing(standing, eligible)
        ):
            return None
        public_details: dict[str, Any] = {}
        binding = (run.definition_snapshot or {}).get("binding") or {}
        if arc.choice_config.public_progress and binding.get("reward"):
            from engine.session.choices import BUDGET_GRANT_DECISION
            from engine.session.mini_game_reward import REWARD_SOURCE

            grants = await db.execute(
                select(Decision).where(
                    Decision.session_id == session_id,
                    Decision.decision_type == BUDGET_GRANT_DECISION,
                )
            )
            public_details["rewards"] = [
                {
                    "participant_id": row.context["participant_id"],
                    "amount": row.outcome["amount"],
                }
                for row in grants.scalars()
                if row.context.get("source") == REWARD_SOURCE
                and row.context.get("run_id") == str(run.run_id)
                and row.context.get("participant_id") in eligible
            ]
        # Per-player marks a result may show beside the standing, keyed like
        # the standing: by seat, not by character. Each has its own shape.
        per_player = {
            public: (outcome[key], valid)
            for key, public, valid in (
                ("landing_marks", "landing_marks", _landing_mark),
                ("claim-counts", "claim_counts", _whole_number),
            )
            if isinstance(outcome.get(key), dict)
        }
        if per_player:
            seats = (
                await db.execute(
                    select(
                        SessionParticipant.character_id,
                        SessionParticipant.participant_id,
                    ).where(SessionParticipant.session_id == session_id)
                )
            ).all()
            for public, (marks, valid) in per_player.items():
                public_details[public] = {
                    str(participant): marks[str(character)]
                    for character, participant in seats
                    if str(participant) in eligible and valid(marks.get(str(character)))
                }
        return {
            "run_id": str(run.run_id),
            "game_id": run.game_id,
            "definition_version": run.definition_version,
            "phase_entry": state.entry,
            "deadline_at": state.deadline_at,
            "standing": standing,
            **public_details,
        }


async def _settle(
    db: AsyncSession,
    orm: OrmSession,
    arc: ArcDefinition,
    now: datetime,
    publish: Publish,
) -> list[str]:
    """Apply everything that is due, re-reading saved state before each change.

    Each phase entered has a deadline in the future, so this stops after at
    most one phase per call plus any beat change; a late tick never skips a
    phase. Returns what changed (empty when nothing was due).
    """
    changes: list[str] = []
    for _ in range(_MAX_STEPS):
        state = await current_phase(db, orm.session_id)
        if state is None:
            await _enter(db, orm, arc, None, orm.current_beat_id, 0, now, publish)
            changes.append("entered")
            continue
        if not _still_in_arc(arc, orm.session_id, state):
            break
        if state.status == "paused":
            break
        if state.status == "running":
            reason = await _due_reason(db, orm.session_id, arc, state, now, publish)
            if reason is None:
                break
            if reason == mini_game_phase.ENDED and await _start_result_hold(
                db, orm, arc, state, now, publish
            ):
                changes.append("result_hold")
                continue
            await _end(db, orm, arc, state, reason, now, publish)
            changes.append(f"ended:{reason}")
            continue
        # "ended" is saved only for the last phase of a beat that could not move
        # on: the final beat, or an exit condition that is not met yet.
        if await _advance_beat(db, orm, arc, state, now, publish) is None:
            break
        changes.append("beat_advanced")
    return changes


def _require_active_phased(orm: OrmSession | None) -> tuple[OrmSession, ArcDefinition]:
    if orm is None:
        raise RoundError("session_not_found")
    if orm.status != SessionStatus.active.value:
        raise RoundError("session_not_active", f"session is {orm.status}")
    arc = load_arc_definition(orm.arc_id)
    if arc is None or not arc.is_phased:
        raise RoundError("not_phased", "this game does not run by phases")
    return orm, arc


# --- public engine functions ----------------------------------------------------


async def tick(
    db: AsyncSession, session_id: UUID, now: datetime, publish: Publish = None
) -> list[str]:
    """Apply every deadline that is due for ``session_id`` at ``now``.

    Safe to call twice: the second call finds nothing due and changes nothing.
    A session that is not active, or whose arc has no phases, is left alone. A
    phased session with no saved phase yet enters its first phase.
    """
    async with session_lock(db, session_id) as orm:
        if orm is None or orm.status != SessionStatus.active.value:
            return []
        arc = load_arc_definition(orm.arc_id)
        if arc is None or not arc.is_phased:
            return []
        return await _settle(db, orm, arc, now, publish)


async def mark_ready(
    db: AsyncSession,
    session_id: UUID,
    participant_id: UUID,
    now: datetime,
    publish: Publish = None,
    phase_entry: int | None = None,
) -> PhaseState:
    """A player says they are done with this phase. Ends it when every player
    has. Marking twice saves once.

    ``phase_entry`` is the visit the player saw (from the round view). If the
    round has since moved on, the request is stale: nothing is saved and the
    current state comes back, so a retry or a late tap cannot mark the player
    ready for a phase they never saw. ``None`` means "the current one", for
    callers inside the engine."""
    async with session_lock(db, session_id) as locked:
        orm, arc = _require_active_phased(locked)
        if participant_id not in await human_player_ids(db, session_id):
            raise RoundError("not_a_participant")
        state = await current_phase(db, session_id)
        if state is None or state.status != "running":
            raise RoundError("phase_not_running")
        if phase_entry is not None and phase_entry != state.entry:
            return state
        if state.result_eligible and str(participant_id) not in state.result_eligible:
            raise RoundError("not_a_participant")
        if _timed_narration(arc, state) or (
            PhaseKind(state.phase) not in _READY_PHASES
            and not state.result_run_id
            and not state.briefing
        ):
            raise RoundError("phase_not_ready_able", f"{state.phase} ends on its own")
        if str(participant_id) not in await _ready_ids(db, session_id, state.entry):
            db.add(
                Decision(
                    session_id=session_id,
                    timestamp=now,
                    decision_type=READY_DECISION,
                    context={
                        "participant_id": str(participant_id),
                        "beat_id": state.beat_id,
                        "phase": state.phase,
                        "phase_entry": state.entry,
                    },
                    outcome={},
                )
            )
            await db.flush()
            if state.result_run_id:
                await emit(
                    publish,
                    content_event(
                        session_id,
                        now,
                        category=EventCategory.state_transition,
                        event_type="mini_game_result_ready_changed",
                        audience=AudienceTarget.all,
                        payload={"phase_entry": state.entry},
                    ),
                )
        await _settle(db, orm, arc, now, publish)
        newest = await current_phase(db, session_id)
        assert newest is not None
        return newest


async def host_move_on(
    db: AsyncSession,
    session_id: UUID,
    now: datetime,
    publish: Publish = None,
    phase_entry: int | None = None,
) -> PhaseState:
    """The host ends the current phase by hand: the way a host-paced phase moves,
    and the safety valve for a live room. In a briefing it starts the phase's own
    timer.

    ``phase_entry`` is the visit the host saw. If the round has since moved on,
    nothing changes, so a double tap cannot skip a step."""
    async with session_lock(db, session_id) as locked:
        orm, arc = _require_active_phased(locked)
        state = await current_phase(db, session_id)
        if state is None:
            raise RoundError("phase_not_running")
        if phase_entry is not None and phase_entry != state.entry:
            return state
        if state.status == "running":
            await _end(db, orm, arc, state, "host", now, publish)
        elif state.status == "ended":
            await _advance_beat(db, orm, arc, state, now, publish)
        newest = await current_phase(db, session_id)
        assert newest is not None
        return newest


async def _host_page(db: AsyncSession, session_id: UUID, phase_entry: int) -> int:
    """The page the host has turned to in this visit to a phase, from 0."""
    result = await db.execute(
        select(Decision.context).where(
            Decision.session_id == session_id,
            Decision.decision_type == HOST_PAGE_DECISION,
        )
    )
    contexts: list[dict[str, Any]] = list(result.scalars().all())
    return sum(1 for ctx in contexts if ctx.get("phase_entry") == phase_entry)


async def host_next_page(
    db: AsyncSession,
    session_id: UUID,
    now: datetime,
    publish: Publish = None,
    *,
    phase_entry: int,
    from_page: int,
) -> tuple[int, int]:
    """The host turns to the next page of a host-paced step. Returns the current
    visit and its page.

    How the words are split into pages is the screens' business; the engine only
    keeps the number every screen reads. ``phase_entry`` and ``from_page`` are
    what the host saw: if either has moved on, or the step is not running,
    nothing changes, so a double tap cannot skip a page."""
    async with session_lock(db, session_id) as locked:
        _, arc = _require_active_phased(locked)
        state = await current_phase(db, session_id)
        if state is None:
            raise RoundError("phase_not_running")
        page = await _host_page(db, session_id, state.entry)
        if phase_entry != state.entry or state.status != "running":
            return state.entry, page
        if not _host_paced(arc, state):
            raise RoundError("phase_not_host_paced")
        if from_page != page:
            return state.entry, page
        page += 1
        db.add(
            Decision(
                session_id=session_id,
                timestamp=now,
                decision_type=HOST_PAGE_DECISION,
                context={
                    "beat_id": state.beat_id,
                    "phase": state.phase,
                    "phase_entry": state.entry,
                },
                outcome={"page": page},
            )
        )
        await db.flush()
        await emit(
            publish,
            content_event(
                session_id,
                now,
                category=EventCategory.state_transition,
                event_type=HOST_PAGE_EVENT,
                audience=AudienceTarget.all,
                payload={"phase_entry": state.entry, "page": page},
            ),
        )
        return state.entry, page


async def finish_mini_game_phase(
    db: AsyncSession, session_id: UUID, now: datetime, publish: Publish = None
) -> bool:
    """The mini-game's run has reached an end state: end its phase and go on.

    For a caller outside the tick (the tick reaches the same rule from inside
    the lock it already holds). Returns False, changing nothing, when the
    session is not in a running mini-game phase, or its run is not over (a
    repeated, late or early call).

    It publishes inside the caller's open transaction. There is no production
    caller yet; any caller must run under ``delivery_lock`` with an ``Outbox``
    as ``publish``, commit, and then flush it, as the round routes do.
    """
    async with session_lock(db, session_id) as orm:
        if orm is None or orm.status != SessionStatus.active.value:
            return False
        arc = load_arc_definition(orm.arc_id)
        if arc is None or not arc.is_phased:
            return False
        state = await current_phase(db, session_id)
        if (
            state is None
            or state.status != "running"
            or state.phase != PhaseKind.mini_game.value
            or state.briefing
        ):
            return False
        if not await mini_game_phase.run_is_over(
            db, session_id, state.beat_id, state.entry
        ):
            return False
        if state.result_run_id:
            return False
        if not await _start_result_hold(db, orm, arc, state, now, publish):
            await _end(db, orm, arc, state, mini_game_phase.ENDED, now, publish)
        return True


def _commit_refusal(refusal: commit_phase.CommitRefusal) -> RoundError:
    return RoundError(refusal.code, str(refusal))


async def _commit_visit(
    db: AsyncSession,
    session_id: UUID,
    participant_id: UUID,
    now: datetime,
    *,
    editing: bool,
) -> PhaseState:
    """The running commit phase this player may change, or a refusal."""
    if participant_id not in await human_player_ids(db, session_id):
        raise RoundError("not_a_participant")
    state = await current_phase(db, session_id)
    if state is None or state.phase != PhaseKind.commit.value:
        raise RoundError("not_in_commit_phase")
    if editing:
        if state.briefing:
            raise RoundError("briefing_running", "the theory phase has not started")
        if state.status != "running":
            raise RoundError("phase_not_running")
        if state.deadline_at is not None and now >= state.deadline_at:
            raise RoundError("phase_time_up", "the time for this phase is up")
    return state


async def read_theory_form(
    db: AsyncSession, session_id: UUID, participant_id: UUID, now: datetime
) -> commit_phase.TheoryForm:
    """This player's theory form: the slots, what they may pick, the account
    text, their own saved draft or lock, and the time left. Private to them. It
    never says whether anything is right."""
    async with session_lock(db, session_id) as orm:
        if orm is None:
            raise RoundError("session_not_found")
        if participant_id not in await human_player_ids(db, session_id):
            raise RoundError("not_a_participant")
        arc = load_arc_definition(orm.arc_id)
        if arc is None or not arc.is_phased:
            raise RoundError("not_phased", "this game does not run by phases")
        state = await current_phase(db, session_id)
        building = (
            state is not None
            and state.phase == PhaseKind.commit.value
            and state.status in ("running", "paused")
            and not state.briefing
        )
        seconds_left: float | None = None
        deadline: datetime | None = None
        open_now = False
        if state is not None and building:
            if state.status == "running" and state.deadline_at is not None:
                deadline = state.deadline_at
                seconds_left = max(0.0, (deadline - now).total_seconds())
                open_now = seconds_left > 0
            elif state.status == "paused":
                seconds_left = state.remaining_seconds
        try:
            return await commit_phase.read_form(
                db,
                session_id,
                await _commit_case(db, session_id, arc),
                participant_id,
                entry=state.entry if state is not None and building else None,
                open_now=open_now,
                deadline_at=deadline,
                seconds_left=seconds_left,
            )
        except commit_phase.CommitRefusal as refusal:
            raise _commit_refusal(refusal) from refusal


async def save_theory_draft(
    db: AsyncSession,
    session_id: UUID,
    participant_id: UUID,
    answers: dict[str, str],
    proof: str | None,
    now: datetime,
    publish: Publish = None,
) -> commit_phase.Theory:
    """Replace this player's draft. The draft goes to this player only."""
    async with session_lock(db, session_id) as locked:
        orm, arc = _require_active_phased(locked)
        state = await _commit_visit(db, session_id, participant_id, now, editing=True)
        try:
            return await commit_phase.save_draft(
                db,
                session_id,
                await _commit_case(db, session_id, arc),
                participant_id,
                entry=state.entry,
                beat_id=state.beat_id,
                answers=answers,
                proof=proof,
                now=now,
                publish=publish,
            )
        except commit_phase.CommitRefusal as refusal:
            raise _commit_refusal(refusal) from refusal


async def lock_theory(
    db: AsyncSession,
    session_id: UUID,
    participant_id: UUID,
    now: datetime,
    publish: Publish = None,
    *,
    phase_entry: int | None = None,
) -> commit_phase.Theory:
    """Lock this player's saved draft. When that makes everyone locked, the
    phase ends in the same call. Publishes inside the caller's transaction, so
    run it under ``delivery_lock`` with an ``Outbox``, as the round routes do."""
    async with session_lock(db, session_id) as locked:
        if phase_entry is not None:
            if participant_id not in await human_player_ids(db, session_id):
                raise RoundError("not_a_participant")
            saved = await commit_phase.player_lock_of(
                db, session_id, participant_id, phase_entry
            )
            if saved is not None:
                return saved
        orm, arc = _require_active_phased(locked)
        state = await _commit_visit(db, session_id, participant_id, now, editing=True)
        if phase_entry is not None and phase_entry != state.entry:
            raise RoundError("stale_phase")
        try:
            theory = await commit_phase.lock(
                db,
                session_id,
                await _commit_case(db, session_id, arc),
                participant_id,
                entry=state.entry,
                beat_id=state.beat_id,
                humans=await human_player_ids(db, session_id),
                now=now,
                publish=publish,
            )
        except commit_phase.CommitRefusal as refusal:
            raise _commit_refusal(refusal) from refusal
        await _settle(db, orm, arc, now, publish)
        return theory


async def freeze_phase(db: AsyncSession, session_id: UUID, now: datetime) -> None:
    """Pause: keep the time that was left, and stop the clock."""
    async with session_lock(db, session_id):
        state = await current_phase(db, session_id)
        if state is None or state.status != "running" or state.deadline_at is None:
            return
        await _save(
            db,
            session_id,
            state,
            now,
            status="paused",
            beat_id=state.beat_id,
            phase_index=state.phase_index,
            phase=state.phase,
            remaining_seconds=max(0.0, (state.deadline_at - now).total_seconds()),
            result_run_id=state.result_run_id,
            result_eligible=state.result_eligible,
            briefing=state.briefing,
        )
        if state.phase == PhaseKind.mini_game.value:
            await mini_game_phase.pause_bound_run(
                db, session_id, state.beat_id, state.entry, now
            )


async def thaw_phase(db: AsyncSession, session_id: UUID, now: datetime) -> None:
    """Resume: the clock restarts with the time that was left.

    Timed narration gets its whole time again: screens start its lines over, so
    the leftover time would cut them off.
    """
    async with session_lock(db, session_id):
        state = await current_phase(db, session_id)
        if state is None or state.status != "paused":
            return
        seconds = state.remaining_seconds or 0.0
        orm = await db.get(OrmSession, session_id)
        assert orm is not None
        arc = load_arc_definition(orm.arc_id)
        if arc is not None and _timed_narration(arc, state):
            definition = _phases(_beat(arc, state.beat_id))[state.phase_index]
            seconds = _phase_seconds(
                definition, await phase_lines(db, session_id, arc, definition)
            )
        await _save(
            db,
            session_id,
            state,
            now,
            status="running",
            beat_id=state.beat_id,
            phase_index=state.phase_index,
            phase=state.phase,
            deadline_at=now + timedelta(seconds=seconds),
            result_run_id=state.result_run_id,
            result_eligible=state.result_eligible,
            briefing=state.briefing,
        )
        if state.phase == PhaseKind.mini_game.value:
            await mini_game_phase.resume_bound_run(
                db, session_id, state.beat_id, state.entry, now
            )


def _beat_name(arc: ArcDefinition | None, beat_id: str) -> str | None:
    if arc is None:
        return None
    return next((b.beat_name for b in arc.beats if b.beat_id == beat_id), None)


async def round_view(db: AsyncSession, session_id: UUID, now: datetime) -> RoundView:
    """The current beat, phase and deadline, for a screen rebuilding itself."""
    orm = await db.get(OrmSession, session_id)
    if orm is None:
        raise RoundError("session_not_found")
    await db.refresh(orm)
    humans = await human_player_ids(db, session_id)
    state = await current_phase(db, session_id)
    arc = load_arc_definition(orm.arc_id)
    if state is None:
        return RoundView(
            session_status=orm.status,
            beat_id=orm.current_beat_id,
            beat_name=_beat_name(arc, orm.current_beat_id),
            phase_entry=None,
            phase=None,
            phase_index=None,
            status=None,
            deadline_at=None,
            seconds_left=None,
            ready_count=0,
            player_count=len(humans),
            lines=(),
        )
    seconds_left: float | None = None
    if state.status == "running" and state.deadline_at is not None:
        seconds_left = max(0.0, (state.deadline_at - now).total_seconds())
    elif state.status == "paused":
        seconds_left = state.remaining_seconds
    lines: tuple[dict[str, Any], ...] = ()
    if arc is not None and arc.is_phased:
        definition = _phases(_beat(arc, state.beat_id))[state.phase_index]
        if definition.audience in _PUBLIC_AUDIENCES:
            from engine.session import timed_responses

            public_responses = await timed_responses.public_results(
                db, session_id, arc, definition, state, now
            )
            lines = tuple(
                {
                    "text": line.text,
                    "speaker": line.speaker,
                    "hints": line.hints.model_dump(),
                    **({"caption": line.caption} if line.caption else {}),
                }
                for line in await phase_lines(db, session_id, arc, definition)
            )
            if definition.timed_responses:
                for line in lines:
                    line["public_responses"] = public_responses
            if definition.source == "case_briefing":
                from engine.session import case_brief

                page = await case_brief.public(db, session_id, now)
                for line in lines:
                    line["case_brief"] = page
    if state.phase == PhaseKind.commit.value and not state.briefing:
        ready = await commit_phase.locked_ids(db, session_id, state.entry)
    else:
        ready = await _ready_ids(db, session_id, state.entry)
    eligible = set(state.result_eligible) or {str(p) for p in humans}
    briefing: Briefing | None = None
    host_paced = False
    waiting: set[str] = set()
    if arc is not None and arc.is_phased and state.status in ("running", "paused"):
        if state.briefing:
            binding = (
                await _briefed_binding(
                    db, session_id, arc, _beat(arc, state.beat_id), state.phase_index
                )
                if state.phase == PhaseKind.mini_game.value
                else None
            )
            briefing = (
                Briefing(binding.game_id, binding.version, binding.tie_break_attempt)
                if binding
                else Briefing()
            )
        host_paced = _host_paced(arc, state)
        running_game = (
            state.phase == PhaseKind.mini_game.value
            and not state.briefing
            and not state.result_run_id
        )
        if not host_paced and not running_game and not _timed_narration(arc, state):
            waiting = eligible - ready
    return RoundView(
        session_status=orm.status,
        beat_id=state.beat_id,
        beat_name=_beat_name(arc, state.beat_id),
        phase_entry=state.entry,
        phase=state.phase,
        phase_index=state.phase_index,
        status=state.status,
        deadline_at=state.deadline_at,
        seconds_left=seconds_left,
        ready_count=len(eligible & ready),
        player_count=len(eligible),
        lines=lines,
        briefing=briefing,
        host_paced=host_paced,
        host_page=(await _host_page(db, session_id, state.entry) if host_paced else 0),
        waiting_ids=tuple(sorted(waiting)),
        eligible_to_play=state.result_eligible,
    )


async def tick_active_sessions(
    factory: async_sessionmaker[AsyncSession],
    now: datetime,
    publisher_for: Callable[[UUID], Publish],
) -> int:
    """One pass of the API's once-a-second loop: tick every active session whose
    arc has phases, each in its own transaction. Returns how many were ticked.
    One session failing is logged and does not stop the others. Events are held
    until that session's commit succeeds, then sent in order; any that failed
    to send earlier are retried first, including for sessions no longer active."""
    async with factory() as db:
        result = await db.execute(
            select(OrmSession.session_id, OrmSession.arc_id).where(
                OrmSession.status == SessionStatus.active.value
            )
        )
        active = list(result.all())
    ticked = 0
    seen: set[UUID] = set()
    for session_id, arc_id in active:
        seen.add(session_id)
        arc = load_arc_definition(arc_id)
        if arc is None or not arc.is_phased:
            continue
        async with delivery_lock(session_id):
            outbox = Outbox(session_id)
            committed = False
            try:
                async with factory() as db:
                    try:
                        publisher = publisher_for(session_id)
                        await tick(db, session_id, now, outbox)
                        await db.commit()
                        committed = True
                    except Exception:
                        await db.rollback()
                        outbox.discard()
                        logger.exception("tick failed for session %s", session_id)
            except Exception:
                # Only the session's close can fail here. If the commit went
                # through, the state is saved and its events must still go out.
                logger.exception(
                    "closing the database session failed for %s", session_id
                )
            if not committed:
                continue
            await outbox.flush(publisher)
        ticked += 1
    for session_id in [sid for sid in _PENDING if sid not in seen]:
        async with delivery_lock(session_id):
            try:
                await drain_pending(session_id, publisher_for(session_id))
            except Exception:
                logger.exception("retrying events failed for session %s", session_id)
    return ticked
