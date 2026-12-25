"""Run the engine and the screens, and restart whichever one stops (AW-367).

One thread decides everything: ``check`` is called about once a second. Reader
threads only copy each part's output into its log file and hand the lines over.
"""

from __future__ import annotations

import os
import queue
import signal
import subprocess
import threading
import time
from collections.abc import Callable
from contextlib import suppress
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

# Row titles (or their start) in the cheat sheet's "When it breaks" table.
ENGINE_CRASHED = "Engine stopped"
SCREENS_CRASHED = "Screens program stopped"
SCREEN_FROZEN = "TV frozen"
DATABASE_DOWN = "Database stopped answering"
ADDRESS_CHANGED = "PC restarted or Wi-Fi changed"
ADVICE_KEYS = (
    ENGINE_CRASHED,
    SCREENS_CRASHED,
    SCREEN_FROZEN,
    DATABASE_DOWN,
    ADDRESS_CHANGED,
)

CRASH_LIMIT = 3
CRASH_WINDOW_S = 300
SILENT_S = 30
DATABASE_REPEAT_S = 60
ERROR_REPEAT_S = 30
OLD_LOGS = 5  # engine logs kept from earlier launches
_DATABASE_LINE = "round tick pass failed"
_LABELS = {"engine": "engine", "screens": "screens program"}


@dataclass
class Part:
    name: str
    command: list[str]
    cwd: Path
    env: dict[str, str] = field(repr=False)
    health_url: str
    crash_advice: str
    log_file: Path


@dataclass
class _State:
    process: subprocess.Popen[str] | None = None
    reader: threading.Thread | None = None
    crashes: list[float] = field(default_factory=list)
    given_up: bool = False
    ready: bool = False
    announce_ready: bool = False
    silent_since: float | None = None
    silence_said: bool = False


def old_log(path: Path, number: int) -> Path:
    """An earlier launch's log: 1 is the last one."""
    return path.with_name(f"{path.stem}.{number}{path.suffix}")


def start_fresh_log(path: Path, say: Callable[[str], None]) -> int:
    """Give this launch its own log and keep the last few. Returns where this
    launch's lines start in it: past 0 only if the old log would not move."""
    if not path.exists() or not path.stat().st_size:
        return 0
    numbers = range(1, OLD_LOGS + 1)
    free = next((n for n in numbers if not old_log(path, n).exists()), None)
    # Only as far as the first free number, so only a sixth log is ever dropped.
    moves = [
        (old_log(path, n), old_log(path, n + 1))
        for n in range((free or OLD_LOGS) - 1, 0, -1)
    ]
    dropped = path.with_name(path.name + ".drop")
    if free is None:
        moves.insert(0, (old_log(path, OLD_LOGS), dropped))
    moves.append((path, old_log(path, 1)))  # last: a failure leaves it in place
    done: list[tuple[Path, Path]] = []
    try:
        for source, target in moves:
            os.replace(source, target)
            done.append((source, target))
    except OSError:
        with suppress(OSError):  # stops at the first, so nothing is written over
            for source, target in reversed(done):
                os.replace(target, source)
        say(f"[!] Could not start a new {path.name}. Adding to the old one.")
        return path.stat().st_size
    if free is None:
        with suppress(OSError):
            dropped.unlink()
    return 0


def kill_tree(process: subprocess.Popen[str]) -> None:
    """Stop a part together with anything it started itself."""
    if process.poll() is None:
        if os.name == "nt":
            subprocess.run(
                ["taskkill", "/T", "/F", "/PID", str(process.pid)],
                capture_output=True,
                check=False,
            )
        else:
            with suppress(ProcessLookupError):
                os.killpg(process.pid, signal.SIGTERM)
    try:
        process.wait(timeout=10)
    except subprocess.TimeoutExpired:
        process.kill()
        process.wait(timeout=10)


