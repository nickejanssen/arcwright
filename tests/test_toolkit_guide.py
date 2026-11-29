"""Every command printed in the mini-game guide is checked."""

import importlib.util
import re
import shlex
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GUIDE = ROOT / "docs/toolkit/play-a-mini-game.md"
TOOL = "docs/skills/arcwright-minigame/scripts/minigame_tool.py"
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


def test_every_command_works(monkeypatch, tmp_path):
    monkeypatch.chdir(ROOT)
    assert commands()
    for command in commands():
        if command in SETUP:
            assert (ROOT / SETUP[command]).is_file(), command
        elif command.startswith(f"python {TOOL} "):
            args = shlex.split(command)[2:]
            parsed = tool.build_parser().parse_args(args)
            assert (ROOT / parsed.path).is_dir(), command
            if parsed.command == "play" and not parsed.check:
                continue  # Opening the room is tested in test_mini_game_play_command.
            assert tool.main(args) == 0, command
        elif command == UNDO:
            check_undo(tmp_path)
        else:
            raise AssertionError(f"untested guide command: {command}")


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


def test_settings_in_the_guide_exist_in_the_package():
    definition = (
        ROOT / "nightcap/mini_games/battle-of-wits/definitions/0.1.0.json"
    ).read_text(encoding="utf-8")
    for setting in re.findall(r"`(\w+_seconds)`", text()):
        assert f'"{setting}"' in definition, setting


def test_links_in_the_guide_lead_somewhere():
    for target in re.findall(r"\]\((?!https?:)([^)#]+)\)", text()):
        assert (GUIDE.parent / target).exists(), target
