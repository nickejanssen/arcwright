"""What the TV and each phone may see during Last Call and after.

Mixed into ``Game``. The rules that decide this: before every report is locked
nobody sees anybody's answers or whether anything is right; the accepted answers
appear only from The Truth on, and only on the TV; a phone sees its own report
and its own result.
"""

from __future__ import annotations

from typing import Any

from game import endgame
from game.rounds import Detective


class EndgameViews:
    # These come from Game; declared so the mixin reads on its own.
    players: dict[str, Detective]
    cfg: dict[str, Any]
    say: dict[str, Any]
    loaded: Any
    last_call: endgame.LastCall | None
    verdict: endgame.Verdict | None
    survey: endgame.Survey | None
    steps: list[dict[str, Any]]
    step: int
    post_lines: dict[str, str]

    def _label(self, agent: str) -> str:
        raise NotImplementedError

    def _names(self, agents: list[str]) -> str:
        raise NotImplementedError

    def _agent_of(self, pid: str) -> str:
        return self.players[pid].agent

    def _cast_slot(self) -> Any:
        return next((s for s in self.loaded.case.solution if s.kind == "cast"), None)

    def _view_lc_intro(
        self, v: dict[str, Any], me: Detective | None, now: float
    ) -> None:
        v["line"] = self.say["lastcall"]["intro"]
        v["lc"] = {
            "total": float(self.cfg["endgame"]["last_call_seconds"]),
            "slots": [s.label for s in self.loaded.case.solution],
        }

    def _view_lc_build(
        self, v: dict[str, Any], me: Detective | None, now: float
    ) -> None:
        lc = self.last_call
        assert lc is not None
        left = lc.left(now)
        ten = left <= lc.ten_left
        v["line"] = self.say["lastcall"]["ten" if ten else "build"]
        v["lc"] = {
            "total": lc.total,
            "ten": ten,
            "locked": [self._agent_of(p) for p, r in lc.reports.items() if r.locked],
            "slots": [s.label for s in lc.slots],
        }
        if me is None:
            return
        rep = lc.reports[me.pid]
        case = self.loaded.case
        v["lc"].update(
            {
                "slots": [
                    {
                        "id": s.slot_id,
                        "label": s.label,
                        "kind": s.kind,
                        "options": lc.options(me, s),
                    }
                    for s in lc.slots
                ],
                "account": [
                    {"t": text} if slot is None else {"slot": slot}
                    for text, slot in endgame.account_parts(case)
                ],
                "draft": dict(rep.answers),
                "exhibit": rep.exhibit,
                "exhibits": [
                    {
                        "id": f.opportunity_id,
                        "subject": f.subject_label,
                        "label": f.label,
                    }
                    for f in me.findings
                ],
                "locked": rep.locked,
                "complete": lc.complete(me.pid),
            }
        )

    # --- the accused -----------------------------------------------------

    def _accused_row(self, agent: str) -> dict[str, Any]:
        lc = self.last_call
        assert lc is not None
        pid = next(p for p, d in self.players.items() if d.agent == agent)
        rep = lc.reports[pid]
        slot = self._cast_slot()
        case = self.loaded.case
        value = rep.answers.get(slot.slot_id, "") if slot is not None else ""
        name = next((c.display_name for c in case.cast if c.cast_id == value), "")
        replies = self.say["suspect_lines"]
        index = list(self.players).index(pid)
        exhibit = next(
            (
                {"subject": f.subject_label, "label": f.label}
                for f in self.players[pid].findings
                if f.opportunity_id == rep.exhibit
            ),
            None,
        )
        return {
            "agent": agent,
            "accused": name,
            "reply": replies[index % len(replies)] if name else "",
            "exhibit": exhibit,
            "by_clock": rep.auto,
        }

    def _view_lc_accused(
        self, v: dict[str, Any], me: Detective | None, now: float
    ) -> None:
        a = self.say["accused"]
        rows = [
            self._accused_row(s["agent"])
            for s in self.steps[1 : self.step + 1]
            if s["kind"] == "agent"
        ]
        v["acc"] = {"step": self.step, "steps": len(self.steps), "rows": rows}
        if not rows:
            v["line"] = a["intro"]
            return
        row = rows[-1]
        key = "unsure" if row["by_clock"] and not row["accused"] else "line"
        v["line"] = a[key].format(
            name=self._label(row["agent"]), accused=row["accused"] or "nobody"
        )

    # --- the Truth -------------------------------------------------------

    def _view_truth(self, v: dict[str, Any], me: Detective | None, now: float) -> None:
        t = self.say["truth"]
        case = self.loaded.case
        step = self.steps[self.step]
        kind = step["kind"]
        v["truth"] = {
            "kind": kind,
            "n": step.get("i", -1) + 1,
            "of": len(case.closing),
        }
        v["line"] = {
            "open": t["open"],
            "account": t["account"],
            "outro": t["outro"],
        }.get(kind, "")
        if me is not None:
            return  # the Truth is for the TV
        if kind == "account":
            filled = {s.slot_id: endgame.accepted_label(case, s) for s in case.solution}
            v["truth"]["account"] = [
                {"t": text} if slot is None else {"filled": filled[slot]}
                for text, slot in endgame.account_parts(case)
            ]
        elif kind == "close":
            v["truth"]["text"] = case.closing[step["i"]]

    # --- the Verdict -----------------------------------------------------

    def _slot_state(self, pid: str) -> list[dict[str, Any]]:
        assert self.verdict is not None and self.last_call is not None
        case = self.loaded.case
        vs = self.say["verdict"]
        check = dict(self.verdict.checks[pid].slots)
        given = self.last_call.reports[pid].answers
        out = []
        for s in case.solution:
            value = given.get(s.slot_id)
            pool = case.cast if s.kind == "cast" else case.concepts
            ident = "cast_id" if s.kind == "cast" else "concept_id"
            text = "display_name" if s.kind == "cast" else "label"
            shown = next(
                (getattr(o, text) for o in pool if getattr(o, ident) == value), ""
            )
            state = (
                "empty" if value is None else "right" if check[s.slot_id] else "wrong"
            )
            out.append(
                {
                    "label": s.label,
                    "given": shown,
                    "state": state,
                    "word": vs[f"slot_{state}"],
                }
            )
        return out

    def _verdict_public(self) -> dict[str, Any]:
        ver = self.verdict
        assert ver is not None
        vs = self.say["verdict"]
        rows = []
        for pid, check in ver.checks.items():
            right = sum(1 for _, ok in check.slots if ok)
            rows.append(
                {
                    "agent": self._agent_of(pid),
                    "solved": check.solved,
                    "right": right,
                    "of": len(check.slots),
                }
            )
        winners = [self._agent_of(p) for p in ver.winners]
        solvers = [self._agent_of(p) for p in ver.solvers]
        line = vs[ver.decided_by].format(
            names=self._names(winners), solvers=self._names(solvers)
        )
        return {
            "rows": rows,
            "winners": winners,
            "solvers": solvers,
            "decided_by": ver.decided_by,
            "line": line,
        }

    def _view_verdict(
        self, v: dict[str, Any], me: Detective | None, now: float
    ) -> None:
        public = self._verdict_public()
        v["verdict"] = public
        v["line"] = public["line"]
        if me is not None:
            check = self.verdict.checks[me.pid]  # type: ignore[union-attr]
            v["verdict"]["mine"] = {
                "solved": check.solved,
                "slots": self._slot_state(me.pid),
                "won": me.agent in public["winners"],
            }

    # --- the postmortem --------------------------------------------------

    def _view_post(self, v: dict[str, Any], me: Detective | None, now: float) -> None:
        p = self.say["post"]
        shown = [
            {"agent": s["agent"], "line": self.post_lines[self._pid_of(s["agent"])]}
            for s in self.steps[1 : self.step + 1]
            if s["kind"] == "line"
        ]
        kind = self.steps[self.step]["kind"]
        v["post"] = {"step": self.step, "steps": len(self.steps), "rows": shown}
        v["line"] = {"intro": p["intro"], "outro": p["outro"]}.get(kind, "")

    def _pid_of(self, agent: str) -> str:
        return next(pid for pid, d in self.players.items() if d.agent == agent)

    # --- the survey and the end ------------------------------------------

    def _view_survey(self, v: dict[str, Any], me: Detective | None, now: float) -> None:
        sv = self.survey
        assert sv is not None
        s = self.say["survey"]
        v["line"] = s["sent"] if me is not None and me.pid in sv.sent else s["intro"]
        v["survey"] = {
            "sent": [d.agent for pid, d in self.players.items() if pid in sv.sent]
        }
        if me is not None:
            v["survey"].update(
                {
                    "questions": sv.questions,
                    "change": sv.change,
                    "answers": dict(sv.answers[me.pid]),
                    "done": me.pid in sv.sent,
                }
            )

    def _view_thanks(self, v: dict[str, Any], me: Detective | None, now: float) -> None:
        v["line"] = self.say["thanks"]
        if self.verdict is not None:
            v["verdict"] = self._verdict_public()
