"""Deterministic mini-game runtime.

Architecture:
  docs/decisions/0009-mini-game-runtime-boundary.md
  docs/architecture/03-arc-execution.md §3.4 (human arc primacy)
  docs/architecture/04-knowledge-graph.md §4.3 (knowledge assertion invariant)
  docs/architecture/05-session-persistence.md §5.2 (persistence model)
  docs/architecture/08-event-system.md §8.1 (surface agnosticism)

Invariants (non-negotiable, per AGENTS.md):
  - Python exclusively decides lifecycle, validity, scoring, outcome, and clue release.
  - Deadlines are set from the injected clock at create_run time; client timestamps
    are never trusted.
  - Submission IDs are caller-supplied idempotency keys deduplicated per run.
  - Optimistic concurrency via revision counter on mini_game_runs.
  - assert_knowledge is called for every unlocked fact before the run is committed.
  - Surface-agnostic ContentEvent emission only; no rendering logic here.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Any, Protocol, cast, runtime_checkable
from uuid import UUID

import structlog
from sqlalchemy import select, update
from sqlalchemy.engine import CursorResult
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm.attributes import set_committed_value

from engine.db.orm import MiniGameRun, MiniGameSubmission
from engine.db.orm import Session as OrmSession
from engine.events.bus import SessionEventBus
from engine.events.models import AudienceTarget, ContentEvent, EventCategory
from engine.knowledge.graph import assert_knowledge
from engine.mini_games.models import BehavioralScope, ClueVariant, DelayedClueFallback
from engine.mini_games.resolver import ResolvedMiniGameSnapshot

# ---------------------------------------------------------------------------
# Clock abstraction — injected so no test touches wall time.
# ---------------------------------------------------------------------------

Clock = Callable[[], datetime]
_RANKED_ROSTER = "_runtime_ranked_roster"
_STEP = "step"
_STALLED = "stalled"
STALL_FACTOR = 2
"""A step unchanged for this many times its own seconds means the run is stuck."""


def _utcnow() -> datetime:
    return datetime.now(tz=timezone.utc)


def _record(run: MiniGameRun) -> dict[str, Any]:
    """A copy of the run's saved JSON record: game state, releases and steps."""
    return dict(run.clue_unlock_record or {})


def _keep_record(run: MiniGameRun, record: dict[str, Any]) -> None:
    run.clue_unlock_record = record


# ---------------------------------------------------------------------------
# Errors
# ---------------------------------------------------------------------------


class MiniGameRuntimeError(Exception):
    """Base for all runtime errors raised by this module."""


class UnknownMechanicTypeError(MiniGameRuntimeError):
    """Raised when a mechanic_type is not registered. Rejects before run creation."""


class RunStateError(MiniGameRuntimeError):
    """Raised when a lifecycle operation is invalid for the current run state."""


class RevisionConflictError(MiniGameRuntimeError):
    """Raised when an optimistic concurrency write conflicts with a concurrent update."""


class DerivedOutputValidationError(MiniGameRuntimeError):
    """Raised when a derived behavioral output has no non-derived sibling in scope."""


# ---------------------------------------------------------------------------
# Mechanic plugin protocol
# ---------------------------------------------------------------------------


@runtime_checkable
class MechanicPlugin(Protocol):
    """Contract every mechanic plugin must satisfy.

    Mechanic-specific scoring implementations are out of scope for AW-251.
    Plugins provide the dispatch slot; implementations ship as separate tasks.
    """

    mechanic_type: str

    def validate_payload(self, payload: dict[str, Any]) -> None:
        """Raise ValueError if the payload shape is invalid for this mechanic."""
        ...

    def is_threshold_met(
        self,
        snapshot: ResolvedMiniGameSnapshot,
        submissions: list[MiniGameSubmission],
    ) -> bool:
        """Return True if scoring threshold is met and the run should finalize."""
        ...

    def score(
        self,
        snapshot: ResolvedMiniGameSnapshot,
        submissions: list[MiniGameSubmission],
    ) -> dict[str, Any]:
        """Return the scoring outcome dict. Called only on finalization."""
        ...


@dataclass(frozen=True)
class MechanicEventDirective:
    """Surface-agnostic event emitted by a mechanic-specific runtime hook."""

    category: EventCategory
    event_type: str
    target_audience: AudienceTarget
    payload: dict[str, Any]
    target_player_id: UUID | None = None


@dataclass(frozen=True)
class MechanicProgress:
    """Optional mechanic-owned state transition applied by the runtime."""

    state: dict[str, Any] | None = None
    deadline: datetime | None = None
    finalize_status: str | None = None
    events: tuple[MechanicEventDirective, ...] = ()
    synthetic_submissions: tuple["MechanicSyntheticSubmission", ...] = ()
    step: "MechanicStep | None" = None
    """The step the game is on. A mechanic that reports one gets a stall
    backstop: see ``MiniGameRuntime.check_timeout``."""


@dataclass(frozen=True)
class MechanicStep:
    """One step of a run, such as one timed turn.

    ``key`` changes when the game really moves on. ``seconds`` is the time the
    game gives players to act in it."""

    key: str
    seconds: int


@dataclass(frozen=True)
class MechanicSyntheticSubmission:
    """Mechanic-authored accepted submission inserted by the runtime."""

    submission_id: str
    character_id: UUID
    payload: dict[str, Any]
    submitted_at: datetime


@runtime_checkable
class StatefulMechanicPlugin(Protocol):
    """Optional extension for mechanics that need multi-phase runtime authority."""

    def initialize_state(
        self,
        snapshot: ResolvedMiniGameSnapshot,
        *,
        participants: list[tuple[UUID, UUID]],
        now: datetime,
    ) -> MechanicProgress:
        """Return initial state and any start-of-run events for the mechanic."""
        ...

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
        """Advance mechanic state after an accepted submission is recorded."""
        ...

    def on_deadline_expired(
        self,
        snapshot: ResolvedMiniGameSnapshot,
        *,
        state: dict[str, Any],
        participants: list[tuple[UUID, UUID]],
        accepted_submissions: list[MiniGameSubmission],
        now: datetime,
    ) -> MechanicProgress:
        """Advance the mechanic when the current authoritative deadline expires."""
        ...


@runtime_checkable
class RunPreparingMechanic(Protocol):
    """Opt-in preparation with a frozen roster of human, non-host seats."""

    def prepare_run(
        self,
        snapshot: ResolvedMiniGameSnapshot,
        *,
        run_id: UUID,
        participants: list[tuple[UUID, UUID]],
    ) -> ResolvedMiniGameSnapshot:
        """Return server-only content to persist before initializing the game."""
        ...


