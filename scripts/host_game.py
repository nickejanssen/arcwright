"""Host a case 1 home game with one command (AW-367).

    python scripts/host_game.py              start everything and create a game
    python scripts/host_game.py --continue   reconnect to the last game

Standard library only, so a missing package is reported, not crashed on.
The case file is only checked for existence. It is never opened.
"""

from __future__ import annotations

import argparse
import http.client
import importlib.util
import json
import os
import queue
import re
import shutil
import signal
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import webbrowser
from collections.abc import Callable
from contextlib import suppress
from dataclasses import dataclass
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from scripts import host_net, tap_times  # noqa: E402
from scripts import host_supervisor as supervisor_module  # noqa: E402
from scripts.rehearsal import REQUIRED_KEYS  # noqa: E402

DEFAULT_ARC_ID = "nightcap-agency-race-1a"
CHEAT_SHEET = "docs/roadmap/operations/session-1-host-cheat-sheet.md"
STATE_DIR = ".host-game"
API_PORT = 8000
WEB_PORT = 5173
API = f"http://127.0.0.1:{API_PORT}"
WEB = f"http://127.0.0.1:{WEB_PORT}"
VITE = "dashboard/node_modules/vite/bin/vite.js"
PACKAGES = (
    "fastapi",
    "uvicorn",
    "alembic",
    "sqlalchemy",
    "asyncpg",
    "dotenv",
    "firebase_admin",
    "litellm",
)
COMMANDS = {
    "start": "start",
    "pause": "pause",
    "resume": "resume",
    "end": "end",
    "move-on": "round/move-on",
}
CONFIRM = {
    "end": "end the game",
    "new": "leave this game and create a new one",
}
OPEN_STATUSES = ("created", "active", "paused")
COMMAND_HELP = (
    "Type: start, move-on, pause, resume, end, new, restart engine, "
    "restart screens, help. Ctrl+C stops everything."
)


def say(text: str) -> None:
    print(text, flush=True)


# --- checks -------------------------------------------------------------------


@dataclass(frozen=True)
class Problem:
    what: str
    fix: str


def _docker_running() -> bool:
    try:
        return (
            subprocess.run(
                ["docker", "info"], capture_output=True, timeout=30, check=False
            ).returncode
            == 0
        )
    except (OSError, subprocess.TimeoutExpired):
        return False


def _credentials() -> list[tuple[str, ...]]:
    # The routing layer is the only code allowed to name a provider (AGENTS.md).
    from engine.routing.router import required_credential_env_vars

    return required_credential_env_vars()


@dataclass(frozen=True)
class Probes:
    """What the checks ask the machine. Tests replace these."""

    python_version: tuple[int, ...] = tuple(sys.version_info[:3])
    has_module: Callable[[str], bool] = lambda name: (
        importlib.util.find_spec(name) is not None
    )
    which: Callable[[str], str | None] = shutil.which
    docker_running: Callable[[], bool] = _docker_running
    port_busy: Callable[[int], bool] = host_net.port_busy
    lan_ip: Callable[[], str] = host_net.lan_ip
    credentials: Callable[[], list[tuple[str, ...]]] = _credentials


def read_env(path: Path) -> dict[str, str]:
    env: dict[str, str] = {}
    for raw_line in path.read_text(encoding="utf-8-sig").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        value = value.strip()
        if len(value) > 1 and value[0] == value[-1] and value[0] in "\"'":
            value = value[1:-1]
        env[key.strip()] = value
    return env


def case_file_for(root: Path, arc_id: str) -> str | None:
    """The case file the arc names. Raises LookupError for an unknown arc."""
    registry = json.loads((root / "config/arcs.json").read_text(encoding="utf-8"))
    for entry in registry["arcs"]:
        if arc_id.startswith(entry["id_prefix"]):
            arc = json.loads((root / entry["path"]).read_text(encoding="utf-8"))
            return arc.get("case_file")
    raise LookupError(arc_id)


