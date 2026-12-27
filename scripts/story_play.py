"""Open any case file as a real Nightcap game at a chosen round (AW-468).

    python scripts/story_play.py --case <case.json> --round 2

    from scripts.story_play import start, stop
    urls = start(Path("case.json"), 2)  # {"tv_url": ..., "phone_url": ...}
    stop()

It runs the real engine, API and screens with your case in place of the
evening's own. Robots hold the other three seats, play up to the round you ask
for, and keep playing. The game lives in memory in its own process, on its own
ports, on 127.0.0.1 only. Phones sign in the same way as in a home game, so it
needs the Firebase values in ``.env``. No model keys are read.

Guide: docs/toolkit/story-play.md
"""

from __future__ import annotations

import argparse
import asyncio
import atexit
import json
import logging
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import urllib.request
import webbrowser
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager, suppress
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path
from secrets import token_hex
from typing import Any
from uuid import UUID, uuid4

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker  # noqa: E402

from engine.arc.models import ArcDefinition  # noqa: E402
from engine.case.authored import (  # noqa: E402
    AuthoredCase,
    check_authored_case_file,
)
from engine.db.testing import make_sqlite_session_factory  # noqa: E402
from engine.mini_games.plugins import default_registry  # noqa: E402
from engine.mini_games.plugins._lock_race import is_hit  # noqa: E402
from engine.mini_games.runtime import MiniGameRuntime, RunStateError  # noqa: E402
from engine.session import phases  # noqa: E402
from engine.session.case_seating import (  # noqa: E402
    CaseRefusedAtStartError,
    cached_arc_case,
)
from engine.session.phases import RoundError, current_phase, tick  # noqa: E402
from engine.tests.rounds_support import Recorder  # noqa: E402
from scripts.evening_driver import (  # noqa: E402
    Clock,
    Evening,
    Seat,
    evening_arc,
    invented_case,
    registered_arc,
    utc,
)
from scripts.host_game import read_env  # noqa: E402
from scripts.host_net import port_busy  # noqa: E402
from scripts.host_supervisor import kill_tree  # noqa: E402

logger = logging.getLogger("story_play")
API_PORT = 8468
WEB_PORT = 5468
ROUND_COUNT = 4
VITE = ROOT / "dashboard" / "node_modules" / "vite" / "bin" / "vite.js"
# Ignored by git, and apart from the cache a game on port 5173 is using.
STATE = ROOT / "dashboard" / "node_modules" / ".story-play"
# The only .env values used. No model key and no database address is read.
ENV_KEYS = (
    "FIREBASE_PROJECT_ID",
    "FIREBASE_TOKEN_SIGNING_SERVICE_ACCOUNT",
    "FIREBASE_WEB_API_KEY",
    "GOOGLE_APPLICATION_CREDENTIALS",
)
ENV_FILE_VARIABLE = "ARCWRIGHT_ENV_FILE"
# Hands the game process the key that opens your seat.
SEAT_KEY_VARIABLE = "ARCWRIGHT_STORY_SEAT_KEY"
# Your seat's name. The screens write it into sentences such as "... accuses Sam".
YOU = "The Writer"
ROBOTS = ("Robo Ada", "Robo Bea", "Robo Cal")
# How the four seats play up to the chosen round. The first is yours, so you
# arrive holding findings.
LINEUP = ("shares", "hides", "gamer", "shares")
# Robot pacing in the live game, in seconds. All are guesses to tune by use.
ROBOT_PAUSE = 4  # before looking around, voting or saying ready
ROBOT_SKILL = 0.4  # how quick a robot is, from 0 to 1
RACE_HEAD_START = 30  # yours, in a mini-game that the first finisher ends
MOVE_ON_AFTER = 90  # on a page only the host can turn, if you do not
RACES = ("evidence-search-race", "lock-race")


class StoryPlayError(ValueError):
    """Why the game did not open, in words a person can act on."""


# --- the caller's side --------------------------------------------------------

_guard = threading.Lock()
_game: subprocess.Popen[str] | None = None
_screens: subprocess.Popen[str] | None = None
_ports: tuple[int, int] | None = None  # (API, screens)


