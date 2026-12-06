"""Search and Find, "Before the Broom": the same floor on every phone.

Each item goes to whoever's tap the server receives first. A tap on empty floor
freezes that phone for a moment. Claims are decided by the server's clock when a
tap arrives, so a phone's speed matters only as how fast its owner taps. Players
here are agent letters. Pure rules: the caller passes the time in.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any


def choose_items(raw: Sequence[dict[str, Any]], players: int) -> list[dict[str, Any]]:
    """The items for this table: the short list at two players, all of them above."""
    pool = [dict(i) for i in raw]
    if players <= 2:
        pool = [i for i in pool if i.get("two")]
    return pool


def region(item: dict[str, Any]) -> str:
    """Where on the floor an item sits, in words, for the half-time hint."""
    row = "top" if item["y"] < 187 else "bottom" if item["y"] > 373 else "middle"
    col = " left" if item["x"] < 120 else " right" if item["x"] > 240 else ""
    return row + col


class SearchAndFind:
    def __init__(
        self,
        agents: Sequence[str],
        items: Sequence[dict[str, Any]],
        cfg: dict[str, Any],
    ) -> None:
        self.cfg = cfg
        self.agents = list(agents)
        self.items = [dict(i) for i in items]
        self.by_id = {i["id"]: i for i in self.items}
        self.stage = "intro"
        self.deadline = 0.0
        self.t0 = 0.0
        self.claims: dict[str, dict[str, Any]] = {}
        self.frozen_until: dict[str, float] = {}
        self.lost_taps: list[dict[str, Any]] = []
        self.hints: list[dict[str, str]] | None = None
        self.ended_by = ""

    # --- timing ----------------------------------------------------------

    def start(self, now: float) -> None:
        self.stage = "intro"
        self.deadline = now + float(self.cfg["intro_seconds"])

    @property
    def broom(self) -> float:
        return float(self.cfg["broom_seconds"])

    def skip(self, now: float) -> None:
        """The host moves a waiting screen on. Never cuts the race short."""
        if self.stage in ("intro", "reveal"):
            self.deadline = now
            self.tick(now)

    def tick(self, now: float) -> None:
        for _ in range(3):
            if self.stage == "intro" and now >= self.deadline:
                self.stage = "play"
                self.t0 = self.deadline
                self.deadline = self.t0 + self.broom
            elif self.stage == "play":
                self._maybe_hint(now)
                if now >= self.deadline:
                    self._finish(now, "broom")
                else:
                    return
            elif self.stage == "reveal" and now >= self.deadline:
                self.stage = "done"
            else:
                return

    def _maybe_hint(self, now: float) -> None:
        if self.hints is None and now >= self.t0 + self.broom / 2:
            left = [i for i in self.items if i["id"] not in self.claims]
            self.hints = [{"n": i["n"], "where": region(i)} for i in left[:3]]

    def _finish(self, now: float, why: str) -> None:
        self.ended_by = why
        self.stage = "reveal"
        self.deadline = now + float(self.cfg["reveal_seconds"])

    # --- play ------------------------------------------------------------

    def frozen_left(self, agent: str, now: float) -> float:
        return max(0.0, self.frozen_until.get(agent, 0.0) - now)

    def tap(self, agent: str, item: str, now: float) -> dict[str, Any]:
        """One tap. ``item`` is an item id, or "" for a tap on empty floor."""
        self.tick(now)
        if self.stage != "play" or agent not in self.agents:
            return {"result": "late"}
        self._maybe_hint(now)
        if self.frozen_left(agent, now) > 0:
            return {"result": "frozen"}
        if item == "":
            self.frozen_until[agent] = now + float(self.cfg["freeze_seconds"])
            return {"result": "freeze"}
        found = self.by_id.get(item)
        if found is None:
            return {"error": "That is not on this floor."}
        held = self.claims.get(item)
        if held is not None:
            if held["by"] != agent:
                self.lost_taps.append(
                    {
                        "item": item,
                        "by": agent,
                        "t": now - self.t0,
                        "winner": held["by"],
                        "wt": held["t"],
                    }
                )
            return {"result": "taken", "by": held["by"]}
        self.claims[item] = {"by": agent, "t": now - self.t0}
        if len(self.claims) == len(self.items):
            self._finish(now, "all_claimed")
        return {"result": "claimed", "item": found["n"]}

    # --- results ---------------------------------------------------------

    def counts(self) -> dict[str, int]:
        out = {a: 0 for a in self.agents}
        for c in self.claims.values():
            out[c["by"]] += 1
        return out

    def swept(self) -> int:
        """Items nobody claimed before the broom arrived."""
        return len(self.items) - len(self.claims)

    def standing(self) -> list[list[str]]:
        counts = self.counts()
        tiers = []
        for n in sorted(set(counts.values()), reverse=True):
            tiers.append([a for a in self.agents if counts[a] == n])
        return tiers

    def winners(self) -> list[str]:
        """The most claims. Ties share. Nobody wins by claiming nothing."""
        counts = self.counts()
        top = max(counts.values(), default=0)
        return [a for a in self.agents if counts[a] == top] if top > 0 else []

    def closest(self) -> dict[str, Any] | None:
        """The claim that came nearest to going the other way: a losing tap by
        another agent that arrived soonest after the winning tap."""
        best = None
        for lost in self.lost_taps:
            gap = lost["t"] - lost["wt"]
            if best is None or gap < best["gap"]:
                best = {
                    "item": self.by_id[lost["item"]]["n"],
                    "item_id": lost["item"],
                    "winner": lost["winner"],
                    "loser": lost["by"],
                    "win_t": lost["wt"],
                    "lose_t": lost["t"],
                    "gap": gap,
                }
        return best

    # --- what a screen may see ---------------------------------------------

    def public(self, now: float) -> dict[str, Any]:
        out: dict[str, Any] = {
            "stage": self.stage,
            "left": max(0.0, round(self.deadline - now, 2)),
            "items": [self._shown(i) for i in self.items],
            "claims": {k: v["by"] for k, v in self.claims.items()},
            "counts": self.counts(),
            "total": len(self.items),
            "ten_left": self.stage == "play" and self.deadline - now <= 10,
            "hints": list(self.hints or []) if self.stage == "play" else [],
            "broom": self.broom,
            "ended_by": self.ended_by,
        }
        if self.stage in ("reveal", "done"):
            out["swept"] = self.swept()
            out["standing"] = self.standing()
            out["closest"] = self.closest()
            out["winners"] = self.winners()
        return out

    def _shown(self, item: dict[str, Any]) -> dict[str, Any]:
        """An item as a screen sees it. Where it lies is sent only once the race is on."""
        if self.stage == "intro":
            return {"id": item["id"], "n": item["n"]}
        return {"id": item["id"], "n": item["n"], "x": item["x"], "y": item["y"]}

    def private(self, agent: str, now: float) -> dict[str, Any]:
        return {
            "frozen": self.stage == "play" and self.frozen_left(agent, now) > 0,
            "frozen_left": round(self.frozen_left(agent, now), 2),
            "mine": self.counts().get(agent, 0),
        }