def comparison_arc_id(root: Path, arc_id: str, comparison: str) -> str:
    """Select an authored slot variant without modifying the arc or saved room."""
    registry = json.loads((root / "config/arcs.json").read_text(encoding="utf-8"))
    for entry in registry["arcs"]:
        if arc_id.startswith(entry["id_prefix"]):
            variants = entry.get("mini_game_comparisons", {})
            if comparison in variants:
                return f"{arc_id}+compare={comparison}"
            choices = ", ".join(variants) or "none"
            raise ValueError(
                f"Unknown comparison {comparison!r}. Available: {choices}."
            )
    raise ValueError(f"Unknown arc {arc_id!r}.")


def preflight(root: Path, arc_id: str, probes: Probes) -> list[Problem]:
    """Every reason the game cannot start, each with its fix."""
    found: list[Problem] = []

    def problem(what: str, fix: str) -> None:
        found.append(Problem(what, fix))

    if probes.python_version < (3, 11):
        problem("Python is older than 3.11.", "Install Python 3.11 or newer.")
    missing = [name for name in PACKAGES if not probes.has_module(name)]
    if missing:
        problem(
            f"Python packages are missing: {', '.join(missing)}.",
            "Run: python -m pip install -r requirements.txt",
        )

    if probes.which("docker") is None:
        problem("Docker is not installed.", "Install Docker Desktop and open it.")
    elif not probes.docker_running():
        problem(
            "Docker is not running.",
            "Open Docker Desktop and wait until it says the engine is running.",
        )

    if probes.which("node") is None:
        problem(
            "Node is not installed.", "Install Node.js LTS, then open a new window."
        )
    installed = (
        VITE,
        "sdk/dist/index.js",
        "dashboard/node_modules/@arcwright/sdk/package.json",
    )
    if not all((root / name).is_file() for name in installed):
        problem(
            "The screen packages are not installed.",
            "Run: npm ci --prefix sdk   then: npm ci --prefix dashboard",
        )

    for port in (API_PORT, WEB_PORT):
        if probes.port_busy(port):
            problem(
                f"Something else is using port {port}.",
                "Close the older game window. To find the program, run: "
                f"Get-NetTCPConnection -LocalPort {port} -State Listen",
            )
    if probes.lan_ip().startswith("127."):
        problem("This PC has no Wi-Fi address.", "Connect to your home Wi-Fi.")

    env_file = root / ".env"
    if not env_file.is_file():
        problem(
            "There is no .env file in this folder.",
            "Run this from the arcwright folder that holds your .env file.",
        )
    else:
        env = read_env(env_file)
        blank = [key for key in REQUIRED_KEYS if not env.get(key)]
        if not missing:
            try:
                blank += [
                    " or ".join(names)
                    for names in probes.credentials()
                    if not any(env.get(name) for name in names)
                ]
            except Exception as error:  # report it with the other problems
                problem(
                    f"The model settings did not load ({type(error).__name__}).",
                    "Run: python -m pip install -r requirements.txt",
                )
        if blank:
            problem(
                f".env is missing values for: {', '.join(blank)}.",
                "Open .env and fill them in.",
            )

    try:
        case_file = case_file_for(root, arc_id)
    except (LookupError, OSError, ValueError):
        problem(f"The arc '{arc_id}' cannot be read.", "Check the --arc value.")
    else:
        if case_file and not (root / case_file).is_file():
            problem(
                f"The case file is missing: {case_file}",
                "Copy your converted case file to that path.",
            )
    return found


# --- repair advice ------------------------------------------------------------


def _plain(cell: str) -> str:
    cell = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", cell)
    return cell.replace("**", "").replace("`", "").strip()


class Advice:
    """The cheat sheet's "When it breaks" table, so the advice has one home."""

    def __init__(
        self, rows: list[tuple[str, str, str]], source: str = CHEAT_SHEET
    ) -> None:
        self._rows = rows
        self._source = source

    @classmethod
    def load(cls, path: Path) -> Advice:
        try:
            text = path.read_text(encoding="utf-8")
        except OSError:
            return cls([], str(path))
        section = text.partition("## When it breaks\n")[2].partition("\n## ")[0]
        rows = []
        for line in section.splitlines():
            cells = [_plain(cell) for cell in line.strip().strip("|").split("|")]
            if line.startswith("|") and len(cells) == 3:
                rows.append((cells[0], cells[1], cells[2]))
        return cls(rows[2:], str(path))  # drop the heading and divider rows

    def titles(self) -> list[str]:
        return [title for title, _, _ in self._rows]

    def text(self, key: str) -> str:
        for title, action, give_up in self._rows:
            if title.startswith(key):
                return f"{title}\n  Do this: {action}\n  Give up when: {give_up}"
        return f"{key}: see 'When it breaks' in {self._source}"


