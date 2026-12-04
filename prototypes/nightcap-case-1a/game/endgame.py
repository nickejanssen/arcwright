"""Last Call, the Verdict, the postmortem lines and the survey.

Pure rules, no clock of their own and no web. The theory check and the winner
rule are the engine's own pure functions, called once when every report is
locked (D-125, D-152); nothing here decides who won by hand and nothing asks a
model for anything. Case text only ever passes through as data: every written
line in ``content/`` is generic.
"""

from __future__ import annotations

import json
import random
from collections.abc import Sequence
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any

from engine.case.authored.models import AuthoredCase, AuthoredSlot, split_account
from engine.case.authored.theory import TheoryCheck, check_theories
from engine.session.winner import decide_winners
from game.case import LoadedCase
from game.rounds import Detective


def account_parts(case: AuthoredCase) -> list[tuple[str, str | None]]:
    """The account as ``(text, None)`` and ``("", slot_id)`` parts. A case with no
    written account gets one built from its slot labels."""
    if case.account:
        return split_account(case.account)
    parts: list[tuple[str, str | None]] = []
    for i, slot in enumerate(case.solution):
        parts.append((f"{'' if i == 0 else '. '}{slot.label}: ", None))
        parts.append(("", slot.slot_id))
    parts.append((".", None))
    return parts


def accepted_label(case: AuthoredCase, slot: AuthoredSlot) -> str:
    """The first accepted answer for a slot, as the words a player would read."""
    value = slot.accepted[0].value
    if slot.kind == "cast":
        return next((c.display_name for c in case.cast if c.cast_id == value), value)
    return next((c.label for c in case.concepts if c.concept_id == value), value)


# --- Last Call -------------------------------------------------------------


@dataclass
class Report:
    answers: dict[str, str] = field(default_factory=dict)
    exhibit: str = ""
    locked: bool = False
    auto: bool = False  # locked by the clock, not by the player
    changes: int = 0  # answers replaced after being set
    locked_at: float = 0.0


class LastCall:
    """Every detective builds a private report, then locks it. Nothing about right
    or wrong is known here until the verdict is worked out from the locked ones."""

    def __init__(
        self,
        loaded: LoadedCase,
        detectives: Sequence[Detective],
        now: float,
        seconds: float,
        ten_left: float,
    ) -> None:
        self.loaded = loaded
        self.started = now
        self.total = seconds
        self.deadline = now + seconds
        self.ten_left = ten_left
        self.reports = {d.pid: Report() for d in detectives}
        self.order: list[str] = []  # pids, in the order they locked by hand

    @property
    def slots(self) -> list[AuthoredSlot]:
        return list(self.loaded.case.solution)

    def left(self, now: float) -> float:
        return max(0.0, self.deadline - now)

    def options(self, d: Detective, slot: AuthoredSlot) -> list[dict[str, str]]:
        """What this detective may put in a blank. Every nameable character, equal
        buttons; or every concept this detective holds, true or misleading."""
        case = self.loaded.case
        if slot.kind == "cast":
            named = sorted(
                (c for c in case.cast if c.nameable), key=lambda c: c.display_name
            )
            return [
                {"v": c.cast_id, "label": c.display_name, "text": ""} for c in named
            ]
        held = sorted(
            (c for c in case.concepts if c.concept_id in d.concepts),
            key=lambda c: c.label,
        )
        return [{"v": c.concept_id, "label": c.label, "text": c.text} for c in held]

    def complete(self, pid: str) -> bool:
        answers = self.reports[pid].answers
        return all(s.slot_id in answers for s in self.slots)

    def set_answer(self, d: Detective, slot_id: str, value: str) -> str | None:
        report = self.reports[d.pid]
        if report.locked:
            return "Your report is locked."
        slot = next((s for s in self.slots if s.slot_id == slot_id), None)
        if slot is None:
            return "That blank is not in the report."
        if value == "":
            report.answers.pop(slot_id, None)
            return None
        if value not in {o["v"] for o in self.options(d, slot)}:
            return "You cannot put that there."
        if slot_id in report.answers and report.answers[slot_id] != value:
            report.changes += 1
        report.answers[slot_id] = value
        return None

    def set_exhibit(self, d: Detective, opportunity_id: str) -> str | None:
        report = self.reports[d.pid]
        if report.locked:
            return "Your report is locked."
        if opportunity_id == "":
            report.exhibit = ""
            return None
        if not any(f.opportunity_id == opportunity_id for f in d.findings):
            return "You do not hold that finding."
        report.exhibit = opportunity_id
        return None

    def lock(self, d: Detective, now: float) -> str | None:
        report = self.reports[d.pid]
        if report.locked:
            return None
        if not self.complete(d.pid):
            return "Fill every blank first."
        if d.findings and not report.exhibit:
            return "Pick your Exhibit A first."
        report.locked, report.locked_at = True, now
        self.order.append(d.pid)
        return None

    def all_locked(self) -> bool:
        return all(r.locked for r in self.reports.values())

    def time_up(self, now: float) -> bool:
        return now >= self.deadline

    def expire(self, now: float) -> None:
        """Time is up (or the host moved on). A complete draft locks as it stands
        (D-125); an incomplete one locks as it stands too, and cannot solve it."""
        for report in self.reports.values():
            if not report.locked:
                report.locked, report.auto, report.locked_at = True, True, now

    def theories(self) -> dict[str, dict[str, str]]:
        return {pid: dict(r.answers) for pid, r in self.reports.items()}