def start(case_path: Path, round_number: int = 1) -> dict:
    """Open ``case_path`` at ``round_number``. Returns ``tv_url`` and
    ``phone_url``. A game this process opened before is replaced, so a changed
    case file shows in the new one. Raises StoryPlayError."""
    global _game, _screens, _ports
    case_path = Path(case_path).resolve()
    if not case_path.is_file():
        raise StoryPlayError(f"There is no case file at {case_path}")
    if round_number not in range(1, ROUND_COUNT + 1):
        raise StoryPlayError(f"Choose a round from 1 to {ROUND_COUNT}.")
    with _guard:
        env = _game_env()
        _require_screens()
        _end(_game)
        _game = None
        if _screens is not None and _screens.poll() is not None:
            _screens = None
        if _screens is None:
            _ports = (_free_port(API_PORT), _free_port(WEB_PORT))
        assert _ports is not None
        api_port, web_port = _ports
        STATE.mkdir(parents=True, exist_ok=True)
        ready = STATE / f"ready-{os.getpid()}.json"
        ready.unlink(missing_ok=True)
        seat_key = token_hex(32)
        try:
            _game = _spawn(
                [
                    sys.executable,
                    str(Path(__file__).resolve()),
                    "--serve",
                    "--case",
                    str(case_path),
                    "--round",
                    str(round_number),
                    "--api-port",
                    str(api_port),
                    "--ready-file",
                    str(ready),
                ],
                cwd=ROOT,
                env={**env, SEAT_KEY_VARIABLE: seat_key},
                log=STATE / "game.log",
            )
            if _screens is None:
                _screens = _spawn_screens(env, api_port, web_port)
            session_id = _wait_for_game(_game, ready)
            _wait_for_screens(_screens, web_port)
        except BaseException:
            _stop_locked()
            raise
        finally:
            ready.unlink(missing_ok=True)
    web = f"http://127.0.0.1:{web_port}"
    return {
        "tv_url": f"{web}/display/{session_id}?join_base_url={web}",
        # The part after "#" never leaves the browser, so only whoever has
        # this link can open your seat.
        "phone_url": f"{web}/v1/story/phone#{seat_key}",
    }


def stop() -> None:
    """End the game this process opened, and its screens. Nothing else."""
    with _guard:
        _stop_locked()


def _stop_locked() -> None:
    global _game, _screens, _ports
    _end(_game)
    _end(_screens)
    _game = _screens = _ports = None


def _end(process: subprocess.Popen[str] | None) -> None:
    if process is None:
        return
    with suppress(OSError):
        if process.stdin:
            process.stdin.close()
    kill_tree(process)


atexit.register(stop)


def _free_port(preferred: int) -> int:
    if not port_busy(preferred):
        return preferred
    import socket

    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        return int(probe.getsockname()[1])


def _env_file() -> Path:
    return Path(os.environ.get(ENV_FILE_VARIABLE) or ROOT / ".env")


def _game_env() -> dict[str, str]:
    path = _env_file()
    values = read_env(path) if path.is_file() else {}
    env = {
        key: value
        for key, value in os.environ.items()
        # A database address in this window must not reach the game.
        if key != "DATABASE_URL" and not key.startswith("POSTGRES_")
    }
    env.update({key: values[key] for key in ENV_KEYS if values.get(key)})
    missing = [key for key in ENV_KEYS[:3] if not env.get(key)]
    if missing:
        raise StoryPlayError(
            f"Phones cannot sign in: {', '.join(missing)} not found in {path}. "
            f"Run from the folder that holds your .env, or set {ENV_FILE_VARIABLE} "
            "to its path."
        )
    env["VITE_FIREBASE_WEB_API_KEY"] = env["FIREBASE_WEB_API_KEY"]
    env["PYTHONUNBUFFERED"] = "1"
    env["PYTHONIOENCODING"] = "utf-8"
    env["LITELLM_LOCAL_MODEL_COST_MAP"] = "True"
    env["NO_COLOR"] = "1"
    return env