# --- the game -----------------------------------------------------------------


class HostError(Exception):
    """Something to tell the host in plain words."""


def http_json(
    method: str,
    url: str,
    *,
    headers: dict[str, str] | None = None,
    body: dict[str, Any] | None = None,
    form: dict[str, str] | None = None,
    timeout: int = 15,
) -> dict[str, Any]:
    """One web call. Errors never carry the address, which can hold a key."""
    headers = dict(headers or {})
    data = None
    if body is not None:
        data = json.dumps(body).encode()
        headers["Content-Type"] = "application/json"
    elif form is not None:
        data = urllib.parse.urlencode(form).encode()
        headers["Content-Type"] = "application/x-www-form-urlencoded"
    request = urllib.request.Request(url, data=data, method=method, headers=headers)
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return json.loads(response.read() or b"{}")
    except urllib.error.HTTPError as error:
        detail = error.read().decode("utf-8", errors="replace").strip()
        raise HostError(f"HTTP {error.code}: {detail[:300] or error.reason}") from None
    except (OSError, ValueError, http.client.HTTPException) as error:
        raise HostError(
            f"No usable answer ({type(error).__name__}). Check the internet and "
            "the engine, then try again."
        ) from None


class Game:
    """One game and the host's sign-in for it."""

    def __init__(
        self,
        *,
        env: dict[str, str],
        arc_id: str,
        state_file: Path,
        http: Callable[..., dict[str, Any]] = http_json,
    ) -> None:
        self._env = env
        self.arc_id = arc_id
        self._state_file = state_file
        self._http = http
        self.session_id: str | None = None
        self._refresh_token: str | None = None

    def _web_url(self, base: str) -> str:
        return f"{base}?key={self._env['FIREBASE_WEB_API_KEY']}"

    def create(self) -> tuple[str, str]:
        created = self._http(
            "POST",
            f"{API}/v1/sessions",
            headers={"X-Api-Key": self._env["ARCWRIGHT_API_KEY"]},
            body={"arc_id": self.arc_id},
            timeout=90,
        )
        # The sign-in must be taken within an hour of creating the game.
        refresh_token = self._sign_in(created.get("host_token"))
        if not created.get("session_id") or not refresh_token:
            raise HostError("The game was created but the host sign-in was not.")
        return str(created["session_id"]), refresh_token

    def _sign_in(self, custom_token: object) -> str:
        """Trade the engine's host token for one that lasts. "" if none came."""
        signed = self._http(
            "POST",
            self._web_url(
                "https://identitytoolkit.googleapis.com/v1/accounts:signInWithCustomToken"
            ),
            body={"token": custom_token, "returnSecureToken": True},
            timeout=30,
        )
        return str(signed.get("refreshToken") or "")

    def _host_headers(self) -> dict[str, str]:
        token = self._http(
            "POST",
            self._web_url("https://securetoken.googleapis.com/v1/token"),
            form={
                "grant_type": "refresh_token",
                "refresh_token": str(self._refresh_token),
            },
            timeout=30,
        ).get("id_token")
        return {"Authorization": f"Bearer {token}"}

    def follow_retry(self) -> None:
        """Move to the game Try again made from this one. The engine gives its
        host sign-in only to the holder of this game's."""
        seen: set[str] = set()
        while self.session_id and self.session_id not in seen:
            seen.add(self.session_id)
            lobby = self._public(self.session_id, "lobby")
            if not lobby.get("retry_session_id"):
                return
            given = self._http(
                "POST",
                f"{API}/v1/sessions/{self.session_id}/retry/host-token",
                headers=self._host_headers(),
                timeout=30,
            )
            refresh_token = self._sign_in(given.get("host_token"))
            if not given.get("session_id") or not refresh_token:
                raise HostError("No host sign-in for the new game.")
            self.adopt(str(given["session_id"]), refresh_token)

    def adopt(self, session_id: str, refresh_token: str) -> None:
        """Save a newly created game only after any guarded replacement succeeds."""
        self._state_file.parent.mkdir(parents=True, exist_ok=True)
        self._state_file.write_text(
            json.dumps(
                {
                    "session_id": session_id,
                    "refresh_token": refresh_token,
                }
            ),
            encoding="utf-8",
        )
        self.session_id, self._refresh_token = session_id, refresh_token

    def last_session_id(self) -> str | None:
        """The game this one would replace: the open one, or the saved one."""
        if self.session_id:
            return self.session_id
        try:
            saved = json.loads(self._state_file.read_text(encoding="utf-8"))
            return str(saved["session_id"])
        except (OSError, ValueError, KeyError, TypeError):
            return None

    def _public(self, session_id: str, page: str) -> dict[str, Any]:
        return self._http("GET", f"{API}/v1/sessions/{session_id}/{page}")

    def newest(self, session_id: str) -> str:
        """The game Try again made from this one, however many times over."""
        seen = {session_id}
        while True:
            successor = self._public(session_id, "lobby").get("retry_session_id")
            if not successor or successor in seen:
                return session_id
            session_id = str(successor)
            seen.add(session_id)

    def is_over(self, session_id: str, status: object) -> bool:
        """Ended, or played to the last page with nobody typing end. The engine
        lets the host try again on the same rule."""
        if status in ("completed", "abandoned"):
            return True
        if status != "active":
            return False
        if self._public(session_id, "lobby").get("is_terminal") is not True:
            return False
        now = self._public(session_id, "round")
        return (now.get("phase"), now.get("status")) == ("recap", "ended")

    def state_of(self, session_id: str) -> dict[str, Any]:
        return self._http(
            "GET",
            f"{API}/v1/sessions/{session_id}",
            headers={"X-Api-Key": self._env["ARCWRIGHT_API_KEY"]},
        )

    def supersede(self, previous: str, successor: str, *, allow_running: bool) -> None:
        """Tell the engine the game just created has replaced ``previous``."""
        self._http(
            "POST",
            f"{API}/v1/sessions/{previous}/superseded-by",
            headers={"X-Api-Key": self._env["ARCWRIGHT_API_KEY"]},
            body={"session_id": successor, "allow_running": allow_running},
        )

    def reconnect(self) -> None:
        try:
            saved = json.loads(self._state_file.read_text(encoding="utf-8"))
            session_id = str(saved["session_id"])
            refresh_token = str(saved["refresh_token"])
        except (OSError, ValueError, KeyError, TypeError):
            raise HostError("There is no saved game to continue.") from None
        self.session_id, self._refresh_token = session_id, refresh_token
        try:
            self.follow_retry()
            if self.state_of(str(self.session_id)).get("status") not in OPEN_STATUSES:
                raise HostError("The last game is over.")
        except HostError:
            self.session_id = self._refresh_token = None
            raise

    def join_code(self) -> str | None:
        try:
            lobby = self._public(str(self.session_id), "lobby")
        except HostError:
            return None
        code = lobby.get("join_code")
        return code if isinstance(code, str) and code else None

    def send(self, command: str) -> str:
        """Send a host command and return the game's status afterwards."""
        if self.session_id is None or self._refresh_token is None:
            raise HostError("There is no game yet. Type new to create one.")
        self.follow_retry()
        headers = self._host_headers()
        result = self._http(
            "POST",
            f"{API}/v1/sessions/{self.session_id}/{COMMANDS[command]}",
            headers=headers,
            timeout=90,
        )
        return str(result.get("status", ""))


