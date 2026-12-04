"""Battle of Wits under D-163 and ADR 0027.

Two lives each. A wrong or missing answer costs one life, except that nobody
loses a life when every agent left would go out on the same question. A sorting
question keeps the life when at least two of its four items are in place.
Answer time is 15 s for a choice and 20 s for a sort, and there is no speed
scoring: when an answer arrives never changes the result. The quiz ends when one
agent is left, after the question limit (then most lives, then most points,
then a shared win), when the questions run out, or when a question is still
unresolved after twice its answer time (something is wrong). A player alone in
last place gets wrong choice answers struck out.

Pure rules. The caller passes the time in, so a test moves time by hand.
"""

from __future__ import annotations

import random
from collections.abc import Sequence
from typing import Any

CHOICE_POINTS = 4
SORT_SAFE_PLACES = 2


def prepare_questions(
    raw: Sequence[dict[str, Any]], rng: random.Random, count: int
) -> list[dict[str, Any]]:
    """Pick and shuffle ``count`` questions, an easy choice first, the kinds mixed.

    A choice question has ``a`` (four answers) and ``right`` (the index of the
    right one). A sort question has ``type: "sort"`` and ``a`` holding its four
    items in the correct order; they are shown shuffled.
    """
    pool = [dict(q) for q in raw]
    rng.shuffle(pool)
    openers = [q for q in pool if q.get("opener")]
    first = openers[0] if openers else pool[0]
    rest = [q for q in pool if q is not first]
    out = []
    for q in [first, *rest][:count]:
        order = list(range(len(q["a"])))
        rng.shuffle(order)
        shown = [q["a"][i] for i in order]
        prepared = {
            "id": q["id"],
            "kind": q["kind"],
            "type": q.get("type", "choice"),
            "q": q["q"],
            "a": shown,
            "intro": q.get("intro", ""),
            "why": q.get("why", ""),
        }
        if prepared["type"] == "sort":
            # right[k] is the shown index of the item that belongs in place k
            prepared["right"] = [order.index(k) for k in range(len(order))]
        else:
            prepared["right"] = order.index(q["right"])
        out.append(prepared)
    return out


def score(question: dict[str, Any], answer: Any) -> int:
    """Points for one answer: 4 for a right choice, or the items in place."""
    if answer is None:
        return 0
    if question["type"] == "sort":
        return sum(given == want for given, want in zip(answer, question["right"]))
    return CHOICE_POINTS if answer == question["right"] else 0


def keeps_life(question: dict[str, Any], answer: Any) -> bool:
    needed = SORT_SAFE_PLACES if question["type"] == "sort" else CHOICE_POINTS
    return score(question, answer) >= needed


