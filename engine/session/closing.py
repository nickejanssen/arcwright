"""The closing sequence: reveal, result and recap (spec 0094, Part J; AW-327).

``enter`` runs once when each of the three phases starts, inside the session
lock and the caller's transaction (events go through the caller's ``Outbox``,
so nothing is sent unless the save succeeds):

  - ``reveal``: tell everyone, for each player, the answer in the one slot the
    case marks shown first. Nothing else from any theory, and no right or wrong.
  - ``result``: work out who solved it and who wins (``endgame.resolve_endgame``),
    save the whole result once, tell everyone the public part and each player
    their own part.
  - ``recap``: count what each player did, choose one written line each by rule
    (``recap.select_lines``), save them, tell everyone.

``closing_view`` is the one read of all of it, for any caller that needs it
after the fact (a route, a screen rebuilding). It shows only what the session
has reached: nothing about right or wrong before the ``result`` phase.

Players are always listed in participant-ID order. It carries no meaning and
never depends on who is right; staging and order for a room belong to the game.
No model is called and no line is written here.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from engine.arc.models import ArcDefinition, PhaseKind
from engine.arc.registry import load_arc_definition
from engine.case.authored import AuthoredCase
from engine.db.orm import Decision, Event, MiniGameRun
from engine.db.orm import Session as OrmSession
from engine.events.models import AudienceTarget, EventCategory
from engine.session import commit_phase, phases, recap
from engine.session.case_seating import session_case
from engine.session.endgame import (
    EndgameResult,
    PlayerResult,
    resolve_endgame,
    solution_sealed,
)

REVEAL_EVENT = "theory_reveal"
RESULT_EVENT = "endgame_result"
PRIVATE_RESULT_EVENT = "endgame_result_private"
RECAP_EVENT = "recap_lines"
RESULT_DECISION = "endgame_result"
WINNER_DECISION = "endgame_winner"
RECAP_DECISION = "recap_lines"


@dataclass(frozen=True)
class ClosingView:
    """What has been reached so far. A part is None until its phase has been
    entered. ``private`` is the asking player's own part of the result, or None
    when no player asked or the result is not out yet."""

    reveal: dict[str, Any] | None
    result: dict[str, Any] | None
    recap: dict[str, Any] | None
    private: dict[str, Any] | None


async def _case(db: AsyncSession, session_id: UUID, arc: ArcDefinition) -> AuthoredCase:
    case = await session_case(db, session_id, arc)
    if case is None:
        raise phases.RoundError("no_written_case", "this game has no written case")
    return case


def _label(case: AuthoredCase, kind: str, value: str) -> str:
    if kind == "cast":
        return next((c.display_name for c in case.cast if c.cast_id == value), value)
    return next(
        (c.name or c.label for c in case.concepts if c.concept_id == value), value
    )


# --- reveal ---------------------------------------------------------------------


async def _reveal_payload(
    db: AsyncSession, session_id: UUID, case: AuthoredCase
) -> dict[str, Any]:
    slot = next(s for s in case.solution if s.shown_first)
    entry = await commit_phase.latest_entry(db, session_id)
    players: list[dict[str, Any]] = []
    for player in sorted(await phases.human_player_ids(db, session_id), key=str):
        theory = (
            await commit_phase.theory_of(db, session_id, player, entry)
            if entry is not None
            else None
        )
        value = (
            theory.answers.get(slot.slot_id)
            if theory is not None and theory.state == "locked"
            else None
        )
        players.append(
            {
                "participant_id": str(player),
                "answer": None
                if not value
                else {"value": value, "label": _label(case, slot.kind, value)},
            }
        )
    return {
        "slot_id": slot.slot_id,
        "slot_label": slot.label,
        "players": players,
    }


# --- result ---------------------------------------------------------------------


def _marks(case: AuthoredCase, player: PlayerResult) -> list[dict[str, Any]]:
    labels = {slot.slot_id: slot.label for slot in case.solution}
    return [
        {"slot_id": slot_id, "label": labels[slot_id], "right": right}
        for slot_id, right in player.check.slots
    ]


def _public_result(
    case: AuthoredCase, result: EndgameResult, sealed: bool
) -> dict[str, Any]:
    """What the room hears: who solved it and how many cards each got, never
    which of them (those reach that player alone). ``sealed`` also leaves out
    the winners' proofs."""
    proofs = {p.participant_id: p.proof for p in result.players}
    concepts = {c.concept_id: c for c in case.concepts}

    def proof_of(player: str) -> dict[str, Any] | None:
        concept = concepts.get(proofs.get(player) or "")
        if concept is None:
            return None
        return {
            "concept_id": concept.concept_id,
            "label": concept.name or concept.label,
            "text": concept.text,
        }

    result_payload = {
        "decided_by": result.decided_by,
        "contenders": list(result.contenders),
        "winners": [
            {
                "participant_id": w,
                "proof": None if sealed or case.four_card_report else proof_of(w),
            }
            for w in result.winners
        ],
        "players": [
            {
                "participant_id": p.participant_id,
                "solved": p.check.solved,
                "correct_count": p.check.correct_count,
            }
            for p in result.players
        ],
        "solution_sealed": sealed,
        "report_size": len(case.solution),
        "closest_wins": case.four_card_report,
    }
    return _sealed_public(result_payload) if sealed else result_payload