class Host:
    """What the person hosting can type."""

    def __init__(
        self,
        *,
        game: Game,
        supervisor: Any,
        advice: Advice,
        address: str,
        say: Callable[[str], None] = say,
        open_page: Callable[[str], Any] = webbrowser.open,
    ) -> None:
        self.game = game
        self.supervisor = supervisor
        self.advice = advice
        self.address = address
        self._say = say
        self._open_page = open_page
        self._confirming = ""

    def _show_game(self) -> None:
        join = f"http://{self.address}:{WEB_PORT}"
        tv = f"{WEB}/display/{self.game.session_id}?join_base_url={join}"
        code = self.game.join_code()
        phone = "scan the QR code on the TV"
        if code:
            query = urllib.parse.urlencode({"code": code})
            phone = f"{join}/join?{query}  (or {phone})"
        self._say(
            "\n" + "=" * 68 + f"\nTV page:  {tv}\n"
            f"Phones:   {phone}\n" + "=" * 68 + f"\n{COMMAND_HELP}"
        )
        self._open_page(tv)

    def new_game(self) -> None:
        # A game open here was replaced on purpose: new was typed twice. A game
        # only found in the saved file may still be running, and is closed only
        # if it never started. One that is over is left as it ended.
        confirmed = self.game.session_id is not None
        previous = self.game.last_session_id()
        saved_room = False
        different_arc = False
        continue_help = "Restart using python scripts/host_game.py --continue."
        if previous:
            try:
                previous = self.game.newest(previous)
                if not confirmed:
                    state = self.game.state_of(previous)
                    status = state.get("status")
                    over = self.game.is_over(previous, status)
            except HostError:
                if not confirmed:
                    self._say(f"[X] Could not check the saved game. {continue_help}")
                    return
        if previous and not confirmed:
            if status != "created" and not over:
                self._say(f"[X] A game may still be running. {continue_help}")
                return
            saved_room = status == "created"
            saved_arc = state.get("arc_id")
            different_arc = (
                saved_room
                and isinstance(saved_arc, str)
                and bool(saved_arc)
                and saved_arc != self.game.arc_id
            )
        self._say("[..] Creating the game.")
        try:
            session_id, refresh_token = self.game.create()
        except HostError as error:
            self._say(f"[X] No game was created. {error}\nType new to try again.")
            return
        if previous and saved_room and not different_arc:
            try:
                self.game.supersede(previous, session_id, allow_running=False)
            except HostError:
                self._say(f"[X] Could not replace the saved game. {continue_help}")
                return
        self.game.adopt(session_id, refresh_token)
        if different_arc:
            self._say(
                "[!] The old lobby is still open. Phones can join this game with the code on the TV."
            )
        if previous and confirmed:
            try:
                self.game.supersede(previous, session_id, allow_running=True)
            except HostError:
                self._say(
                    "[!] Could not tell phones in the old room about this one. "
                    "They can join with the code on the TV."
                )
        self._show_game()

    def continue_game(self) -> None:
        try:
            self.game.reconnect()
        except HostError as error:
            self._say(f"[X] {error}\nType new to create a game.")
            return
        self._show_game()

    def handle(self, typed: str) -> None:
        command = " ".join(typed.lower().split())
        if not command:
            return
        confirmed = self._confirming == command
        self._confirming = ""
        # Nothing to lose when there is no game yet.
        if command in CONFIRM and self.game.session_id and not confirmed:
            self._confirming = command
            self._say(f"Type {command} again to {CONFIRM[command]}.")
        elif command == "new":
            self.new_game()
        elif command in COMMANDS:
            try:
                status = self.game.send(command)
            except HostError as error:
                self._say(f"[X] {command} did not work. {error}")
            else:
                self._say(f"[ok] {command}" + (f" (game: {status})" if status else ""))
        elif command in ("restart engine", "restart screens"):
            self.supervisor.restart(command.split()[1])
        elif command == "help":
            self._say("\n".join(self._help_lines()))
        elif command.isdigit() and 0 < int(command) <= len(self.advice.titles()):
            self._say(self.advice.text(self.advice.titles()[int(command) - 1]))
        else:
            self._say(f"'{command}' is not a command. Type help.")

    def _help_lines(self) -> list[str]:
        numbered = [f"{n}. {t}" for n, t in enumerate(self.advice.titles(), 1)]
        return ["Type a number to read what to do:", *numbered, COMMAND_HELP]