class Supervisor:
    def __init__(
        self,
        parts: list[Part],
        *,
        say: Callable[[str], None],
        advice: Any,
        healthy: Callable[[str], bool],
        start_database: Callable[[], None],
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self.parts = {part.name: part for part in parts}
        self._states = {part.name: _State() for part in parts}
        self._say = say
        self._advice = advice
        self._healthy = healthy
        self._start_database = start_database
        self._clock = clock
        self._lines: queue.Queue[tuple[str, str]] = queue.Queue()
        self._database_said = float("-inf")
        self._error_said = float("-inf")
        self._stopped = False

    def process(self, name: str) -> subprocess.Popen[str] | None:
        return self._states[name].process

    def start_all(self) -> None:
        for name in self.parts:
            self._start(name)

    def _start(self, name: str) -> None:
        part, state = self.parts[name], self._states[name]
        state.ready = False
        state.silent_since = None
        state.process = None
        # Its own process group, so Ctrl+C reaches only this program, which
        # then stops the parts in order.
        if os.name == "nt":
            group: dict[str, Any] = {
                "creationflags": subprocess.CREATE_NEW_PROCESS_GROUP
            }
        else:
            group = {"start_new_session": True}
        try:
            part.log_file.parent.mkdir(parents=True, exist_ok=True)
            state.process = subprocess.Popen(
                part.command,
                cwd=part.cwd,
                env={**os.environ, **part.env},
                stdin=subprocess.DEVNULL,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                encoding="utf-8",
                errors="replace",
                **group,
            )
        except OSError as error:
            self._say(f"[X] The {_LABELS[name]} could not start: {error}")
            return
        state.reader = threading.Thread(
            target=self._read, args=(part, state.process), daemon=True
        )
        state.reader.start()

    def _read(self, part: Part, process: subprocess.Popen[str]) -> None:
        assert process.stdout is not None
        with part.log_file.open("a", encoding="utf-8") as log:
            for line in process.stdout:
                log.write(line)
                log.flush()
                self._lines.put((part.name, line))
        process.stdout.close()

    def check(self) -> None:
        if self._stopped:
            return
        self._read_notices()
        for name, state in self._states.items():
            if state.given_up:
                continue
            if state.process is None or state.process.poll() is not None:
                self._crashed(name)
            else:
                self._check_answers(name)

    def _crashed(self, name: str) -> None:
        part, state = self.parts[name], self._states[name]
        now = self._clock()
        state.crashes = [t for t in state.crashes if now - t < CRASH_WINDOW_S]
        state.crashes.append(now)
        code = None if state.process is None else state.process.returncode
        stopped = "is not running" if code is None else f"stopped (exit code {code})"
        self._say(f"\n[X] The {_LABELS[name]} {stopped}. Details: {part.log_file}")
        self._say(self._advice.text(part.crash_advice))
        if len(state.crashes) >= CRASH_LIMIT:
            state.given_up = True
            self._say(
                f"[X] The {_LABELS[name]} has stopped {CRASH_LIMIT} times in five minutes, "
                "so it is staying stopped. The rest keeps running. "
                f"To try again, type: restart {name}"
            )
            return
        self._say(f"[..] Restarting the {_LABELS[name]}.")
        state.announce_ready = True
        self._start(name)

    def _check_answers(self, name: str) -> None:
        state = self._states[name]
        if self._healthy(self.parts[name].health_url):
            state.silent_since = None
            state.silence_said = False
            state.ready = True
            if state.announce_ready:
                state.announce_ready = False
                self._say(
                    f"[ok] The {_LABELS[name]} is back. "
                    "Reload the TV and any stuck phone."
                )
        elif state.ready:
            now = self._clock()
            if state.silent_since is None:
                state.silent_since = now
            elif now - state.silent_since >= SILENT_S and not state.silence_said:
                state.silence_said = True
                self._say(
                    f"\n[!] The {_LABELS[name]} is running but has not answered "
                    f"for {SILENT_S} seconds."
                )
                self._say(self._advice.text(SCREEN_FROZEN))

    def _read_notices(self) -> None:
        while True:
            try:
                name, line = self._lines.get_nowait()
            except queue.Empty:
                return
            if name != "engine":
                continue
            now = self._clock()
            database_failing = now - self._database_said < DATABASE_REPEAT_S
            if _DATABASE_LINE in line:
                if not database_failing:
                    self._database_said = now
                    self._say("\n[!] The engine cannot reach the database.")
                    self._say(self._advice.text(DATABASE_DOWN))
                    self._start_database()
            elif (
                line.startswith("ERROR:")
                and not database_failing
                and now - self._error_said >= ERROR_REPEAT_S
            ):
                self._error_said = now
                self._say(
                    "\n[!] The engine reported an error. Details: "
                    f"{self.parts[name].log_file}"
                )

    def wait_ready(self, name: str, timeout_s: float) -> bool:
        """Wait for a first start. False if the part exits or never answers."""
        deadline = time.monotonic() + timeout_s
        while time.monotonic() < deadline:
            state = self._states[name]
            if state.process is None or state.process.poll() is not None:
                if state.reader is not None:
                    state.reader.join(timeout=5)
                return False
            if self._healthy(self.parts[name].health_url):
                state.ready = True
                return True
            time.sleep(0.5)
        return False

    def restart(self, name: str) -> None:
        state = self._states[name]
        self._end(state)
        state.crashes = []
        state.given_up = False
        state.announce_ready = True
        self._say(f"[..] Restarting the {_LABELS[name]}.")
        self._start(name)

    def _end(self, state: _State) -> None:
        if state.process is not None:
            kill_tree(state.process)
        if state.reader is not None:
            state.reader.join(timeout=5)

    def stop(self) -> None:
        self._stopped = True
        for state in reversed(list(self._states.values())):
            self._end(state)
