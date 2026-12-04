"""Battle of Wits under D-163.

Two lives each. A wrong or missing answer costs one life, except that nobody
loses a life when every agent left would go out on the same question. The quiz
ends when one agent is left, after the question limit, when the questions run
out, or when nobody answers for several questions in a row. Answers are
multiple choice and there is no speed scoring: when an answer arrives never
changes the result. A player alone in last place gets wrong answers struck out.

Pure rules. The caller passes the time in, so a test moves time by hand.
"""

from __future__ import annotations

import random
from collections.abc import Sequence
from typing import Any


def prepare_questions(
    raw: Sequence[dict[str, Any]], rng: random.Random, count: int
) -> list[dict[str, Any]]:
    """Pick and shuffle ``count`` questions, an easy one first, the kinds mixed."""
    pool = [dict(q) for q in raw]
    rng.shuffle(pool)
    openers = [q for q in pool if q.get("opener")]
    first = openers[0] if openers else pool[0]
    rest = [q for q in pool if q is not first]
    picked = [first, *rest][:count]
    out = []
    for q in picked:
        order = list(range(len(q["a"])))
        rng.shuffle(order)
        out.append(
            {
                "id": q["id"],
                "kind": q["kind"],
                "q": q["q"],
                "a": [q["a"][i] for i in order],
                "right": order.index(q["right"]),
                "intro": q.get("intro", ""),
                "why": q.get("why", ""),
            }
        )
    return out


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
        self.out_groups: list[list[str]] = []
        self.questions = list(questions)
        self.asked = 0
        self.stage = "intro"
        self.deadline = 0.0
        self.answers: dict[str, int] = {}
        self.struck: dict[str, list[int]] = {}
        self.reveal: dict[str, Any] | None = None
        self.idle_streak = 0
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

    def start(self, now: float) -> None:
        self.stage = "intro"
        self.deadline = now + self.cfg["intro_seconds"]

    def standing(self) -> list[list[str]]:
        """Tiers, best first: the agents left by lives, then the others, the
        last to go out ranking highest. Agents who went out together share."""
        tiers: list[list[str]] = []
        for lives in sorted({self.lives[p] for p in self.alive}, reverse=True):
            tiers.append([p for p in self.alive if self.lives[p] == lives])
        for group in reversed(self.out_groups):
            tiers.append(list(group))
        return tiers

    def winners(self) -> list[str]:
        """The top tier, or nobody when the whole room is tied."""
        tiers = self.standing()
        if len(tiers) < 2:
            return []
        return list(tiers[0])

    # --- play ------------------------------------------------------------

    def submit(self, player: str, choice: int, now: float) -> bool:
        if self.stage != "asking" or player not in self.alive:
            return False
        if player in self.answers:
            return False
        if now > self.deadline + self.cfg["grace_seconds"]:
            return False
        question = self.questions[self.asked - 1]
        if not 0 <= choice < len(question["a"]):
            return False
        if choice in self.struck.get(player, []):
            return False
        self.answers[player] = choice
        if len(self.answers) == len(self.alive):
            self._resolve(now)
        return True

    def skip(self, now: float) -> None:
        """The host moves a waiting screen on. Never cuts a question short."""
        if self.stage in ("intro", "reveal", "standings"):
            self.deadline = now
            self.tick(now)

    def tick(self, now: float) -> None:
        for _ in range(4):
            if self.stage == "intro" and now >= self.deadline:
                self._ask(now)
            elif self.stage == "asking" and now >= (
                self.deadline + self.cfg["grace_seconds"]
            ):
                self._resolve(now)
            elif self.stage == "reveal" and now >= self.deadline:
                if self._finished():
                    self.stage = "standings"
                    self.deadline = now + self.cfg["standings_seconds"]
                else:
                    self._ask(now)
            elif self.stage == "standings" and now >= self.deadline:
                self.stage = "done"
            else:
                return

    # --- internals -------------------------------------------------------

    def _finished(self) -> bool:
        if len(self.alive) <= 1:
            self.ended_by = self.ended_by or "last_standing"
        elif self.asked >= self.cfg["max_questions"]:
            self.ended_by = "question_limit"
        elif self.asked >= len(self.questions):
            self.ended_by = "questions_ran_out"
        elif self.idle_streak >= self.cfg["idle_questions_to_stop"]:
            self.ended_by = "stalled"
        return bool(self.ended_by)

    def _ask(self, now: float) -> None:
        self.asked += 1
        self.stage = "asking"
        self.deadline = now + self.cfg["answer_seconds"]
        self.answers = {}
        self.reveal = None
        self.struck = {}
        helped = self._lone_last()
        if helped is not None:
            question = self.questions[self.asked - 1]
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
        wrong = [p for p in alive if self.answers.get(p) != question["right"]]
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
        self.idle_streak = 0 if self.answers else self.idle_streak + 1
        self.reveal = {
            "right": question["right"],
            "picks": {p: self.answers.get(p) for p in alive},
            "lost": lost,
            "out": went_out,
            "protected": protected,
            "helped": list(self.struck),
        }
        self.history.append(
            {
                "q": question["id"],
                "picks": dict(self.reveal["picks"]),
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
            "alive": self.alive,
            "locked": sorted(self.answers) if self.stage == "asking" else [],
            "ended_by": self.ended_by,
        }
        question = self.question
        if question is not None:
            out["question"] = {
                "kind": question["kind"],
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
