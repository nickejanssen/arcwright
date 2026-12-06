"""The mini-game tool's play command, without opening a real network room."""

import importlib.util
import json
import sys
from pathlib import Path
from shutil import copytree

import pytest

from scripts import mini_game_room as room

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "engine/tests/fixtures/mini_games/battle-of-wits"
SPEC = importlib.util.spec_from_file_location(
    "minigame_tool_play",
    ROOT / "docs/skills/arcwright-minigame/scripts/minigame_tool.py",
)
tool = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(tool)


def run(capsys, *args):
    try:
        code = tool.main([str(arg) for arg in args])
    except SystemExit as exc:
        code = exc.code
    return code, capsys.readouterr()


def test_check_says_a_playable_package_is_ready(capsys):
    code, out = run(capsys, "play", FIXTURE, "--check")
    assert code == 0
    assert out.out.strip() == "OK to play: Battle of Wits, 1 to 8 players"


def test_check_gives_one_line_for_an_unplayable_package(capsys, tmp_path):
    target = tmp_path / "package"
    copytree(FIXTURE, target)
    (target / "client/renderer.ts").unlink()
    code, out = run(capsys, "play", target, "--check")
    assert code == 1
    assert out.out.strip() == (
        "ERROR: cannot play this package yet: "
        "the phone screen client/renderer.ts is missing."
    )
    assert "Traceback" not in out.err


def test_play_prints_the_addresses_and_how_to_stop(capsys, monkeypatch):
    served = {}
    monkeypatch.setattr(room, "build_screens", lambda loaded, out: None)
    monkeypatch.setattr(room, "create_app", lambda assets, **kwargs: "app")
    monkeypatch.setattr(room, "port_busy", lambda port: False)
    monkeypatch.setattr(room.uvicorn, "run", lambda app, **kw: served.update(kw))
    code, out = run(capsys, "play", FIXTURE, "--port", "9001")
    assert code == 0
    assert served == {"host": "0.0.0.0", "port": 9001, "log_level": "warning"}
    assert "Host only, open on this PC: http://127.0.0.1:9001/#host=" in out.out
    assert "Players, open on the same trusted Wi-Fi: http://" in out.out
    assert "0.0.0.0" not in out.out
    assert "Keep this PowerShell window open" in out.out
    assert "Anyone on this Wi-Fi with the player address can join" in out.out
    assert "press Ctrl+C" in out.out


def test_local_mode_never_offers_a_phone_address(capsys, monkeypatch):
    served = {}
    access = {}
    monkeypatch.setattr(room, "build_screens", lambda loaded, out: None)
    monkeypatch.setattr(
        room, "create_app", lambda assets, **kwargs: access.update(kwargs)
    )
    monkeypatch.setattr(room, "port_busy", lambda port: False)
    monkeypatch.setattr(room.uvicorn, "run", lambda app, **kw: served.update(kw))
    code, out = run(capsys, "play", FIXTURE, "--local", "--join-code")
    assert code == 0
    assert served["host"] == "127.0.0.1"
    assert access["host_token"] and access["join_code"]
    assert "This room is available on this PC only" in out.out
    assert "Players, open" not in out.out


def test_missing_python_packages_get_a_plain_message(capsys, monkeypatch):
    # A None entry makes the import fail as it would before "pip install".
    monkeypatch.setitem(sys.modules, "scripts.mini_game_room", None)
    monkeypatch.delattr(sys.modules["scripts"], "mini_game_room", raising=False)
    code, out = run(capsys, "play", FIXTURE)
    assert code == 1
    assert "pip install -r requirements.txt" in out.out


def test_validate_suggests_play(capsys):
    code, out = run(capsys, "validate", FIXTURE)
    assert code == 0
    assert "Next, play it on phones:" in out.out
    assert f"minigame_tool.py play {FIXTURE}" in out.out


def test_validate_says_why_a_package_cannot_be_played(capsys, tmp_path):
    target = tmp_path / "package"
    copytree(FIXTURE, target)
    definition = target / "definitions/0.1.0.json"
    data = json.loads(definition.read_text(encoding="utf-8"))
    data["rules"]["choice_seconds"] = 30
    definition.write_text(json.dumps(data), encoding="utf-8")
    code, out = run(capsys, "validate", target)
    assert code == 0
    assert "Not playable on phones yet:" in out.out


@pytest.mark.parametrize("words", ["--port", "--check", "trusted network", "Ctrl+C"])
def test_play_help_explains_itself(capsys, words):
    code, out = run(capsys, "play", "--help")
    assert code == 0
    assert words in " ".join(out.out.split())
