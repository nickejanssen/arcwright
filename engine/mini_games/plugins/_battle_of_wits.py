"""Authoritative rules for the timed choice and sorting quiz.

Players start with a set number of lives. A wrong or missing answer costs one,
and a player with none left watches. A question closes when its time is up, or
as soon as every player still in has locked an answer. A question may open with
a countdown, during which no answer is taken. The quiz ends when one player is
left, after its question limit, or after too many questions in a row that nobody
answered; then most lives and then most points win.
"""

from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, Field, TypeAdapter, model_validator

from engine.db.orm import MiniGameSubmission
from engine.events.models import AudienceTarget, EventCategory
from engine.mini_games.audience_view import AudienceRule
from engine.mini_games.resolver import ResolvedMiniGameSnapshot
from engine.mini_games.runtime import (
    EarlierRun,
    MechanicEventDirective,
    MechanicProgress,
    MechanicStep,
)

_QUESTION_POINTS = 4
# Seconds counted down before an answer is taken, and how many questions in a row
# may go unanswered before the quiz ends. Either left out or zero turns it off.
_OPTIONAL_SETTINGS = ("countdown_seconds", "idle_limit")
# A sorting answer keeps a life with at least this many items in place.
_SORT_SAFE_PLACES = 2


class _Option(BaseModel):
    id: str = Field(min_length=1)
    label: str = Field(min_length=1)


class _Question(BaseModel):
    kind: Literal["choice", "sort"]
    prompt: str = Field(min_length=1)
    options: list[_Option] = Field(min_length=4, max_length=4)
    answer: list[str]

    @model_validator(mode="after")
    def validate_answer(self) -> _Question:
        options = {option.id for option in self.options}
        if len(options) != _QUESTION_POINTS:
            raise ValueError("question options must have distinct IDs")
        expected = 1 if self.kind == "choice" else _QUESTION_POINTS
        if len(self.answer) != expected or len(set(self.answer) & options) != expected:
            raise ValueError(
                "answer must reference the correct number of distinct options"
            )
        return self


_QUESTIONS: TypeAdapter[list[_Question]] = TypeAdapter(list[_Question])


def _points(question: dict[str, Any], payload: dict[str, Any]) -> int:
    answer = question["answer"]
    if question["kind"] == "choice":
        return _QUESTION_POINTS if payload["option_id"] == answer[0] else 0
    return sum(given == correct for given, correct in zip(payload["order"], answer))


def _tiers(ranks: dict[str, Any]) -> list[list[str]]:
    """Characters grouped by rank value, highest first."""
    by_rank: dict[Any, list[str]] = {}
    for character, value in sorted(ranks.items()):
        by_rank.setdefault(value, []).append(character)
    return [by_rank[value] for value in sorted(by_rank, reverse=True)]


def _keeps_life(question: dict[str, Any], payload: dict[str, Any]) -> bool:
    needed = _QUESTION_POINTS if question["kind"] == "choice" else _SORT_SAFE_PLACES
    return _points(question, payload) >= needed


def _after_question(
    lives: dict[str, int], safe: set[str]
) -> tuple[dict[str, int], list[str]]:
    """Lives once a question closes, and who just went out. When every player
    still in would go out together, nobody loses a life."""
    alive = [character for character, left in lives.items() if left > 0]
    missed = [character for character in alive if character not in safe]
    if len(alive) > 1 and missed == alive and all(lives[c] == 1 for c in alive):
        return dict(lives), []
    updated = {**lives, **{character: lives[character] - 1 for character in missed}}
    return updated, sorted(c for c in missed if updated[c] == 0)


def _is_over(lives: dict[str, int]) -> bool:
    alive = sum(left > 0 for left in lives.values())
    return alive == 0 or (len(lives) > 1 and alive == 1)


def _ranking(
    lives: dict[str, int], out_at: dict[str, int], scores: dict[str, int]
) -> list[list[str]]:
    """Players still in rank above those out, by lives left; among those out,
    whoever lasted longer ranks higher. Points break either tie."""
    return _tiers(
        {
            character: (
                left > 0,
                left if left > 0 else out_at[character],
                scores.get(character, 0),
            )
            for character, left in lives.items()
        }
    )


def _question_key(question: dict[str, Any]) -> str:
    return json.dumps([question.get("kind"), question.get("prompt")])