@runtime_checkable
class ServerTimedMechanic(Protocol):
    """Opt-in for mechanics that score when the engine received a submission."""

    def stamp_submission(
        self,
        snapshot: ResolvedMiniGameSnapshot,
        *,
        payload: dict[str, Any],
        received_at: datetime,
        deadline: datetime | None,
    ) -> dict[str, Any]:
        """Return the timing data stored with a valid submission."""
        ...


@dataclass(frozen=True)
class EarlierRun:
    """What an earlier run of the same game in this session saved."""

    snapshot: ResolvedMiniGameSnapshot
    state: dict[str, Any]


@runtime_checkable
class HistoryAwareMechanic(Protocol):
    """Opt-in: a game that plays differently after earlier runs, for example to
    avoid repeating content."""

    def use_history(
        self, snapshot: ResolvedMiniGameSnapshot, history: list[EarlierRun]
    ) -> ResolvedMiniGameSnapshot:
        """Return the snapshot to prepare, given earlier runs, oldest first."""
        ...


@runtime_checkable
class PauseAwareMechanic(Protocol):
    """Opt-in: a game that keeps its own clock times in saved state, such as
    when a count-in ends, and moves them on when a paused run resumes, as the
    runtime moves the deadline."""

    def on_resumed(
        self,
        snapshot: ResolvedMiniGameSnapshot,
        *,
        state: dict[str, Any],
        paused_at: datetime,
        resumed_at: datetime,
    ) -> dict[str, Any]:
        """Return the saved state with its clock times moved past the pause."""
        ...


@runtime_checkable
class StateScoredMechanic(Protocol):
    """Opt-in: a game whose outcome depends on more than the submissions, such
    as who stayed silent. Used instead of ``score`` when the run ends."""

    def score_saved_state(
        self,
        snapshot: ResolvedMiniGameSnapshot,
        submissions: list[MiniGameSubmission],
        state: dict[str, Any],
    ) -> dict[str, Any]:
        """Return the scoring outcome from submissions and saved state."""
        ...


# ---------------------------------------------------------------------------
# Mechanic registry — closed; unknown types rejected at runtime resolution.
# ---------------------------------------------------------------------------


class MechanicRegistry:
    """Closed registry of approved mechanic plugins.

    Unknown mechanic_type values are rejected before any run is created (AC7).
    """

    def __init__(self, plugins: Sequence[MechanicPlugin]) -> None:
        self._registry: dict[str, MechanicPlugin] = {}
        for plugin in plugins:
            self._registry[plugin.mechanic_type] = plugin

    def get(self, mechanic_type: str) -> MechanicPlugin:
        plugin = self._registry.get(mechanic_type)
        if plugin is None:
            registered = sorted(self._registry)
            raise UnknownMechanicTypeError(
                f"mechanic_type {mechanic_type!r} is not registered. "
                f"Registered types: {registered}"
            )
        return plugin


# ---------------------------------------------------------------------------
# Behavioral output validation (AC8)
# ---------------------------------------------------------------------------


def _validate_behavioral_outputs(snapshot: ResolvedMiniGameSnapshot) -> None:
    """Reject a derived output if no non-derived sibling in the same scope exists.

    Validation is against the resolved definition snapshot (not authoring time).
    """
    non_derived_scopes: set[BehavioralScope] = {
        o.scope for o in snapshot.behavioral_outputs if not o.derived
    }
    for output in snapshot.behavioral_outputs:
        if output.derived and output.scope not in non_derived_scopes:
            raise DerivedOutputValidationError(
                f"behavioral output {output.key!r} is derived but no non-derived "
                f"sibling exists in scope {output.scope.value!r}"
            )


# ---------------------------------------------------------------------------
# Clue unlock helpers
# ---------------------------------------------------------------------------

_MINI_GAME_FACT_TYPE = "mini_game_clue"


def _build_clue_unlock_entry(
    clue: dict[str, Any],
    *,
    release_type: str,
    host_account_id: UUID | None = None,
    host_participant_id: UUID | None = None,
    timestamp: datetime,
) -> dict[str, Any]:
    entry: dict[str, Any] = {
        "clue_id": clue.get("clue_id", ""),
        "release_type": release_type,
        "variant": clue.get("variant", "full"),
        "timestamp": timestamp.isoformat(),
    }
    if host_account_id is not None:
        entry["host_account_id"] = str(host_account_id)
    if host_participant_id is not None:
        entry["host_participant_id"] = str(host_participant_id)
    return entry


async def _assert_clue_knowledge(
    db: AsyncSession,
    *,
    session_id: UUID,
    clue: dict[str, Any],
    eligible_character_ids: list[UUID],
) -> None:
    """Call assert_knowledge for every eligible character for a single clue.

    This is the mandatory platform invariant from docs/architecture/04-knowledge-graph.md §4.3.
    It cannot be skipped for performance or any other reason.
    """
    fact_content = {
        "clue_id": clue.get("clue_id", ""),
        "variant": clue.get("variant", "full"),
        "content": clue.get("content", {}),
    }
    for character_id in eligible_character_ids:
        await assert_knowledge(
            db,
            session_id=session_id,
            character_id=character_id,
            fact_type=_MINI_GAME_FACT_TYPE,
            fact_content=fact_content,
        )


# ---------------------------------------------------------------------------
# Main runtime
# ---------------------------------------------------------------------------

_TERMINAL_STATUSES = frozenset({"completed", "timed_out", "cancelled"})
_PAUSED_STATUS = "paused"


