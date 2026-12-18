"""Simultaneous writing and secret ballots, with server-timed reveals."""

from collections import Counter
from copy import deepcopy
from datetime import datetime, timedelta
from random import Random
from secrets import token_hex
from typing import Any
from uuid import UUID

from engine.db.orm import MiniGameSubmission
from engine.events.models import AudienceTarget, EventCategory
from engine.mini_games.audience_view import AudienceRule
from engine.mini_games.plugins._social_truth_bluff import SocialTruthBluffPlugin
from engine.mini_games.resolver import ResolvedMiniGameSnapshot
from engine.mini_games.runtime import MechanicEventDirective, MechanicProgress
from engine.safety.player_text import PlayerTextRefused, check_player_text

State = dict[str, Any]


def _progress(
    state: State, now: datetime, seconds: float | None = None
) -> MechanicProgress:
    event = MechanicEventDirective(
        EventCategory.state_transition,
        "ballot_updated",
        AudienceTarget.all,
        {"phase": state["phase"]},
    )
    return MechanicProgress(
        state=state,
        deadline=now + timedelta(seconds=seconds) if seconds else None,
        events=(event,),
    )


def _turn(state: State, now: datetime) -> MechanicProgress:
    index = state["turn"]
    state.update(
        phase="countdown",
        subject=state["players"][index],
        question=state["bank"][index][0],
        answers={},
        votes={},
        ready=[],
        private={},
        revealed=[],
        deck=[],
        reasons={},
    )
    return _progress(state, now, 3)


def _ballot(state: State, now: datetime) -> MechanicProgress:
    rng = Random(f"{state['seed']}:{state['turn']}")
    players = state["players"]
    pool = state["bank"][state["turn"]][1:]
    rng.shuffle(pool)
    # Compare only after writing closes. A fast submission never reserves a lie.
    counts = Counter(text.casefold() for text in state["answers"].values() if text)
    used = set(counts)
    cards = []
    for author in [*players, *([None] if len(players) == 2 else [])]:
        text = state["answers"].get(author)
        if text and author != state["subject"] and counts[text.casefold()] > 1:
            state["reasons"][author] = "duplicate"
            text = None
        if not text:
            text = next(item for item in pool if item.casefold() not in used)
            used.add(text.casefold())
            if author:
                state["reasons"].setdefault(author, "missing")
            author = None
        cards.append(
            {"author": author, "text": text, "truth": author == state["subject"]}
        )
    rng.shuffle(cards)
    for i, card in enumerate(cards):
        card["id"] = i
    state.update(phase="vote", ready=[], deck=cards)
    for player in players:
        if player != state["subject"]:
            state["private"][player] = {
                "choices": [
                    {"id": c["id"], "text": c["text"]}
                    for c in cards
                    if c["author"] != player
                ]
            }
    return _progress(state, now, state["vote_seconds"])


def _reveal(state: State, now: datetime) -> MechanicProgress:
    # Stable sort keeps the shuffled order among all non-truth cards.
    card = sorted(state["deck"], key=lambda c: c["truth"])[len(state["revealed"])]
    voters = [p for p in state["players"] if state["votes"].get(p) == card["id"]]
    author = card["author"]
    if card["truth"]:
        for voter in voters:
            state["scores"][voter] += 1
    if author and (not card["truth"] or len(state["players"]) > 2):
        state["scores"][author] += len(voters)
    state["revealed"].append({**card, "voters": voters})
    state.update(phase="reveal", private={}, ready=[])
    return _progress(state, now, 3.6 if card["truth"] else 2.6)


def _advance(state: State, now: datetime) -> MechanicProgress:
    phase = state["phase"]
    if phase == "countdown":
        state["phase"] = "write"
        return _progress(state, now, state["write_seconds"])
    if phase == "write":
        return _ballot(state, now)
    if phase == "vote" or (
        phase == "reveal" and len(state["revealed"]) < len(state["deck"])
    ):
        state.update(phase="suspense", private={})
        return _progress(state, now, 1.4)
    if phase == "suspense":
        return _reveal(state, now)
    if phase == "reveal":
        if state["turn"] + 1 < len(state["players"]):
            state["turn"] += 1
            return _turn(state, now)
        scores = state["scores"]
        top = max(scores.values())
        leaders = [p for p in scores if scores[p] == top]
        state.update(
            phase="result", winners=leaders if len(leaders) == 1 else [], top=top
        )
        return _progress(state, now, 8)
    return MechanicProgress(state=state, finalize_status="completed")