def _sealed_public(result: dict[str, Any]) -> dict[str, Any]:
    """Remove scores even from results saved before the sealed policy changed."""
    return {
        **result,
        "players": [
            {key: value for key, value in player.items() if key != "correct_count"}
            for player in result["players"]
        ],
    }


def _sealed_private(result: dict[str, Any]) -> dict[str, Any]:
    return {
        key: value
        for key, value in result.items()
        if key not in {"correct_count", "slots"}
    }


def _activity_awards(measures: dict[str, dict[str, int]]) -> list[dict[str, Any]]:
    """Select leaders using only recorded activity, never answer correctness."""
    awards = []
    for measure in (
        "investigations_used",
        "subjects_looked_into",
        "investigations_left",
    ):
        highest = max((values[measure] for values in measures.values()), default=0)
        if highest > 0:
            awards.append(
                {
                    "kind": measure,
                    "participants": sorted(
                        player
                        for player, values in measures.items()
                        if values[measure] == highest
                    ),
                }
            )
    return awards


async def _exposed_deceptions(
    db: AsyncSession, session_id: UUID, participant_id: UUID, case: AuthoredCase
) -> list[dict[str, Any]]:
    from engine.session.choices import read_holdings

    found = {
        item.concept_id
        for item in await read_holdings(db, session_id, participant_id)
        if item.found_from is not None
    }
    concepts = {item.concept_id: item for item in case.concepts if not item.hidden}
    pairs = []
    for deception in case.deceptions:
        misleading = concepts.get(deception.concept_id)
        if misleading is None:
            continue
        exposers = [
            concepts[ref].name or concepts[ref].label
            for ref in deception.exposed_by
            if ref in concepts and concepts[ref].standing == "true"
        ]
        if exposers:
            pairs.append(
                {
                    "concept": misleading.name or misleading.label,
                    "exposed_by": exposers,
                    "found": deception.concept_id in found,
                }
            )
    return sorted(pairs, key=lambda pair: not pair["found"])


def _private_results(
    case: AuthoredCase, result: EndgameResult, sealed: bool
) -> dict[str, dict[str, Any]]:
    """Each player's own part. ``sealed`` keeps their count but says of no card
    whether it was right."""
    return {
        p.participant_id: {
            "participant_id": p.participant_id,
            "state": p.state,
            "solved": p.check.solved,
            "correct_count": p.check.correct_count,
            "sealed": sealed,
            "slots": [
                {**mark, "right": None if sealed else mark["right"]}
                for mark in _marks(case, p)
            ],
        }
        for p in result.players
    }


async def _saved(
    db: AsyncSession, session_id: UUID, decision_type: str, entry: int | None = None
) -> Decision | None:
    result = await db.execute(
        select(Decision).where(
            Decision.session_id == session_id, Decision.decision_type == decision_type
        )
    )
    rows = [
        r
        for r in result.scalars().all()
        if entry is None or r.context.get("phase_entry") == entry
    ]
    if not rows:
        return None
    return max(rows, key=lambda r: r.context.get("phase_entry", 0))


async def _attempt_leaders(
    db: AsyncSession, session_id: UUID, attempt: int
) -> tuple[str, ...]:
    rows = await db.scalars(
        select(MiniGameRun).where(MiniGameRun.session_id == session_id)
    )
    for run in rows:
        binding = (run.definition_snapshot or {}).get("binding")
        if not isinstance(binding, dict) or binding.get("tie_break_attempt") != attempt:
            continue
        if run.status not in ("completed", "timed_out"):
            continue
        standing = (run.outcome or {}).get("standing")
        if isinstance(standing, list) and standing and isinstance(standing[0], list):
            return tuple(str(player) for player in standing[0])
    return ()


async def tie_break_players(
    db: AsyncSession, session_id: UUID, attempt: int
) -> tuple[str, ...]:
    row = await _saved(db, session_id, RESULT_DECISION)
    if row is None:
        return ()
    eligible = tuple(row.outcome["public"].get("contenders", ()))
    if attempt == 2 and eligible:
        eligible = await _attempt_leaders(db, session_id, 1)
    return eligible if len(eligible) >= 2 else ()