def _require_screens() -> None:
    if shutil.which("node") is None:
        raise StoryPlayError("Node is not installed. Install Node.js LTS.")
    if not VITE.is_file() or not (ROOT / "sdk" / "dist" / "index.js").is_file():
        raise StoryPlayError(
            "The screen packages are not installed. In this folder run: "
            "npm ci --prefix sdk, then npm run build --prefix sdk, "
            "then npm ci --prefix dashboard"
        )


def _spawn(
    command: list[str], *, cwd: Path, env: dict[str, str], log: Path
) -> subprocess.Popen[str]:
    # The open stdin is the lifeline: both programs exit when it closes, so
    # nothing is left running if this process dies without calling stop().
    with log.open("w", encoding="utf-8") as output:
        return subprocess.Popen(
            command,
            cwd=cwd,
            env=env,
            stdin=subprocess.PIPE,
            stdout=output,
            stderr=subprocess.STDOUT,
            text=True,
            start_new_session=os.name != "nt",
        )


def _spawn_screens(
    env: dict[str, str], api_port: int, web_port: int
) -> subprocess.Popen[str]:
    """The dashboard's own Vite setup, pointed at this game's API."""
    env = {key: value for key, value in env.items() if key != "CI"}
    config = STATE / "vite.config.mjs"
    config.write_text(
        'import base from "../../vite.config";\n'
        "export default {\n"
        "  ...base,\n"
        f'  cacheDir: "node_modules/.story-play/cache-{web_port}",\n'
        "  server: { ...base.server, proxy: { '/v1': "
        f'{{ target: "http://127.0.0.1:{api_port}", changeOrigin: true }} }} }},\n'
        "};\n",
        encoding="utf-8",
    )
    return _spawn(
        [
            shutil.which("node") or "node",
            str(VITE),
            "--config",
            str(config),
            "--host",
            "127.0.0.1",
            "--port",
            str(web_port),
            "--strictPort",
        ],
        cwd=ROOT / "dashboard",
        env=env,
        log=STATE / "screens.log",
    )


def _log_tail(name: str, lines: int = 15) -> str:
    try:
        text = (STATE / name).read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""
    return "\n".join(text.strip().splitlines()[-lines:])


def _wait_for_game(process: subprocess.Popen[str], ready: Path) -> str:
    deadline = time.monotonic() + 90
    while time.monotonic() < deadline:
        answer = None
        with suppress(OSError, ValueError):  # not written yet
            answer = json.loads(ready.read_text(encoding="utf-8"))
        # Outside the suppress: a StoryPlayError is a ValueError too.
        if answer is not None:
            if "refused" in answer:
                raise StoryPlayError(answer["refused"])
            return str(answer["session_id"])
        if process.poll() is not None and not ready.exists():
            break
        time.sleep(0.05)
    raise StoryPlayError(f"The game did not start.\n{_log_tail('game.log')}")


def _wait_for_screens(process: subprocess.Popen[str], web_port: int) -> None:
    deadline = time.monotonic() + 60
    while time.monotonic() < deadline and process.poll() is None:
        with suppress(OSError):
            urllib.request.urlopen(f"http://127.0.0.1:{web_port}/", timeout=2).close()
            return
        time.sleep(0.05)
    raise StoryPlayError(f"The screens did not start.\n{_log_tail('screens.log')}")


# --- the game's own process ---------------------------------------------------


def now() -> datetime:
    return datetime.now(timezone.utc)


class _Live(Recorder):
    """Keeps what robots publish and sends it on to the screens."""

    def __init__(self, bus: Any) -> None:
        super().__init__()
        self.bus = bus

    async def __call__(self, event: Any) -> Any:
        return await super().__call__(await self.bus.publish(event))