# --- what the night cost -----------------------------------------------------


def model_call_totals(log: Path, start: int) -> tuple[int, int, float]:
    """Calls, calls that used the cache, and estimated cost, from the engine's
    ``model_call`` lines after ``start``."""
    calls = cached = 0
    cost = 0.0
    with log.open("rb") as lines:
        lines.seek(start)
        for raw in lines:
            if b"model_call" not in raw:
                continue
            found = tap_times.fields(raw.decode("utf-8", errors="replace"))
            if "outcome" not in found:
                continue
            calls += 1
            cached += found.get("cached_tokens", "0") not in ("0", "None")
            with suppress(KeyError, ValueError):  # None: no price was known
                cost += float(found["est_cost_usd"])
    return calls, cached, cost


def night_cost(log: Path, start: int) -> str | None:
    try:
        calls, cached, cost = model_call_totals(log, start)
    except OSError:
        return None
    money = "under $0.01" if 0 < cost < 0.005 else f"about ${cost:.2f}"
    return (
        f"[ok] Since this window opened: {calls} AI call{'' if calls == 1 else 's'}, "
        f"{cached} used the cache, {money}."
    )


# --- running ------------------------------------------------------------------


def _run_command(command: list[str], *, cwd: Path, env: dict[str, str]) -> int:
    executable = shutil.which(command[0]) or command[0]
    try:
        return subprocess.run(
            [executable, *command[1:]],
            cwd=cwd,
            env={**os.environ, **env},
            check=False,
        ).returncode
    except OSError as error:
        say(f"[X] {error}")
        return 1


