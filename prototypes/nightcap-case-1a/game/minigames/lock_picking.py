"""Lock Picking, "The Locked Hut": the final race.

A marker sweeps to and fro at one fixed speed, the same on every phone, from the
moment the race starts. A tap in the gold band sets a pin, a tap in the small
centre stripe sets two, a tap outside both drops a pin. The band shrinks with each
pin set. First to the last pin opens the lock. If nobody does within the cap, most
pins wins. The server judges every tap against its own clock when the tap arrives,
using time windows worked out from the marker's fixed schedule, so a phone's
speed cannot change a result. Players here are agent letters. Pure rules: the
caller passes the time in.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any


class LockPicking:
    def __init__(self, agents: Sequence[str], cfg: dict[str, Any]) -> None:
        self.cfg = cfg
        self.agents = list(agents)
        self.pins = {a: 0 for a in self.agents}
        self.stage = "intro"
        self.deadline = 0.0
        self.t0 = 0.0
        self.last_tap: dict[str, float] = {}
        self.opened_by = ""
        self.opened_at = 0.0
        self.taps: list[dict[str, Any]] = []
        self.ended_by = ""

    # --- the marker's schedule ----------------------------------------------

    @property
    def needed(self) -> int:
        return int(self.cfg["pins"])

    @property
    def period(self) -> float:
        return float(self.cfg["period_seconds"])

    def position(self, since_start: float) -> float:
        """Where the marker is, 0 to 1 along the track, ``since_start`` seconds
        after the race began. It runs up and down at one constant speed."""
        phase = (since_start % self.period) / self.period
        return 1 - abs(2 * phase - 1)

    def band(self, pins: int) -> float:
        """The width of the gold band, as a fraction of the track, at this many pins."""
        widths = self.cfg["band"]
        return float(widths[min(max(pins, 0), len(widths) - 1)])

    def windows(self, pins: int) -> list[tuple[float, float, int]]:
        """The seconds, within one sweep up and down, when a tap lands in gold
        (worth one pin) or in the centre stripe (worth two). Judging uses these."""
        half = self.period / 2
        out = []
        for width, worth in ((self.band(pins), 1), (float(self.cfg["stripe"]), 2)):
            lo, hi = (0.5 - width / 2) * half, (0.5 + width / 2) * half
            out.append((lo, hi, worth))
            out.append((self.period - hi, self.period - lo, worth))
        return out

    def judge(self, since_start: float, pins: int) -> int:
        """Pins gained by a tap this long after the start: 2, 1, or 0 for a miss."""
        into = since_start % self.period
        worth = 0
        for lo, hi, value in self.windows(pins):
            if lo <= into <= hi:
                worth = max(worth, value)
        return worth

    # --- timing ----------------------------------------------------------

    def start(self, now: float) -> None:
        self.stage = "intro"
        self.deadline = now + float(self.cfg["intro_seconds"])

    def skip(self, now: float) -> None:
        """The host moves a waiting screen on. The countdown is not skippable and
        the race is never cut short."""
        if self.stage in ("intro", "reveal"):
            self.deadline = now
            self.tick(now)

    def tick(self, now: float) -> None:
        for _ in range(4):
            if self.stage == "intro" and now >= self.deadline:
                self.stage = "ready"
                self.deadline = self.deadline + float(self.cfg["countdown_seconds"])
            elif self.stage == "ready" and now >= self.deadline:
                self.stage = "play"
                self.t0 = self.deadline
                self.deadline = self.t0 + float(self.cfg["cap_seconds"])
            elif self.stage == "play" and now >= self.deadline:
                self._finish(now, "cap")
            elif self.stage == "reveal" and now >= self.deadline:
                self.stage = "done"
            else:
                return

    def _finish(self, now: float, why: str) -> None:
        self.ended_by = why
        self.stage = "reveal"
        self.deadline = now + float(self.cfg["reveal_seconds"])

    # --- play ------------------------------------------------------------

    def tap(self, agent: str, now: float) -> dict[str, Any]:
        """One tap, judged on the server's clock when it arrives."""
        self.tick(now)
        if self.stage != "play" or agent not in self.agents:
            return {"result": "late"}
        gap = float(self.cfg["tap_gap_seconds"])
        if agent in self.last_tap and now - self.last_tap[agent] < gap:
            return {"result": "ignored"}
        self.last_tap[agent] = now
        before = self.pins[agent]
        worth = self.judge(now - self.t0, before)
        if worth:
            self.pins[agent] = min(self.needed, before + worth)
            result = "stripe" if worth == 2 else "gold"
        else:
            self.pins[agent] = max(0, before - 1)
            result = "miss"
        self.taps.append(
            {
                "agent": agent,
                "t": now - self.t0,
                "result": result,
                "pins": self.pins[agent],
            }
        )
        if self.pins[agent] >= self.needed:
            self.opened_by = agent
            self.opened_at = now - self.t0
            self._finish(now, "opened")
            return {"result": result, "opened": True, "pins": self.pins[agent]}
        return {"result": result, "pins": self.pins[agent]}

    # --- results ---------------------------------------------------------

    def standing(self) -> list[list[str]]:
        """The one who opened it first, then the rest by pins; equals share a rank."""
        tiers: list[list[str]] = []
        rest = [a for a in self.agents if a != self.opened_by]
        if self.opened_by:
            tiers.append([self.opened_by])
        for n in sorted({self.pins[a] for a in rest}, reverse=True):
            tiers.append([a for a in rest if self.pins[a] == n])
        return tiers

    def winners(self) -> list[str]:
        """The one who opened it, else the most pins (ties share), never zero pins."""
        if self.opened_by:
            return [self.opened_by]
        top = max(self.pins.values(), default=0)
        return [a for a in self.agents if self.pins[a] == top] if top > 0 else []

    # --- what a screen may see ---------------------------------------------

    def public(self, now: float) -> dict[str, Any]:
        out: dict[str, Any] = {
            "stage": self.stage,
            "left": max(0.0, round(self.deadline - now, 2)),
            "pins": dict(self.pins),
            "needed": self.needed,
            "cap": float(self.cfg["cap_seconds"]),
            "opened_by": self.opened_by,
            "ended_by": self.ended_by,
            "period": self.period,
            "t0": round(self.t0, 3),
            "stripe": float(self.cfg["stripe"]),
        }
        if self.stage in ("reveal", "done"):
            out["standing"] = self.standing()
            out["winners"] = self.winners()
        return out

    def private(self, agent: str, now: float) -> dict[str, Any]:
        """What one phone adds: the gold band at its own pin count."""
        return {"band": self.band(self.pins.get(agent, 0))}