# --- entering a phase -----------------------------------------------------------


async def enter(
    db: AsyncSession,
    arc: ArcDefinition,
    session_id: UUID,
    kind: PhaseKind,
    state: phases.PhaseState,
    now: datetime,
    publish: phases.Publish,
    definition_index: int,
) -> None:
    """Do what ``kind`` does when it starts. Safe to call twice for one visit:
    the second call finds the saved row and does nothing."""
    case = await _case(db, session_id, arc)
    if kind is PhaseKind.reveal:
        await phases.emit(
            publish,
            phases.content_event(
                session_id,
                now,
                category=EventCategory.state_transition,
                event_type=REVEAL_EVENT,
                audience=AudienceTarget.all,
                payload=await _reveal_payload(db, session_id, case),
            ),
        )
    elif kind is PhaseKind.result:
        defer_winner = any(
            phase.kind is PhaseKind.winner
            for beat in arc.beats
            for phase in beat.phases or ()
        )
        sealed = await solution_sealed(db, session_id, arc, case)
        await _enter_result(
            db, arc, case, session_id, state, now, publish, defer_winner, sealed
        )
    elif kind is PhaseKind.winner:
        await _enter_winner(db, session_id, state, now, publish)
    elif kind is PhaseKind.recap:
        await _enter_recap(
            db, arc, case, session_id, state, now, publish, definition_index
        )


async def _enter_result(
    db: AsyncSession,
    arc: ArcDefinition,
    case: AuthoredCase,
    session_id: UUID,
    state: phases.PhaseState,
    now: datetime,
    publish: phases.Publish,
    defer_winner: bool,
    sealed: bool,
) -> None:
    if await _saved(db, session_id, RESULT_DECISION, state.entry) is not None:
        return
    result = await resolve_endgame(
        db, session_id, case, solver_tie_break=arc.solver_tie_break
    )
    public = _public_result(case, result, sealed)
    saved_winners = public["winners"]
    if defer_winner:
        public["winners"] = []
        public["winner_deferred"] = True
    private = _private_results(case, result, sealed)
    db.add(
        Decision(
            session_id=session_id,
            timestamp=now,
            decision_type=RESULT_DECISION,
            context={"beat_id": state.beat_id, "phase_entry": state.entry},
            outcome={"public": public, "private": private, "winners": saved_winners},
        )
    )
    await db.flush()
    await phases.emit(
        publish,
        phases.content_event(
            session_id,
            now,
            category=EventCategory.state_transition,
            event_type=RESULT_EVENT,
            audience=AudienceTarget.all,
            payload=public,
        ),
    )
    for player, part in private.items():
        await phases.emit(
            publish,
            phases.content_event(
                session_id,
                now,
                category=EventCategory.private_delivery,
                event_type=PRIVATE_RESULT_EVENT,
                audience=AudienceTarget.specific_player,
                target_player_id=UUID(player),
                payload=_sealed_private(part) if sealed else part,
            ),
        )


async def _enter_winner(
    db: AsyncSession,
    session_id: UUID,
    state: phases.PhaseState,
    now: datetime,
    publish: phases.Publish,
) -> None:
    if await _saved(db, session_id, WINNER_DECISION, state.entry) is not None:
        return
    saved = await _saved(db, session_id, RESULT_DECISION)
    if saved is None:
        raise phases.RoundError("result_not_ready")
    result = dict(saved.outcome["public"])
    result["winners"] = saved.outcome.get("winners", result["winners"])
    result["winner_deferred"] = False
    contenders = tuple(result.get("contenders", ()))
    if contenders:
        first = await _attempt_leaders(db, session_id, 1)
        winners = await _attempt_leaders(db, session_id, 2) if len(first) > 1 else first
        if not winners:
            winners = first or contenders
            result["decided_by"] = "duel_unavailable"
        else:
            result["decided_by"] = "duel" if len(winners) == 1 else "duel_shared"
        result["winners"] = [{"participant_id": who, "proof": None} for who in winners]
    if result.get("solution_sealed"):
        result = _sealed_public(result)
    db.add(
        Decision(
            session_id=session_id,
            timestamp=now,
            decision_type=WINNER_DECISION,
            context={"beat_id": state.beat_id, "phase_entry": state.entry},
            outcome={"public": result},
        )
    )
    await db.flush()
    await phases.emit(
        publish,
        phases.content_event(
            session_id,
            now,
            category=EventCategory.state_transition,
            event_type=WINNER_DECISION,
            audience=AudienceTarget.all,
            payload=result,
        ),
    )