def _answers(url: str) -> bool:
    try:
        with urllib.request.urlopen(url, timeout=2) as response:
            return response.status < 500
    except (OSError, ValueError, http.client.HTTPException):
        return False


def build_supervisor(root: Path, env: dict[str, str], advice: Advice) -> Any:
    logs = root / STATE_DIR
    engine = supervisor_module.Part(
        name="engine",
        command=[
            sys.executable,
            "-m",
            "uvicorn",
            "api.main:app",
            "--host",
            "127.0.0.1",
            "--port",
            str(API_PORT),
            "--env-file",
            ".env",
        ],
        cwd=root,
        env={**env, "PYTHONUNBUFFERED": "1", "PYTHONIOENCODING": "utf-8"},
        health_url=f"{API}/health",
        crash_advice=supervisor_module.ENGINE_CRASHED,
        log_file=logs / "engine.log",
    )
    screens = supervisor_module.Part(
        name="screens",
        command=[
            shutil.which("node") or "node",
            str(root / VITE),
            "--host",
            "0.0.0.0",
            "--port",
            str(WEB_PORT),
            "--strictPort",
        ],
        cwd=root / "dashboard",
        env={
            **env,
            "VITE_FIREBASE_WEB_API_KEY": env["FIREBASE_WEB_API_KEY"],
            "NO_COLOR": "1",
        },
        health_url=f"{WEB}/",
        crash_advice=supervisor_module.SCREENS_CRASHED,
        log_file=logs / "screens.log",
    )

    def start_database() -> None:
        # Not waited for, so the other part is still watched meanwhile.
        try:
            with (logs / "database.log").open("a", encoding="utf-8") as log:
                subprocess.Popen(
                    ["docker", "compose", "up", "-d", "--wait"],
                    cwd=root,
                    env={**os.environ, **env},
                    stdin=subprocess.DEVNULL,
                    stdout=log,
                    stderr=subprocess.STDOUT,
                )
        except OSError as error:
            say(f"[X] Could not restart the database: {error}")

    return supervisor_module.Supervisor(
        [engine, screens],
        say=say,
        advice=advice,
        healthy=_answers,
        start_database=start_database,
    )


def watch(host: Host, supervisor: Any, lan_ip: Callable[[], str]) -> None:
    """Watch the parts and take typed commands until Ctrl+C."""
    typed: queue.Queue[str] = queue.Queue()

    def read() -> None:
        for line in sys.stdin:
            typed.put(line)

    threading.Thread(target=read, daemon=True).start()
    next_address_check = 0.0
    while True:
        supervisor.check()
        if time.monotonic() >= next_address_check:
            next_address_check = time.monotonic() + 15
            address = lan_ip()
            if address != host.address:
                host.address = address
                say(f"\n[!] This PC's address is now {address}.")
                say(host.advice.text(supervisor_module.ADDRESS_CHANGED))
        try:
            command = typed.get(timeout=1)
        except queue.Empty:
            continue
        try:
            host.handle(command)
        except Exception as error:  # a running game outlives a failed command
            say(f"[X] That did not work ({type(error).__name__}: {error}).")