class MiniGameRuntime:
    """Deterministic mini-game lifecycle manager.

    All state transitions are Python-authoritative. TypeScript renders only.
    Pass a ``clock`` callable (returning UTC datetime) so tests never touch
    wall time.
    """

    def __init__(
        self,
        db: AsyncSession,
        bus: SessionEventBus,
        registry: MechanicRegistry,
        *,
        clock: Clock = _utcnow,
    ) -> None:
        self._db = db
        self._bus = bus
        self._registry = registry
        self._clock = clock

    # ------------------------------------------------------------------
    # create_run
    # ------------------------------------------------------------------

    async def create_run(
        self,
        session_id: UUID,
        resolved_snapshot: ResolvedMiniGameSnapshot,
    ) -> MiniGameRun:
        """Create a pending run from a resolved snapshot.

        Validates mechanic_type against the closed registry (AC7) and
        behavioral outputs for derived-sibling constraint (AC8) before
        inserting any row.
        """
        # AC7: reject unknown mechanic_type before run is created
        self._registry.get(resolved_snapshot.mechanic_type)

        # AC8: validate derived outputs against the snapshot
        _validate_behavioral_outputs(resolved_snapshot)

        now = self._clock()

        deadline = now + timedelta(seconds=resolved_snapshot.duration_seconds)

        run = MiniGameRun(
            session_id=session_id,
            game_id=resolved_snapshot.game_id,
            definition_version=resolved_snapshot.definition_version,
            definition_snapshot=resolved_snapshot.model_dump(mode="json"),
            status="pending",
            revision=0,
            started_at=None,
            deadline=deadline,
            paused_at=None,
            pause_deadline_remaining_seconds=None,
            completed_at=None,
            cancelled_at=None,
            outcome=None,
            behavioral_outputs=None,
            clue_unlock_record={},
        )
        self._db.add(run)
        await self._db.flush()
        return run

    # ------------------------------------------------------------------
    # start_run
    # ------------------------------------------------------------------

    async def start_run(
        self, run_id: UUID, *, eligible_players: frozenset[UUID] | None = None
    ) -> MiniGameRun:
        """Transition pending → active. Emits a game-start ContentEvent."""
        run = await self._load_run(run_id, to_change=True)
        if run.status != "pending":
            raise RunStateError(
                f"start_run requires status=pending, got {run.status!r}"
            )

        now = self._clock()
        snapshot = self._decode_snapshot(run)
        plugin = self._registry.get(snapshot.mechanic_type)
        if isinstance(plugin, HistoryAwareMechanic):
            snapshot = plugin.use_history(snapshot, await self._earlier_runs(run))
        roster = None
        if isinstance(plugin, RunPreparingMechanic):
            roster = await self._ranked_participants(run.session_id)
            if eligible_players is not None:
                roster = [seat for seat in roster if seat[1] in eligible_players]
                if len(roster) != len(eligible_players):
                    raise RunStateError("eligible players must have active seats")
            snapshot = plugin.prepare_run(
                snapshot, run_id=run.run_id, participants=roster
            )
        elif eligible_players is not None:
            raise RunStateError("this mechanic cannot prepare an eligible roster")
        await self._increment_revision(run)
        if isinstance(plugin, HistoryAwareMechanic):
            run.definition_snapshot = snapshot.model_dump(mode="json")
        if roster is not None:
            snapshot = snapshot.model_copy(
                update={
                    "resolved_content": {
                        **snapshot.resolved_content,
                        _RANKED_ROSTER: [
                            [str(character_id), str(participant_id)]
                            for character_id, participant_id in roster
                        ],
                    }
                },
            )
            run.definition_snapshot = snapshot.model_dump(mode="json")
        run.status = "active"
        run.started_at = now
        await self._db.flush()

        await self._publish(
            run,
            category=EventCategory.state_transition,
            event_type="mini_game_started",
            target_audience=AudienceTarget.all,
            payload={
                "game_id": run.game_id,
                "mechanic_type": snapshot.mechanic_type,
                "deadline": run.deadline.isoformat() if run.deadline else None,
                "duration_seconds": snapshot.duration_seconds,
            },
        )
        await self._initialize_mechanic_state(run, snapshot, now)
        return run

    # ------------------------------------------------------------------
    # submit_action
    # ------------------------------------------------------------------

    async def submit_action(
        self,
        run_id: UUID,
        submission_id: str,
        character_id: UUID,
        payload: dict[str, Any],
        *,
        participant_id: UUID | None = None,
        received_at: datetime | None = None,
    ) -> MiniGameSubmission:
        """Validate and record a player submission. Idempotent on submission_id.

        ``received_at`` is when the request reached the engine. A caller that did
        other work first (sign-in, waiting for a connection) passes it, so that
        work never counts against the player. Left out, it is now.

        - Expired prepared runs wait for the tick to publish their transition.
          Other runs retain the existing timeout-on-submit behavior.
        - Concurrent submissions take turns on the run row, and wait for a
          Move on or a tick already under way; the revision increment still
          refuses a write from a stale read.
        - Duplicate submission_id returns the existing record unchanged.
        """
        times: dict[str, datetime] = {}
        if received_at is None:
            received_at = self._clock()
        else:
            times["door"] = received_at
        result = "error"
        try:
            submission = await self._record_submission(
                run_id,
                submission_id,
                character_id,
                payload,
                participant_id=participant_id,
                received_at=received_at,
                times=times,
            )
            result = submission.rejection_reason or "accepted"
            return submission
        except RunStateError as exc:
            result = str(exc)
            raise
        finally:
            self._log_timed_submission(run_id, submission_id, payload, times, result)

    def _log_timed_submission(
        self,
        run_id: UUID,
        submission_id: str,
        payload: Any,
        times: dict[str, datetime],
        result: str,
    ) -> None:
        """One log line for a submission that carries its own time (``at_ms``):
        when the player acted, when the request reached the engine, when it held
        the run and when it was decided, in ms from the start of the game. No
        player and no content is named. A caller that gave no ``received_at``
        has no door to time, so simulated games write nothing.
        ``scripts/tap_times.py`` reads the lines."""
        try:
            started = times.get("started")
            door = times.get("door")
            if started is None or door is None or type(payload.get("at_ms")) is not int:
                return
            now = self._clock()

            def since(moment: datetime) -> int:
                return round((moment - started).total_seconds() * 1000)

            structlog.get_logger().info(
                "timed_submission",
                run=str(run_id),
                submission=submission_id,
                at_ms=payload["at_ms"],
                door_ms=since(door),
                held_ms=since(times["held"]),
                decided_ms=since(now),
                result=result,
            )
        except Exception:
            # A log line is never worth a lost tap.
            pass

    async def _record_submission(
        self,
        run_id: UUID,
        submission_id: str,
        character_id: UUID,
        payload: dict[str, Any],
        *,
        participant_id: UUID | None,
        received_at: datetime,
        times: dict[str, datetime],
    ) -> MiniGameSubmission:
        run = await self._load_run(run_id, to_change=True)
        times["held"] = self._clock()
        started = self._mechanic_state(run).get("started_at")
        if isinstance(started, str):
            times["started"] = datetime.fromisoformat(started)
        saved_roster = self._saved_roster(run)
        if saved_roster is not None:
            if not any(
                character == str(character_id)
                and (participant_id is None or participant == str(participant_id))
                for character, participant in saved_roster
            ):
                raise RunStateError("player is not eligible for this run")
            saved = await self._find_submission(run_id, submission_id)
            if saved is not None:
                if saved.character_id != character_id:
                    raise RunStateError("submission ID belongs to another player")
                return saved

        if run.status != "active":
            raise RunStateError(
                f"submit_action requires status=active, got {run.status!r}"
            )

        now = self._clock()

        prepared = saved_roster is not None
        expired = run.deadline is not None and now > run.deadline
        if expired and not prepared:
            handled = await self._handle_deadline_transition(run, now)
            if handled:
                await self._db.flush()
                run = await self._load_run(run_id)
            elif run.status == "active":
                await self._finalize_run(run, status="timed_out")
            if run.status != "active":
                raise RunStateError(
                    "submission rejected: run deadline exceeded and run transitioned"
                )

        # Idempotency: return existing record for duplicate submission_id
        existing = (
            None if prepared else await self._find_submission(run_id, submission_id)
        )
        if existing is not None:
            return existing
        if expired and prepared:
            # A rejected request is rolled back. The tick owns stage changes
            # so it cannot leave clients with an event for a rolled-back reveal.
            raise RunStateError("answer window has closed")

        snapshot = self._decode_snapshot(run)
        plugin = self._registry.get(snapshot.mechanic_type)

        # Validate payload and record acceptance/rejection
        rejection_reason: str | None = None
        is_accepted = True
        try:
            plugin.validate_payload(payload)
            if isinstance(plugin, ServerTimedMechanic):
                payload = plugin.stamp_submission(
                    snapshot,
                    payload=payload,
                    received_at=received_at,
                    deadline=run.deadline,
                )
        except (ValueError, TypeError) as exc:
            rejection_reason = str(exc)
            is_accepted = False

        # Acquire optimistic lock by bumping revision
        await self._increment_revision(run)

        submission = MiniGameSubmission(
            run_id=run_id,
            submission_id=submission_id,
            character_id=character_id,
            submitted_at=now,
            payload=payload,
            is_accepted=is_accepted,
            rejection_reason=rejection_reason,
            scored_at=None,
        )
        self._db.add(submission)
        await self._db.flush()

        # Personal acknowledgement to the submitting player (AC3: specific_player)
        if participant_id is not None:
            await self._publish(
                run,
                category=EventCategory.acknowledgement,
                event_type="mini_game_submission_accepted",
                target_audience=AudienceTarget.specific_player,
                target_player_id=participant_id,
                payload={
                    "submission_id": submission_id,
                    "is_accepted": is_accepted,
                    "rejection_reason": rejection_reason,
                },
            )

        # Check scoring threshold after accepted submission
        if is_accepted:
            accepted = await self._load_accepted_submissions(run_id)
            try:
                progress = await self._apply_stateful_submission_progress(
                    run,
                    snapshot,
                    submission,
                    accepted,
                    now,
                )
            except ValueError as exc:
                raise RunStateError(str(exc)) from exc
            # Progress count to shared display (no scores, no rankings per ADR-0008)
            await self._publish(
                run,
                category=EventCategory.acknowledgement,
                event_type="mini_game_submission_progress",
                target_audience=AudienceTarget.shared_display,
                payload={"submission_count": len(accepted)},
            )
            if progress and progress.finalize_status is not None:
                await self._finalize_run(run, status=progress.finalize_status)
            elif plugin.is_threshold_met(snapshot, accepted):
                await self._finalize_run(run, status="completed")

        return submission

    # ------------------------------------------------------------------
    # check_timeout
    # ------------------------------------------------------------------

    async def check_timeout(self, run_id: UUID) -> MiniGameRun | None:
        """Externally-driven clock check. Returns the run if its deadline had
        passed or it was cancelled as stalled.

        A due deadline is applied first, so a late check moves the game on
        instead of calling it stuck. A run still on the same step after
        ``STALL_FACTOR`` times that step's seconds is cancelled as stalled."""
        run = await self._load_run(run_id, to_change=True)
        if run.status != "active":
            return None
        deadline = run.deadline
        if deadline is not None and deadline.tzinfo is None:
            # SQLite drops the zone, also for games that save no roster.
            deadline = deadline.replace(tzinfo=timezone.utc)
        expired = deadline is not None and self._clock() > deadline
        if expired:
            handled = await self._handle_deadline_transition(run, self._clock())
            if not handled and run.status == "active":
                await self._finalize_run(run, status="timed_out")
        if run.status == "active" and self._step_is_stuck(run, self._clock()):
            _keep_record(run, {**_record(run), _STALLED: True})
            await self.cancel_run(run.run_id)
            return run
        return run if expired else None

    @staticmethod
    def stalled(run: MiniGameRun) -> bool:
        """True when the run was cancelled because it stopped moving."""
        return bool(_record(run).get(_STALLED))

    @staticmethod
    def _step_is_stuck(run: MiniGameRun, now: datetime) -> bool:
        step = _record(run).get(_STEP)
        if not step:
            return False
        limit = timedelta(seconds=STALL_FACTOR * step["seconds"])
        return now - datetime.fromisoformat(step["since"]) > limit

    # ------------------------------------------------------------------
    # pause_run / resume_run
    # ------------------------------------------------------------------

    async def pause_run(self, run_id: UUID) -> MiniGameRun:
        """Capture remaining deadline and freeze the run in paused state (AC3)."""
        run = await self._load_run(run_id, to_change=True)
        if run.status != "active":
            raise RunStateError(f"pause_run requires status=active, got {run.status!r}")

        now = self._clock()
        if run.deadline:
            remaining = max(0.0, (run.deadline - now).total_seconds())
        else:
            remaining = 0.0

        await self._increment_revision(run)
        run.status = _PAUSED_STATUS
        run.paused_at = now
        run.pause_deadline_remaining_seconds = remaining
        await self._db.flush()
        return run

    async def resume_run(self, run_id: UUID) -> MiniGameRun:
        """Restore active state; adjust deadline forward by pause duration (AC3)."""
        run = await self._load_run(run_id, to_change=True)
        if run.status != _PAUSED_STATUS:
            raise RunStateError(
                f"resume_run requires status=paused, got {run.status!r}"
            )

        now = self._clock()
        record = _record(run)
        if record.get(_STEP) and run.paused_at is not None:
            # Paused time does not count towards a stalled step.
            paused_at = run.paused_at
            if paused_at.tzinfo is None:  # SQLite drops the zone
                paused_at = paused_at.replace(tzinfo=timezone.utc)
            since = datetime.fromisoformat(record[_STEP]["since"]) + (now - paused_at)
            _keep_record(
                run, {**record, _STEP: {**record[_STEP], "since": since.isoformat()}}
            )
        snapshot = self._decode_snapshot(run)
        plugin = self._registry.get(snapshot.mechanic_type)
        if isinstance(plugin, PauseAwareMechanic) and run.paused_at is not None:
            paused_at = run.paused_at
            if paused_at.tzinfo is None:  # SQLite drops the zone
                paused_at = paused_at.replace(tzinfo=timezone.utc)
            moved = _record(run)
            moved["runtime_state"] = plugin.on_resumed(
                snapshot,
                state=self._mechanic_state(run),
                paused_at=paused_at,
                resumed_at=now,
            )
            _keep_record(run, moved)
        remaining = run.pause_deadline_remaining_seconds or 0.0
        new_deadline = now + timedelta(seconds=remaining)

        await self._increment_revision(run)
        run.status = "active"
        run.deadline = new_deadline
        run.paused_at = None
        run.pause_deadline_remaining_seconds = None
        await self._db.flush()

        await self._publish(
            run,
            category=EventCategory.state_transition,
            event_type="mini_game_resumed",
            target_audience=AudienceTarget.all,
            payload={
                "game_id": run.game_id,
                "mechanic_type": snapshot.mechanic_type,
                "deadline": new_deadline.isoformat(),
                "remaining_seconds": remaining,
            },
        )
        return run

    # ------------------------------------------------------------------
    # override_clue_release
    # ------------------------------------------------------------------

    async def override_clue_release(
        self,
        run_id: UUID,
        clues: list[dict[str, Any]],
        host_account_id: UUID | None = None,
        *,
        host_participant_id: UUID | None = None,
    ) -> MiniGameRun:
        """Release clues immediately outside the scoring path. Logs the override (AC4).

        The host may override regardless of run state except cancelled. Who did it
        is logged under its honest name: ``host_account_id`` for the session
        creator's account, ``host_participant_id`` for a player seat that holds
        the host role. At least one must be given.
        """
        if host_account_id is None and host_participant_id is None:
            raise ValueError("say who made the release")
        run = await self._load_run(run_id, to_change=True)
        if run.status == "cancelled":
            raise RunStateError(
                "override_clue_release is not allowed on a cancelled run"
            )

        now = self._clock()
        eligible_participants = await self._eligible_participants(run.session_id)
        eligible_character_ids = [char_id for char_id, _ in eligible_participants]

        unlock_record: dict[str, Any] = _record(run)
        overrides: list[dict[str, Any]] = list(unlock_record.get("overrides", []))

        for clue in clues:
            # Mandatory knowledge assertion (platform invariant, §4.3)
            await _assert_clue_knowledge(
                self._db,
                session_id=run.session_id,
                clue=clue,
                eligible_character_ids=eligible_character_ids,
            )
            entry = _build_clue_unlock_entry(
                clue,
                release_type="host_override",
                host_account_id=host_account_id,
                host_participant_id=host_participant_id,
                timestamp=now,
            )
            overrides.append(entry)

            clue_id = clue.get("clue_id", "")
            # Private delivery to each participant (AC3: specific_player per recipient)
            for _char_id, part_id in eligible_participants:
                await self._publish(
                    run,
                    category=EventCategory.private_delivery,
                    event_type="mini_game_clue_delivery",
                    target_audience=AudienceTarget.specific_player,
                    target_player_id=part_id,
                    payload={
                        "clue_id": clue_id,
                        "release_type": "host_override",
                        "variant": clue.get("variant", "full"),
                        "content": clue.get("content", {}),
                    },
                )
            # Public receipt for shared display — no clue content
            await self._publish(
                run,
                category=EventCategory.acknowledgement,
                event_type="mini_game_clue_acknowledged",
                target_audience=AudienceTarget.shared_display,
                payload={"message": "A clue was shared"},
            )
            # Full receipt for host — which clue, override by whom
            await self._publish(
                run,
                category=EventCategory.acknowledgement,
                event_type="mini_game_clue_acknowledged",
                target_audience=AudienceTarget.host_only,
                payload={
                    "clue_id": clue_id,
                    "release_type": "host_override",
                    **(
                        {"host_account_id": str(host_account_id)}
                        if host_account_id is not None
                        else {}
                    ),
                    **(
                        {"host_participant_id": str(host_participant_id)}
                        if host_participant_id is not None
                        else {}
                    ),
                },
            )

        unlock_record["overrides"] = overrides
        await self._increment_revision(run)
        run.clue_unlock_record = unlock_record
        await self._db.flush()
        return run

    # ------------------------------------------------------------------
    # Internal: finalization
    # ------------------------------------------------------------------

    async def _finalize_run(
        self,
        run: MiniGameRun,
        *,
        status: str,
    ) -> None:
        """Score, release clues, assert knowledge, emit events, transition to terminal.

        Called when threshold is met (status=completed) or deadline expires
        (status=timed_out). Knowledge assertion is mandatory before commit (§4.3).
        """
        snapshot = self._decode_snapshot(run)
        plugin = self._registry.get(snapshot.mechanic_type)
        submissions = await self._load_accepted_submissions(run.run_id)

        if isinstance(plugin, StateScoredMechanic):
            outcome = plugin.score_saved_state(
                snapshot, submissions, self._mechanic_state(run)
            )
        else:
            outcome = plugin.score(snapshot, submissions)

        now = self._clock()
        eligible_participants = await self._eligible_participants(run.session_id)
        outcome = {
            **outcome,
            "standing": build_standing(
                plugin,
                snapshot,
                submissions,
                outcome,
                await self._run_roster(run, ranked=True),
            ),
        }
        eligible_character_ids = [char_id for char_id, _ in eligible_participants]

        clues_to_unlock: list[dict[str, Any]] = []
        release_type: str

        releases = snapshot.binding is None or snapshot.binding.release_content
        if not releases:
            release_type = "switched_off"
        elif status == "timed_out":
            fallback: DelayedClueFallback = snapshot.clue_fallback
            authored_clues = _extract_authored_clues(snapshot, fallback.clue_variant)
            clues_to_unlock = authored_clues
            release_type = (
                "fallback_reduced"
                if fallback.clue_variant is ClueVariant.reduced
                else "fallback_full"
            )
        else:
            clues_to_unlock = _extract_authored_clues(snapshot, ClueVariant.full)
            release_type = "scoring_unlock"

        unlock_record: dict[str, Any] = _record(run)
        unlocked: list[dict[str, Any]] = list(unlock_record.get("unlocked", []))

        for clue in clues_to_unlock:
            # Mandatory knowledge assertion for every clue × every eligible character
            await _assert_clue_knowledge(
                self._db,
                session_id=run.session_id,
                clue=clue,
                eligible_character_ids=eligible_character_ids,
            )
            entry = _build_clue_unlock_entry(
                clue,
                release_type=release_type,
                timestamp=now,
            )
            unlocked.append(entry)

            clue_id = clue.get("clue_id", "")
            # Private delivery to each participant (AC3: specific_player per recipient)
            for _char_id, part_id in eligible_participants:
                await self._publish(
                    run,
                    category=EventCategory.private_delivery,
                    event_type="mini_game_clue_delivery",
                    target_audience=AudienceTarget.specific_player,
                    target_player_id=part_id,
                    payload={
                        "clue_id": clue_id,
                        "release_type": release_type,
                        "variant": clue.get("variant", "full"),
                        "content": clue.get("content", {}),
                    },
                )
            # Public receipt for shared display — no clue content
            await self._publish(
                run,
                category=EventCategory.acknowledgement,
                event_type="mini_game_clue_acknowledged",
                target_audience=AudienceTarget.shared_display,
                payload={"message": "A clue was shared"},
            )
            # Full receipt for host — which clue, what release type
            await self._publish(
                run,
                category=EventCategory.acknowledgement,
                event_type="mini_game_clue_acknowledged",
                target_audience=AudienceTarget.host_only,
                payload={"clue_id": clue_id, "release_type": release_type},
            )

        unlock_record["unlocked"] = unlocked
        if status == "timed_out":
            unlock_record["fallback_type"] = release_type

        behavioral_outputs = _compute_behavioral_outputs(snapshot, submissions, outcome)

        await self._increment_revision(run)
        run.status = status
        run.outcome = outcome
        run.behavioral_outputs = behavioral_outputs
        run.clue_unlock_record = unlock_record
        if status == "completed":
            run.completed_at = now
        else:
            run.completed_at = now  # timed_out also records completion time

        # Mark submissions as scored
        for sub in submissions:
            sub.scored_at = now

        await self._db.flush()

        await self._publish(
            run,
            category=EventCategory.state_transition,
            event_type="mini_game_finalized",
            target_audience=AudienceTarget.all,
            payload={
                "game_id": run.game_id,
                "status": status,
                "release_type": release_type,
                "clues_released": len(clues_to_unlock),
            },
        )

    # ------------------------------------------------------------------
    # cancel_run
    # ------------------------------------------------------------------

    async def cancel_run(self, run_id: UUID) -> MiniGameRun:
        """Cancel a run from any non-terminal state. Emits a cancellation event."""
        run = await self._load_run(run_id, to_change=True)
        if run.status in _TERMINAL_STATUSES:
            raise RunStateError(
                f"cancel_run is not allowed on a terminal run (status={run.status!r})"
            )
        now = self._clock()
        await self._increment_revision(run)
        run.status = "cancelled"
        run.cancelled_at = now
        await self._db.flush()
        await self._publish(
            run,
            category=EventCategory.state_transition,
            event_type="mini_game_cancelled",
            target_audience=AudienceTarget.all,
            payload={"game_id": run.game_id},
        )
        return run

    # ------------------------------------------------------------------
    # resolve_run
    # ------------------------------------------------------------------

    async def resolve_run(self, run_id: UUID) -> MiniGameRun:
        """Force-complete an active run with full scoring outside the normal threshold."""
        run = await self._load_run(run_id, to_change=True)
        if run.status != "active":
            raise RunStateError(
                f"resolve_run requires status=active, got {run.status!r}"
            )
        await self._finalize_run(run, status="completed")
        return run

    # ------------------------------------------------------------------
    # get_active_run
    # ------------------------------------------------------------------

    async def get_active_run(self, session_id: UUID) -> MiniGameRun | None:
        """Return the current non-terminal run for the session, or None.

        Submissions are eagerly loaded so callers can filter without a second
        round-trip or an async lazy-load error.
        """
        from sqlalchemy.orm import selectinload

        result = await self._db.execute(
            select(MiniGameRun)
            .where(
                MiniGameRun.session_id == session_id,
                MiniGameRun.status.not_in(list(_TERMINAL_STATUSES)),
            )
            .options(selectinload(MiniGameRun.submissions))
        )
        run = result.scalar_one_or_none()
        if run is not None:
            self._normalize_prepared_deadline(run)
        return run

    # ------------------------------------------------------------------
    # Internal: helpers
    # ------------------------------------------------------------------

    async def _load_run(self, run_id: UUID, *, to_change: bool = False) -> MiniGameRun:
        """The saved run. ``to_change`` holds the row until the caller commits and
        reads it again even if this session has already seen it, so that two
        requests arriving together take turns instead of one being refused.

        Everything that changes a run loads it this way, and holds the game
        session's row before the run's. Changing a run twice in one transaction
        makes Postgres check its session again, which waits for anyone holding
        that row; the host's Move on and the tick hold it before they reach the
        run. Taking the run first left each waiting for the other (AW-462).
        The hold is one tap at a time on purpose. A shared one (``KEY SHARE``)
        lets steady tapping keep joining in front of a waiting Move on or tick,
        which then waits until the tapping stops."""
        query = select(MiniGameRun).where(MiniGameRun.run_id == run_id)
        if to_change:
            session_id = (
                select(MiniGameRun.session_id)
                .where(MiniGameRun.run_id == run_id)
                .scalar_subquery()
            )
            await self._db.execute(
                select(OrmSession.session_id)
                .where(OrmSession.session_id == session_id)
                .with_for_update(key_share=True)  # FOR NO KEY UPDATE
            )
            query = query.with_for_update().execution_options(populate_existing=True)
        result = await self._db.execute(query)
        run = result.scalar_one_or_none()
        if run is None:
            raise MiniGameRuntimeError(f"run {run_id} not found")
        self._normalize_prepared_deadline(run)
        if to_change and run.deadline is not None and run.deadline.tzinfo is None:
            # Reading the row again drops the zone on SQLite, whatever it held.
            set_committed_value(
                run, "deadline", run.deadline.replace(tzinfo=timezone.utc)
            )
        return run

    def _normalize_prepared_deadline(self, run: MiniGameRun) -> None:
        # SQLite drops the timezone from a persisted UTC datetime.
        deadline = run.deadline
        if (
            deadline is not None
            and deadline.tzinfo is None
            and self._saved_roster(run) is not None
        ):
            set_committed_value(run, "deadline", deadline.replace(tzinfo=timezone.utc))

    async def _earlier_runs(self, run: MiniGameRun) -> list[EarlierRun]:
        """Started runs of the same game in this session, oldest first."""
        result = await self._db.execute(
            select(MiniGameRun)
            .where(
                MiniGameRun.session_id == run.session_id,
                MiniGameRun.game_id == run.game_id,
                MiniGameRun.run_id != run.run_id,
                MiniGameRun.started_at.is_not(None),
            )
            .order_by(MiniGameRun.started_at)
        )
        return [
            EarlierRun(self._decode_snapshot(other), self._mechanic_state(other))
            for other in result.scalars().all()
        ]

    async def _find_submission(
        self,
        run_id: UUID,
        submission_id: str,
    ) -> MiniGameSubmission | None:
        result = await self._db.execute(
            select(MiniGameSubmission).where(
                MiniGameSubmission.run_id == run_id,
                MiniGameSubmission.submission_id == submission_id,
            )
        )
        return result.scalar_one_or_none()

    async def _load_accepted_submissions(
        self, run_id: UUID
    ) -> list[MiniGameSubmission]:
        result = await self._db.execute(
            select(MiniGameSubmission)
            .where(
                MiniGameSubmission.run_id == run_id,
                MiniGameSubmission.is_accepted.is_(True),
            )
            .order_by(MiniGameSubmission.submitted_at)
        )
        return list(result.scalars().all())

    async def _increment_revision(self, run: MiniGameRun) -> None:
        """Atomically increment revision via a WHERE-guarded UPDATE (optimistic lock).

        Raises RevisionConflictError if the expected revision no longer matches,
        indicating a concurrent modification. The caller must retry or surface the
        conflict.
        """
        expected = run.revision
        cursor = cast(
            CursorResult[Any],
            await self._db.execute(
                update(MiniGameRun)
                .where(
                    MiniGameRun.run_id == run.run_id,
                    MiniGameRun.revision == expected,
                )
                .values(revision=expected + 1)
            ),
        )
        if cursor.rowcount == 0:
            raise RevisionConflictError(
                f"revision conflict on run {run.run_id}: "
                f"expected revision {expected} but it was already updated"
            )
        run.revision = expected + 1

    async def _eligible_participants(self, session_id: UUID) -> list[tuple[UUID, UUID]]:
        """Return (character_id, participant_id) pairs for all session participants.

        Used for knowledge assertion (character_id) and private event routing
        (participant_id, which keys the SSE connection registry).
        """
        from engine.db.orm import SessionParticipant

        result = await self._db.execute(
            select(
                SessionParticipant.character_id, SessionParticipant.participant_id
            ).where(SessionParticipant.session_id == session_id)
        )
        return [(row[0], row[1]) for row in result.all()]

    async def _ranked_participants(self, session_id: UUID) -> list[tuple[UUID, UUID]]:
        """(character_id, participant_id) of the players a standing ranks: not
        the host, not an AI seat (the same people a round waits for)."""
        from engine.db.orm import SessionParticipant

        result = await self._db.execute(
            select(
                SessionParticipant.character_id, SessionParticipant.participant_id
            ).where(
                SessionParticipant.session_id == session_id,
                SessionParticipant.surface_type != "host",
                SessionParticipant.is_ai_controlled.is_(False),
            )
        )
        return [(row[0], row[1]) for row in result.all()]

    async def _run_roster(
        self, run: MiniGameRun, *, ranked: bool = False
    ) -> list[tuple[UUID, UUID]]:
        roster = self._saved_roster(run)
        if roster is not None:
            return [
                (UUID(character), UUID(participant))
                for character, participant in roster
            ]
        if ranked:
            return await self._ranked_participants(run.session_id)
        return await self._eligible_participants(run.session_id)

    def _saved_roster(self, run: MiniGameRun) -> list[list[str]] | None:
        snapshot = run.definition_snapshot or {}
        content = snapshot.get("resolved_content") or {}
        roster = content.get(_RANKED_ROSTER)
        if roster is None:
            return None
        plugin = self._registry.get(snapshot["mechanic_type"])
        return roster if isinstance(plugin, RunPreparingMechanic) else None

    async def _publish(
        self,
        run: MiniGameRun,
        *,
        category: EventCategory,
        event_type: str,
        target_audience: AudienceTarget,
        payload: dict[str, Any],
        target_player_id: UUID | None = None,
    ) -> None:
        from engine.events.models import PresentationHints

        event = ContentEvent(
            session_id=run.session_id,
            timestamp=self._clock(),
            category=category,
            event_type=event_type,
            target_audience=target_audience,
            target_player_id=target_player_id,
            payload=payload,
            presentation_hints=PresentationHints(),
        )
        await self._bus.publish(event)

    async def _initialize_mechanic_state(
        self,
        run: MiniGameRun,
        snapshot: ResolvedMiniGameSnapshot,
        now: datetime,
    ) -> None:
        plugin = self._registry.get(snapshot.mechanic_type)
        if not isinstance(plugin, StatefulMechanicPlugin):
            return

        # A mechanic that sets ``players_only`` lays itself out for the people
        # playing, leaving out the shared screen's own seat and AI seats.
        participants = await self._run_roster(
            run, ranked=getattr(plugin, "players_only", False)
        )
        progress = plugin.initialize_state(
            snapshot,
            participants=participants,
            now=now,
        )
        await self._apply_mechanic_progress(run, progress)

    async def _apply_stateful_submission_progress(
        self,
        run: MiniGameRun,
        snapshot: ResolvedMiniGameSnapshot,
        submission: MiniGameSubmission,
        accepted_submissions: list[MiniGameSubmission],
        now: datetime,
    ) -> MechanicProgress | None:
        plugin = self._registry.get(snapshot.mechanic_type)
        if not isinstance(plugin, StatefulMechanicPlugin):
            return None

        state = self._mechanic_state(run)
        participants = await self._run_roster(run)
        progress = plugin.on_submission(
            snapshot,
            state=state,
            participants=participants,
            submission=submission,
            accepted_submissions=accepted_submissions,
            now=now,
        )
        await self._apply_mechanic_progress(run, progress)
        return progress

    async def _handle_deadline_transition(
        self,
        run: MiniGameRun,
        now: datetime,
    ) -> bool:
        snapshot = self._decode_snapshot(run)
        plugin = self._registry.get(snapshot.mechanic_type)
        if not isinstance(plugin, StatefulMechanicPlugin):
            return False

        progress = plugin.on_deadline_expired(
            snapshot,
            state=self._mechanic_state(run),
            participants=await self._run_roster(run),
            accepted_submissions=await self._load_accepted_submissions(run.run_id),
            now=now,
        )
        await self._apply_mechanic_progress(run, progress)
        if progress.finalize_status is not None:
            await self._finalize_run(run, status=progress.finalize_status)
        return True

    async def _apply_mechanic_progress(
        self,
        run: MiniGameRun,
        progress: MechanicProgress,
    ) -> None:
        record = _record(run)
        step = progress.step
        new_step = step is not None and (record.get(_STEP) or {}).get("key") != step.key
        if step is not None and new_step:
            record[_STEP] = {
                "key": step.key,
                "seconds": step.seconds,
                "since": self._clock().isoformat(),
            }
        if progress.state is not None:
            record["runtime_state"] = progress.state
            _keep_record(run, record)
        if progress.deadline is not None or progress.state is not None or new_step:
            await self._increment_revision(run)
            if progress.deadline is not None:
                run.deadline = progress.deadline
            _keep_record(run, record)
            await self._db.flush()
        if progress.synthetic_submissions:
            for synthetic in progress.synthetic_submissions:
                existing = await self._find_submission(
                    run.run_id, synthetic.submission_id
                )
                if existing is not None:
                    continue
                self._db.add(
                    MiniGameSubmission(
                        run_id=run.run_id,
                        submission_id=synthetic.submission_id,
                        character_id=synthetic.character_id,
                        submitted_at=synthetic.submitted_at,
                        payload=synthetic.payload,
                        is_accepted=True,
                        rejection_reason=None,
                        scored_at=None,
                    )
                )
            await self._db.flush()
        for event in progress.events:
            await self._publish(
                run,
                category=event.category,
                event_type=event.event_type,
                target_audience=event.target_audience,
                payload=event.payload,
                target_player_id=event.target_player_id,
            )

    @staticmethod
    def _mechanic_state(run: MiniGameRun) -> dict[str, Any]:
        record = _record(run)
        state = record.get("runtime_state")
        if isinstance(state, dict):
            return dict(state)
        return {}

    @staticmethod
    def _decode_snapshot(run: MiniGameRun) -> ResolvedMiniGameSnapshot:
        return ResolvedMiniGameSnapshot.model_validate(run.definition_snapshot)


