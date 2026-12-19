"""Every command printed in the mini-game guide is checked."""

import importlib.util
import json
import re
import shlex
import shutil
import subprocess
from pathlib import Path

import pytest

from scripts import arcwright, mini_game_preview, mini_game_room, mini_game_simulation

ROOT = Path(__file__).resolve().parents[1]
GUIDE = ROOT / "docs/toolkit/play-a-mini-game.md"
TOOL = "docs/skills/arcwright-minigame/scripts/minigame_tool.py"
START = "python scripts/arcwright.py"
# Each install command, with the file it installs from.
SETUP = {
    "pip install -r requirements.txt": "requirements.txt",
    "npm ci --prefix sdk": "sdk/package-lock.json",
    "npm ci --prefix dashboard": "dashboard/package-lock.json",
}
UNDO = "git restore nightcap/mini_games/battle-of-wits"
SPEC = importlib.util.spec_from_file_location("minigame_tool_guide", ROOT / TOOL)
tool = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(tool)


def text() -> str:
    return GUIDE.read_text(encoding="utf-8")


def commands() -> list[str]:
    blocks = re.findall(r"```powershell\n(.*?)```", text(), re.S)
    return [line for block in blocks for line in block.strip().splitlines()]


def test_every_command_works(monkeypatch, tmp_path, capsys):
    monkeypatch.chdir(ROOT)
    checkout = tmp_path / "checkout"
    (checkout / "config").mkdir(parents=True)
    shutil.copy2(ROOT / "config/games.json", checkout / "config/games.json")
    package = Path("nightcap/mini_games/battle-of-wits")
    shutil.copytree(ROOT / package, checkout / package)
    asset = tmp_path / "card.png"
    asset.write_bytes(b"guide asset fixture")
    assert commands()
    for command in commands():
        if command in SETUP:
            assert (ROOT / SETUP[command]).is_file(), command
        elif command == START:
            check_start(command, monkeypatch)
        elif command.startswith(f"{START} minigame "):
            check_minigame(command, checkout, asset, monkeypatch, capsys)
        elif command.startswith(f"python {TOOL} "):
            args = shlex.split(command)[2:]
            parsed = tool.build_parser().parse_args(args)
            assert (ROOT / parsed.path).is_dir(), command
            if parsed.command == "play" and not parsed.check:
                continue  # Opening the room is tested in test_mini_game_play_command.
            assert tool.main(args) == 0, command
        elif command == UNDO:
            undo_repo = tmp_path / "undo"
            undo_repo.mkdir()
            check_undo(undo_repo)
        else:
            raise AssertionError(f"untested guide command: {command}")


def check_start(command, monkeypatch):
    assert (ROOT / shlex.split(command)[1]).is_file()
    responses = iter(["mini-game", "battle-of-wits"])
    calls = []

    def launch(root, script, args, *, as_json):
        calls.append((root, script, args, as_json))
        return 0

    with monkeypatch.context() as patch:
        patch.setattr(arcwright.sys.stdin, "isatty", lambda: True)
        patch.setattr("builtins.input", lambda _: next(responses))
        patch.setattr(arcwright, "launch", launch)
        patch.chdir(ROOT.parent)
        assert arcwright.main([*shlex.split(command)[2:], "--root", str(ROOT)]) == 0

    assert calls == [
        (
            ROOT,
            arcwright.MINIGAME_SCRIPT,
            ["play", "nightcap/mini_games/battle-of-wits"],
            False,
        )
    ]


def check_minigame(command, checkout, asset, monkeypatch, capsys):
    args = shlex.split(command)[2:]
    _, verb, name, *_ = args
    if "--screen" in args:
        from scripts import toolkit_question_editor

        launched = []

        def open_editor(root, package):
            launched.append((root, package))
            return {"message": "Question editor stopped."}

        with monkeypatch.context() as patch:
            patch.setattr(toolkit_question_editor, "launch", open_editor)
            assert arcwright.main([*args, "--root", str(checkout)]) == 0
        assert launched == [(checkout, checkout / "nightcap/mini_games" / name)]
        return
    if verb == "add-asset":
        file_arg = args.index("--file") + 1
        assert args[file_arg] == r"C:\art\card.png"
        args[file_arg] = str(asset)
    calls = []
    previews = []

    def launch(root, script, args, *, as_json):
        calls.append((root, script, args, as_json))
        return 0

    def build_preview(_package, output, *, diagnostics_to_stderr):
        assert diagnostics_to_stderr
        (output / "assets").mkdir()

    def serve_preview(app, *, host, port, log_level):
        assert host == "127.0.0.1"
        assert port == 8766
        previews.append({route.path for route in app.routes})

    with monkeypatch.context() as patch:
        patch.chdir(ROOT.parent)
        patch.setattr(arcwright, "launch", launch)
        patch.setattr(mini_game_room, "build_screens", build_preview)
        patch.setattr(mini_game_room, "select_room_port", lambda *a, **kw: 8766)
        patch.setattr(mini_game_preview.uvicorn, "run", serve_preview)
        capsys.readouterr()
        status = arcwright.main([*args, "--root", str(checkout), "--json"])
        result = json.loads(capsys.readouterr().out)
    data = result["data"]

    if verb in {"edit", "variant", "new-version", "add-asset"}:
        assert status == 3, (command, result)
        assert data["applied"] is False
        assert data["changes"], command
        apply_line = result["errors"][0]["next_step"].splitlines()[-1]
        if apply_line.startswith("& "):
            quoted = re.findall(r"'((?:[^']|'')*)'", apply_line)
            apply_args = [arg.replace("''", "'") for arg in quoted[2:]]
        else:
            apply_args = shlex.split(apply_line)[2:]
        assert apply_args == [
            *args,
            "--root",
            str(checkout),
            "--json",
            "--apply",
            data["preview_id"],
        ]
        assert arcwright.main(apply_args) == 0, (command, capsys.readouterr())
        assert json.loads(capsys.readouterr().out)["data"]["applied"] is True
    elif verb == "preview":
        assert status == 0, (command, result)
        assert previews == [{"/", "/api/preview", "/assets"}]
        assert data["surfaces"] == ["phone", "shared_display"]
        assert data["counts_as_playtest"] is False
    elif verb == "play" and "--simulate" in args:
        assert status == 0, (command, result)
        assert calls == []
        count = int(args[args.index("--simulate") + 1])
        assert len(data["players"]) == count
        assert data["standings"]
        assert data["accepted_submissions"] >= count
    else:
        assert verb == "play" and status == 0, (command, result)
        assert calls == [
            (
                checkout,
                arcwright.MINIGAME_SCRIPT,
                ["play", f"nightcap/mini_games/{name}", *args[3:]],
                True,
            )
        ]


