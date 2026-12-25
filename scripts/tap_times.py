"""How long the taps of one mini-game took, from the engine's log (AW-457).

    py scripts/tap_times.py [--log PATH] [--run RUN_ID]

Reads the ``timed_submission`` lines the engine writes for games that judge by
the phone's own time. It takes the newest game in the log unless ``--run`` names
one, and looks in earlier launches' logs if this one has none. It exits 1 when fewer than 95 in 100 taps, refused ones included, reached
the engine in time to be judged at the player's own moment.
"""

from __future__ import annotations

import argparse
import re
import sys
from collections import Counter
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.host_supervisor import OLD_LOGS, old_log  # noqa: E402

DEFAULT_LOG = ROOT / ".host-game" / "engine.log"
EVENT = "timed_submission"
ALLOWED_MS = 600
"""Lock Race's ``max_lag_ms``: a tap later than this is judged at a later moment."""
AHEAD_MS = 1000
"""The engine's skew allowance: a phone clock further ahead is pulled back."""

_ANSI = re.compile(r"\x1b\[[0-9;]*m")
_FIELD = re.compile(r"(\w+)=(\'[^\']*\'|\"[^\"]*\"|\S+)")


@dataclass(frozen=True)
class Tap:
    run: str
    submission: str
    at: int
    door: int
    held: int
    decided: int
    result: str


def fields(line: str) -> dict[str, str]:
    """The ``name=value`` pairs of one engine log line, without its colours."""
    pairs = _FIELD.findall(_ANSI.sub("", line))
    return {name: value.strip("'\"") for name, value in pairs}


def read_taps(lines: Iterable[str]) -> list[Tap]:
    """Every timed line, in order. A tap sent twice counts once, by its first
    answer; a try the engine could not finish is replaced by the next."""
    taps: dict[tuple[str, str], Tap] = {}
    for line in lines:
        if EVENT not in line:
            continue
        found = fields(line)
        try:
            tap = Tap(
                run=found["run"],
                submission=found["submission"],
                at=int(found["at_ms"]),
                door=int(found["door_ms"]),
                held=int(found["held_ms"]),
                decided=int(found["decided_ms"]),
                result=found["result"],
            )
        except (KeyError, ValueError):
            continue
        key = (tap.run, tap.submission)
        if key not in taps or taps[key].result == "error":
            taps[key] = tap
    return list(taps.values())


def percentile(values: list[int], share: float) -> int:
    ordered = sorted(values)
    return ordered[min(len(ordered) - 1, int(share * len(ordered)))]


def report(taps: list[Tap], allowed: int) -> tuple[str, bool]:
    steps = {
        "tap to engine": [t.door - t.at for t in taps],
        "wait for turn": [t.held - t.door for t in taps],
        "decide": [t.decided - t.held for t in taps],
        "all": [t.decided - t.at for t in taps],
    }
    lines = [
        f"Game {taps[0].run}: {len(taps)} taps",
        f"{'ms':<15}{'middle':>8}{'95th':>8}{'worst':>8}",
    ]
    for name, values in steps.items():
        lines.append(
            f"{name:<15}{percentile(values, 0.5):>8}"
            f"{percentile(values, 0.95):>8}{max(values):>8}"
        )
    delays = steps["tap to engine"]
    late = sum(d > allowed for d in delays)
    ahead = sum(d < -AHEAD_MS for d in delays)
    own = len(taps) - late - ahead
    share = 100 * own / len(taps)
    lines.append(
        f"In time to be judged at the player's own moment: {own} ({share:.1f}%)"
    )
    lines.append(f"Over {allowed} ms late: {late}")
    lines.append(f"Phone clock over {AHEAD_MS} ms ahead: {ahead}")
    refused = Counter(t.result for t in taps if t.result != "accepted")
    lines.append(f"Refused: {sum(refused.values())}")
    lines.extend(f"  {count} x {reason}" for reason, count in refused.most_common())
    good = share >= 95
    lines.append("Result: " + ("GOOD" if good else "NOT GOOD ENOUGH"))
    return "\n".join(lines), good


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="How long a game's taps took.")
    parser.add_argument("--log", type=Path, help="only this log")
    parser.add_argument("--run", help="a game's run id; the newest if left out")
    parser.add_argument("--allowed", type=int, default=ALLOWED_MS)
    args = parser.parse_args(argv)
    logs = [args.log or DEFAULT_LOG]
    if not args.log:  # the launcher starts a new log each time: look back too
        logs += [old_log(DEFAULT_LOG, n) for n in range(1, OLD_LOGS + 1)]
    logs = [path for path in logs if path.exists()]
    if not logs:
        where = args.log or DEFAULT_LOG
        print(f"No log at {where}. Play a Lock Race first.", file=sys.stderr)
        return 2
    taps: list[Tap] = []
    for path in logs:  # newest first: stop at the first that has the game
        with path.open(encoding="utf-8", errors="replace") as log:
            found = read_taps(log)
        run = args.run or (found[-1].run if found else None)
        taps = [t for t in found if t.run == run]
        if taps:
            break
    if not taps:
        print("No timed taps in that log. Play a Lock Race first.", file=sys.stderr)
        return 2
    text, good = report(taps, args.allowed)
    print(text)
    return 0 if good else 1


if __name__ == "__main__":
    raise SystemExit(main())
