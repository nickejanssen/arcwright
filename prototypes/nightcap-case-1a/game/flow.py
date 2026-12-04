"""The evening, step by step: lobby, opening, how to play, round 1, to be continued.

One ``Game`` holds everything in memory. Screens poll ``view`` and send taps to
``act``. Every timer is checked lazily by ``tick`` against an injected clock.
Nothing here asks a model for anything.
"""

from __future__ import annotations

import json
import random
import secrets
from pathlib import Path
from typing import Any

from game.case import LoadedCase
from game.minigames.battle_of_wits import BattleOfWits, prepare_questions
from game.rounds import Detective, Investigation

HERE = Path(__file__).resolve().parents[1]
AGENTS = ("w", "r", "a", "f")
AGENT_NAMES = {"w": "Wren", "r": "Rook", "a": "Ashcombe", "f": "Finch"}
CODE_LETTERS = "ABCDEFGHJKLMNPQRSTUVWXYZ"
PHASES = (
    "lobby",
    "opening",
    "howto",
    "r1_beat",
    "r1_invest",
    "r1_wits",
    "r1_prize",
    "tbc",
)


INVESTIGATING = ("r1_invest", "r1_prize")
MAX_TEXT = 64


class BadInput(ValueError):
    """A request that no screen of ours would send."""


# The keys each tap may carry, and their types. Anything else is refused.
PAYLOADS: dict[str, dict[str, type | tuple[type, ...]]] = {
    "start": {},
    "next": {},
    "ready": {},
    "done": {},
    "practice": {"index": int},
    "look": {"opportunity_id": str},
    "share": {"opportunity_id": str},
    "show": {"subject_id": str, "opportunity_id": str},
    "answer": {"choice": (int, list)},
}


def check_payload(action: str, data: dict[str, Any]) -> None:
    """Refuse an unknown action, unexpected keys, wrong types and oversize values."""
    allowed = PAYLOADS.get(action)
    if allowed is None:
        raise BadInput("Unknown action.")
    if set(data) - set(allowed):
        raise BadInput("Unexpected field.")
    for key, value in data.items():
        if isinstance(value, bool) or not isinstance(value, allowed[key]):
            raise BadInput(f"Wrong type for {key}.")
        if isinstance(value, str) and len(value) > MAX_TEXT:
            raise BadInput(f"{key} is too long.")
        if isinstance(value, int) and not -1000 <= value <= 1000:
            raise BadInput(f"{key} is out of range.")
        if isinstance(value, list) and (
            len(value) > 8
            or any(isinstance(i, bool) or not isinstance(i, int) for i in value)
        ):
            raise BadInput(f"Wrong list for {key}.")


def load_content() -> tuple[dict[str, Any], dict[str, Any], dict[str, Any]]:
    def read(name: str) -> dict[str, Any]:
        return json.loads((HERE / "content" / name).read_text(encoding="utf-8"))

    return read("settings.json"), read("vesper.json"), read("battle_of_wits.json")


def agent_label(agent: str) -> str:
    return f"Detective {AGENT_NAMES[agent]}"


def join_names(agents: list[str]) -> str:
    names = [agent_label(a) for a in agents]
    if len(names) <= 1:
        return "".join(names)
    return ", ".join(names[:-1]) + " and " + names[-1]