def check_undo(repo: Path) -> None:
    def git(*args):
        subprocess.run(["git", *args], cwd=repo, check=True, capture_output=True)

    package = repo / "nightcap/mini_games/battle-of-wits"
    package.mkdir(parents=True)
    (package / "settings.json").write_text("saved", encoding="utf-8")
    git("init")
    git("add", ".")
    git(
        "-c",
        "user.name=t",
        "-c",
        "user.email=t@example.invalid",
        "-c",
        "commit.gpgsign=false",
        "commit",
        "-m",
        "x",
    )
    (package / "settings.json").write_text("changed", encoding="utf-8")
    git(*UNDO.split()[1:])
    assert (package / "settings.json").read_text(encoding="utf-8") == "saved"


def test_the_sdk_is_installed_before_the_dashboard():
    # On a fresh copy the dashboard install fails the other way round.
    listed = commands()
    assert listed.index("npm ci --prefix sdk") < listed.index(
        "npm ci --prefix dashboard"
    )


def test_one_command_simulates_four_players_and_reports_real_submissions(capsys):
    code = arcwright.main(
        [
            "minigame",
            "play",
            "battle-of-wits",
            "--simulate",
            "4",
            "--json",
            "--root",
            str(ROOT),
        ]
    )
    result = json.loads(capsys.readouterr().out)
    assert code == 0, result
    assert result["ok"] is True
    report = result["data"]
    assert report["simulated"] is True
    assert report["counts_as_playtest"] is False
    assert len(report["players"]) == 4
    assert sorted(name for rank in report["standings"] for name in rank) == sorted(
        report["players"]
    )
    assert report["accepted_submissions"] >= 4
    assert report["status"] == "completed"


def test_simulation_player_count_above_package_limit_is_bad_input(capsys):
    args = [
        "minigame",
        "play",
        "battle-of-wits",
        "--simulate",
        "99",
        "--json",
        "--root",
        str(ROOT),
    ]
    assert arcwright.main(args) == 2
    error = json.loads(capsys.readouterr().out)["errors"][0]
    assert error["code"] == "bad_input"
    assert "1 to 8 players" in error["message"]


@pytest.mark.parametrize("failure", [KeyError, TypeError, RuntimeError])
def test_unexpected_simulation_errors_use_the_json_envelope(
    capsys, monkeypatch, failure
):
    async def fail(*_):
        raise failure("unexpected test detail")

    monkeypatch.setattr(mini_game_simulation, "simulate", fail)
    args = [
        "minigame",
        "play",
        "battle-of-wits",
        "--simulate",
        "4",
        "--json",
        "--root",
        str(ROOT),
    ]
    assert arcwright.main(args) == 1
    out = capsys.readouterr()
    report = json.loads(out.out)
    assert report["ok"] is False
    assert report["errors"][0]["code"] == "internal_error"
    assert "games.json" not in out.out
    assert "Traceback" not in out.err


def test_settings_in_the_guide_exist_in_the_package():
    definition = (
        ROOT / "nightcap/mini_games/battle-of-wits/definitions/0.1.0.json"
    ).read_text(encoding="utf-8")
    for setting in re.findall(r"`(\w+_seconds)`", text()):
        assert f'"{setting}"' in definition, setting


def test_links_in_the_guide_lead_somewhere():
    for target in re.findall(r"\]\((?!https?:)([^)#]+)\)", text()):
        assert (GUIDE.parent / target).exists(), target


def live_rules() -> dict:
    path = ROOT / "nightcap/mini_games/battle-of-wits/definitions/0.1.0.json"
    return json.loads(path.read_text(encoding="utf-8"))["rules"]


def test_the_example_change_really_changes_something():
    # A request for the current value would change nothing and prove nothing.
    asked = re.findall(r"choice time (?:in Battle of Wits )?(\d+) seconds", text())
    assert len(asked) == 2
    assert all(int(value) != live_rules()["choice_seconds"] for value in asked)


def test_every_rule_a_person_can_change_is_in_the_guide():
    for setting in live_rules():
        assert f"`{setting}`" in text(), setting