class Robots(Evening):
    """The evening driver's pretend players, without its privacy checks. They
    read every screen, which is slow and is not this tool's job."""

    async def observe(self, *, phones: bool = True) -> None:
        return

    def check_events(self) -> None:
        return

    async def play_to(self, round_number: int) -> None:
        """Play on a clock set in the past, then enter the chosen round now, so
        its countdown is right on the screens."""
        before = "briefing_room" if round_number == 1 else f"round_{round_number - 1}"
        last = len(next(b for b in self.arc.beats if b.beat_id == before).phases) - 1
        self.clock.now = now() - timedelta(hours=6)
        await self.clock.tick()
        for _ in range(200):
            state = await current_phase(self.db, self.clock.session_id)
            assert state is not None, "the evening has no phase"
            if (state.beat_id, state.phase_index) == (before, last):
                break
            await self._step(state)
        self.clock.now = now()
        await tick(self.db, self.clock.session_id, self.clock.now, self.rec)

    async def live(self, db: Any, seen: dict[str, Any]) -> None:
        """One look at the running game, for the robot seats only. ``seen``
        carries what has already been done."""
        self.db = self.clock.db = db
        session_id = self.clock.session_id
        self.clock.now = now()
        state = await current_phase(db, session_id)
        if state is None or state.status != "running":
            seen.pop("key", None)  # a pause restarts the robots' wait
            return
        key = (state.entry, state.briefing, state.result_run_id)
        if seen.get("key") != key:
            seen.update(key=key, since=now(), done=set(), turned=False)
        waited = (now() - seen["since"]).total_seconds()
        if waited < ROBOT_PAUSE:
            return
        view = await phases.round_view(db, session_id, self.clock.now)
        game = state.phase == "mini_game" and not (
            state.briefing or state.result_run_id
        )
        if game:
            await self._play_game(state, waited, seen)
        elif state.phase == "commit" and not state.briefing:
            if "filed" not in seen["done"]:
                seen["done"].add("filed")
                await self._file(db)
        else:
            if state.phase == "choices" and not state.briefing:
                if "looked" not in seen["done"]:
                    seen["done"].add("looked")
                    await self._investigate(state)
            await self._say_ready()
        if view.host_paced and waited > MOVE_ON_AFTER and not seen["turned"]:
            seen["turned"] = True
            await phases.host_move_on(
                db, session_id, now(), self.rec, phase_entry=state.entry
            )

    async def _say_ready(self) -> None:
        for seat in self.seats:
            try:
                await phases.mark_ready(
                    self.db,
                    self.clock.session_id,
                    seat.participant,
                    now(),
                    self.rec,
                )
            except RoundError:
                return  # this step does not wait for players

    async def _play_game(self, state: Any, waited: float, seen: dict[str, Any]) -> None:
        runtime = MiniGameRuntime(
            self.db,
            self.rec.bus,
            default_registry(),
            clock=lambda: self.clock.now,
        )
        run = await runtime.get_active_run(self.clock.session_id)
        if run is None or run.status in ("completed", "timed_out"):
            return
        if (
            runtime._decode_snapshot(run).mechanic_type in RACES
            and waited < RACE_HEAD_START
        ):
            return
        eligible = set(state.result_eligible)
        movers = [
            s for s in self.seats if not eligible or str(s.participant) in eligible
        ]
        # The races are judged by when a tap arrives, so they are played in real
        # time. The driver's own moves are timed from the start of the game.
        kind = runtime._decode_snapshot(run).mechanic_type
        if kind == "lock-race":
            await self._tap_lock(runtime, run, movers, waited - RACE_HEAD_START)
        elif kind == "evidence-search-race":
            await self._tap_search(runtime, run, movers, waited - RACE_HEAD_START)
        else:
            await self._act(
                runtime,
                run,
                runtime._mechanic_state(run),
                movers,
                {s.number: ROBOT_SKILL for s in movers},
                seen["since"],  # their moves are timed from when the game began
                seen["done"],
            )

    async def _tap_lock(
        self, runtime: MiniGameRuntime, run: Any, movers: list[Any], racing: float
    ) -> None:
        """At most one tap a seat each look: the latest moment just gone when
        the gold was under its marker. If there was none, the next look tries."""
        rules = runtime._decode_snapshot(run).rules
        for seat in movers:
            board = runtime._mechanic_state(run)
            who = str(seat.character)
            if run.status != "active" or who not in board["pins"]:
                return
            pin = board["pins"][who]
            if who in board["finish"] or pin >= board["total"]:
                continue
            began = utc(datetime.fromisoformat(board["started_at"]))
            arrived = round((self.clock.now - began).total_seconds() * 1000)
            ready = max(
                rules["lead_ms"],
                board["since"][who] + int((1 - ROBOT_SKILL) * 6000),
                board["jam_until"][who],
                board["lock_until"][who],
            )
            earliest = max(ready, arrived - rules["max_lag_ms"])
            hit = next(
                (
                    at
                    for at in range(arrived, earliest - 1, -5)
                    if is_hit(rules, board["seed"], pin, board["since"][who], at)
                ),
                None,
            )
            if hit is not None:
                move = {"tap": True, "at_ms": hit}
                await self._send(runtime, run, seat, f"pin-{pin}-{arrived}", move)

    async def _tap_search(
        self, runtime: MiniGameRuntime, run: Any, movers: list[Any], racing: float
    ) -> None:
        """Each seat finds its next item, a few seconds after its last."""
        for seat in movers:
            board = runtime._mechanic_state(run)
            if run.status != "active":
                return
            claims = board.get("claims", {})
            left = [
                item
                for item in board["wanted"]
                if str(seat.character) not in claims.get(item, [])
            ]
            found = len(board["wanted"]) - len(left)
            if not left or racing < found * (1 - ROBOT_SKILL) * 8:
                continue
            x, y = board["spots"][left[0]][0][:2]
            move = {"action": "tap", "x": x, "y": y}
            await self._send(runtime, run, seat, f"find-{left[0]}", move)

    async def _send(
        self,
        runtime: MiniGameRuntime,
        run: Any,
        seat: Any,
        key: str,
        move: dict[str, Any],
    ) -> None:
        with suppress(RunStateError):  # somebody was quicker, or the game ended
            await runtime.submit_action(
                run.run_id,
                f"{seat.number}-{key}",
                seat.character,
                move,
                participant_id=seat.participant,
            )

    async def _file(self, db: Any) -> None:
        session_id = self.clock.session_id
        for seat in self.seats:
            state = await current_phase(db, session_id)
            if state is None or state.phase != "commit":
                return
            await self._remember(seat)
            form = await phases.read_theory_form(
                db, session_id, seat.participant, now()
            )
            answers, proof = self._answers(seat, form)
            if len(answers) < len(self.case.solution):
                continue
            await phases.save_theory_draft(
                db, session_id, seat.participant, answers, proof, now(), self.rec
            )
            await phases.lock_theory(db, session_id, seat.participant, now(), self.rec)