class Game:
    def __init__(
        self,
        loaded: LoadedCase,
        clock: Any,
        *,
        settings: dict[str, Any] | None = None,
        vesper: dict[str, Any] | None = None,
        wits: dict[str, Any] | None = None,
        seed: int | None = None,
        start_at: str = "",
        log_path: Path | None = None,
        join_url: str = "",
    ) -> None:
        s, v, w = load_content()
        self.loaded = loaded
        self.clock = clock
        self.cfg = settings or s
        self.say = vesper or v
        self.wits_content = wits or w
        self.rng = random.Random(seed)
        self.start_at = start_at
        self.log_path = log_path
        self.join_url = join_url
        self.code = "".join(self.rng.choice(CODE_LETTERS) for _ in range(4))
        self.players: dict[str, Detective] = {}
        self.phase = "lobby"
        self.beat = 0
        self.deadline: float | None = None
        self.phase_started = clock.now()
        self.go_at: float | None = None
        self.inv: Investigation | None = None
        self.bow: BattleOfWits | None = None
        self.standings: list[list[list[str]]] = []
        self.prize_to: list[str] = []
        self.version = 0

    # --- small helpers ---------------------------------------------------

    def _log(self, event: str, **data: Any) -> None:
        if self.log_path is None:
            return
        self.log_path.parent.mkdir(parents=True, exist_ok=True)
        row = {
            "t": round(self.clock.now(), 2),
            "phase": self.phase,
            "event": event,
            **data,
        }
        with self.log_path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(row) + "\n")

    def _enter(self, phase: str, seconds: float | None = None) -> None:
        now = self.clock.now()
        self.phase = phase
        self.phase_started = now
        self.deadline = None if seconds is None else now + seconds
        self.go_at = None
        self._log("enter")

    def by_token(self, token: str) -> Detective | None:
        return next((p for p in self.players.values() if p.token == token), None)

    # --- joining ---------------------------------------------------------

    def join(self, code: str, name: str) -> tuple[str | None, str]:
        """Returns (token, error)."""
        if code.strip().upper() != self.code:
            return None, "That code is not right. Check the TV."
        clean = " ".join(name.split())[:14]
        if not clean:
            return None, "Type your first name."
        if self.phase != "lobby":
            return None, "The case has started. Rejoin on the phone you used."
        if len(self.players) >= int(self.cfg["max_players"]):
            return None, "The table is full."
        agent = AGENTS[len(self.players)]
        pid = f"p{len(self.players) + 1}"
        token = secrets.token_urlsafe(12)
        self.players[pid] = Detective(
            pid, token, clean, agent, host=not self.players, seen=self.clock.now()
        )
        self._log("join", agent=agent)
        return token, ""

    # --- taps ------------------------------------------------------------

    def act(self, token: str, action: str, **data: Any) -> dict[str, Any]:
        """Run one tap. Raises ``BadInput`` for a malformed request."""
        check_payload(action, data)
        self.tick()
        d = self.by_token(token)
        if d is None:
            return {"ok": False, "error": "Unknown seat."}
        d.seen = self.clock.now()
        result = getattr(self, f"_act_{action}")(d, **data) or {}
        self.version += 1
        self.tick()
        return {"ok": "error" not in result, **result}

    def _act_start(self, d: Detective) -> dict[str, Any] | None:
        if not d.host or self.phase != "lobby":
            return {"error": "Only the host starts the case."}
        if len(self.players) < int(self.cfg["min_players"]):
            return {"error": "Two detectives at least."}
        self._log("start", players=len(self.players))
        self._start_evening()
        return None

    def _act_next(self, d: Detective) -> dict[str, Any] | None:
        if not d.host:
            return {"error": "Only the host moves on."}
        self.skip()
        return None

    def skip(self) -> None:
        """Move the current screen on. Host phone or the TV keyboard."""
        now = self.clock.now()
        if self.phase == "opening":
            self._next_beat()
        elif self.phase == "howto":
            self._enter_round_beat()
        elif self.phase == "r1_beat":
            self._enter_invest()
        elif self.phase == "r1_invest":
            self._end_invest()
        elif self.phase == "r1_wits" and self.bow:
            self.bow.skip(now)
        elif self.phase == "r1_prize":
            self._enter("tbc")
        self.version += 1

    def _act_ready(self, d: Detective) -> dict[str, Any] | None:
        if self.phase != "howto":
            return {"error": "Not now."}
        d.ready = True
        if all(p.ready for p in self.players.values()) and self.go_at is None:
            self.go_at = self.clock.now() + 3
        return None

    def _act_practice(self, d: Detective, index: int = 0) -> dict[str, Any] | None:
        places = self.say["howto"]["places"]
        if self.phase != "howto" or not 0 <= index < len(places):
            return {"error": "Not now."}
        d.practiced = index
        return None

    def _act_look(
        self, d: Detective, opportunity_id: str = ""
    ) -> dict[str, Any] | None:
        if self.inv is None or self.phase not in INVESTIGATING:
            return {"error": "Not now."}
        error = self.inv.look(d, opportunity_id, self.clock.now())
        self._log("look", agent=d.agent, opportunity=opportunity_id)
        return {"error": error} if error else None

    def _act_share(
        self, d: Detective, opportunity_id: str = ""
    ) -> dict[str, Any] | None:
        if self.inv is None or self.phase not in INVESTIGATING:
            return {"error": "Not now."}
        error = self.inv.share(d, opportunity_id)
        self._log("share", agent=d.agent, opportunity=opportunity_id)
        return {"error": error} if error else None

    def _act_show(
        self, d: Detective, subject_id: str = "", opportunity_id: str = ""
    ) -> dict[str, Any] | None:
        if self.inv is None or self.phase not in INVESTIGATING:
            return {"error": "Not now."}
        error, result = self.inv.show(d, subject_id, opportunity_id, self.clock.now())
        self._log("show", agent=d.agent, result=result)
        return {"error": error} if error else {"result": result}

    def _act_done(self, d: Detective) -> dict[str, Any] | None:
        if self.inv is None or self.phase not in INVESTIGATING:
            return {"error": "Not now."}
        self.inv.finish(d)
        self._log("done", agent=d.agent)
        return None

    def _act_answer(self, d: Detective, choice: Any = None) -> dict[str, Any] | None:
        if self.phase != "r1_wits" or self.bow is None:
            return {"error": "Not now."}
        if not self.bow.submit(d.pid, choice, self.clock.now()):
            return {"error": "That answer was not accepted."}
        self._log("answer", agent=d.agent)
        return None

    # --- the evening -----------------------------------------------------

    def _start_evening(self) -> None:
        if self.start_at and self.start_at in PHASES[1:]:
            self._jump(self.start_at)
            return
        self.beat = 0
        self._enter("opening", self._opening_seconds())

    def _jump(self, phase: str) -> None:
        if phase == "opening":
            self.beat = 0
            self._enter("opening", self._opening_seconds())
        elif phase == "howto":
            self._enter("howto", self.cfg["howto_backstop_seconds"])
        elif phase == "r1_beat":
            self._enter_round_beat()
        elif phase == "r1_invest":
            self._enter_invest()
        elif phase == "r1_wits":
            self._enter_wits()
        elif phase == "r1_prize":
            self.prize_to = [next(iter(self.players))]
            self._enter_prize()
        else:
            self._enter("tbc")

    def _opening_seconds(self) -> float:
        return float(self.cfg["opening_beat_seconds"][self.beat])

    def _next_beat(self) -> None:
        self.beat += 1
        if self.beat >= len(self.say["opening"]):
            self._enter("howto", self.cfg["howto_backstop_seconds"])
        else:
            self.deadline = self.clock.now() + self._opening_seconds()
            self._log("beat", beat=self.beat)

    def _enter_round_beat(self) -> None:
        self._enter("r1_beat", self.cfg["round_beat_seconds"])

    def _detectives(self) -> list[Detective]:
        return list(self.players.values())

    def _enter_invest(self) -> None:
        looks = {p.pid: int(self.cfg["looks_per_round"]) for p in self.players.values()}
        self.inv = Investigation(
            self.loaded,
            "round_1",
            self._detectives(),
            looks,
            self.clock.now(),
            float(self.cfg["round_backstop_seconds"]),
            float(self.cfg["round_sergeant_seconds"]),
            float(self.cfg["scene_seconds"]),
        )
        self._enter("r1_invest")

    def _end_invest(self) -> None:
        self._enter_wits()

    def _enter_wits(self) -> None:
        cfg = self.cfg["battle_of_wits"]
        questions = prepare_questions(
            self.wits_content["questions"], self.rng, int(cfg["max_questions"]) + 3
        )
        self.bow = BattleOfWits(list(self.players), questions, cfg, self.rng)
        self._enter("r1_wits")
        self.bow.start(self.clock.now())

    def _enter_prize(self) -> None:
        looks = {pid: 1 for pid in self.prize_to}
        before = self.inv
        self.inv = Investigation(
            self.loaded,
            "round_1",
            self._detectives(),
            looks,
            self.clock.now(),
            float(self.cfg["prize_look_seconds"]),
            0.0,
            float(self.cfg["scene_seconds"]),
            prize=True,
        )
        if before is not None:  # the shared board and the feed carry over
            self.inv.shared = before.shared
            self.inv.feed = before.feed
        self._enter("r1_prize")

    def tick(self) -> None:
        now = self.clock.now()
        for _ in range(6):
            before = (self.phase, self.beat)
            if self.phase == "opening" and self.deadline and now >= self.deadline:
                self._next_beat()
            elif self.phase == "howto":
                if (self.go_at and now >= self.go_at) or (
                    self.deadline and now >= self.deadline
                ):
                    self._enter_round_beat()
            elif self.phase == "r1_beat" and self.deadline and now >= self.deadline:
                self._enter_invest()
            elif self.phase == "r1_invest" and self.inv:
                if self.inv.everyone_finished() or self.inv.timed_out(now):
                    self._end_invest()
            elif self.phase == "r1_wits" and self.bow:
                self.bow.tick(now)
                if self.bow.stage == "done":
                    self._wits_done()
            elif self.phase == "r1_prize" and self.inv:
                if self.inv.everyone_finished() or self.inv.timed_out(now):
                    self._enter("tbc")
            if (self.phase, self.beat) == before:
                return

    def _wits_done(self) -> None:
        assert self.bow is not None
        standing = self.bow.standing()
        self.standings.append(standing)
        self.prize_to = self.bow.winners()
        self._log(
            "wits_done",
            standing=standing,
            ended_by=self.bow.ended_by,
            questions=self.bow.asked,
        )
        if self.prize_to:
            self._enter_prize()
        else:
            self._enter("tbc")

    # --- views -----------------------------------------------------------

    def _timer(self, now: float) -> dict[str, float] | None:
        if self.deadline is None:
            return None
        return {"left": round(max(0.0, self.deadline - now), 2)}

    def _roster(self, now: float) -> list[dict[str, Any]]:
        out = []
        for p in self.players.values():
            row = {
                "agent": p.agent,
                "name": p.name,
                "host": p.host,
                "away": now - p.seen > 12 and self.phase != "lobby",
                "ready": p.ready,
            }
            if self.inv and self.phase in ("r1_invest", "r1_prize"):
                row["done"] = self.inv.finished(p)
                row["looks_left"] = p.looks_left
            if self.bow and self.phase == "r1_wits":
                row["lives"] = self.bow.lives[p.pid]
            out.append(row)
        return out

    def view(self, token: str | None = None) -> dict[str, Any]:
        """The TV's view when ``token`` is None, else that one phone's view."""
        self.tick()
        now = self.clock.now()
        v: dict[str, Any] = {
            "room": self.code,
            "phase": self.phase,
            "players": self._roster(now),
            "min_players": int(self.cfg["min_players"]),
            "t": self._timer(now),
        }
        me = self.by_token(token) if token else None
        if token and me is None:
            return {"phase": "unknown"}
        if me is not None:
            me.seen = now
            v["me"] = {
                "agent": me.agent,
                "name": me.name,
                "host": me.host,
                "ready": me.ready,
                "label": agent_label(me.agent),
            }
        else:
            v["join_url"] = self.join_url
        getattr(self, f"_view_{self.phase}")(v, me, now)
        return v

    def _view_lobby(self, v: dict[str, Any], me: Detective | None, now: float) -> None:
        v["can_start"] = len(self.players) >= int(self.cfg["min_players"])
        v["line"] = self.say["lobby"]["ready" if v["can_start"] else "wait"]

    def _view_opening(
        self, v: dict[str, Any], me: Detective | None, now: float
    ) -> None:
        beat = self.say["opening"][self.beat]
        v["beat"] = self.beat
        v["beats"] = len(self.say["opening"])
        v["opening"] = {k: beat[k] for k in ("mood", "head", "scene", "line")}
        if me is not None:
            lines = self.loaded.case.opening
            v["prop"] = lines[self.beat] if self.beat < len(lines) else ""

    def _view_howto(self, v: dict[str, Any], me: Detective | None, now: float) -> None:
        howto = self.say["howto"]
        everyone = all(p.ready for p in self.players.values())
        v["line"] = howto["all_ready"] if everyone else howto["practice"]
        v["waiting"] = howto["ready"]
        v["practice_places"] = [p["label"] for p in howto["places"]]
        if me is not None:
            v["practice"] = (
                None if me.practiced is None else howto["places"][me.practiced]["text"]
            )
        else:
            v["practising"] = [
                {"agent": p.agent, "place": howto["places"][p.practiced]["label"]}
                for p in self.players.values()
                if p.practiced is not None
            ]

    def _view_r1_beat(
        self, v: dict[str, Any], me: Detective | None, now: float
    ) -> None:
        v["line"] = self.say["round_1"]["beat"]

    def _invest_common(
        self, v: dict[str, Any], me: Detective | None, now: float
    ) -> None:
        inv = self.inv
        assert inv is not None
        v["prize"] = inv.prize
        v["feed"] = list(inv.feed)
        v["shared"] = [
            {"agent": f.from_agent, "subject": f.subject_label, "text": f.text}
            for f in inv.shared
        ]
        v["clock"] = inv.sergeant_left(now) if not inv.prize else None
        v["done_count"] = sum(inv.finished(p) for p in self.players.values())
        v["total"] = len(self.players)
        scene = inv.public_scene(now)
        if scene is not None:
            v["scene"] = dict(scene)
            if scene["kind"] in ("show",):
                key = "catch" if scene["result"] == "catch" else "deflect"
                v["scene"]["line"] = self.say["show"][key]
        if me is not None:
            v["looks_left"] = me.looks_left
            v["done"] = inv.finished(me)
            v["menu"] = [] if inv.finished(me) else inv.menu(me)
            v["notes"] = self._notes(me)
            v["people"] = [
                {"id": s.subject_id, "label": s.label}
                for s in self.loaded.subjects_in(inv.beat)
                if s.kind == "person"
            ]

    def _view_r1_invest(
        self, v: dict[str, Any], me: Detective | None, now: float
    ) -> None:
        self._invest_common(v, me, now)
        r1 = self.say["round_1"]
        v["line"] = r1["invest"]
        if self.inv and self.inv.feed and self.inv.feed[-1]["kind"] == "look":
            v["line"] = r1["looked_nudge"]
        if v["clock"] is not None:
            v["line"] = r1["sergeant"]

    def _view_r1_prize(
        self, v: dict[str, Any], me: Detective | None, now: float
    ) -> None:
        self._invest_common(v, me, now)
        v["line"] = self.say["round_1"]["handback"]
        v["winners"] = list(self._winner_agents())

    def _winner_agents(self) -> list[str]:
        return [self.players[pid].agent for pid in self.prize_to]

    def _notes(self, me: Detective) -> list[dict[str, Any]]:
        return [
            {
                "id": f.opportunity_id,
                "subject": f.subject_label,
                "label": f.label,
                "text": f.text,
                "shared": f.shared,
            }
            for f in me.findings
        ]

    def _view_tbc(self, v: dict[str, Any], me: Detective | None, now: float) -> None:
        v["line"] = self.say["tbc"]
        if self.inv is not None:
            v["shared"] = [
                {"agent": f.from_agent, "subject": f.subject_label, "text": f.text}
                for f in self.inv.shared
            ]
        if me is not None:
            v["notes"] = self._notes(me)
        v["standings"] = [
            [[self.players[pid].agent for pid in tier] for tier in standing]
            for standing in self.standings
        ]

    def _view_r1_wits(
        self, v: dict[str, Any], me: Detective | None, now: float
    ) -> None:
        bow = self.bow
        assert bow is not None
        pub = bow.public(now)
        agents = {pid: p.agent for pid, p in self.players.items()}
        v["wits"] = self._wits_public(pub, agents)
        if v["wits"].get("standing"):
            v["wits"]["standing"] = [
                [agents[p] for p in tier] for tier in pub["standing"]
            ]
        v["wits"]["howto"] = self.say["wits"]["howto"]
        v["line"] = self._wits_line(pub, agents)
        if me is not None:
            v["wits"].update(bow.private(me.pid))
            v["wits"]["out"] = bow.lives[me.pid] <= 0

    def _wits_public(
        self, pub: dict[str, Any], agents: dict[str, str]
    ) -> dict[str, Any]:
        out = {
            k: v
            for k, v in pub.items()
            if k not in ("lives", "points", "alive", "locked", "reveal")
        }
        out["lives"] = {agents[p]: n for p, n in pub["lives"].items()}
        out["points"] = {agents[p]: n for p, n in pub["points"].items()}
        out["alive"] = [agents[p] for p in pub["alive"]]
        out["locked"] = [agents[p] for p in pub["locked"]]
        if "reveal" in pub:
            r = pub["reveal"]
            out["reveal"] = {
                "right": r["right"],
                "points": {agents[p]: n for p, n in r["points"].items()},
                "picks": {agents[p]: c for p, c in r["picks"].items()},
                "lost": [agents[p] for p in r["lost"]],
                "out": [agents[p] for p in r["out"]],
                "protected": r["protected"],
                "helped": [agents[p] for p in r["helped"]],
                "why": r["why"],
            }
        return out

    def _wits_line(self, pub: dict[str, Any], agents: dict[str, str]) -> str:
        w = self.say["wits"]
        stage = pub["stage"]
        if stage == "intro":
            return str(self.say["round_1"]["trigger"])
        if stage == "asking":
            q = pub.get("question", {})
            line = str(q.get("intro", ""))
            if q.get("sudden"):
                line = w["sudden"] + " " + line
            return line
        if stage == "reveal":
            r = pub["reveal"]
            bits = [r["why"]]
            lost = [agents[p] for p in r["lost"] if p not in r["out"]]
            out = [agents[p] for p in r["out"]]
            if r["protected"]:
                bits.append(w["none_right"])
            elif lost:
                bits.append(w["lost"].format(names=join_names(lost)))
            if out:
                bits.append(
                    w["out"].format(
                        names=join_names(out), is_are="is" if len(out) == 1 else "are"
                    )
                )
            if not r["protected"] and not r["lost"]:
                bits.append(w["right_all"])
            return " ".join(bits)
        tiers = [[agents[p] for p in t] for t in pub.get("standing", [])]
        if self.bow and self.bow.ended_by == "stalled":
            return str(w["stalled"])
        if tiers and len(tiers) > 1:
            top = tiers[0]
            key = "winner" if len(top) == 1 else "winners"
            return w["standings"] + " " + w[key].format(names=join_names(top))
        return str(w["standings"])
