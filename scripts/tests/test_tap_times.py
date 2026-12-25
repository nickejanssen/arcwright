"""The tap report reads what the engine really logs (AW-457)."""

from __future__ import annotations

import io
from pathlib import Path

import pytest
import structlog

from scripts import tap_times


def _line(**fields: object) -> str:
    """A line as the engine's default logger prints it."""
    out = io.StringIO()
    structlog.wrap_logger(
        structlog.PrintLogger(out),
        processors=[
            structlog.processors.add_log_level,
            structlog.dev.ConsoleRenderer(colors=True),
        ],
    ).info("timed_submission", **fields)
    return out.getvalue()


def _tap(n: int, late: int, result: str = "accepted", run: str = "run-b") -> str:
    at = 4000 + n * 1000
    return _line(
        run=run,
        submission=f"s{n}",
        at_ms=at,
        door_ms=at + late,
        held_ms=at + late + 5,
        decided_ms=at + late + 20,
        result=result,
    )


def _run(tmp_path: Path, lines: list[str], *args: str) -> int:
    log = tmp_path / "engine.log"
    log.write_text("".join(["other line\n", *lines]), encoding="utf-8")
    return tap_times.main(["--log", str(log), *args])


def test_a_quick_race_is_good_and_a_repeat_send_counts_once(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    lines = [_tap(n, 40) for n in range(20)] + [_tap(3, 900)]
    lines.append(_tap(30, 50, "your pick is jammed"))
    assert _run(tmp_path, lines) == 0
    out = capsys.readouterr().out
    assert "21 taps" in out
    assert "1 x your pick is jammed" in out
    assert "Over 600 ms late: 0" in out


@pytest.mark.parametrize(("late", "result"), [(700, "accepted"), (900, "over")])
def test_five_in_a_hundred_late_is_the_limit_and_refused_taps_count(
    tmp_path: Path, late: int, result: str
) -> None:
    quick = [_tap(n, 40) for n in range(95)]
    slow = [_tap(200 + n, late, result) for n in range(6)]
    assert _run(tmp_path, quick + slow[:5]) == 0
    assert _run(tmp_path, quick + slow) == 1


def test_phones_whose_clock_is_far_ahead_are_not_good(tmp_path: Path) -> None:
    assert _run(tmp_path, [_tap(n, -900) for n in range(20)]) == 0
    assert _run(tmp_path, [_tap(n, -3000) for n in range(20)]) == 1


def test_a_retry_replaces_a_try_the_engine_could_not_finish(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    _run(tmp_path, [_tap(1, 40, "error"), _tap(1, 90)])
    assert "Refused: 0" in capsys.readouterr().out


def test_the_newest_game_is_read_unless_one_is_named(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    lines = [_tap(1, 40, run="run-a"), _tap(1, 40), _tap(2, 40)]
    _run(tmp_path, lines)
    assert "run-b: 2 taps" in capsys.readouterr().out
    _run(tmp_path, lines, "--run", "run-a")
    assert "run-a: 1 taps" in capsys.readouterr().out


def test_a_log_with_no_taps_says_so(tmp_path: Path) -> None:
    assert _run(tmp_path, []) == 2
    assert tap_times.main(["--log", str(tmp_path / "none.log")]) == 2
