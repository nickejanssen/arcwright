"""One investigation: looks, Done, shared findings, interrogation.

The server decides what a look finds. A finding's text goes to the phone that
took it and nowhere else, unless that player shares it with the table.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from game.case import LoadedCase


@dataclass
class Finding:
    opportunity_id: str
    subject_id: str
    subject_label: str
    label: str
    text: str
    gives: list[str]
    shared: bool = False
    from_agent: str = ""


@dataclass
class Detective:
    pid: str
    token: str
    name: str
    agent: str
    host: bool = False
    seen: float = 0.0
    ready: bool = False
    practiced: int | None = None
    looks_left: int = 0
    done: bool = False
    taken: set[str] = field(default_factory=set)
    concepts: set[str] = field(default_factory=set)
    findings: list[Finding] = field(default_factory=list)
    shown: set[tuple[str, str]] = field(default_factory=set)


class Investigation:
    def __init__(
        self,
        loaded: LoadedCase,
        beat: str,
        detectives: list[Detective],
        looks: dict[str, int],
        now: float,
        backstop: float,
        sergeant: float,
        scene_seconds: float,
        prize: bool = False,
    ) -> None:
        self.loaded = loaded
        self.beat = beat
        self.detectives = {d.pid: d for d in detectives}
        self.prize = prize
        self.started = now
        self.backstop = backstop
        self.sergeant = sergeant
        self.scene_seconds = scene_seconds
        self.shared: list[Finding] = []
        self.feed: list[dict[str, Any]] = []
        self.scene: dict[str, Any] | None = None
        self.scene_until = 0.0
        for d in detectives:
            d.looks_left = looks.get(d.pid, 0)
            d.done = d.pid not in looks

    # --- rules -----------------------------------------------------------

    def available(self, d: Detective) -> list[Any]:
        """The looks this detective may take now."""
        out = []
        for o in self.loaded.case.opportunities:
            if self.beat not in o.beats or o.opportunity_id in d.taken:
                continue
            if any(r not in d.concepts for r in o.requires):
                continue
            if o.cost > d.looks_left:
                continue
            out.append(o)
        return out

    def finished(self, d: Detective) -> bool:
        return d.done or not self.available(d)

    def everyone_finished(self) -> bool:
        return all(self.finished(d) for d in self.detectives.values())

    def sergeant_left(self, now: float) -> float | None:
        """Seconds on the sergeant's clock once it has appeared."""
        appears = self.started + self.backstop
        if now < appears:
            return None
        return max(0.0, appears + self.sergeant - now)

    def timed_out(self, now: float) -> bool:
        return now >= self.started + self.backstop + self.sergeant

    def look(self, d: Detective, opportunity_id: str, now: float) -> str | None:
        """Take a look. Returns an error, or None when it worked."""
        if d.done:
            return "You have tapped Done."
        chosen = next(
            (o for o in self.available(d) if o.opportunity_id == opportunity_id), None
        )
        if chosen is None:
            return "That look is not open to you."
        subject = next(
            s for s in self.loaded.case.subjects if s.subject_id == chosen.subject_id
        )
        d.looks_left -= chosen.cost
        d.taken.add(chosen.opportunity_id)
        d.concepts.update(chosen.gives)
        d.findings.append(
            Finding(
                chosen.opportunity_id,
                subject.subject_id,
                subject.label,
                chosen.label,
                chosen.content,
                list(chosen.gives),
            )
        )
        person = subject.kind == "person"
        self._feed(d.agent, subject.label, person, chosen.cost)
        if person:
            self.scene = {
                "kind": "ask",
                "agent": d.agent,
                "subject_id": subject.subject_id,
                "subject": subject.label,
                "question": chosen.label,
            }
            self.scene_until = now + self.scene_seconds
        return None

    def share(self, d: Detective, opportunity_id: str) -> str | None:
        found = next(
            (f for f in d.findings if f.opportunity_id == opportunity_id), None
        )
        if found is None:
            return "You do not hold that finding."
        if found.shared:
            return None
        found.shared = True
        found.from_agent = d.agent
        self.shared.append(found)
        for other in self.detectives.values():
            other.concepts.update(found.gives)
        self.feed.append(
            {"agent": d.agent, "kind": "shared", "subject": found.subject_label}
        )
        return None

    def show(
        self, d: Detective, subject_id: str, opportunity_id: str, now: float
    ) -> tuple[str | None, str]:
        """Show a held finding to a person. Returns (error, 'catch' or 'deflect')."""
        subject = next(
            (s for s in self.loaded.case.subjects if s.subject_id == subject_id), None
        )
        found = next(
            (f for f in d.findings if f.opportunity_id == opportunity_id), None
        )
        if subject is None or subject.kind != "person" or found is None:
            return "That cannot be shown there.", ""
        matched = any(
            subject_id == o.subject_id and set(o.requires) & set(found.gives)
            for o in self.loaded.case.opportunities
        )
        result = "catch" if matched else "deflect"
        d.shown.add((subject_id, opportunity_id))
        self.scene = {
            "kind": "show",
            "agent": d.agent,
            "subject_id": subject_id,
            "subject": subject.label,
            "result": result,
        }
        self.scene_until = now + self.scene_seconds
        self.feed.append({"agent": d.agent, "kind": result, "subject": subject.label})
        return None, result

    def finish(self, d: Detective) -> None:
        d.done = True

    def _feed(self, agent: str, subject: str, person: bool, cost: int) -> None:
        kind = "question" if person else "look"
        self.feed.append({"agent": agent, "kind": kind, "subject": subject})
        del self.feed[:-8]

    # --- what a screen may see -----------------------------------------

    def menu(self, d: Detective) -> list[dict[str, Any]]:
        """The subjects this detective can look at, with the looks open to them."""
        out = []
        for s in self.loaded.subjects_in(self.beat):
            opps = []
            for o in self.loaded.opportunities(self.beat, s.subject_id):
                state = "taken" if o.opportunity_id in d.taken else "open"
                if state == "open" and any(r not in d.concepts for r in o.requires):
                    continue
                if state == "open" and o.cost > d.looks_left:
                    state = "no_looks"
                opps.append(
                    {
                        "id": o.opportunity_id,
                        "label": o.label,
                        "cost": o.cost,
                        "state": state,
                    }
                )
            if opps:
                out.append(
                    {
                        "id": s.subject_id,
                        "label": s.label,
                        "kind": s.kind,
                        "person": s.kind == "person",
                        "opps": opps,
                    }
                )
        return out

    def public_scene(self, now: float) -> dict[str, Any] | None:
        if self.scene and now < self.scene_until:
            return self.scene
        return None
