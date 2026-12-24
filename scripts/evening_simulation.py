"""Play whole case 1a evenings with pretend players and write a readable report.

    python scripts/arcwright.py evening
    python scripts/evening_simulation.py --out evening-report.md

The committed invented case is used unless ``--private-case`` is given. A report
on the private case holds seats, player types and counts only: no name, answer
or clue wording reaches the screen or a file (D-153). The run exits 1 if any
screen or event showed a player something private to someone else.

Everything here is simulated. It is not a playtest and never counts as one.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import logging
import os
import sys
import tempfile
import time
import warnings
from collections.abc import Iterator
from concurrent.futures import ProcessPoolExecutor
from contextlib import contextmanager
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
os.environ.setdefault("LITELLM_LOCAL_MODEL_COST_MAP", "True")

from scripts import evening_driver as driver  # noqa: E402

# Every player count and every player type, with sharing against hiding.
TABLES = (
    ("shares", "hides"),
    ("gamer", "idle"),
    ("hides", "shares", "gamer"),
    ("shares", "hides", "idle"),
    ("shares", "hides", "gamer", "idle"),
)
# Every way of picking types for each player count, sharing and hiding swapped.
FULL_TABLES = (
    *TABLES,
    ("hides", "shares"),
    ("shares", "hides", "gamer"),
    ("hides", "shares", "idle"),
    ("hides", "shares", "idle", "gamer"),
    ("shares", "gamer"),
    ("hides", "gamer"),
    ("shares", "idle"),
    ("hides", "idle"),
    ("shares", "gamer", "idle"),
    ("hides", "gamer", "idle"),
    ("gamer", "idle", "shares", "hides"),
    ("idle", "gamer", "hides", "shares"),
)
FULL_REPEATS = 5
# A gap in solve rates at or below this is noise: one seat in the default eight.
CLEAR_GAP = 1 / 8


def plan(tables: tuple[tuple[str, ...], ...], repeats: int) -> list[tuple]:
    """(table, mode, seed). A table with no detective cannot play a solved
    evening, so it is left out of that mode."""
    return [
        (table, mode, seed)
        for seed in range(1, repeats + 1)
        for table in tables
        for mode in driver.MODES
        if mode != "solved" or set(table) & set(driver.DETECTIVES)
    ]


@contextmanager
def _quiet(private: bool) -> Iterator[None]:
    """Engine warnings are noise here, and on the private case a log line can
    quote it."""
    before = logging.root.manager.disable
    logging.disable(logging.CRITICAL if private else logging.WARNING)
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            yield
    finally:
        logging.disable(before)


def _one(job: tuple[str, tuple[str, ...], str, int, bool]) -> dict[str, Any]:
    case_path, table, mode, seed, private = job
    try:
        # The selector loop runs the in-memory database faster on Windows.
        with _quiet(private):
            with asyncio.Runner(loop_factory=asyncio.SelectorEventLoop) as runner:
                return runner.run(
                    driver.play_evening(Path(case_path), table, mode, seed)
                )
    except Exception as error:
        # An error message can quote the case too.
        detail = "" if private else f": {error}"
        return {
            "players": len(table),
            "lineup": list(table),
            "mode": mode,
            "failed": type(error).__name__ + detail,
        }


def run(
    case_path: Path,
    jobs: list[tuple],
    *,
    private: bool,
    workers: int,
) -> list[dict[str, Any]]:
    work = [(str(case_path), *job, private) for job in jobs]
    if workers <= 1:
        return [_one(item) for item in work]
    with ProcessPoolExecutor(max_workers=workers) as pool:
        return list(pool.map(_one, work))


def _minutes(seconds: float) -> str:
    whole = int(round(seconds))
    return f"{whole // 60}:{whole % 60:02d}"


def _table_name(evening: dict[str, Any]) -> str:
    return ", ".join(evening["lineup"])


def _verdict(hidden: dict[str, float], shared: dict[str, float]) -> str:
    """Whether hiding or sharing solved the case more often. A gap of one seat in
    eight or less is noise, whatever the number of seats."""
    if not hidden["seats"] or not shared["seats"]:
        return "Not measured: no evening had both at the table."
    gap = hidden["solved"] / hidden["seats"] - shared["solved"] / shared["seats"]
    if abs(gap) <= CLEAR_GAP:
        return "No clear difference at solving the case."
    better, worse = ("Hiding", "sharing") if gap > 0 else ("Sharing", "hiding")
    return f"{better} beat {worse} at solving the case."


def summarize(evenings: list[dict[str, Any]]) -> dict[str, Any]:
    finished = [e for e in evenings if "failed" not in e]
    leaks: dict[str, int] = {}
    for evening in finished:
        for what, count in evening["leaks"].items():
            leaks[what] = leaks.get(what, 0) + count
    seats = [(e, s) for e in finished for s in e["seats"]]
    waits = sorted(
        seats, key=lambda pair: pair[1]["longest_wait_seconds"], reverse=True
    )
    both = [e for e in finished if {"shares", "hides"} <= set(e["lineup"])]
    contest: dict[str, dict[str, float]] = {}
    for kind in driver.DETECTIVES:
        # An unsolved evening files wrong answers on purpose, so it says nothing
        # about who could solve or win.
        rows = [s for e in both if e["mode"] != "unsolved" for s in e["seats"]]
        rows = [s for s in rows if s["type"] == kind]
        held = [s for e in both for s in e["seats"] if s["type"] == kind]
        contest[kind] = {
            "seats": len(rows),
            "solved": sum(s["solved"] for s in rows),
            "won": sum(s["won"] for s in rows),
            "findings": round(
                sum(s["findings_held"] for s in held) / max(1, len(held)), 1
            ),
        }
    hiders = [s for e in both for s in e["seats"] if s["type"] == "hides"]
    winners: dict[str, int] = {}
    reasons: dict[str, int] = {}
    for evening in finished:
        why = _why(evening)
        reasons[why] = reasons.get(why, 0) + 1
        for seat in evening["seats"]:
            if seat["won"]:
                winners[seat["type"]] = winners.get(seat["type"], 0) + 1
    worst = waits[0] if waits else None
    shared, hidden = contest["shares"], contest["hides"]
    verdict = _verdict(hidden, shared)
    return {
        "simulated": True,
        "counts_as_playtest": False,
        "evenings": len(evenings),
        "failed": len(evenings) - len(finished),
        "leaks": leaks,
        "longest_wait": None
        if worst is None
        else {
            "seconds": worst[1]["longest_wait_seconds"],
            "type": worst[1]["type"],
            "players": worst[0]["players"],
            "mode": worst[0]["mode"],
            "where": worst[1]["longest_wait_at"],
        },
        "hoarding": {
            "verdict": verdict,
            **contest,
            "leads_hiders_followed": sum(s["leads_followed"] for s in hiders),
            "leads_that_paid": sum(s["leads_that_paid"] for s in hiders),
        },
        "winners_by_type": winners,
        "decided_by": reasons,
    }


REASONS = {
    "no_solver": "nobody solved it",
    "only_solver": "only one player solved it",
    "duel": "several solved it; one won sudden death",
    "duel_shared": "several solved it; sudden death was level",
    "duel_unavailable": "sudden death could not be played",
    "closest": "nobody solved it; one player got most cards",
    "closest_tie": "nobody solved it; level on cards",
    "solver_tie": "several solved it; sudden death pending",
    "mini_game_wins": "most mini-games won",
    "mini_game_placings": "best mini-game placings",
    "shared": "shared",
}


def _why(evening: dict[str, Any]) -> str:
    """The reason for the result in words. Sudden death follows two different
    ties: between solvers, or on cards when nobody solved it."""
    decided = evening["decided_by"]
    if decided.startswith("duel") and evening["ending"] == "unsolved":
        return "nobody solved it; level on cards, then sudden death"
    return REASONS.get(decided, decided)


def markdown(evenings: list[dict[str, Any]], *, private: bool) -> str:
    total = summarize(evenings)
    lines = [
        "# Robot evening report (SIMULATED, NOT A PLAYTEST)",
        "",
        "Pretend players ran the real engine with a robot-moved clock. Nothing here",
        "says whether the game is fun, funny, readable or a good length with people.",
        "",
        f"Case: {'private (seats and counts only)' if private else 'invented'}. "
        f"Evenings: {total['evenings']}, failed to finish: {total['failed']}. "
        f"Private leaks: {sum(total['leaks'].values())}.",
        "",
        "## What stands out",
        "",
    ]
    wait = total["longest_wait"]
    if wait:
        lines.append(
            f"- **Longest wait with nothing to do:** {_minutes(wait['seconds'])} "
            f"({TYPE(wait['type'])}, {wait['players']} players, {wait['where']}). "
            "Fixed clocks only, so real waits are at least this long."
        )
    hoard = total["hoarding"]
    hid, shared = hoard["hides"], hoard["shares"]
    stuck = [
        beat
        for evening in evenings
        for seat in evening.get("seats", [])
        for beat in seat["rounds_with_nothing_to_spend"]
    ]
    rounds = {beat: stuck.count(beat) for beat in sorted(set(stuck))}
    seated = sum(len(evening.get("seats", [])) for evening in evenings)
    lines += [
        "- **Rounds a player had nothing to investigate:** "
        + (
            ", ".join(
                f"{beat} ({count} of {seated} seats)" for beat, count in rounds.items()
            )
            or "none"
        )
        + (". Those players wait for the others." if rounds else ".")
        + (
            ""
            if private or not rounds
            else " Expected in the invented case, whose last round offers only "
            "the places of the round before."
        ),
        f"- **Did hoarding pay?** {hoard['verdict']} Solved: hiders "
        f"{hid['solved']} of {hid['seats']}, sharers {shared['solved']} of "
        f"{shared['seats']}. Findings held on average: hiders {hid['findings']}, "
        f"sharers {shared['findings']}. Wins: hiders {hid['won']}, sharers "
        f"{shared['won']}; when both solve, sudden death picks the winner and "
        "sharing cannot change it, so a small gap there is luck.",
        f"- Hiders looked where a sharer had shown something "
        f"{hoard['leads_hiders_followed']} times; "
        f"{hoard['leads_that_paid']} of those gave them something the answer needs. "
        "A rule read in the code on 2026-12-24, not measured by this run: showing "
        "a find pays the sharer nothing, so it can only help rivals.",
        "- **Winners by type:** "
        + (
            ", ".join(
                f"{TYPE(kind)} {count}"
                for kind, count in sorted(total["winners_by_type"].items())
            )
            or "nobody"
        )
        + ".",
        "- **How evenings were decided:** "
        + ", ".join(
            f"{reason} ({count})"
            for reason, count in sorted(total["decided_by"].items())
        )
        + ".",
        "",
        "## Private fields",
        "",
    ]
    if total["leaks"]:
        lines.append("**FAILED.** Something private reached the wrong place:")
        lines += [f"- {what} ({count} times)" for what, count in total["leaks"].items()]
    else:
        lines.append(
            "None seen: no screen, phone view or event showed one player another's "
            "clue text, unshared finding, draft theory or sealed score."
        )
    lines += [
        "",
        "## Evenings",
        "",
        "All clocks: every phase run to its limit, the longest it lasts if nobody",
        "taps ready (steps the host moves on count nothing). Fixed clocks: only the",
        "narration, the games and other time nobody can skip. Both columns use the",
        "robots' game and contest speed, not a person's.",
        "",
        "| # | Table | Kind | Ending | Winner (seat) | Why | All clocks | Fixed clocks |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for number, evening in enumerate(evenings, start=1):
        if "failed" in evening:
            lines.append(
                f"| {number} | {_table_name(evening)} | {evening['mode']} | "
                f"**did not finish** ({evening['failed']}) | | | | |"
            )
            continue
        lines.append(
            f"| {number} | {_table_name(evening)} | {evening['mode']} | "
            f"{evening['ending']} | "
            f"{', '.join(map(str, evening['winners'])) or 'nobody'} | "
            f"{_why(evening)} | "
            f"{_minutes(evening['seconds_all_clocks'])} | "
            f"{_minutes(evening['seconds_fixed_clocks'])} |"
        )
    lines += [
        "",
        "## Players",
        "",
        "Longest wait counts fixed clocks only. Looks are places investigated.",
        "Sleuths are the looks a player can spend: won in mini-games, and unspent.",
        "",
        "| # | Seat | Type | Longest wait | Looks | Held | Shared | Game moves | Games won | Sleuths won/left | Cards right | Result |",
        "|---|---|---|---|---|---|---|---|---|---|---|---|",
    ]
    for number, evening in enumerate(evenings, start=1):
        for seat in evening.get("seats", []):
            result = (
                "won"
                if seat["won"]
                else "solved, lost"
                if seat["solved"]
                else "filed, missed"
                if seat["filed"]
                else "filed nothing"
            )
            lines.append(
                f"| {number} | {seat['seat']} | {seat['type']} | "
                f"{_minutes(seat['longest_wait_seconds'])} | {seat['looks']} | "
                f"{seat['findings_held']} | {seat['looks_shared']} | "
                f"{seat['mini_game_moves']} | {seat['mini_game_wins']} | "
                f"{seat['sleuths_won']}/{seat['sleuths_left']} | "
                f"{seat['cards_right']} | {result} |"
            )
    example = next((e for e in evenings if "phase_seconds" in e), None)
    if example:
        lines += [
            "",
            f"## Phase times (evening 1 of the list: {_table_name(example)})",
            "",
            "Each phase run to its authored clock. Players can end investigations,",
            "rules screens and results early by tapping ready.",
            "",
            "| Beat | Phase | Time |",
            "|---|---|---|",
        ]
        lines += [
            f"| {beat} | {phase} | "
            f"{_minutes(seconds) if seconds else 'until the host moves on'} |"
            for beat, phase, seconds in example["phase_seconds"]
        ]
    lines += [
        "",
        "## How the pretend players behave (assumptions, not findings)",
        "",
        "- **shares** shows every find; **hides** shows none. Both look first where",
        "  another player has shown something, then anywhere.",
        "- **gamer** always does best at mini-games, looks at random and guesses",
        "  every answer. **idle** never touches the phone.",
        "- **solved** evenings: shares and hides go straight for what the answer",
        "  needs. **unsolved**: every filed answer is wrong. **natural**: they look",
        "  at random (leads first) and file what they can prove.",
        "- Not exercised: the web routes, event delivery to real phones, screens,",
        "  sound, questions shown to characters, tutorial taps, Try again.",
        "- Game and contest times are the robots' pace, not a person's.",
        "- Each run differs a little: free looks and ties are drawn per session.",
        "",
    ]
    return "\n".join(lines)


def TYPE(kind: str) -> str:
    return driver.TYPE_LABELS[kind]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument(
        "--private-case",
        nargs="?",
        const="",
        metavar="FILE",
        help="Use the private case (default: the arc's own case file)",
    )
    parser.add_argument(
        "--full",
        action="store_true",
        help=f"Every table, {FULL_REPEATS} times each (much slower)",
    )
    parser.add_argument("--workers", type=int, default=min(4, os.cpu_count() or 1))
    parser.add_argument("--out", type=Path, help="Write the report to this file")
    parser.add_argument("--json", action="store_true", help="Report as JSON")
    options = parser.parse_args(argv)
    private = options.private_case is not None

    started = time.monotonic()
    with tempfile.TemporaryDirectory() as directory:
        if not private:
            case_path = driver.invented_case(Path(directory))
        else:
            case_path = Path(
                options.private_case
                or ROOT / driver.load_arc_definition(driver.ARC_ID).case_file
            ).resolve()
            if not case_path.is_file():
                print("The private case file is not on this PC.", file=sys.stderr)
                return 2
        jobs = plan(
            FULL_TABLES if options.full else TABLES,
            FULL_REPEATS if options.full else 1,
        )
        evenings = run(case_path, jobs, private=private, workers=options.workers)

    summary = summarize(evenings)
    if options.json:
        report = json.dumps({**summary, "results": evenings}, indent=2)
    else:
        report = markdown(evenings, private=private)
    if options.out:
        options.out.write_text(report + "\n", encoding="utf-8")
        print(f"Report written to {options.out}")
    else:
        print(report)
    print(
        f"{len(evenings)} simulated evenings in {time.monotonic() - started:.0f}s. "
        f"Failed: {summary['failed']}. Leaks: {sum(summary['leaks'].values())}.",
        file=sys.stderr,
    )
    return 1 if summary["failed"] or summary["leaks"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