class BattleOfWits:
    def __init__(
        self,
        players: Sequence[str],
        questions: Sequence[dict[str, Any]],
        cfg: dict[str, Any],
        rng: random.Random,
    ) -> None:
        self.cfg = cfg
        self.rng = rng
        self.players = list(players)
        self.lives = {p: int(cfg["lives"]) for p in self.players}
        self.points = {p: 0 for p in self.players}
        self.out_groups: list[list[str]] = []
        self.questions = list(questions)
        self.asked = 0
        self.stage = "intro"
        self.deadline = 0.0
        self.asked_at = 0.0
        self.answers: dict[str, Any] = {}
        self.struck: dict[str, list[int]] = {}
        self.reveal: dict[str, Any] | None = None
        self.ended_by = ""
        self.history: list[dict[str, Any]] = []

    # --- state -----------------------------------------------------------

    @property
    def alive(self) -> list[str]:
        return [p for p in self.players if self.lives[p] > 0]

    @property
    def question(self) -> dict[str, Any] | None:
        if self.stage in ("asking", "reveal") and self.asked:
            return self.questions[self.asked - 1]
        return None

    def answer_seconds(self, question: dict[str, Any]) -> float:
        key = "sort_answer_seconds" if question["type"] == "sort" else "answer_seconds"
        return float(self.cfg[key])

    def start(self, now: float) -> None:
        self.stage = "intro"
        self.deadline = now + self.cfg["intro_seconds"]

    def standing(self) -> list[list[str]]:
        """Tiers, best first. The agents left rank by lives, then points. The
        others follow, the last to go out ranking highest; agents who went out
        together share a tier."""
        tiers: list[list[str]] = []
        keys = sorted(
            {(self.lives[p], self.points[p]) for p in self.alive}, reverse=True
        )
        for lives, points in keys:
            tiers.append(
                [
                    p
                    for p in self.alive
                    if (self.lives[p], self.points[p]) == (lives, points)
                ]
            )
        for group in reversed(self.out_groups):
            tiers.append(list(group))
        return tiers

    def winners(self) -> list[str]:
        """The top tier. A tie that survives lives and points is a shared win."""
        tiers = self.standing()
        return list(tiers[0]) if tiers else []

    # --- play ------------------------------------------------------------

    def submit(self, player: str, answer: Any, now: float) -> bool:
        if self.stage != "asking" or player not in self.alive:
            return False
        if player in self.answers:
            return False
        if now > self.deadline + self.cfg["grace_seconds"]:
            return False
        question = self.questions[self.asked - 1]
        if not self._valid(question, answer, player):
            return False
        self.answers[player] = answer
        if len(self.answers) == len(self.alive):
            self._resolve(now)
        return True

    def _valid(self, question: dict[str, Any], answer: Any, player: str) -> bool:
        size = len(question["a"])
        if question["type"] == "sort":
            return (
                isinstance(answer, list)
                and len(answer) == size
                and sorted(answer) == list(range(size))
            )
        return (
            isinstance(answer, int)
            and not isinstance(answer, bool)
            and 0 <= answer < size
            and answer not in self.struck.get(player, [])
        )

    def skip(self, now: float) -> None:
        """The host moves a waiting screen on. Never cuts a question short."""
        if self.stage in ("intro", "reveal", "standings"):
            self.deadline = now
            self.tick(now)

    def tick(self, now: float) -> None:
        for _ in range(4):
            if self.stage == "asking":
                question = self.questions[self.asked - 1]
                catch = self.asked_at + 2 * self.answer_seconds(question)
                if now >= catch:
                    self._stall(now)
                elif now >= self.deadline + self.cfg["grace_seconds"]:
                    self._resolve(now)
                else:
                    return
            elif self.stage == "intro" and now >= self.deadline:
                self._ask(now)
            elif self.stage == "reveal" and now >= self.deadline:
                if self._finished():
                    self._to_standings(now)
                else:
                    self._ask(now)
            elif self.stage == "standings" and now >= self.deadline:
                self.stage = "done"
            else:
                return

    # --- internals -------------------------------------------------------

    def _to_standings(self, now: float) -> None:
        self.stage = "standings"
        self.deadline = now + self.cfg["standings_seconds"]

    def _stall(self, now: float) -> None:
        """A question left open for twice its answer time: the quiz ends."""
        self.ended_by = "stalled"
        self.reveal = None
        self._to_standings(now)

    def _finished(self) -> bool:
        if len(self.alive) <= 1:
            self.ended_by = self.ended_by or "last_standing"
        elif self.asked >= self.cfg["max_questions"]:
            self.ended_by = "question_limit"
        elif self.asked >= len(self.questions):
            self.ended_by = "questions_ran_out"
        return bool(self.ended_by)

    def _ask(self, now: float) -> None:
        self.asked += 1
        self.stage = "asking"
        question = self.questions[self.asked - 1]
        self.asked_at = now
        self.deadline = now + self.answer_seconds(question)
        self.answers = {}
        self.reveal = None
        self.struck = {}
        helped = self._lone_last()
        if helped is not None and question["type"] == "choice":
            wrong = [i for i in range(len(question["a"])) if i != question["right"]]
            self.rng.shuffle(wrong)
            self.struck[helped] = sorted(wrong[: int(self.cfg["strike_count"])])

    def _lone_last(self) -> str | None:
        alive = self.alive
        if len(alive) < 2:
            return None
        low = min(self.lives[p] for p in alive)
        lowest = [p for p in alive if self.lives[p] == low]
        if len(lowest) == 1 and low < max(self.lives[p] for p in alive):
            return lowest[0]
        return None

    def _resolve(self, now: float) -> None:
        question = self.questions[self.asked - 1]
        alive = self.alive
        earned = {p: score(question, self.answers.get(p)) for p in alive}
        for p in alive:
            self.points[p] += earned[p]
        wrong = [p for p in alive if not keeps_life(question, self.answers.get(p))]
        would_go = [p for p in wrong if self.lives[p] == 1]
        protected = bool(wrong) and set(would_go) == set(alive)
        lost: list[str] = []
        went_out: list[str] = []
        if not protected:
            for p in wrong:
                self.lives[p] -= 1
                lost.append(p)
                if self.lives[p] == 0:
                    went_out.append(p)
            if went_out:
                self.out_groups.append(list(went_out))
        self.reveal = {
            "right": question["right"],
            "picks": {p: self.answers.get(p) for p in alive},
            "points": earned,
            "lost": lost,
            "out": went_out,
            "protected": protected,
            "helped": list(self.struck),
        }
        self.history.append(
            {
                "q": question["id"],
                "points": dict(earned),
                "lost": lost,
                "out": went_out,
            }
        )
        self.stage = "reveal"
        self.deadline = now + self.cfg["reveal_seconds"]
        self._finished()

    # --- what a screen may see ---------------------------------------------

    def public(self, now: float) -> dict[str, Any]:
        """Everything the TV may show. The right answer appears only at the reveal."""
        out: dict[str, Any] = {
            "stage": self.stage,
            "left": max(0.0, round(self.deadline - now, 2)),
            "n": self.asked,
            "max": int(self.cfg["max_questions"]),
            "lives": dict(self.lives),
            "points": dict(self.points),
            "alive": self.alive,
            "locked": sorted(self.answers) if self.stage == "asking" else [],
            "ended_by": self.ended_by,
        }
        question = self.question
        if question is not None:
            out["question"] = {
                "kind": question["kind"],
                "type": question["type"],
                "q": question["q"],
                "a": question["a"],
                "intro": question["intro"],
                "sudden": len(self.alive) == 2
                and len(self.players) > 2
                and all(self.lives[p] == 1 for p in self.alive),
            }
        if self.stage == "reveal" and self.reveal and question is not None:
            out["reveal"] = {**self.reveal, "why": question["why"]}
        if self.stage in ("standings", "done"):
            out["standing"] = self.standing()
        return out

    def private(self, player: str) -> dict[str, Any]:
        """What one phone may add: its own pick and its own struck answers."""
        return {
            "pick": self.answers.get(player) if self.stage == "asking" else None,
            "struck": self.struck.get(player, []),
        }
