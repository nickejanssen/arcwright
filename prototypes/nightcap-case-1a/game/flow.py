"""The evening, step by step: lobby, opening, how to play, three rounds, the final race,
Last Call, the Truth, the Verdict, the postmortem and the survey.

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

from game import endgame, snapshot
from game.case import LoadedCase
from game.endgame_views import EndgameViews
from game.minigames.alibi_hour import AlibiHour
from game.minigames.battle_of_wits import BattleOfWits, prepare_questions
from game.minigames.lock_picking import LockPicking
from game.minigames.search_find import SearchAndFind, choose_items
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
    "r2_beat",
    "r2_invest",
    "r2_search",
    "r2_prize",
    "r3_beat",
    "r3_invest",
    "r3_alibi",
    "r3_prize",
    "final_lock",
    "final_prize",
    "lc_intro",
    "lc_build",
    "lc_accused",
    "truth",
    "verdict",
    "post",
    "survey",
    "thanks",
    "practice_over",
)
STEPPED = ("lc_accused", "truth", "post")  # screens that play one beat at a time
ENDGAME_FIRST = "lc_intro"
END_PHASES = PHASES[PHASES.index(ENDGAME_FIRST) : PHASES.index("practice_over")]
# What a Game holds that is not saved: its settings, the case, and local plumbing.
NOT_SAVED = {
    "loaded",
    "clock",
    "cfg",
    "say",
    "wits_content",
    "sf_content",
    "alibi_content",
    "end_content",
    "start_at",
    "only",
    "log_path",
    "join_url",
    "survey_path",
    "snapshot_path",
    "dirty",
    "last_save",
}
FINAL = 4  # the final race is "round 4" in the phase table below
GAME_PHASE = {1: "r1_wits", 2: "r2_search", 3: "r3_alibi", FINAL: "final_lock"}
ONLY = {
    "wits": "r1_wits",
    "search-find": "r2_search",
    "alibi": "r3_alibi",
    "lock": "final_lock",
}
# phase -> (round, kind); kind is beat, invest, game or prize
PHASE_KIND: dict[str, tuple[int, str]] = {}
for _n in (1, 2, 3):
    PHASE_KIND[f"r{_n}_beat"] = (_n, "beat")
    PHASE_KIND[f"r{_n}_invest"] = (_n, "invest")
    PHASE_KIND[f"r{_n}_prize"] = (_n, "prize")
for _n, _phase in GAME_PHASE.items():
    PHASE_KIND[_phase] = (_n, "game")
PHASE_KIND["final_prize"] = (FINAL, "prize")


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
    "tap": {"item": str},
    "alibi": {"slot": str, "pick": int},
    "alibi_vote": {"vote": int},
    "lock": {},
    "again": {},
    "theory": {"slot": str, "value": str},
    "exhibit": {"opportunity_id": str},
    "report": {},
    "survey": {"q": str, "v": int},
    "survey_send": {},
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


def load_endgame() -> dict[str, Any]:
    """The written postmortem lines and survey questions (none of it case material)."""
    return {
        name: json.loads(
            (HERE / "content" / f"{name}.json").read_text(encoding="utf-8")
        )
        for name in ("postmortem", "survey")
    }


def load_extra() -> tuple[dict[str, Any], dict[str, Any]]:
    """The Search and Find items and the Alibi Hour lists."""

    def read(name: str) -> dict[str, Any]:
        return json.loads((HERE / "content" / name).read_text(encoding="utf-8"))

    return read("search_find.json"), read("alibi_hour.json")


def agent_label(agent: str) -> str:
    return f"Detective {AGENT_NAMES[agent]}"


def join_names(agents: list[str]) -> str:
    names = [agent_label(a) for a in agents]
    if len(names) <= 1:
        return "".join(names)
    return ", ".join(names[:-1]) + " and " + names[-1]


class Game(EndgameViews):
    def __init__(
        self,
        loaded: LoadedCase,
        clock: Any,
        *,
        settings: dict[str, Any] | None = None,
        vesper: dict[str, Any] | None = None,
        wits: dict[str, Any] | None = None,
        extra: tuple[dict[str, Any], dict[str, Any]] | None = None,
        seed: int | None = None,
        start_at: str = "",
        only: str = "",
        log_path: Path | None = None,
        join_url: str = "",
        snapshot_path: Path | None = None,
        survey_path: Path | None = None,
    ) -> None:
        s, v, w = load_content()
        sf, ah = load_extra()
        self.loaded = loaded
        self.clock = clock
        self.cfg = settings or s
        self.say = vesper or v
        self.wits_content = wits or w
        self.sf_content, self.alibi_content = extra or (sf, ah)
        self.rng = random.Random(seed)
        self.start_at = start_at
        self.only = only
        self.practice_phase = ""
        self.log_path = log_path
        self.join_url = join_url
        self.snapshot_path = snapshot_path
        self.survey_path = survey_path
        self.end_content = load_endgame()
        self.dirty = False
        self.last_save = clock.now()
        self.code = "".join(self.rng.choice(CODE_LETTERS) for _ in range(4))
        self.players: dict[str, Detective] = {}
        self.phase = "lobby"
        self.beat = 0
        self.deadline: float | None = None
        self.phase_started = clock.now()
        self.go_at: float | None = None
        self.inv: Investigation | None = None
        self.bow: BattleOfWits | None = None
        self.mg: SearchAndFind | AlibiHour | LockPicking | None = None
        self.standings: list[list[list[str]]] = []
        self.prize_to: list[str] = []
        self.version = 0
        self.step = 0  # which beat of a stepped screen (accused, truth, postmortem)
        self.steps: list[dict[str, Any]] = []
        self.obs: dict[str, Any] = {}  # what the game saw each detective do
        self.last_call: endgame.LastCall | None = None
        self.verdict: endgame.Verdict | None = None
        self.post_lines: dict[str, str] = {}
        self.survey: endgame.Survey | None = None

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
        self.dirty = True
        self._log("enter")

    def by_token(self, token: str) -> Detective | None:
        return next((p for p in self.players.values() if p.token == token), None)

    def _round(self) -> int:
        return PHASE_KIND.get(self.phase, (0, ""))[0]

    def _say(self, n: int) -> dict[str, Any]:
        return dict(self.say["final" if n == FINAL else f"round_{n}"])

    def _agents(self) -> list[str]:
        return [p.agent for p in self.players.values()]

    def _label(self, agent: str) -> str:
        return agent_label(agent)

    def _names(self, agents: list[str]) -> str:
        return join_names(agents)

    def _pid(self, agent: str) -> str:
        return next(pid for pid, p in self.players.items() if p.agent == agent)

    def _investigating(self) -> bool:
        return self.inv is not None and PHASE_KIND.get(self.phase, (0, ""))[1] in (
            "invest",
            "prize",
        )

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
        self.dirty = True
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
        self.dirty = True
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

    def _act_again(self, d: Detective) -> dict[str, Any] | None:
        """Practice mode only: the host plays the same mini-game once more."""
        if not d.host or self.phase != "practice_over":
            return {"error": "Not now."}
        self._enter_game(PHASE_KIND[self.practice_phase][0])
        return None

    def skip(self) -> None:
        """Move the current screen on. Host phone or the TV keyboard."""
        now = self.clock.now()
        n, kind = PHASE_KIND.get(self.phase, (0, ""))
        if self.phase == "opening":
            self._next_beat()
        elif self.phase == "howto":
            self._enter_beat(1)
        elif kind == "beat":
            self._enter_invest(n)
        elif kind == "invest":
            self._enter_game(n)
        elif kind == "game":
            if self.phase == GAME_PHASE[1] and self.bow:
                self.bow.skip(now)
            elif self.mg is not None:
                self.mg.skip(now)
        elif kind == "prize":
            self._after_prize(n)
        elif self.phase == "lc_intro":
            self._enter_build()
        elif self.phase == "lc_build" and self.last_call is not None:
            self.last_call.expire(now)  # the host moves on: time is up
            self._finish_last_call()
        elif self.phase in STEPPED:
            self._advance_step()
        elif self.phase == "verdict":
            self._enter_stepped("post")
        elif self.phase == "survey":
            self._enter("thanks")
        self.version += 1
        self.dirty = True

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
        if self.inv is None or not self._investigating():
            return {"error": "Not now."}
        error = self.inv.look(d, opportunity_id, self.clock.now())
        self._log("look", agent=d.agent, opportunity=opportunity_id)
        return {"error": error} if error else None

    def _act_share(
        self, d: Detective, opportunity_id: str = ""
    ) -> dict[str, Any] | None:
        if self.inv is None or not self._investigating():
            return {"error": "Not now."}
        error = self.inv.share(d, opportunity_id)
        self._log("share", agent=d.agent, opportunity=opportunity_id)
        return {"error": error} if error else None

    def _act_show(
        self, d: Detective, subject_id: str = "", opportunity_id: str = ""
    ) -> dict[str, Any] | None:
        if self.inv is None or not self._investigating():
            return {"error": "Not now."}
        error, result = self.inv.show(d, subject_id, opportunity_id, self.clock.now())
        self._log("show", agent=d.agent, result=result)
        return {"error": error} if error else {"result": result}

    def _act_done(self, d: Detective) -> dict[str, Any] | None:
        if self.inv is None or not self._investigating():
            return {"error": "Not now."}
        self.inv.finish(d)
        self._log("done", agent=d.agent)
        return None

    def _act_answer(self, d: Detective, choice: Any = None) -> dict[str, Any] | None:
        if self.phase != GAME_PHASE[1] or self.bow is None:
            return {"error": "Not now."}
        if not self.bow.submit(d.pid, choice, self.clock.now()):
            return {"error": "That answer was not accepted."}
        self._log("answer", agent=d.agent)
        return None

    def _act_tap(self, d: Detective, item: str = "") -> dict[str, Any] | None:
        """Search and Find: a tap on an item, or "" for empty floor."""
        if self.phase != GAME_PHASE[2] or not isinstance(self.mg, SearchAndFind):
            return {"error": "Not now."}
        r = self.mg.tap(d.agent, item, self.clock.now())
        if "error" in r:
            return {"error": r["error"]}
        self._log("tap", agent=d.agent, result=r["result"])
        return {k: v for k, v in r.items() if k in ("result", "by", "item")}

    def _act_alibi(
        self, d: Detective, slot: str = "", pick: int = -1
    ) -> dict[str, Any] | None:
        if self.phase != GAME_PHASE[3] or not isinstance(self.mg, AlibiHour):
            return {"error": "Not now."}
        if not self.mg.pick(d.agent, slot, pick, self.clock.now()):
            return {"error": "That pick was not accepted."}
        self._log("alibi", agent=d.agent)
        return None

    def _act_alibi_vote(self, d: Detective, vote: int = -1) -> dict[str, Any] | None:
        if self.phase != GAME_PHASE[3] or not isinstance(self.mg, AlibiHour):
            return {"error": "Not now."}
        if not self.mg.vote(d.agent, vote, self.clock.now()):
            return {"error": "That vote was not accepted."}
        self._log("alibi_vote", agent=d.agent)
        return None

    def _act_lock(self, d: Detective) -> dict[str, Any] | None:
        if self.phase != GAME_PHASE[FINAL] or not isinstance(self.mg, LockPicking):
            return {"error": "Not now."}
        r = self.mg.tap(d.agent, self.clock.now())
        self._log("lock", agent=d.agent, result=r["result"])
        return {k: v for k, v in r.items() if k in ("result", "pins", "opened")}

    def _act_theory(
        self, d: Detective, slot: str = "", value: str = ""
    ) -> dict[str, Any] | None:
        if self.phase != "lc_build" or self.last_call is None:
            return {"error": "Not now."}
        error = self.last_call.set_answer(d, slot, value)
        if error:
            return {"error": error}
        self._log("theory", agent=d.agent, slot=slot, filled=bool(value))
        return None

    def _act_exhibit(
        self, d: Detective, opportunity_id: str = ""
    ) -> dict[str, Any] | None:
        if self.phase != "lc_build" or self.last_call is None:
            return {"error": "Not now."}
        error = self.last_call.set_exhibit(d, opportunity_id)
        return {"error": error} if error else None

    def _act_report(self, d: Detective) -> dict[str, Any] | None:
        if self.phase != "lc_build" or self.last_call is None:
            return {"error": "Not now."}
        error = self.last_call.lock(d, self.clock.now())
        if error:
            return {"error": error}
        self._log("locked", agent=d.agent)
        return None

    def _act_survey(
        self, d: Detective, q: str = "", v: int = 0
    ) -> dict[str, Any] | None:
        if self.phase != "survey" or self.survey is None:
            return {"error": "Not now."}
        error = self.survey.answer(d.pid, q, v)
        return {"error": error} if error else None

    def _act_survey_send(self, d: Detective) -> dict[str, Any] | None:
        if self.phase != "survey" or self.survey is None:
            return {"error": "Not now."}
        if self.survey.submit(d.pid):
            return {"error": self.say["survey"]["need"]}
        self._log("survey_sent", agent=d.agent)
        return None

    # --- the evening -----------------------------------------------------

    def _start_evening(self) -> None:
        if self.only:
            self.practice_phase = ONLY[self.only]
            self._enter_game(PHASE_KIND[self.practice_phase][0])
            return
        if self.start_at and self.start_at in PHASES[1:]:
            self._jump(self.start_at)
            return
        self.beat = 0
        self._enter("opening", self._opening_seconds())

    def _jump(self, phase: str) -> None:
        n, kind = PHASE_KIND.get(phase, (0, ""))
        if phase == "opening":
            self.beat = 0
            self._enter("opening", self._opening_seconds())
        elif phase == "howto":
            self._enter("howto", self.cfg["howto_backstop_seconds"])
        elif kind == "beat":
            self._enter_beat(n)
        elif kind == "invest":
            self._enter_invest(n)
        elif kind == "game":
            self._enter_game(n)
        elif kind == "prize":
            self.prize_to = [next(iter(self.players))]
            self._enter_prize(n)
        elif phase in END_PHASES:
            self._enter(ENDGAME_FIRST, self._endgame_seconds("intro_seconds"))
            for _ in range(len(PHASES)):  # the quickest honest way to a later step
                if self.phase == phase:
                    break
                self.skip()
        else:
            self._enter(phase)

    def _opening_seconds(self) -> float:
        return float(self.cfg["opening_beat_seconds"][self.beat])

    def _next_beat(self) -> None:
        self.beat += 1
        if self.beat >= len(self.say["opening"]):
            self._enter("howto", self.cfg["howto_backstop_seconds"])
        else:
            self.deadline = self.clock.now() + self._opening_seconds()
            self._log("beat", beat=self.beat)

    def _enter_beat(self, n: int) -> None:
        self._enter(f"r{n}_beat", self.cfg["round_beat_seconds"])

    def _detectives(self) -> list[Detective]:
        return list(self.players.values())

    def _new_investigation(
        self,
        beat: str,
        looks: dict[str, int],
        backstop: float,
        sergeant: float,
        prize: bool = False,
    ) -> Investigation:
        """A fresh look phase. The shared board carries over from the last one."""
        before = self.inv
        inv = Investigation(
            self.loaded,
            beat,
            self._detectives(),
            looks,
            self.clock.now(),
            backstop,
            sergeant,
            float(self.cfg["scene_seconds"]),
            prize=prize,
        )
        if before is not None:
            inv.shared = before.shared
            inv.shared_before = before.shared_before if prize else len(before.shared)
            if prize:
                inv.feed = before.feed
        return inv

    def _enter_invest(self, n: int) -> None:
        looks = {p.pid: int(self.cfg["looks_per_round"]) for p in self.players.values()}
        self.inv = self._new_investigation(
            f"round_{n}",
            looks,
            float(self.cfg["round_backstop_seconds"]),
            float(self.cfg["round_sergeant_seconds"]),
        )
        self._enter(f"r{n}_invest")

    def _enter_game(self, n: int) -> None:
        cfg = self.cfg
        now = self.clock.now()
        if self.inv is not None and PHASE_KIND.get(self.phase, (0, ""))[1] == "invest":
            unused = self.obs.setdefault("unused", {})
            for p in self.players.values():  # a look still unspent as the round ended
                unused[p.pid] = unused.get(p.pid, 0) + (1 if p.looks_left > 0 else 0)
        self.bow = None
        self.mg = None
        if n == 1:
            wits = cfg["battle_of_wits"]
            questions = prepare_questions(
                self.wits_content["questions"], self.rng, int(wits["max_questions"]) + 3
            )
            self.bow = BattleOfWits(list(self.players), questions, wits, self.rng)
            self._enter(GAME_PHASE[1])
            self.bow.start(now)
            return
        agents = self._agents()
        if n == 2:
            items = choose_items(self.sf_content["items"], len(agents))
            self.mg = SearchAndFind(agents, items, cfg["search_find"])
        elif n == 3:
            self.mg = AlibiHour(agents, self.alibi_content, cfg["alibi_hour"], self.rng)
        else:
            self.mg = LockPicking(agents, cfg["lock_picking"])
        self._enter(GAME_PHASE[n])
        self.mg.start(now)

    def _enter_prize(self, n: int) -> None:
        looks = {pid: 1 for pid in self.prize_to}
        final = n == FINAL
        seconds = float(
            self.cfg["final_read_seconds" if final else "prize_look_seconds"]
        )
        self.inv = self._new_investigation(
            f"round_{min(n, 3)}", looks, seconds, 0.0, prize=True
        )
        self._enter(
            "final_prize" if final else f"r{n}_prize", seconds if final else None
        )

    def _after_prize(self, n: int) -> None:
        """The round is over: on to the next beat, the final race, or the end."""
        if n >= FINAL:
            self._enter(ENDGAME_FIRST, self._endgame_seconds("intro_seconds"))
        elif n < 3:
            self._enter_beat(n + 1)
        else:
            self._enter_game(FINAL)

    def tick(self) -> None:
        now = self.clock.now()
        for _ in range(6):
            before = (self.phase, self.beat)
            n, kind = PHASE_KIND.get(self.phase, (0, ""))
            if self.phase == "opening" and self.deadline and now >= self.deadline:
                self._next_beat()
            elif self.phase == "howto":
                if (self.go_at and now >= self.go_at) or (
                    self.deadline and now >= self.deadline
                ):
                    self._enter_beat(1)
            elif kind == "beat" and self.deadline and now >= self.deadline:
                self._enter_invest(n)
            elif kind == "invest" and self.inv:
                if self.inv.everyone_finished() or self.inv.timed_out(now):
                    self._enter_game(n)
            elif kind == "game":
                self._tick_game(n, now)
            elif self.phase == "lc_intro" and self.deadline and now >= self.deadline:
                self._enter_build()
            elif self.phase == "lc_build" and self.last_call is not None:
                if self.last_call.all_locked() or self.last_call.time_up(now):
                    self._finish_last_call()
            elif self.phase in STEPPED and self.deadline and now >= self.deadline:
                self._advance_step()
            elif self.phase == "verdict" and self.deadline and now >= self.deadline:
                self._enter_stepped("post")
            elif self.phase == "survey" and self.survey is not None:
                if self.survey.all_sent() or (self.deadline and now >= self.deadline):
                    self._enter("thanks")
            elif kind == "prize" and self.inv:
                over = self.inv.timed_out(now)
                if (
                    n != FINAL
                ):  # the final race keeps everyone for the read-your-notes time
                    over = over or self.inv.everyone_finished()
                if over:
                    self._after_prize(n)
            if (self.phase, self.beat) == before:
                break
        self.save()

    def _tick_game(self, n: int, now: float) -> None:
        if n == 1 and self.bow:
            self.bow.tick(now)
            if self.bow.stage == "done":
                self._game_done(n)
        elif self.mg is not None:
            self.mg.tick(now)
            if self.mg.stage == "done":
                self._game_done(n)

    def _game_done(self, n: int) -> None:
        """A mini-game has ended: record its standing and who wins the prize look."""
        if n == 1:
            assert self.bow is not None
            standing = self.bow.standing()
            self.prize_to = self.bow.winners()
            self._log(
                "wits_done",
                standing=standing,
                ended_by=self.bow.ended_by,
                questions=self.bow.asked,
            )
        else:
            assert self.mg is not None
            agent_tiers = self.mg.standing()
            standing = [[self._pid(a) for a in tier] for tier in agent_tiers]
            self.prize_to = [self._pid(a) for a in self.mg.winners()]
            self._log("game_done", standing=standing, game=GAME_PHASE[n])
        self.standings.append(standing)
        self._observe(n)
        if self.only:
            self._enter("practice_over")
        elif n == FINAL or self.prize_to:
            self._enter_prize(n)
        else:
            self._after_prize(n)

    def _observe(self, n: int) -> None:
        """Note what the game saw happen in a finished mini-game, by seat id. The
        postmortem lines are built from these and from nothing else."""
        if n == 1 and self.bow is not None:
            bow = self.bow
            self.obs["wits"] = {
                "winners": list(bow.winners()),
                "tiers": len(bow.standing()),
                "first_out": list(bow.out_groups[0]) if bow.out_groups else [],
                "lives": dict(bow.lives),
                "start_lives": int(bow.cfg["lives"]),
            }
        elif isinstance(self.mg, SearchAndFind):
            counts = self.mg.counts()
            self.obs["search"] = {
                "counts": {self._pid(a): c for a, c in counts.items()}
            }
        elif isinstance(self.mg, AlibiHour):
            fooled = {p: 0 for p in self.players}
            caught = {p: 0 for p in self.players}
            for turn in self.mg.history:
                fooled[self._pid(turn["teller"])] += len(turn["fooled"])
                for a in turn["caught"]:
                    caught[self._pid(a)] += 1
            self.obs["alibi"] = {"fooled": fooled, "caught": caught}
        elif isinstance(self.mg, LockPicking):
            opened = self.mg.opened_by
            self.obs["lock"] = {
                "opened_by": self._pid(opened) if opened else "",
                "pins": {self._pid(a): n for a, n in self.mg.pins.items()},
            }

    # --- the endgame -----------------------------------------------------

    def _endgame_seconds(self, key: str) -> float:
        return float(self.cfg["endgame"][key])

    def _enter_build(self) -> None:
        self.last_call = endgame.LastCall(
            self.loaded,
            self._detectives(),
            self.clock.now(),
            self._endgame_seconds("last_call_seconds"),
            self._endgame_seconds("ten_left_seconds"),
        )
        self._enter("lc_build", self._endgame_seconds("last_call_seconds"))

    def _finish_last_call(self) -> None:
        """Every report is locked (or time is up): work out the verdict once."""
        lc = self.last_call
        assert lc is not None
        lc.expire(self.clock.now())
        self.verdict = endgame.decide_verdict(
            self.loaded, lc.theories(), self.standings
        )
        v = self.verdict
        self._log(
            "verdict",
            solvers=[self.players[p].agent for p in v.solvers],
            winners=[self.players[p].agent for p in v.winners],
            decided_by=v.decided_by,
            auto=[self.players[p].agent for p, r in lc.reports.items() if r.auto],
        )
        self._enter_stepped("lc_accused")

    def _steps_for(self, phase: str) -> list[dict[str, Any]]:
        e = self.cfg["endgame"]
        agents = self._agents()
        if phase == "lc_accused":
            steps = [{"kind": "intro", "s": e["accused_intro_seconds"]}]
            return steps + [
                {"kind": "agent", "agent": a, "s": e["accused_each_seconds"]}
                for a in agents
            ]
        if phase == "post":
            steps = [{"kind": "intro", "s": e["post_intro_seconds"]}]
            steps += [
                {"kind": "line", "agent": a, "s": e["post_each_seconds"]}
                for a in agents
            ]
            return steps + [{"kind": "outro", "s": e["post_outro_seconds"]}]
        steps = [
            {"kind": "open", "s": e["truth_open_seconds"]},
            {"kind": "account", "s": e["truth_account_seconds"]},
        ]
        steps += [
            {"kind": "close", "i": i, "s": e["truth_close_seconds"]}
            for i in range(len(self.loaded.case.closing))
        ]
        return steps + [{"kind": "outro", "s": e["truth_outro_seconds"]}]

    def _enter_stepped(self, phase: str) -> None:
        self.step = 0
        self.steps = self._steps_for(phase)
        if phase == "post":
            self._make_postmortem()
        self._enter(phase, float(self.steps[0]["s"]))

    def _advance_step(self) -> None:
        self.step += 1
        if self.step < len(self.steps):
            self.deadline = self.clock.now() + float(self.steps[self.step]["s"])
            self.dirty = True
            self._log("step", step=self.step)
        elif self.phase == "lc_accused":
            self._enter_stepped("truth")
        elif self.phase == "truth":
            self._enter("verdict", self._endgame_seconds("verdict_seconds"))
        else:
            self._enter_survey()

    def _make_postmortem(self) -> None:
        lc, verdict = self.last_call, self.verdict
        assert lc is not None and verdict is not None
        signals = endgame.postmortem_signals(
            self._detectives(), self.obs, lc, verdict, self.loaded.case
        )
        self.post_lines = endgame.postmortem_lines(
            self._detectives(),
            signals,
            self.end_content["postmortem"],
            self.rng,
            agent_label,
        )
        self._log(
            "postmortem", signals={self.players[p].agent: s for p, s in signals.items()}
        )

    def _enter_survey(self) -> None:
        self.survey = endgame.Survey(
            self.end_content["survey"],
            list(self.players),
            {pid: p.agent for pid, p in self.players.items()},
            self.survey_path,
            {"case_id": self.loaded.case.case_id, "source": self.loaded.source},
        )
        self._enter("survey", self._endgame_seconds("survey_backstop_seconds"))

    # --- saving and resuming ---------------------------------------------

    def save(self, force: bool = False) -> bool:
        """Write the game to its snapshot file (at most once a second unless forced)."""
        if self.snapshot_path is None or self.only:
            return False
        now = self.clock.now()
        since = now - self.last_save
        # A change is saved within a second. With no change at all the clock position
        # still moves, so an untouched countdown is refreshed every few seconds.
        due = (
            self.dirty and since >= self._endgame_seconds("snapshot_every_seconds")
        ) or since >= self._endgame_seconds("snapshot_heartbeat_seconds")
        if not (force or due):
            return False
        state = {k: v for k, v in self.__dict__.items() if k not in NOT_SAVED}
        ok = snapshot.write(self.snapshot_path, now, self.loaded.case.case_id, state)
        self.dirty, self.last_save = not ok, now
        return ok

    def restore(self, saved: snapshot.Snapshot) -> None:
        """Take on a saved game. The clock must carry on from ``saved.saved_now``."""
        self.__dict__.update(saved.state)
        self.dirty, self.last_save = False, self.clock.now()
        self._log("resumed")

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
            if self.inv and self._investigating():
                row["done"] = self.inv.finished(p)
                row["looks_left"] = p.looks_left
            if self.bow and self.phase == GAME_PHASE[1]:
                row["lives"] = self.bow.lives[p.pid]
            if self.phase == "lc_build" and self.last_call is not None:
                row["locked"] = self.last_call.reports[p.pid].locked
            if self.phase == "survey" and self.survey is not None:
                row["done"] = p.pid in self.survey.sent
            out.append(row)
        return out

    def view(self, token: str | None = None) -> dict[str, Any]:
        """The TV's view when ``token`` is None, else that one phone's view."""
        self.tick()
        now = self.clock.now()
        n, kind = PHASE_KIND.get(self.phase, (0, ""))
        v: dict[str, Any] = {
            "room": self.code,
            "phase": self.phase,
            "round": n,
            "players": self._roster(now),
            "min_players": int(self.cfg["min_players"]),
            "t": self._timer(now),
            "only": self.only,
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
        handler = getattr(self, f"_view_{self.phase}", None)
        if handler is None:
            handler = getattr(self, f"_view_{kind}")
        handler(v, me, now)
        if me is not None and "notes" not in v:
            v["notes"] = self._notes(me)  # findings stay readable on every screen
        if self.inv is not None and "shared" not in v and not self.only:
            v["shared"] = self._shared_view()
        return v

    def _shared_view(self) -> list[dict[str, Any]]:
        inv = self.inv
        assert inv is not None
        return [
            {
                "agent": f.from_agent,
                "subject": f.subject_label,
                "text": f.text,
                "new": i >= inv.shared_before,
            }
            for i, f in enumerate(inv.shared)
        ]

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

    def _view_beat(self, v: dict[str, Any], me: Detective | None, now: float) -> None:
        v["line"] = self._say(self._round())["beat"]

    def _invest_common(
        self, v: dict[str, Any], me: Detective | None, now: float
    ) -> None:
        inv = self.inv
        assert inv is not None
        v["prize"] = inv.prize
        v["feed"] = list(inv.feed)
        v["shared"] = self._shared_view()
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

    def _view_invest(self, v: dict[str, Any], me: Detective | None, now: float) -> None:
        self._invest_common(v, me, now)
        say = self._say(self._round())
        v["line"] = say["invest"]
        if self.inv and self.inv.feed and self.inv.feed[-1]["kind"] == "look":
            v["line"] = say["looked_nudge"]
        if v["clock"] is not None:
            v["line"] = say["sergeant"]

    def _view_prize(self, v: dict[str, Any], me: Detective | None, now: float) -> None:
        self._invest_common(v, me, now)
        n = self._round()
        say = self._say(n)
        if n == FINAL:
            v["read_total"] = float(self.cfg["final_read_seconds"])
            v["line"] = say["read"] if self.prize_to else say["read_none"]
        else:
            v["line"] = say["handback"]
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

    def _view_practice_over(
        self, v: dict[str, Any], me: Detective | None, now: float
    ) -> None:
        v["line"] = self.say["practice"]["over"]
        v["game"] = self.practice_phase
        last = self.standings[-1] if self.standings else []
        v["standing"] = [[self.players[pid].agent for pid in tier] for tier in last]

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

    # --- the three newer mini-games ------------------------------------------

    def _view_r2_search(
        self, v: dict[str, Any], me: Detective | None, now: float
    ) -> None:
        mg = self.mg
        assert isinstance(mg, SearchAndFind)
        pub = mg.public(now)
        pub["howto"] = self.say["search"]["howto"]
        v["mg"] = pub
        v["line"] = self._search_line(mg, pub)
        if me is not None:
            v["mg"].update(mg.private(me.agent, now))

    def _search_line(self, mg: SearchAndFind, pub: dict[str, Any]) -> str:
        s = self.say["search"]
        stage = pub["stage"]
        if stage == "intro":
            return str(self.say["round_2"]["trigger"])
        if stage == "play":
            if pub["ten_left"]:
                return str(s["ten"])
            if mg.hints is not None:
                return str(s["half"] if mg.hints else s["bare"])
            return str(s["play"])
        winners = pub.get("winners", [])
        if not winners:
            return str(s["nobody"])
        n = pub["counts"][winners[0]]
        key = "winner" if len(winners) == 1 else "winners"
        return str(s[key].format(names=join_names(winners), n=n))

    def _view_r3_alibi(
        self, v: dict[str, Any], me: Detective | None, now: float
    ) -> None:
        mg = self.mg
        assert isinstance(mg, AlibiHour)
        pub = mg.public(now)
        pub["howto"] = self.say["alibi"]["howto"]
        v["mg"] = pub
        v["line"] = self._alibi_line(pub)
        if me is not None:
            v["mg"].update(mg.private(me.agent, now))

    def _alibi_line(self, pub: dict[str, Any]) -> str:
        a = self.say["alibi"]
        stage = pub["stage"]
        two = pub["two"]
        if stage == "intro":
            return str(self.say["round_3"]["trigger"])
        if stage == "pick":
            return str(a["pick_two" if two else "pick"])
        if stage == "vote":
            teller = agent_label(pub["teller"])
            return str(a["vote_two" if two else "vote"].format(teller=teller))
        if stage == "reveal":
            r = pub["reveal"]
            teller = agent_label(r["teller"])
            fooled, caught = join_names(r["fooled"]), join_names(r["caught"])
            if not r["votes"]:
                return str(a["no_votes"].format(teller=teller))
            if two:
                if r["fooled"]:
                    return str(a["two_fooled"].format(teller=teller, names=fooled))
                return str(a["two_caught"].format(teller=teller, names=caught))
            if r["card"] == "lie":
                if r["fooled"]:
                    return str(a["lie_fooled"].format(teller=teller, names=fooled))
                return str(a["lie_caught"].format(teller=teller, names=caught))
            if r["fooled"]:
                return str(a["truth_doubted"].format(teller=teller, names=fooled))
            return str(a["truth_believed"].format(teller=teller))
        winners = pub.get("winners", [])
        if not winners:
            return str(a["nobody"])
        key = "winner" if len(winners) == 1 else "winners"
        return str(a[key].format(names=join_names(winners)))

    def _view_final_lock(
        self, v: dict[str, Any], me: Detective | None, now: float
    ) -> None:
        mg = self.mg
        assert isinstance(mg, LockPicking)
        pub = mg.public(now)
        pub["howto"] = self.say["lock"]["howto"]
        pub["server_t"] = round(now, 3)
        v["mg"] = pub
        v["line"] = self._lock_line(pub)
        if me is not None:
            v["mg"].update(mg.private(me.agent, now))

    def _lock_line(self, pub: dict[str, Any]) -> str:
        s = self.say["lock"]
        stage = pub["stage"]
        if stage == "intro":
            return str(self.say["final"]["trigger"])
        if stage == "ready":
            return str(s["ready"])
        if stage == "play":
            return str(s["play"])
        winners = pub.get("winners", [])
        if pub["opened_by"]:
            return str(s["opened"].format(name=agent_label(pub["opened_by"])))
        if not winners:
            return str(s["cap_none"])
        key = "result" if len(winners) == 1 else "results"
        return str(s["cap"] + " " + s[key].format(names=join_names(winners)))
