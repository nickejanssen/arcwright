"""A clock the game reads, so tests can move time by hand."""

from __future__ import annotations

import time


class RealClock:
    def now(self) -> float:
        return time.monotonic()


class ResumedClock:
    """The real clock, carried on from where a saved game left off. The time the
    program was stopped does not count: every deadline in the game keeps its
    distance from "now"."""

    def __init__(self, saved_now: float) -> None:
        self.offset = saved_now - time.monotonic()

    def now(self) -> float:
        return time.monotonic() + self.offset


class FakeClock:
    def __init__(self, start: float = 1000.0) -> None:
        self.t = start

    def now(self) -> float:
        return self.t

    def advance(self, seconds: float) -> None:
        self.t += seconds
