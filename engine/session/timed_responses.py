"""Persist authored timed-scene responses without changing the session's rules.

Responses are scoped to a seat and a phase visit. The shared view only exposes
responses after the author-defined publication boundary.
"""

from datetime import datetime
from typing import Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from engine.arc.models import ArcDefinition, PhaseDefinition, TimedResponse
from engine.arc.registry import load_arc_definition
from engine.db.orm import Decision, Session, SessionParticipant
from engine.session import phases

DECISION = "timed_response"


async def _records(db: AsyncSession, session_id: UUID, entry: int) -> list[Decision]:
    result = await db.scalars(
        select(Decision)
        .where(Decision.session_id == session_id, Decision.decision_type == DECISION)
        .order_by(Decision.timestamp, Decision.decision_id)
    )
    return [record for record in result if record.context.get("phase_entry") == entry]


async def _elapsed(
    db: AsyncSession,
    session_id: UUID,
    arc: ArcDefinition,
    definition: PhaseDefinition,
    state: phases.PhaseState,
    now: datetime,
) -> int:
    lines = await phases.phase_lines(db, session_id, arc, definition)
    if phases.alternate_opening_lines(definition, lines):
        return -1
    duration = phases._phase_seconds(definition, lines)
    remaining = state.remaining_seconds
    if state.deadline_at is not None:
        remaining = (state.deadline_at - now).total_seconds()
    return max(0, int((duration - (remaining or 0)) * 1000))


def _window(response: TimedResponse, elapsed: int) -> bool:
    return _remaining(response, elapsed) > 0


def _remaining(response: TimedResponse, elapsed: int) -> int:
    if response.start_ms <= elapsed < response.start_ms + response.duration_ms:
        return response.start_ms + response.duration_ms - elapsed
    if (
        response.retry_duration_ms is not None
        and response.retry_start_ms
        <= elapsed
        < response.retry_start_ms + response.retry_duration_ms
    ):
        return response.retry_start_ms + response.retry_duration_ms - elapsed
    return 0


def _resolve_windows(definition: PhaseDefinition) -> PhaseDefinition:
    """Resolve offsets against the same authored line holds as the scene clock."""
    starts = [0]
    for line in definition.lines:
        starts.append(starts[-1] + (phases._with_duration(line).hints.duration_ms or 0))
    responses = []
    for response in definition.timed_responses:
        start = starts[response.start_line] + response.start_ms
        publish = response.public_after_ms
        if response.public_after_line is not None:
            publish = starts[response.public_after_line] + (publish or 0)
        if publish is not None:
            publish = max(publish, start + response.duration_ms)
        retry_start = (
            starts[response.retry_start_line] + response.retry_start_ms
            if response.retry_start_line is not None
            else 0
        )
        if publish is not None and response.retry_duration_ms is not None:
            publish = max(publish, retry_start + response.retry_duration_ms)
        responses.append(
            response.model_copy(
                update={
                    "start_ms": start,
                    "public_after_ms": publish,
                    "retry_start_ms": retry_start,
                }
            )
        )
    return definition.model_copy(update={"timed_responses": responses})


def _by_response(
    records: list[Decision], participant_id: UUID
) -> dict[str, list[Decision]]:
    grouped: dict[str, list[Decision]] = {}
    for record in records:
        if record.context["participant_id"] == str(participant_id):
            grouped.setdefault(record.context["response_id"], []).append(record)
    return grouped


def _winners(response: TimedResponse, records: list[Decision]) -> tuple[set[str], int]:
    counts: dict[str, int] = {}
    for record in records:
        if record.context["response_id"] == response.response_id:
            participant = record.context["participant_id"]
            counts[participant] = counts.get(participant, 0) + 1
    highest = max(counts.values(), default=0)
    return {pid for pid, count in counts.items() if count == highest}, highest


def _balance(
    definition: PhaseDefinition,
    records: list[Decision],
    participant_id: UUID,
    elapsed: int,
) -> int | None:
    balance = definition.response_budget
    if balance is None:
        return None
    grouped = _by_response(records, participant_id)
    for response in definition.timed_responses:
        balance -= response.cost * len(grouped.get(response.response_id, []))
        if response.reward and elapsed >= response.start_ms + response.duration_ms:
            winners, _ = _winners(response, records)
            if len(winners) == 1 and str(participant_id) in winners:
                balance += response.reward
    return balance