# --- the Verdict -----------------------------------------------------------


@dataclass(frozen=True)
class Verdict:
    checks: dict[str, TheoryCheck]
    solvers: tuple[str, ...]
    winners: tuple[str, ...]
    decided_by: str


def decide_verdict(
    loaded: LoadedCase,
    theories: dict[str, dict[str, str]],
    standings: Sequence[Sequence[Sequence[str]]],
) -> Verdict:
    """Who solved it, and who wins, by the engine's own two pure functions. The
    standings are every finished run in order, the final race included like any
    other run (D-152); nothing about speed is an input."""
    checks = check_theories(loaded.case.solution, theories)
    solvers = tuple(sorted(pid for pid, c in checks.items() if c.solved))
    result = decide_winners(solvers, standings)
    return Verdict(checks, solvers, result.winners, result.decided_by)


# --- the postmortem --------------------------------------------------------


def _unique_top(values: dict[str, int], at_least: int = 1) -> str:
    """The one pid with the strictly highest value, or "" when level or too low."""
    if not values:
        return ""
    top = max(values.values())
    leaders = [p for p, v in values.items() if v == top]
    return leaders[0] if len(leaders) == 1 and top >= at_least else ""


def postmortem_signals(
    detectives: Sequence[Detective],
    obs: dict[str, Any],
    report: LastCall,
    verdict: Verdict,
    case: AuthoredCase,
) -> dict[str, list[str]]:
    """Which true statements the game can make about each detective, from what it
    saw them do. A statement is listed only when its observation exists."""
    pids = [d.pid for d in detectives]
    out: dict[str, list[str]] = {pid: [] for pid in pids}

    def add(pid: str, key: str) -> None:
        if pid in out:
            out[pid].append(key)

    cast_slot = next((s for s in case.solution if s.kind == "cast"), None)
    for pid, check in verdict.checks.items():
        if check.solved:
            add(pid, "solved")
        elif cast_slot is not None:
            right = dict(check.slots).get(cast_slot.slot_id)
            given = report.reports[pid].answers.get(cast_slot.slot_id)
            if given is not None and right is False:
                add(pid, "wrong_person")

    wits = obs.get("wits")
    if wits:
        sole = (
            wits["winners"][0]
            if len(wits["winners"]) == 1 and wits["tiers"] > 1
            else ""
        )
        if sole:
            add(
                sole,
                "wits_perfect"
                if wits["lives"][sole] >= wits["start_lives"]
                else "wits_winner",
            )
        if len(wits["first_out"]) == 1 and wits["first_out"][0] != sole:
            add(wits["first_out"][0], "wits_first_out")

    search = obs.get("search")
    if search:
        if top := _unique_top(search["counts"]):
            add(top, "search_most")
        for pid, n in search["counts"].items():
            if n == 0 and any(search["counts"].values()):
                add(pid, "search_none")

    alibi = obs.get("alibi")
    if alibi:
        if top := _unique_top(alibi["fooled"]):
            add(top, "alibi_fooled")
        if top := _unique_top(alibi["caught"]):
            add(top, "alibi_caught")
        if any(alibi["fooled"].values()):
            for pid, n in alibi["fooled"].items():
                if n == 0:
                    add(pid, "alibi_unfooled")

    lock = obs.get("lock")
    if lock:
        if lock["opened_by"]:
            add(lock["opened_by"], "lock_opened")
        for pid, n in lock["pins"].items():
            if n == 0:
                add(pid, "lock_none")

    for d in detectives:
        held = len(d.findings)
        shared = sum(1 for f in d.findings if f.shared)
        if held >= 2 and shared == 0:
            add(d.pid, "never_shared")
        if held >= 2 and shared == held:
            add(d.pid, "shared_all")
        if obs.get("unused", {}).get(d.pid, 0) > 0:
            add(d.pid, "unused_looks")

    if top := _unique_top({p: r.changes for p, r in report.reports.items()}, 3):
        add(top, "changed_most")
    for pid, r in report.reports.items():
        if r.auto:
            add(pid, "lock_buzzer")
    if len(report.order) >= 2:
        add(report.order[0], "lock_early")
    return out