# ---------------------------------------------------------------------------
# Clue extraction from snapshot
# ---------------------------------------------------------------------------


def _extract_authored_clues(
    snapshot: ResolvedMiniGameSnapshot,
    variant: ClueVariant,
) -> list[dict[str, Any]]:
    """Extract clues from the resolved content for the given variant.

    The resolved_content dict may carry a ``clues`` list where each entry
    has a ``variant`` key (``"full"`` or ``"reduced"``) and a ``clue_id``.
    For ``ClueVariant.full``, all clues are returned.
    For ``ClueVariant.reduced``, only entries explicitly tagged ``"reduced"``
    are returned (solvability guarantee: reduced subset must remain sufficient).
    """
    raw_clues = snapshot.resolved_content.get("clues", [])
    if not isinstance(raw_clues, list):
        return []

    result: list[dict[str, Any]] = []
    for clue in raw_clues:
        if not isinstance(clue, dict):
            continue
        clue_variant = clue.get("variant", "full")
        if variant is ClueVariant.full:
            result.append(clue)
        elif clue_variant == "reduced":
            result.append(clue)
    return result


def build_standing(
    plugin: object,
    snapshot: ResolvedMiniGameSnapshot | None,
    submissions: list[MiniGameSubmission],
    outcome: dict[str, Any],
    eligible: Sequence[tuple[UUID, UUID]],
) -> list[list[str]]:
    """The players in order, best first, ties sharing a tier (AW-328).

    A game may offer ``standing(snapshot, submissions, outcome)``, returning
    tiers of character IDs for the players it can rank. This turns them into
    participant IDs, drops names that are not eligible or are repeated, and puts
    every eligible player the game did not name in one last tier. A game with no
    ranking ties everyone. Each eligible player appears exactly once.
    """
    by_character = {str(char_id): str(part_id) for char_id, part_id in eligible}
    ranker = getattr(plugin, "standing", None)
    ranked: list[list[Any]] = (
        ranker(snapshot, submissions, outcome) if callable(ranker) else []
    )
    seen: set[str] = set()
    tiers: list[list[str]] = []
    for tier in ranked:
        members: list[str] = []
        for character_id in tier:
            participant = by_character.get(str(character_id))
            if participant is not None and participant not in seen:
                seen.add(participant)
                members.append(participant)
        if members:
            tiers.append(sorted(members))
    unranked = sorted(p for p in by_character.values() if p not in seen)
    if unranked:
        tiers.append(unranked)
    return tiers


# ---------------------------------------------------------------------------
# Behavioral output computation (AC5, AC8)
# ---------------------------------------------------------------------------


def _compute_behavioral_outputs(
    snapshot: ResolvedMiniGameSnapshot,
    submissions: list[MiniGameSubmission],
    outcome: dict[str, Any],
) -> dict[str, Any]:
    """Build the session-scoped behavioral output record.

    Derived outputs are validated against non-derived siblings in the same scope
    (AC8). In v1, behavioral outputs are session-scoped observations only;
    they do not feed killer assignment or cross-session analysis (AC5).
    """
    non_derived_scopes: set[BehavioralScope] = {
        o.scope for o in snapshot.behavioral_outputs if not o.derived
    }

    outputs: dict[str, Any] = {}
    for declaration in snapshot.behavioral_outputs:
        if declaration.derived and declaration.scope not in non_derived_scopes:
            # Already caught at create_run time; guard defensively here too.
            raise DerivedOutputValidationError(
                f"behavioral output {declaration.key!r} is derived but no "
                f"non-derived sibling exists in scope {declaration.scope.value!r}"
            )
        # Pull value from outcome dict if present; otherwise None.
        outputs[declaration.key] = outcome.get(declaration.key)

    return outputs