def _view(
    definition: PhaseDefinition,
    records: list[Decision],
    participant_id: UUID,
    elapsed: int,
    running: bool,
) -> dict[str, Any]:
    grouped = _by_response(records, participant_id)
    balance = _balance(definition, records, participant_id, elapsed)
    available = []
    findings = []
    feedback = []
    completed = []
    earned = []
    for response in definition.timed_responses:
        own = grouped.get(response.response_id, [])
        if own and response.finding:
            findings.append(response.finding)
        if own and response.kind == "single":
            completed.append(
                {
                    "label": response.label,
                    "selection": response.options[own[-1].outcome["option"]],
                }
            )
        if response.reward and elapsed >= response.start_ms + response.duration_ms:
            winners, _ = _winners(response, records)
            if len(winners) == 1 and str(participant_id) in winners:
                earned.append({"id": response.response_id, "amount": response.reward})
        if (
            own
            and response.show_picks
            and response.correct_option is not None
            and response.public_after_ms is not None
            and elapsed >= response.public_after_ms + response.answer_delay_ms
        ):
            feedback.append(
                {
                    "label": response.label,
                    "matched": own[-1].outcome["option"] == response.correct_option,
                }
            )
        if not _window(response, elapsed):
            continue
        if response.requires and response.requires not in grouped:
            continue
        available.append(
            {
                "id": response.response_id,
                "label": response.label,
                "options": response.options,
                "count": len(own),
                "cost": response.cost,
                "remaining_ms": _remaining(response, elapsed),
                "selected": own[-1].outcome["option"] if own else None,
                "open": running
                and (
                    len(own) < response.max_count
                    if response.kind == "repeat"
                    else not own
                )
                and (balance is None or balance >= response.cost),
            }
        )
    return {
        "responses": available,
        "findings": findings,
        "balance": balance,
        "feedback": feedback,
        "completed": completed,
        "earned": earned,
    }


async def read(
    db: AsyncSession, session_id: UUID, participant_id: UUID, now: datetime
) -> dict[str, Any]:
    orm = await db.get(Session, session_id)
    if orm is None:
        raise phases.RoundError("session_not_found")
    if participant_id not in await phases.human_player_ids(db, session_id):
        raise phases.RoundError("not_a_participant")
    state = await phases.current_phase(db, session_id)
    arc = load_arc_definition(orm.arc_id)
    if state is None or arc is None:
        return {"responses": [], "findings": []}
    definition = phases._phases(phases._beat(arc, state.beat_id))[state.phase_index]
    if not definition.timed_responses:
        return {"responses": [], "findings": []}
    elapsed = await _elapsed(db, session_id, arc, definition, state, now)
    records = await _records(db, session_id, state.entry)
    return _view(
        _resolve_windows(definition),
        records,
        participant_id,
        elapsed,
        state.status == "running",
    )


async def submit(
    db: AsyncSession,
    session_id: UUID,
    participant_id: UUID,
    entry: int,
    response_id: str,
    option: str,
    request_id: UUID,
    now: datetime,
) -> dict[str, Any]:
    async with phases.session_lock(db, session_id) as orm:
        if orm is not None and orm.status == "paused":
            raise phases.RoundError("session_paused")
        _, arc = phases._require_active_phased(orm)
        if participant_id not in await phases.human_player_ids(db, session_id):
            raise phases.RoundError("not_a_participant")
        state = await phases.current_phase(db, session_id)
        if state is not None and state.status == "paused":
            raise phases.RoundError("session_paused")
        if state is None or state.entry != entry or state.status != "running":
            raise phases.RoundError("phase_not_running")
        definition = phases._phases(phases._beat(arc, state.beat_id))[state.phase_index]
        records = await _records(db, session_id, entry)
        elapsed = await _elapsed(db, session_id, arc, definition, state, now)
        definition = _resolve_windows(definition)
        own = _by_response(records, participant_id)
        for record in own.get(response_id, []):
            if record.context["request_id"] == str(request_id):
                if record.outcome["option"] != option:
                    raise phases.RoundError("invalid_response")
                return _view(definition, records, participant_id, elapsed, True)
        response = next(
            (r for r in definition.timed_responses if r.response_id == response_id),
            None,
        )
        balance = _balance(definition, records, participant_id, elapsed)
        if response is not None and not _window(response, elapsed):
            raise phases.RoundError("timed_response_closed")
        if response is not None and response.kind == "single" and response_id in own:
            raise phases.RoundError("timed_response_recorded")
        if (
            response is not None
            and response.kind == "repeat"
            and len(own.get(response_id, [])) >= response.max_count
        ):
            raise phases.RoundError("timed_response_limit")
        if (
            response is None
            or option not in response.options
            or (response.requires and response.requires not in own)
            or (balance is not None and balance < response.cost)
        ):
            raise phases.RoundError("invalid_response")
        record = Decision(
            session_id=session_id,
            timestamp=now,
            decision_type=DECISION,
            context={
                "participant_id": str(participant_id),
                "phase_entry": entry,
                "response_id": response_id,
                "request_id": str(request_id),
            },
            outcome={"option": option},
        )
        db.add(record)
        await db.flush()
        return _view(definition, [*records, record], participant_id, elapsed, True)