class AlibiVotePlugin:
    mechanic_type = "alibi-vote"
    players_only = True
    audience_rule = AudienceRule(
        public_state=(
            "phase",
            "players",
            "seats",
            "subject",
            "question",
            "turn",
            "ready",
            "revealed",
            "scores",
            "winners",
            "top",
        ),
        own_state=("private",),
    )

    def prepare_run(
        self,
        snapshot: ResolvedMiniGameSnapshot,
        *,
        run_id: UUID,
        participants: list[tuple[UUID, UUID]],
    ) -> ResolvedMiniGameSnapshot:
        bank = snapshot.resolved_content.get("questions")
        if (
            not 2 <= len(participants) <= 4
            or not isinstance(bank, list)
            or len(bank) < len(participants)
            or any(
                not isinstance(row, list)
                or len(row) < 5
                or not all(isinstance(s, str) and s.strip() for s in row)
                or len({s.casefold() for s in row[1:]}) < 4
                for row in bank
            )
        ):
            raise ValueError("invalid roster or question bank")
        if any(
            type(snapshot.rules.get(key)) is not int or snapshot.rules[key] <= 0
            for key in ("write_seconds", "vote_seconds")
        ):
            raise ValueError("invalid ballot timers")
        return snapshot.model_copy(
            update={
                "resolved_content": {
                    **snapshot.resolved_content,
                    "run_seed": token_hex(24),
                }
            }
        )

    def initialize_state(
        self,
        snapshot: ResolvedMiniGameSnapshot,
        *,
        participants: list[tuple[UUID, UUID]],
        now: datetime,
    ) -> MechanicProgress:
        seed = snapshot.resolved_content["run_seed"]
        rng = Random(seed)
        bank = deepcopy(snapshot.resolved_content["questions"])
        rng.shuffle(bank)
        seats = {str(c): str(p) for c, p in participants}
        players = sorted(seats)
        rng.shuffle(players)
        return _turn(
            dict(
                turn=0,
                players=players,
                seats=seats,
                scores=dict.fromkeys(players, 0),
                seed=seed,
                bank=bank,
                write_seconds=snapshot.rules["write_seconds"],
                vote_seconds=snapshot.rules["vote_seconds"],
            ),
            now,
        )

    def validate_payload(self, payload: State) -> None:
        if type(payload.get("turn")) is not int:
            raise ValueError("missing turn")
        if payload.keys() == {"turn", "text"} and isinstance(payload["text"], str):
            return
        if payload.keys() == {"turn", "card"} and type(payload["card"]) is int:
            return
        raise ValueError("invalid ballot action")

    def stamp_submission(
        self,
        snapshot: ResolvedMiniGameSnapshot,
        *,
        payload: State,
        received_at: datetime,
        deadline: datetime | None,
    ) -> State:
        if "text" not in payload:
            return payload
        try:
            return {
                "turn": payload["turn"],
                "text": check_player_text(payload["text"], max_length=40),
            }
        except PlayerTextRefused as exc:
            return {"turn": payload["turn"], "text": None, "reason": exc.code}

    def on_submission(
        self,
        snapshot: ResolvedMiniGameSnapshot,
        *,
        state: State,
        participants: list[tuple[UUID, UUID]],
        submission: MiniGameSubmission,
        accepted_submissions: list[MiniGameSubmission],
        now: datetime,
    ) -> MechanicProgress:
        state = deepcopy(state)
        p = str(submission.character_id)
        data = submission.payload
        if (
            p not in state["players"]
            or p in state["ready"]
            or data["turn"] != state["turn"]
        ):
            raise ValueError("ineligible or stale action")
        if state["phase"] == "write" and "text" in data:
            state["answers"][p] = data["text"]
            if data.get("reason"):
                state["reasons"][p] = data["reason"]
                state["private"][p] = {"replaced": True}
            needed = len(state["players"])
        elif (
            state["phase"] == "vote"
            and "card" in data
            and any(
                c["id"] == data["card"]
                for c in state["private"].get(p, {}).get("choices", [])
            )
        ):
            state["votes"][p] = data["card"]
            needed = len(state["players"]) - 1
        else:
            raise ValueError("action unavailable")
        state["ready"] = sorted([*state["ready"], p])
        return (
            _advance(state, now)
            if len(state["ready"]) == needed
            else _progress(state, now)
        )

    def on_deadline_expired(
        self,
        snapshot: ResolvedMiniGameSnapshot,
        *,
        state: State,
        participants: list[tuple[UUID, UUID]],
        accepted_submissions: list[MiniGameSubmission],
        now: datetime,
    ) -> MechanicProgress:
        return _advance(deepcopy(state), now)

    def is_threshold_met(
        self, snapshot: ResolvedMiniGameSnapshot, submissions: list[MiniGameSubmission]
    ) -> bool:
        return False

    def score(
        self, snapshot: ResolvedMiniGameSnapshot, submissions: list[MiniGameSubmission]
    ) -> State:
        raise ValueError("ballots require saved state")

    def score_saved_state(
        self,
        snapshot: ResolvedMiniGameSnapshot,
        submissions: list[MiniGameSubmission],
        state: State,
    ) -> State:
        winners = state.get("winners", [])
        return {
            "scores": state["scores"],
            "winners": winners,
            "summary": f"Winning score: {state['top']}."
            if winners
            else "Tie. Nobody wins.",
        }

    def standing(
        self,
        snapshot: ResolvedMiniGameSnapshot,
        submissions: list[MiniGameSubmission],
        outcome: State,
    ) -> list[list[str]]:
        return SocialTruthBluffPlugin().standing(snapshot, submissions, outcome)
