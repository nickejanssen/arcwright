"""Read the case through the engine's own reader. Never prints case text.

The converted case holds the solution, so it lives in a git-ignored folder and
this module refuses any real case file that git would track.
"""

from __future__ import annotations

import json
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from engine.case.authored.loader import check_authored_case_file
from engine.case.authored.models import AuthoredCase, AuthoredOpportunity
from engine.case.authored.rules import CaseCheck, check_case

REPO = Path(__file__).resolve().parents[3]
CASE_REL = Path("nightcap/cases/local/agency-race-1a.json")
DEMO_FIXTURE = REPO / "engine/tests/fixtures/authored_case/valid_case.json"
ROUNDS = ("round_1", "round_2", "round_3", "round_4")
FOLDED_ROUNDS = ("round_1", "round_2", "round_3")


class CaseUnavailable(Exception):
    """The case cannot be used. The message never holds case text."""


@dataclass
class LoadedCase:
    case: AuthoredCase
    source: str  # "local" or "demo"
    check: CaseCheck  # the fairness check on the three-round plan
    folded: bool  # round 4's looks were folded into round 3

    def subjects_in(self, beat: str) -> list[Any]:
        ids = {o.subject_id for o in self.case.opportunities if beat in o.beats}
        return [s for s in self.case.subjects if s.subject_id in ids]

    def opportunities(self, beat: str, subject_id: str) -> list[AuthoredOpportunity]:
        return [
            o
            for o in self.case.opportunities
            if beat in o.beats and o.subject_id == subject_id
        ]

    def opportunity(self, opportunity_id: str) -> AuthoredOpportunity | None:
        for o in self.case.opportunities:
            if o.opportunity_id == opportunity_id:
                return o
        return None


def _git(*args: str, cwd: Path) -> str:
    try:
        done = subprocess.run(
            ["git", *args], cwd=cwd, capture_output=True, text=True, check=False
        )
    except OSError:
        return ""
    return done.stdout.strip() if done.returncode == 0 else ""


def find_local_case() -> Path | None:
    """The case in this checkout, or in the main checkout when this is a worktree."""
    candidates = [REPO / CASE_REL]
    common = _git("rev-parse", "--git-common-dir", cwd=REPO)
    if common:
        main_root = (REPO / common).resolve().parent
        candidates.append(main_root / CASE_REL)
    for path in candidates:
        if path.is_file():
            return path
    return None


def git_ignores(path: Path) -> bool:
    """True when git reports the file as ignored, so it can never be committed."""
    cwd = path.parent
    top = _git("rev-parse", "--show-toplevel", cwd=cwd)
    if not top:
        return False
    done = subprocess.run(
        ["git", "check-ignore", "-q", str(path)],
        cwd=top,
        capture_output=True,
        check=False,
    )
    return done.returncode == 0


def _fold(case: AuthoredCase) -> tuple[AuthoredCase, bool]:
    """Offer round 4's looks in round 3, so three rounds cover the case."""
    folded = False
    opportunities = []
    for o in case.opportunities:
        beats = list(o.beats)
        if "round_4" in beats:
            folded = True
            beats = [b for b in beats if b != "round_4"]
            if "round_3" not in beats:
                beats.append("round_3")
        opportunities.append(o.model_copy(update={"beats": beats}))
    return case.model_copy(update={"opportunities": opportunities}), folded


def _demo_path(tmp: Path) -> Path:
    """The engine's invented test case, with its beats renamed to the arc's."""
    fixture = json.loads(DEMO_FIXTURE.read_text(encoding="utf-8"))
    mapped = dict(zip(("beat_one", "beat_two", "beat_three"), ROUNDS[:3], strict=True))
    for o in fixture["opportunities"]:
        o["beats"] = [mapped[b] for b in o["beats"]]
    fixture["account"] = (
        "It was {slot_who} who took it, and it was done this way: {slot_how}."
    )
    tmp.mkdir(parents=True, exist_ok=True)
    path = tmp / "demo-case.json"
    path.write_text(json.dumps(fixture), encoding="utf-8")
    return path


def load_case(
    *, demo: bool = False, path: Path | None = None, scratch: Path | None = None
) -> LoadedCase:
    if demo:
        source = "demo"
        target = _demo_path(scratch or REPO / "prototypes/nightcap-case-1a/runs/tmp")
    else:
        source = "local"
        target = path or find_local_case()
        if target is None:
            raise CaseUnavailable(
                f"The case file {CASE_REL.as_posix()} was not found in this checkout "
                "or the main checkout. Use --demo to play the invented test case."
            )
        if not git_ignores(target):
            raise CaseUnavailable(
                "Refusing to load a case file that git would track. "
                "It must sit in a git-ignored folder."
            )
    case, check = check_authored_case_file(target, beat_order=ROUNDS, budget=_budget())
    if case is None:
        raise CaseUnavailable(f"The case file is malformed ({check.outcomes[0].name}).")
    folded_case, folded = _fold(case)
    folded_check = check_three_rounds(folded_case)
    return LoadedCase(folded_case, source, folded_check, folded)


def _budget() -> int:
    settings = json.loads(
        (Path(__file__).resolve().parents[1] / "content/settings.json").read_text(
            encoding="utf-8"
        )
    )
    return int(settings["choice_budget"])


def check_three_rounds(case: AuthoredCase) -> CaseCheck:
    return check_case(case, beat_order=FOLDED_ROUNDS, budget=_budget())


def shape(loaded: LoadedCase) -> list[str]:
    """Counts only. No ids, labels or text."""
    case = loaded.case
    lines = [
        f"source: {loaded.source}",
        f"cast {len(case.cast)}, nameable {sum(c.nameable for c in case.cast)}, "
        f"subjects {len(case.subjects)}, concepts {len(case.concepts)}, "
        f"opportunities {len(case.opportunities)}, opening lines {len(case.opening)}",
        f"supported players: {list(case.supported_participant_counts)}",
        f"round 4 folded into round 3: {loaded.folded}",
    ]
    for beat in FOLDED_ROUNDS:
        subjects = loaded.subjects_in(beat)
        opps = [o for o in case.opportunities if beat in o.beats]
        free = sum(1 for o in opps if o.cost == 0)
        gated = sum(1 for o in opps if o.requires)
        lines.append(
            f"{beat}: places {sum(s.kind != 'person' for s in subjects)}, "
            f"people {sum(s.kind == 'person' for s in subjects)}, "
            f"looks {len(opps)} (free {free}, need a finding first {gated})"
        )
    for outcome in loaded.check.outcomes:
        lines.append(
            f"fairness {outcome.rule} {outcome.name}: {outcome.status} "
            f"({outcome.problem_count} problems)"
        )
    lines.append(f"fairness check passed: {loaded.check.passed}")
    return lines