class BattleOfWitsPlugin:
    mechanic_type = "battle-of-wits"
    audience_rule = AudienceRule(public_state=("stage",), own_state=("player",))

    def use_history(
        self, snapshot: ResolvedMiniGameSnapshot, history: list[EarlierRun]
    ) -> ResolvedMiniGameSnapshot:
        """Questions not yet asked come first, in file order; after them the
        ones asked longest ago."""
        questions = snapshot.resolved_content.get("questions")
        if not isinstance(questions, list) or not history:
            return snapshot
        last_asked: dict[str, int] = {}
        turn = 0
        for earlier in history:
            stage = earlier.state.get("stage")
            if not stage:
                continue
            shown = earlier.snapshot.resolved_content["questions"]
            for question in shown[: stage["index"] + 1]:
                last_asked[_question_key(question)] = turn
                turn += 1
        ordered = sorted(
            questions,
            key=lambda q: last_asked.get(
                _question_key(q if isinstance(q, dict) else {}), -1
            ),
        )
        return snapshot.model_copy(
            update={
                "resolved_content": {
                    **snapshot.resolved_content,
                    "questions": ordered,
                }
            }
        )

    def prepare_run(
        self,
        snapshot: ResolvedMiniGameSnapshot,
        *,
        run_id: UUID,
        participants: list[tuple[UUID, UUID]],
    ) -> ResolvedMiniGameSnapshot:
        if not snapshot.min_players <= len(participants) <= snapshot.max_players:
            raise ValueError("Battle of Wits requires 1 to 8 seated players")
        question_set = snapshot.resolved_content.get("question_set")
        if not isinstance(question_set, str) or not question_set:
            raise ValueError("unknown Battle of Wits question set")
        questions = _QUESTIONS.validate_python(
            snapshot.resolved_content.get("questions")
        )
        if not questions:
            raise ValueError("Battle of Wits requires at least one question")
        settings = (
            "choice_seconds",
            "sort_seconds",
            "reveal_seconds",
            "lives",
            "max_questions",
        )
        if any(
            type(snapshot.rules.get(key)) is not int or snapshot.rules[key] <= 0
            for key in settings
        ):
            raise ValueError(
                "Battle of Wits requires positive integer times, lives and "
                "question limit"
            )
        if any(
            type(snapshot.rules.get(key, 0)) is not int
            or snapshot.rules.get(key, 0) < 0
            for key in _OPTIONAL_SETTINGS
        ):
            raise ValueError("Battle of Wits optional settings must be 0 or more")
        limit = snapshot.rules["max_questions"]
        longest = sorted(
            (
                snapshot.rules.get("countdown_seconds", 0)
                + snapshot.rules[f"{question.kind}_seconds"]
                + snapshot.rules["reveal_seconds"]
                for question in questions
            ),
            reverse=True,
        )
        # Whichever questions a run draws, it must fit the declared duration.
        if sum(longest[:limit]) > snapshot.duration_seconds:
            raise ValueError("Battle of Wits phase times exceed its duration")
        return snapshot.model_copy(
            update={
                "resolved_content": {
                    **snapshot.resolved_content,
                    "run_id": str(run_id),
                    "characters": [str(character) for character, _ in participants],
                    "questions": _QUESTIONS.dump_python(questions[:limit], mode="json"),
                }
            }
        )

    def validate_payload(self, payload: dict[str, Any]) -> None:
        if (
            type(payload.get("question_index")) is not int
            or payload["question_index"] < 0
        ):
            raise ValueError("answer requires a non-negative question_index")
        base = {"action", "question_index"}
        action = payload.get("action")
        if action == "choice" and payload.keys() == base | {"option_id"}:
            if isinstance(payload["option_id"], str) and payload["option_id"]:
                return
        if action == "sort" and payload.keys() == base | {"order"}:
            order = payload["order"]
            if (
                isinstance(order, list)
                and len(order) == _QUESTION_POINTS
                and all(isinstance(item, str) and item for item in order)
                and len(set(order)) == _QUESTION_POINTS
            ):
                return
        raise ValueError("answer requires one choice or four distinct sorting options")

    def stamp_submission(
        self,
        snapshot: ResolvedMiniGameSnapshot,
        *,
        payload: dict[str, Any],
        received_at: datetime,
        deadline: datetime | None,
    ) -> dict[str, Any]:
        """Refuses an answer sent while the question is still counting down. The
        deadline is measured back from, so a pause moves both together."""
        questions = snapshot.resolved_content["questions"]
        if deadline is None or payload["question_index"] >= len(questions):
            return payload
        if deadline.tzinfo is None:  # SQLite drops the zone
            deadline = deadline.replace(tzinfo=timezone.utc)
        kind = questions[payload["question_index"]]["kind"]
        window = timedelta(seconds=snapshot.rules[f"{kind}_seconds"])
        if snapshot.rules.get("countdown_seconds") and deadline - received_at > window:
            raise ValueError("answers are not open yet")
        return payload

    def is_threshold_met(
        self,
        snapshot: ResolvedMiniGameSnapshot,
        submissions: list[MiniGameSubmission],
    ) -> bool:
        return False

    def score(
        self,
        snapshot: ResolvedMiniGameSnapshot,
        submissions: list[MiniGameSubmission],
    ) -> dict[str, Any]:
        questions = snapshot.resolved_content["questions"]
        scores = dict.fromkeys(snapshot.resolved_content["characters"], 0)
        for submission in submissions:
            character = str(submission.character_id)
            answer = submission.payload
            points = _points(questions[answer["question_index"]], answer)
            scores[character] = scores.get(character, 0) + points
        return {"scores": scores}

    def score_saved_state(
        self,
        snapshot: ResolvedMiniGameSnapshot,
        submissions: list[MiniGameSubmission],
        state: dict[str, Any],
    ) -> dict[str, Any]:
        return {
            **self.score(snapshot, submissions),
            "lives": state["lives"],
            "out_at": state["out_at"],
        }

    def standing(
        self,
        snapshot: ResolvedMiniGameSnapshot,
        submissions: list[MiniGameSubmission],
        outcome: dict[str, Any],
    ) -> list[list[str]]:
        return _ranking(outcome["lives"], outcome["out_at"], outcome["scores"])

    def initialize_state(
        self,
        snapshot: ResolvedMiniGameSnapshot,
        *,
        participants: list[tuple[UUID, UUID]],
        now: datetime,
    ) -> MechanicProgress:
        scores = self.score(snapshot, [])["scores"]
        lives = dict.fromkeys(scores, snapshot.rules["lives"])
        return self._open_question(snapshot, 0, scores, lives, {}, 0, participants, now)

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
        stage = state["stage"]
        payload = submission.payload
        if stage["phase"] != "question" or payload["question_index"] != stage["index"]:
            raise ValueError("answer does not match the current question")
        character = str(submission.character_id)
        private = state["player"].get(character)
        if private is None:
            raise ValueError("player was not seated at the start")
        if private.get("out"):
            raise ValueError("player is out of this round")
        if private["locked"]:
            raise ValueError("answer is already locked")
        options = {option["id"] for option in stage["options"]}
        if payload["action"] != stage["kind"]:
            raise ValueError("answer format does not match the current question")
        if stage["kind"] == "choice":
            option = payload["option_id"]
            if option not in options or option in private.get("disabled", ()):
                raise ValueError("answer option is not available")
        else:
            order = payload["order"]
            pin = private.get("pinned")
            if set(order) != options or (pin and order[pin["position"]] != pin["id"]):
                raise ValueError(
                    "sort order must preserve all options and the pre-placed card"
                )
        players = {**state["player"], character: {**private, "locked": True}}
        locked = sorted(
            c
            for c, entry in players.items()
            if entry["locked"] and not entry.get("out")
        )
        updated = {**state, "stage": {**stage, "locked": locked}, "player": players}
        if all(entry["locked"] for entry in players.values()):
            # Nobody is left to wait for: close the question now.
            return self.on_deadline_expired(
                snapshot,
                state=updated,
                participants=participants,
                accepted_submissions=accepted_submissions,
                now=now,
            )
        payload = {
            "run_id": snapshot.resolved_content["run_id"],
            "index": stage["index"],
            "locked": locked,
        }
        return MechanicProgress(
            state=updated,
            events=tuple(
                MechanicEventDirective(
                    EventCategory.state_transition,
                    "battle_of_wits_locked",
                    audience,
                    payload,
                )
                for audience in (AudienceTarget.all, AudienceTarget.host_only)
            ),
        )

    def on_deadline_expired(
        self,
        snapshot: ResolvedMiniGameSnapshot,
        *,
        state: dict[str, Any],
        participants: list[tuple[UUID, UUID]],
        accepted_submissions: list[MiniGameSubmission],
        now: datetime,
    ) -> MechanicProgress:
        stage = state["stage"]
        index = stage["index"]
        scores = self.score(snapshot, accepted_submissions)["scores"]
        lives, out_at = state["lives"], state["out_at"]
        if stage["phase"] == "reveal":
            if stage["last"]:
                status = "completed" if accepted_submissions else "timed_out"
                return MechanicProgress(finalize_status=status)
            return self._open_question(
                snapshot,
                index + 1,
                scores,
                lives,
                out_at,
                state.get("idle", 0),
                participants,
                now,
            )

        question = snapshot.resolved_content["questions"][index]
        correct = sorted(
            str(submission.character_id)
            for submission in accepted_submissions
            if submission.payload["question_index"] == index
            and _points(question, submission.payload) == _QUESTION_POINTS
        )
        safe = {
            str(submission.character_id)
            for submission in accepted_submissions
            if submission.payload["question_index"] == index
            and _keeps_life(question, submission.payload)
        }
        lives, just_out = _after_question(lives, safe)
        out_at = {**out_at, **dict.fromkeys(just_out, index)}
        answered = any(
            submission.payload["question_index"] == index
            for submission in accepted_submissions
        )
        idle = 0 if answered else state.get("idle", 0) + 1
        idle_limit = snapshot.rules.get("idle_limit", 0)
        reveal = {
            **stage,
            "lives": lives,
            "out": just_out,
            "phase": "reveal",
            "answer": question["answer"],
            "correct": correct,
            "scores": scores,
            "standing": _ranking(lives, out_at, scores),
            # Whether the quiz ends when this reveal does.
            "last": index + 1 == stage["total"]
            or _is_over(lives)
            or bool(idle_limit and idle >= idle_limit),
        }
        deadline = now + timedelta(seconds=snapshot.rules["reveal_seconds"])
        return self._stage_progress(
            snapshot, reveal, {}, lives, out_at, idle, participants, deadline
        )

    def _open_question(
        self,
        snapshot: ResolvedMiniGameSnapshot,
        index: int,
        scores: dict[str, int],
        lives: dict[str, int],
        out_at: dict[str, int],
        idle: int,
        participants: list[tuple[UUID, UUID]],
        now: datetime,
    ) -> MechanicProgress:
        questions = snapshot.resolved_content["questions"]
        question = questions[index]
        kind = question["kind"]
        stage = {
            "phase": "question",
            "index": index,
            "total": len(questions),
            "kind": kind,
            "prompt": question["prompt"],
            "options": question["options"],
            "lives": lives,
            # A screen counts down while more than this remains.
            "answer_seconds": snapshot.rules[f"{kind}_seconds"],
            # Who has locked an answer: the fact only, never the answer.
            "locked": [],
        }
        players: dict[str, dict[str, Any]] = {
            character: {"locked": False}
            if lives[character] > 0
            else {"locked": True, "out": True}
            for character in scores
        }
        # Catch-up help goes to the lowest scorers among the players still in.
        tiers = _tiers({c: s for c, s in scores.items() if lives[c] > 0})
        if len(tiers) > 1:
            for character in tiers[-1]:
                if kind == "choice":
                    players[character]["disabled"] = [
                        option["id"]
                        for option in question["options"]
                        if option["id"] != question["answer"][0]
                    ][:2]
                else:
                    players[character]["pinned"] = {
                        "id": question["answer"][0],
                        "position": 0,
                    }
        deadline = now + timedelta(
            seconds=snapshot.rules.get("countdown_seconds", 0)
            + snapshot.rules[f"{kind}_seconds"]
        )
        return self._stage_progress(
            snapshot, stage, players, lives, out_at, idle, participants, deadline
        )

    @staticmethod
    def _stage_progress(
        snapshot: ResolvedMiniGameSnapshot,
        stage: dict[str, Any],
        players: dict[str, Any],
        lives: dict[str, int],
        out_at: dict[str, int],
        idle: int,
        participants: list[tuple[UUID, UUID]],
        deadline: datetime,
    ) -> MechanicProgress:
        run_id = snapshot.resolved_content["run_id"]
        public = {"run_id": run_id, "stage": stage, "deadline_at": deadline.isoformat()}
        events = [
            MechanicEventDirective(
                EventCategory.state_transition,
                "battle_of_wits_stage",
                audience,
                public,
            )
            for audience in (AudienceTarget.all, AudienceTarget.host_only)
        ]
        events.extend(
            MechanicEventDirective(
                EventCategory.private_delivery,
                "battle_of_wits_player",
                AudienceTarget.specific_player,
                {
                    "run_id": run_id,
                    "index": stage["index"],
                    "player": players[str(character)],
                },
                target_player_id=participant,
            )
            for character, participant in participants
            if str(character) in players
        )
        return MechanicProgress(
            state={
                "stage": stage,
                "player": players,
                "lives": lives,
                "out_at": out_at,
                "idle": idle,
            },
            deadline=deadline,
            events=tuple(events),
            # The question and its reveal are separate steps; both are measured
            # against the question's answer time.
            step=MechanicStep(
                key=f"{stage['index']}:{stage['phase']}",
                seconds=snapshot.rules.get("countdown_seconds", 0)
                + snapshot.rules[f"{stage['kind']}_seconds"],
            ),
        )