def keep_awake(on: bool) -> None:
    """Stop Windows sleeping while the game runs."""
    if os.name == "nt":
        import ctypes

        continuous, system, display = 0x80000000, 0x1, 0x2
        flags = continuous | (system | display if on else 0)
        ctypes.windll.kernel32.SetThreadExecutionState(flags)


def run(
    argv: list[str],
    *,
    root: Path = REPO_ROOT,
    probes: Probes | None = None,
    run_command: Callable[..., int] = _run_command,
) -> int:
    parser = argparse.ArgumentParser(description="Host a home game.")
    parser.add_argument("--arc", default=DEFAULT_ARC_ID, help="which game to create")
    parser.add_argument(
        "--compare",
        metavar="SLOT=GAME",
        help="choose an authored game variant for this evening",
    )
    parser.add_argument(
        "--continue",
        dest="resume_last",
        action="store_true",
        help="reconnect to the last game instead of creating one",
    )
    options = parser.parse_args(argv)
    if options.compare:
        if options.resume_last:
            parser.error(
                "--compare starts a new evening; --continue uses the saved comparison"
            )
        try:
            options.arc = comparison_arc_id(root, options.arc, options.compare)
        except ValueError as error:
            parser.error(str(error))
    probes = probes or Probes()

    say("[..] Checking this PC.")
    problems = preflight(root, options.arc, probes)
    if problems:
        say("\nNothing was started. Fix these, then run the command again:")
        for number, problem in enumerate(problems, 1):
            say(f"\n{number}. {problem.what}\n   Fix: {problem.fix}")
        return 1

    env = read_env(root / ".env")
    advice = Advice.load(root / CHEAT_SHEET)
    supervisor: Any = None
    engine_log = root / STATE_DIR / "engine.log"
    log_start: int | None = None  # set once this launch has an evening to total
    try:
        keep_awake(True)
        say("[..] Starting the database.")
        if run_command(["docker", "compose", "up", "-d", "--wait"], cwd=root, env=env):
            say("[X] The database did not start. Read the messages above.")
            return 1
        say("[..] Updating the database.")
        migrate = [sys.executable, "-m", "alembic", "upgrade", "head"]
        if run_command(migrate, cwd=root, env=env):
            say("[X] The database update failed. Read the messages above.")
            return 1
        say("[..] Starting the engine and the screens. This can take two minutes.")
        supervisor = build_supervisor(root, env, advice)
        fresh_from = supervisor_module.start_fresh_log(engine_log, say)
        supervisor.start_all()
        for name, timeout_s in (("engine", 150), ("screens", 90)):
            if not supervisor.wait_ready(name, timeout_s):
                say(
                    f"[X] The {name} did not start. Read the end of "
                    f"{root / STATE_DIR / (name + '.log')}"
                )
                return 1
            say(f"[ok] The {name} is up.")
        game = Game(
            env=env, arc_id=options.arc, state_file=root / STATE_DIR / "game.json"
        )
        host = Host(
            game=game, supervisor=supervisor, advice=advice, address=probes.lan_ip()
        )
        log_start = fresh_from
        if options.resume_last:
            host.continue_game()
        else:
            host.new_game()
        watch(host, supervisor, probes.lan_ip)
        return 0
    except KeyboardInterrupt:
        return 0
    finally:
        # A second Ctrl+C must not leave things half stopped.
        previous = signal.signal(signal.SIGINT, signal.SIG_IGN)
        try:
            say("\n[..] Stopping.")
            if supervisor is not None:
                supervisor.stop()
            if log_start is not None and (line := night_cost(engine_log, log_start)):
                say(line)
            if run_command(["docker", "compose", "stop"], cwd=root, env=env):
                say("[X] The database may still be running: docker compose stop")
            else:
                say("[ok] Everything has stopped. Saved games are kept.")
            keep_awake(False)
        finally:
            signal.signal(signal.SIGINT, previous)


def main() -> int:
    def interrupt(*_: object) -> None:
        raise KeyboardInterrupt

    for name in ("SIGTERM", "SIGBREAK"):
        if hasattr(signal, name):
            signal.signal(getattr(signal, name), interrupt)
    return run(sys.argv[1:])


if __name__ == "__main__":
    raise SystemExit(main())