async def _checked_case(arc: ArcDefinition, path: Path) -> AuthoredCase:
    """The case, or StoryPlayError saying which rules it breaks."""
    try:
        case, check = check_authored_case_file(
            path,
            beat_order=[beat.beat_id for beat in arc.beats],
            budget=arc.choice_config.budget,
        )
    except (OSError, UnicodeDecodeError) as error:
        raise StoryPlayError(f"Cannot read the case file: {error}") from error
    if case is None or not check.passed:
        lines = [
            f"  {outcome.name}: {problem}"
            for outcome in check.outcomes
            if outcome.status == "fail"
            for problem in outcome.problems[:5]
        ]
        raise StoryPlayError("The case fails the check:\n" + "\n".join(lines))
    try:
        await cached_arc_case(arc)  # the rule a game start adds
    except CaseRefusedAtStartError as refused:
        raise StoryPlayError(str(refused)) from refused
    return case


class _Turn:
    """Whose turn it is to touch the game.

    The database is in memory with a single connection, so two sessions open at
    once would share one transaction. The engine also has a delivery lock, which
    its tick takes before the database and a request takes after it; as two
    locks they can wait on each other for ever. So here they are one lock, which
    the task that holds it may take again.
    """

    def __init__(self) -> None:
        self.lock = asyncio.Lock()
        self.owner: asyncio.Task[Any] | None = None
        self.depth = 0

    async def take(self) -> None:
        task = asyncio.current_task()
        if self.owner is not task:
            await self.lock.acquire()
            self.owner = task
        self.depth += 1

    def give_back(self) -> None:
        self.depth -= 1
        if not self.depth:
            self.owner = None
            self.lock.release()

    @asynccontextmanager
    async def delivery(self, session_id: UUID) -> AsyncIterator[None]:
        """Stands in for ``phases.delivery_lock``."""
        await self.take()
        try:
            yield
        finally:
            self.give_back()


