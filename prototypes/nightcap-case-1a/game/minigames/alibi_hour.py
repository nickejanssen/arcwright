"""Alibi Hour, "Tell Me Something True".

Vesper deals each agent a TRUTH or a LIE card (at least one LIE a round). Everyone
picks an alibi at once from a short written list: a TRUTH card from that agent's
own true evening, a LIE card from the lies. Alibis are then shown one at a time and
the others vote. A point goes to the teller for each agent fooled and to a voter for
each lie caught. At two players each agent gives one true and one false alibi and the
other picks the lie. Players here are agent letters. Pure rules: the caller passes
the time in. Alibis are written for this game and never carry case material.
"""

from __future__ import annotations

import random
from collections.abc import Sequence
from typing import Any

TRUE_SLOT, LIE_SLOT, MAIN_SLOT = "true", "lie", "main"


class AlibiHour:
    def __init__(
        self,
        agents: Sequence[str],
        content: dict[str, Any],
        cfg: dict[str, Any],
        rng: random.Random,
    ) -> None:
        self.cfg = cfg
        self.rng = rng
        self.agents = list(agents)
        self.two = len(self.agents) == 2
        self.points = {a: 0 for a in self.agents}
        self.stage = "intro"
        self.deadline = 0.0
        self.cards = self._deal()
        self.options = self._offer(content)
        self.picks: dict[str, dict[str, int]] = {a: {} for a in self.agents}
        self.auto: set[str] = set()
        self.order = list(self.agents)
        rng.shuffle(self.order)
        self.turn = -1  # index into order of the agent being shown
        self.statements: list[dict[str, Any]] = []
        self.votes: dict[str, int] = {}
        self.reveal: dict[str, Any] | None = None
        self.history: list[dict[str, Any]] = []

    # --- the deal --------------------------------------------------------

    def _deal(self) -> dict[str, str]:
        """TRUTH or LIE for each agent. Always at least one LIE; with three or
        more agents, always at least one TRUTH too, so the vote means something.
        At two players the cards are not used: each agent gives one of each."""
        if self.two:
            return {a: "both" for a in self.agents}
        cards = {a: self.rng.choice(["truth", "lie"]) for a in self.agents}
        if "lie" not in cards.values():
            cards[self.rng.choice(self.agents)] = "lie"
        if "truth" not in cards.values():
            lies = [a for a in self.agents if cards[a] == "lie"]
            cards[self.rng.choice(lies)] = "truth"
        return cards

    def _offer(
        self, content: dict[str, Any]
    ) -> dict[str, dict[str, list[dict[str, str]]]]:
        """The written lists each agent may pick from. No two agents are offered
        the same lie, so no two lies match."""
        n_truth = int(self.cfg["offer_truths"])
        n_lie = int(self.cfg["offer_lies"])
        lies = list(content["lies"])
        self.rng.shuffle(lies)
        out: dict[str, dict[str, list[dict[str, str]]]] = {}
        for i, a in enumerate(self.agents):
            truths = self.rng.sample(list(content["truths"][a]), n_truth)
            mine = lies[i * n_lie : (i + 1) * n_lie]
            out[a] = {
                "truth": [{"text": t["text"], "note": t["proof"]} for t in truths],
                "lie": [{"text": x["text"], "note": x["tell"]} for x in mine],
            }
        return out

    def slots(self) -> list[str]:
        return [TRUE_SLOT, LIE_SLOT] if self.two else [MAIN_SLOT]

    def _list_for(self, agent: str, slot: str) -> list[dict[str, str]]:
        if self.two:
            return self.options[agent]["truth" if slot == TRUE_SLOT else "lie"]
        return self.options[agent][self.cards[agent]]

    # --- timing ----------------------------------------------------------

    def start(self, now: float) -> None:
        self.stage = "intro"
        self.deadline = now + float(self.cfg["intro_seconds"])

    def skip(self, now: float) -> None:
        """The host moves a waiting screen on. Never cuts a pick or a vote short."""
        if self.stage in ("intro", "reveal", "result"):
            self.deadline = now
            self.tick(now)

    def tick(self, now: float) -> None:
        for _ in range(6):
            if self.stage == "intro" and now >= self.deadline:
                self.stage = "pick"
                self.deadline = self.deadline + float(self.cfg["pick_seconds"])
            elif self.stage == "pick" and now >= self.deadline:
                self._fill_missing_picks()
                self._next_turn(now)
            elif self.stage == "vote" and now >= self.deadline:
                self._resolve(now)
            elif self.stage == "reveal" and now >= self.deadline:
                self._next_turn(now)
            elif self.stage == "result" and now >= self.deadline:
                self.stage = "done"
            else:
                return

    def _fill_missing_picks(self) -> None:
        """An agent who did not pick in time gets a random alibi from their list."""
        for a in self.agents:
            for slot in self.slots():
                if slot not in self.picks[a]:
                    size = len(self._list_for(a, slot))
                    self.picks[a][slot] = self.rng.randrange(size)
                    self.auto.add(a)

    def _next_turn(self, now: float) -> None:
        self.turn += 1
        self.votes = {}
        self.reveal = None
        if self.turn >= len(self.order):
            self.stage = "result"
            self.deadline = now + float(self.cfg["result_seconds"])
            return
        self.statements = self._statements(self.order[self.turn])
        self.stage = "vote"
        self.deadline = now + float(self.cfg["vote_seconds"])

    def _statements(self, teller: str) -> list[dict[str, Any]]:
        """What is read out. One alibi, or at two players the two in a random order."""
        if not self.two:
            chosen = self._list_for(teller, MAIN_SLOT)[self.picks[teller][MAIN_SLOT]]
            return [
                {
                    "text": chosen["text"],
                    "note": chosen["note"],
                    "lie": self.cards[teller] == "lie",
                }
            ]
        true = self._list_for(teller, TRUE_SLOT)[self.picks[teller][TRUE_SLOT]]
        lie = self._list_for(teller, LIE_SLOT)[self.picks[teller][LIE_SLOT]]
        both = [
            {"text": true["text"], "note": true["note"], "lie": False},
            {"text": lie["text"], "note": lie["note"], "lie": True},
        ]
        self.rng.shuffle(both)
        return both

    # --- play ------------------------------------------------------------

    def pick(self, agent: str, slot: str, index: int, now: float) -> bool:
        if self.stage != "pick" or agent not in self.agents or now > self.deadline:
            return False
        if slot not in self.slots() or slot in self.picks[agent]:
            return False
        if not 0 <= index < len(self._list_for(agent, slot)):
            return False
        self.picks[agent][slot] = index
        if self.all_picked():
            self._next_turn(now)
        return True

    def locked(self) -> list[str]:
        need = len(self.slots())
        return [a for a in self.agents if len(self.picks[a]) == need]

    def all_picked(self) -> bool:
        return len(self.locked()) == len(self.agents)

    def vote(self, agent: str, choice: int, now: float) -> bool:
        """One vote per voter. At three or more agents, 1 means "I say LIE" and 0
        means "I say TRUE". At two players, the index of the alibi you call the lie."""
        if self.stage != "vote" or agent not in self.voters() or now > self.deadline:
            return False
        if agent in self.votes or choice not in (0, 1):
            return False
        self.votes[agent] = choice
        if len(self.votes) == len(self.voters()):
            self._resolve(now)
        return True

    def voters(self) -> list[str]:
        teller = self.order[self.turn] if 0 <= self.turn < len(self.order) else ""
        return [a for a in self.agents if a != teller]

    def _resolve(self, now: float) -> None:
        teller = self.order[self.turn]
        delta = {a: 0 for a in self.agents}
        fooled: list[str] = []
        caught: list[str] = []
        for voter, choice in self.votes.items():
            if self.two:
                right = self.statements[choice]["lie"]
            else:
                says_lie = choice == 1
                right = says_lie == self.statements[0]["lie"]
            if right and self._lie_present(choice):
                caught.append(voter)
                delta[voter] += 1
            elif not right:
                fooled.append(voter)
                delta[teller] += 1
        for a, n in delta.items():
            self.points[a] += n
        self.reveal = {
            "teller": teller,
            "statements": [dict(s) for s in self.statements],
            "votes": dict(self.votes),
            "fooled": fooled,
            "caught": caught,
            "points": delta,
            "abstained": [a for a in self.voters() if a not in self.votes],
        }
        self.history.append(
            {
                "teller": teller,
                **{k: self.reveal[k] for k in ("fooled", "caught", "points")},
            }
        )
        self.stage = "reveal"
        self.deadline = now + float(self.cfg["reveal_seconds"])

    def _lie_present(self, choice: int) -> bool:
        """A vote catches a lie only when the alibi called a lie was one. At three
        or more agents, calling a true alibi a lie is a wrong guess, not a catch."""
        if self.two:
            return bool(self.statements[choice]["lie"])
        return bool(self.statements[0]["lie"]) and choice == 1

    # --- results ---------------------------------------------------------

    def standing(self) -> list[list[str]]:
        tiers = []
        for n in sorted(set(self.points.values()), reverse=True):
            tiers.append([a for a in self.agents if self.points[a] == n])
        return tiers

    def winners(self) -> list[str]:
        """The most points. Ties share. Nobody wins on nothing."""
        top = max(self.points.values(), default=0)
        return [a for a in self.agents if self.points[a] == top] if top > 0 else []

    # --- what a screen may see ---------------------------------------------

    def public(self, now: float) -> dict[str, Any]:
        """What the TV may show. A card appears only at its reveal."""
        out: dict[str, Any] = {
            "stage": self.stage,
            "left": max(0.0, round(self.deadline - now, 2)),
            "two": self.two,
            "points": dict(self.points),
            "locked": self.locked() if self.stage == "pick" else [],
            "turn": self.turn,
            "of": len(self.order),
            "order": list(self.order),
        }
        if self.stage in ("vote", "reveal"):
            out["teller"] = self.order[self.turn]
            out["voters"] = self.voters()
            out["voted"] = sorted(self.votes) if self.stage == "vote" else []
            out["statements"] = [{"text": s["text"]} for s in self.statements]
        if self.stage == "reveal" and self.reveal:
            out["reveal"] = {
                **self.reveal,
                "card": "both" if self.two else self.cards[self.reveal["teller"]],
            }
        if self.stage in ("result", "done"):
            out["standing"] = self.standing()
            out["winners"] = self.winners()
            out["history"] = [
                {"teller": h["teller"], "fooled": h["fooled"], "caught": h["caught"]}
                for h in self.history
            ]
        return out

    def private(self, agent: str, now: float) -> dict[str, Any]:
        """What one phone may add: its own card and list while picking, its own vote."""
        out: dict[str, Any] = {
            "card": self.cards.get(agent, ""),
            "slots": self.slots(),
        }
        if self.stage == "pick":
            out["lists"] = {
                slot: [o["text"] for o in self._list_for(agent, slot)]
                for slot in self.slots()
            }
            out["picked"] = dict(self.picks[agent])
        if self.stage == "vote":
            out["can_vote"] = agent in self.voters()
            out["my_vote"] = self.votes.get(agent)
            out["is_teller"] = agent == self.order[self.turn]
        return out