def postmortem_lines(
    detectives: Sequence[Detective],
    signals: dict[str, list[str]],
    content: dict[str, Any],
    rng: random.Random,
    label: Any,
) -> dict[str, str]:
    """One line per detective. Each takes the first statement on the priority list
    that is true of them and not already used for someone else; a line is never
    used twice while another true one is free."""
    taken: set[str] = set()
    chosen: dict[str, str] = {}
    order = sorted(detectives, key=lambda d: len(signals.get(d.pid, [])))
    for d in order:
        mine = signals.get(d.pid, [])
        pick = next(
            (k for k in content["priority"] if k in mine and k not in taken), ""
        )
        if pick:
            taken.add(pick)
            template = rng.choice(content["signals"][pick])
        else:
            pool = [t for t in content["fallback"] if t not in chosen.values()]
            template = rng.choice(pool or content["fallback"])
        chosen[d.pid] = template.format(n=label(d.agent))
    return chosen


# --- the survey ------------------------------------------------------------


class Survey:
    """Fixed questions, answered on the phones. Saved locally, one file."""

    def __init__(
        self,
        content: dict[str, Any],
        pids: Sequence[str],
        agent_of: dict[str, str],
        path: Path | None,
        meta: dict[str, Any],
    ) -> None:
        self.questions: list[dict[str, Any]] = []
        for q in content["questions"]:
            self.questions.append({**q, "group": ""})
        for g in content["games"]:
            for gq in content["game_questions"]:
                self.questions.append(
                    {
                        "id": f"{g['id']}_{gq['suffix']}",
                        "kind": gq["kind"],
                        "text": gq["text"].format(game=g["name"]),
                        "low": gq.get("low", ""),
                        "high": gq.get("high", ""),
                        "group": g["name"],
                    }
                )
        change = content["change"]
        self.change = {
            "id": change["id"],
            "kind": "pick",
            "text": change["text"],
            "options": list(change["options"]),
            "group": "",
        }
        self.answers: dict[str, dict[str, int]] = {pid: {} for pid in pids}
        self.sent: set[str] = set()
        self.agent_of = agent_of
        self.path = str(path) if path else ""
        self.meta = meta

    def spec(self, qid: str) -> dict[str, Any] | None:
        if qid == self.change["id"]:
            return self.change
        return next((q for q in self.questions if q["id"] == qid), None)

    def answer(self, pid: str, qid: str, value: int) -> str | None:
        q = self.spec(qid)
        if q is None:
            return "That question is not in the survey."
        if pid in self.sent:
            return "Your answers are already sent."
        low, high = {
            "scale": (1, 5),
            "yesno": (0, 1),
            "pick": (0, len(self.change["options"]) - 1),
        }[q["kind"]]
        if not low <= value <= high:
            return "That is not one of the answers."
        self.answers[pid][qid] = value
        return None

    def complete(self, pid: str) -> bool:
        return all(q["id"] in self.answers[pid] for q in self.questions)

    def submit(self, pid: str) -> str | None:
        if not self.complete(pid):
            return "need"
        self.sent.add(pid)
        self.save()
        return None

    def all_sent(self) -> bool:
        return len(self.sent) == len(self.answers)

    def save(self) -> None:
        """Local and git-ignored. Holds agent letters and answers, never case text."""
        if not self.path:
            return
        target = Path(self.path)
        body = {
            **self.meta,
            "saved": datetime.now().isoformat(timespec="seconds"),
            "players": len(self.answers),
            "answers": {
                self.agent_of[pid]: {**a, "sent": pid in self.sent}
                for pid, a in self.answers.items()
            },
        }
        target.parent.mkdir(parents=True, exist_ok=True)
        tmp = target.with_suffix(".tmp")
        tmp.write_text(json.dumps(body, indent=2), encoding="utf-8")
        tmp.replace(target)