class _OneAtATime(AsyncSession):
    """One database session at a time."""

    turn: _Turn

    async def __aenter__(self) -> _OneAtATime:
        await self.turn.take()
        return self

    async def __aexit__(self, *exc: Any) -> None:
        try:
            await self.close()
        finally:
            self.turn.give_back()


@dataclass
class Built:
    """A game played up to the chosen round, ready to serve."""

    factory: async_sessionmaker[AsyncSession]
    robots: Robots
    session_id: UUID
    join_code: str
    attempt_key: str

    async def robots_look(self, seen: dict[str, Any]) -> None:
        async with self.factory() as db:
            await self.robots.live(db, seen)
            await db.commit()


@asynccontextmanager
async def built_game(case_path: Path, round_number: int) -> AsyncIterator[Built]:
    """A database in memory holding the game, with the arc reading your case."""
    import engine.db.session as database
    from api.routers.events import _get_or_create_session_state
    from engine.session.service import _session_service

    store, _ = await make_sqlite_session_factory()
    turn = _OneAtATime.turn = _Turn()
    factory = async_sessionmaker(store, class_=_OneAtATime, expire_on_commit=False)
    before = database._engine, database._session_factory
    database._engine, database._session_factory = store, factory
    delivery_lock = phases.delivery_lock
    phases.delivery_lock = turn.delivery  # this process only
    try:
        arc = evening_arc(case_path)
        with registered_arc(arc):
            case = await _checked_case(arc, case_path)
            attempt_key = os.environ.get(SEAT_KEY_VARIABLE) or token_hex(32)
            async with factory() as db:
                created, _ = await _session_service.create_session(
                    db, arc_id=arc.arc_id, host_account_id=uuid4()
                )
                session_id: UUID = created.session_id
                # You join first, so the host seat is yours.
                seated = [
                    await _session_service.lobby_join(
                        db,
                        join_code=created.join_code,
                        display_name=name,
                        join_attempt_key=attempt_key if name == YOU else None,
                    )
                    for name in (YOU, *ROBOTS)
                ]
                await _session_service.start_session(db, session_id)
                robots = Robots(db, arc, case, LINEUP, "natural", seed=1)
                robots.seats = [
                    Seat(number, kind, p.participant_id, p.character_id)
                    for number, (kind, p) in enumerate(zip(LINEUP, seated), start=1)
                ]
                robots.rec = _Live(_get_or_create_session_state(session_id)[0])
                robots.clock = Clock(db, session_id, robots.rec)
                await robots.play_to(round_number)
                await db.commit()
            del robots.seats[0]  # from here your seat is yours alone
            yield Built(factory, robots, session_id, created.join_code, attempt_key)
    finally:
        database._engine, database._session_factory = before
        phases.delivery_lock = delivery_lock
        await store.dispose()


async def _run_game(
    case_path: Path, round_number: int, api_port: int, ready_file: Path
) -> None:
    import uvicorn
    from fastapi.responses import HTMLResponse

    import api.main
    from api.main import app

    async def no_model_library() -> None:
        """This game has no model keys, and loading it slows every start."""

    api.main.load_model_library = no_model_library

    async with built_game(case_path, round_number) as game:
        # The API answers any web page (CORS "*"), so no secret is served.
        app.add_api_route("/v1/story/seat", lambda: {"join_code": game.join_code})
        app.add_api_route(
            "/v1/story/phone", lambda: HTMLResponse(PHONE_PAGE), methods=["GET"]
        )
        server = uvicorn.Server(
            uvicorn.Config(app, host="127.0.0.1", port=api_port, log_level="warning")
        )
        serving = asyncio.create_task(server.serve())
        while not server.started and not serving.done():
            await asyncio.sleep(0.02)
        if server.started:
            _tell(ready_file, {"session_id": str(game.session_id)})
        seen: dict[str, Any] = {}
        while not serving.done():
            await asyncio.sleep(1)
            try:
                await game.robots_look(seen)
            except Exception:  # a robot's bad move must not end your game
                logger.exception("robot move failed")
        await serving