async def _enter_recap(
    db: AsyncSession,
    arc: ArcDefinition,
    case: AuthoredCase,
    session_id: UUID,
    state: phases.PhaseState,
    now: datetime,
    publish: phases.Publish,
    definition_index: int,
) -> None:
    if await _saved(db, session_id, RECAP_DECISION, state.entry) is not None:
        return
    saved = await _saved(db, session_id, RESULT_DECISION)
    if saved is None:
        raise phases.RoundError("no_result", "the result has not been worked out")
    config = next(beat for beat in arc.beats if beat.beat_id == state.beat_id).phases
    assert config is not None
    recap_config = config[definition_index].recap
    assert recap_config is not None
    private: dict[str, dict[str, Any]] = saved.outcome["private"]
    humans = sorted(await phases.human_player_ids(db, session_id), key=str)
    measures = await recap.measure_players(
        db,
        session_id,
        humans,
        # A result saved before the count was stored still has its card marks.
        {
            player: part.get(
                "correct_count", sum(1 for slot in part["slots"] if slot["right"])
            )
            for player, part in private.items()
        },
    )
    awards = _activity_awards(measures)
    # Authored recap lines may depend on correctness or imply a particular pick.
    # Until explicitly classified as safe, none may leave a sealed game.
    chosen = (
        []
        if saved.outcome["public"].get("solution_sealed")
        else recap.select_lines(recap_config, measures, [str(p) for p in humans])
    )
    lines = [
        {"participant_id": c.participant_id, "text": c.text, "hints": c.hints}
        for c in chosen
    ]
    db.add(
        Decision(
            session_id=session_id,
            timestamp=now,
            decision_type=RECAP_DECISION,
            context={"beat_id": state.beat_id, "phase_entry": state.entry},
            outcome={
                "lines": lines,
                "awards": awards,
                "measures": measures,
                "fallback": {c.participant_id: c.fallback for c in chosen},
            },
        )
    )
    await db.flush()
    await phases.emit(
        publish,
        phases.content_event(
            session_id,
            now,
            category=EventCategory.narrative,
            event_type=RECAP_EVENT,
            audience=AudienceTarget.all,
            payload={"lines": lines, "awards": awards},
        ),
    )


# --- reading it back ------------------------------------------------------------


async def _entered(db: AsyncSession, session_id: UUID) -> set[str]:
    result = await db.execute(
        select(Event.payload).where(
            Event.session_id == session_id, Event.event_type == phases.PHASE_EVENT
        )
    )
    payloads: list[dict[str, Any]] = list(result.scalars().all())
    return {str(payload["phase"]) for payload in payloads}


async def closing_view(
    db: AsyncSession, session_id: UUID, participant_id: UUID | None = None
) -> ClosingView:
    """Everything the session has reached of the closing sequence, rebuilt from
    saved rows. Before the ``result`` phase it holds no right or wrong. The
    private part is returned only for ``participant_id`` and only that player's."""
    orm = await db.get(OrmSession, session_id)
    if orm is None:
        raise phases.RoundError("session_not_found")
    arc = load_arc_definition(orm.arc_id)
    if arc is None or not arc.is_phased:
        raise phases.RoundError("not_phased", "this game does not run by phases")
    if not arc.case_file:
        raise phases.RoundError("no_written_case", "this game has no written case")
    reached = await _entered(db, session_id)
    if participant_id is not None and participant_id not in set(
        await phases.human_player_ids(db, session_id)
    ):
        raise phases.RoundError("not_a_participant")
    reveal = (
        await _reveal_payload(db, session_id, await _case(db, session_id, arc))
        if PhaseKind.reveal.value in reached
        else None
    )
    result_row = (
        await _saved(db, session_id, RESULT_DECISION)
        if PhaseKind.result.value in reached
        else None
    )
    recap_row = (
        await _saved(db, session_id, RECAP_DECISION)
        if PhaseKind.recap.value in reached
        else None
    )
    private = None
    if result_row is not None and participant_id is not None:
        private = result_row.outcome["private"].get(str(participant_id))
    winner_row = (
        await _saved(db, session_id, WINNER_DECISION)
        if PhaseKind.winner.value in reached
        else None
    )
    public_result = winner_row or result_row
    public = public_result.outcome["public"] if public_result is not None else None
    sealed = bool(public and public.get("solution_sealed"))
    if (
        private
        and not sealed
        and public
        and any(player.get("solved") for player in public["players"])
        and participant_id is not None
    ):
        private = {
            **private,
            "loose_ends": await _exposed_deceptions(
                db, session_id, participant_id, await _case(db, session_id, arc)
            ),
        }
    return ClosingView(
        reveal=reveal,
        result=_sealed_public(public) if sealed and public else public,
        recap={
            "lines": [] if sealed else recap_row.outcome["lines"],
            "awards": recap_row.outcome.get("awards", []),
        }
        if recap_row is not None
        else None,
        private=_sealed_private(private) if sealed and private else private,
    )