async def public_results(
    db: AsyncSession,
    session_id: UUID,
    arc: ArcDefinition,
    definition: PhaseDefinition,
    state: phases.PhaseState,
    now: datetime,
) -> list[dict[str, Any]]:
    if not definition.timed_responses:
        return []
    elapsed = await _elapsed(db, session_id, arc, definition, state, now)
    definition = _resolve_windows(definition)
    records = await _records(db, session_id, state.entry)
    results: list[dict[str, Any]] = []
    seats = await db.execute(
        select(
            SessionParticipant.participant_id, SessionParticipant.display_name
        ).where(SessionParticipant.session_id == session_id)
    )
    humans = set(await phases.human_player_ids(db, session_id))
    names = {str(pid): name or "Detective" for pid, name in seats if pid in humans}
    players = len(humans)
    for response in definition.timed_responses:
        selected = [
            r for r in records if r.context["response_id"] == response.response_id
        ]
        if response.publish_option:
            if any(r.outcome["option"] == response.publish_option for r in selected):
                previous = next(
                    (
                        r
                        for r in definition.timed_responses
                        if r.response_id == response.requires
                    ),
                    None,
                )
                if previous and previous.finding:
                    results.append(
                        {"label": response.label, "finding": previous.finding}
                    )
        if response.public_after_ms is None or elapsed < response.public_after_ms:
            continue
        if response.kind == "repeat":
            winners, high = _winners(response, records)
            winner_names = [
                name for participant, name in names.items() if participant in winners
            ]
            results.append(
                {
                    "label": response.label,
                    "kind": "repeat",
                    "winners": winner_names if len(winners) == 1 else [],
                    "tied": len(winners) > 1,
                    "reward": response.reward,
                    "count": high,
                }
            )
        else:
            answered = elapsed >= response.public_after_ms + response.answer_delay_ms
            correct_count = sum(
                r.outcome["option"] == response.correct_option for r in selected
            )
            submitted = {
                r.context["participant_id"]: r.outcome["option"] for r in selected
            }
            picks = [
                {"name": name, "option": submitted.get(pid)}
                for pid, name in names.items()
            ]
            results.append(
                {
                    "label": response.label,
                    "picks": picks if response.show_picks else None,
                    "options": response.options if response.show_picks else None,
                    "correct_option": response.correct_option
                    if response.show_picks and answered
                    else None,
                    "correct_count": correct_count if answered else None,
                    "reaction": (
                        response.success_line
                        if correct_count > players / 2
                        else response.other_line
                    )
                    if answered
                    else None,
                    "response_count": len(selected),
                    "kind": response.kind,
                }
            )
    graded = [
        result
        for result in results
        if result.get("kind") == "single"
        and result.get("picks") is None
        and result.get("correct_count") is not None
    ]
    if graded:
        results.append(
            {
                "label": "Summary",
                "kind": "summary",
                "correct_count": sum(result["correct_count"] for result in graded),
                "response_count": sum(result["response_count"] for result in graded),
            }
        )
    return results