# Your seat, using the screens' own join and sign-in code.
PHONE_PAGE = """<!doctype html>
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Story play</title>
<p id="status">Opening your seat...</p>
<script type="module">
  import { joinLobby } from "/src/api/lobby.ts";
  import { exchangePlayerToken } from "/src/api/auth.ts";
  import { seatStore } from "/src/api/seatStore.ts";
  try {
    const key = location.hash.slice(1);
    if (!key) throw new Error("Open the whole phone link, with the part after #.");
    const game = await (await fetch("/v1/story/seat")).json();
    const seat = await joinLobby("__SEAT_NAME__", game.join_code, fetch, key);
    const saved = seatStore.save({
      gameId: seat.session_id,
      joinCode: game.join_code,
      participantId: seat.participant_id,
      characterId: seat.character_id,
      displayName: seat.display_name,
      joinToken: seat.join_token,
      auth: await exchangePlayerToken(seat.player_token),
    });
    if (!saved) throw new Error("This browser would not save the seat.");
    location.replace("/join?code=" + game.join_code);
  } catch (error) {
    document.getElementById("status").textContent =
      "Could not open your seat: " + error.message;
  }
</script>
""".replace("__SEAT_NAME__", YOU)


def _tell(ready_file: Path, answer: dict[str, str]) -> None:
    partial = ready_file.with_suffix(".part")
    partial.write_text(json.dumps(answer), encoding="utf-8")
    partial.replace(ready_file)


def _watch_the_caller() -> None:
    """Exit when the caller's pipe closes. The pipe is moved off stdin first:
    on Windows, a thread waiting to read stdin stalls any program started
    meanwhile, and Google's sign-in library starts one."""
    lifeline = os.dup(0)  # not inherited by programs started from here
    nothing = os.open(os.devnull, os.O_RDONLY)
    os.dup2(nothing, 0)
    os.close(nothing)

    def wait() -> None:
        with suppress(OSError):
            while os.read(lifeline, 1024):
                pass
        os._exit(0)

    threading.Thread(target=wait, daemon=True).start()


def serve(case_path: Path, round_number: int, api_port: int, ready_file: Path) -> int:
    """Run one game until the caller closes our stdin."""
    _watch_the_caller()
    logging.basicConfig(level=logging.WARNING)
    try:
        asyncio.run(_run_game(case_path, round_number, api_port, ready_file))
    except StoryPlayError as error:
        _tell(ready_file, {"refused": str(error)})
        return 2
    return 0


def invented_case_file() -> Path:
    """The committed invented case, written where the game can read it."""
    directory = Path(tempfile.gettempdir()) / "arcwright-story-play"
    directory.mkdir(exist_ok=True)
    return invented_case(directory)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=(__doc__ or "").partition("\n")[0])
    parser.add_argument("--case", type=Path, help="default: the invented case")
    parser.add_argument("--round", type=int, default=1, dest="round_number")
    parser.add_argument("--env-file", type=Path, help="default: .env in this folder")
    parser.add_argument("--no-open", action="store_true", help="print links only")
    parser.add_argument("--serve", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument("--api-port", type=int, help=argparse.SUPPRESS)
    parser.add_argument("--ready-file", type=Path, help=argparse.SUPPRESS)
    options = parser.parse_args(argv)
    if options.serve:
        return serve(
            options.case, options.round_number, options.api_port, options.ready_file
        )
    if options.env_file:
        os.environ[ENV_FILE_VARIABLE] = str(options.env_file.resolve())
    try:
        case = options.case or invented_case_file()
        urls = start(case, options.round_number)
    except StoryPlayError as error:
        print(f"[X] {error}", flush=True)
        return 1
    print(f"TV page:    {urls['tv_url']}\nPhone page: {urls['phone_url']}", flush=True)
    if not options.no_open:
        webbrowser.open(urls["tv_url"])
        webbrowser.open(urls["phone_url"])
    print("Ctrl+C ends the game.", flush=True)
    try:
        while _game is not None and _game.poll() is None:
            time.sleep(0.5)
        print(f"[X] The game stopped.\n{_log_tail('game.log')}", flush=True)
        return 1
    except KeyboardInterrupt:
        return 0
    finally:
        stop()


if __name__ == "__main__":
    sys.exit(main())
