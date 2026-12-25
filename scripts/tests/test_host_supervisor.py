"""Watching and restarting the engine and screens (AW-367).

The "parts" here are tiny real Python processes, so a crash is a real crash.
"""

import sys
import time

import pytest

from scripts import host_supervisor as hs

STAY = "import time; time.sleep(60)"


class Advice:
    def text(self, key):
        return f"<{key}>"


class Rig:
    def __init__(self, tmp_path, engine=STAY, screens=STAY):
        self.said: list[str] = []
        self.healthy = {"engine": True, "screens": True}
        self.database_restarts = 0
        self.now = 1000.0
        parts = [
            hs.Part(
                name=name,
                command=[sys.executable, "-u", "-c", code],
                cwd=tmp_path,
                env={},
                health_url=name,
                crash_advice=advice,
                log_file=tmp_path / "logs" / f"{name}.log",
            )
            for name, code, advice in (
                ("engine", engine, hs.ENGINE_CRASHED),
                ("screens", screens, hs.SCREENS_CRASHED),
            )
        ]
        self.supervisor = hs.Supervisor(
            parts,
            say=self.said.append,
            advice=Advice(),
            healthy=lambda url: self.healthy[url],
            start_database=self._start_database,
            clock=lambda: self.now,
        )

    def _start_database(self):
        self.database_restarts += 1

    def pid(self, name):
        return self.supervisor.process(name).pid

    def text(self):
        return "\n".join(self.said)

    def until(self, condition, seconds=15):
        deadline = time.monotonic() + seconds
        while time.monotonic() < deadline:
            self.supervisor.check()
            if condition():
                return
            time.sleep(0.05)
        pytest.fail(f"never happened. Said:\n{self.text()}")


@pytest.fixture
def make_rig(tmp_path):
    rigs = []

    def make(**kwargs):
        rig = Rig(tmp_path, **kwargs)
        rigs.append(rig)
        rig.supervisor.start_all()
        return rig

    yield make
    for rig in rigs:
        rig.supervisor.stop()


def kill(rig, name):
    process = rig.supervisor.process(name)
    process.kill()
    process.wait(timeout=10)


def test_one_crashed_part_is_restarted_and_the_other_keeps_running(make_rig):
    rig = make_rig()
    engine, screens = rig.pid("engine"), rig.pid("screens")
    rig.supervisor.check()

    kill(rig, "engine")
    rig.supervisor.check()

    assert rig.pid("engine") != engine
    assert rig.supervisor.process("engine").poll() is None
    assert rig.pid("screens") == screens
    assert rig.supervisor.process("screens").poll() is None
    assert f"<{hs.ENGINE_CRASHED}>" in rig.text()


def test_it_says_when_the_part_is_back(make_rig):
    rig = make_rig()
    rig.supervisor.check()
    kill(rig, "screens")
    rig.healthy["screens"] = False
    rig.supervisor.check()
    assert "screens program is back" not in rig.text()

    rig.healthy["screens"] = True
    rig.supervisor.check()

    assert "screens program is back" in rig.text()


def test_a_restart_keeps_the_log_lines_from_before_it(make_rig, tmp_path):
    rig = make_rig()
    log = tmp_path / "logs" / "engine.log"
    log.write_text("earlier tonight\n", encoding="utf-8")

    kill(rig, "engine")
    rig.supervisor.check()

    assert rig.supervisor.process("engine").poll() is None
    assert log.read_text("utf-8").startswith("earlier tonight\n")


def test_the_third_crash_in_five_minutes_stops_retrying(make_rig):
    rig = make_rig()
    screens = rig.pid("screens")
    for _ in range(3):
        kill(rig, "engine")
        rig.supervisor.check()
        rig.now += 10
    last = rig.pid("engine")
    rig.supervisor.check()

    assert rig.pid("engine") == last
    assert "restart engine" in rig.text()
    assert rig.supervisor.process("screens").poll() is None
    assert rig.pid("screens") == screens


def test_old_crashes_are_forgotten(make_rig):
    rig = make_rig()
    for _ in range(5):
        kill(rig, "engine")
        rig.supervisor.check()
        rig.now += 301

    assert rig.supervisor.process("engine").poll() is None


def test_a_manual_restart_works_after_giving_up(make_rig):
    rig = make_rig()
    for _ in range(3):
        kill(rig, "engine")
        rig.supervisor.check()

    rig.supervisor.restart("engine")

    assert rig.supervisor.process("engine").poll() is None


def test_a_part_that_cannot_start_does_not_stop_the_launcher(tmp_path):
    rig = Rig(tmp_path)
    rig.supervisor.parts["engine"].command = ["no-such-program-anywhere"]
    try:
        rig.supervisor.start_all()
        for _ in range(5):
            rig.supervisor.check()

        assert "could not start" in rig.text()
        assert rig.supervisor.process("screens").poll() is None
    finally:
        rig.supervisor.stop()


def test_a_part_silent_for_half_a_minute_gets_advice_once(make_rig):
    rig = make_rig()
    rig.supervisor.check()
    rig.healthy["screens"] = False

    # A short pause, such as the screens preparing files, is not a freeze.
    for _ in range(25):
        rig.now += 1
        rig.supervisor.check()
    assert f"<{hs.SCREEN_FROZEN}>" not in rig.text()

    for _ in range(40):
        rig.now += 1
        rig.supervisor.check()

    assert rig.text().count(f"<{hs.SCREEN_FROZEN}>") == 1


def test_a_database_failure_in_the_engine_log_gets_advice_and_a_restart(make_rig):
    rig = make_rig(engine="print('round tick pass failed; will keep trying'); " + STAY)

    rig.until(lambda: rig.database_restarts == 1)
    rig.supervisor.check()

    assert f"<{hs.DATABASE_DOWN}>" in rig.text()
    assert rig.database_restarts == 1


def test_engine_errors_are_announced_and_ordinary_lines_stay_in_the_log(
    make_rig, tmp_path
):
    rig = make_rig(
        engine="print('GET /v1/x 200'); "
        "print('ERROR:    Exception in ASGI application'); " + STAY
    )

    rig.until(lambda: "engine reported an error" in rig.text())

    assert "GET /v1/x" not in rig.text()
    assert "GET /v1/x" in (tmp_path / "logs" / "engine.log").read_text("utf-8")


def test_a_dropped_phone_connection_is_not_announced(make_rig):
    # Windows logs a traceback like this whenever a browser closes abruptly.
    rig = make_rig(
        engine="print('Exception in callback _call_connection_lost()'); "
        "print('Traceback (most recent call last):'); print('seen'); " + STAY
    )
    log = rig.supervisor.parts["engine"].log_file

    rig.until(lambda: log.exists() and "seen" in log.read_text("utf-8"))
    time.sleep(0.2)
    rig.supervisor.check()

    assert "reported an error" not in rig.text()


def test_stop_ends_every_part(make_rig):
    rig = make_rig()
    processes = [rig.supervisor.process(n) for n in ("engine", "screens")]

    rig.supervisor.stop()
    rig.supervisor.check()

    assert all(process.poll() is not None for process in processes)


def test_waiting_for_a_part_that_exits_reports_failure(make_rig):
    rig = make_rig(engine="raise SystemExit(3)")
    rig.healthy["engine"] = False

    assert rig.supervisor.wait_ready("engine", timeout_s=10) is False


def test_waiting_for_a_healthy_part_succeeds(make_rig):
    rig = make_rig()

    assert rig.supervisor.wait_ready("engine", timeout_s=10) is True
