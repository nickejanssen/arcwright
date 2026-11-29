"""Pick a registered game or mini-game and run its existing launcher."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

HOST_SCRIPT = Path("scripts/host_game.py")
MINIGAME_SCRIPT = Path("docs/skills/arcwright-minigame/scripts/minigame_tool.py")


class StartError(Exception):
    def __init__(self, status: int, code: str, message: str, next_step: str) -> None:
        super().__init__(message)
        self.status = status
        self.error = {"code": code, "message": message, "next_step": next_step}


class StartParser(argparse.ArgumentParser):
    def error(self, message: str) -> None:
        raise StartError(2, "bad_input", message, "Run with --help to see examples.")


@dataclass(frozen=True)
class Game:
    name: str
    folder: Path
    arcs: list[str]
    mini_games: Path


@dataclass(frozen=True)
class Case:
    arc: str | None = None
    available: bool = False


def checkout_root(requested: Path | None) -> Path:
    if requested is not None:
        return requested.resolve()
    here = Path.cwd()
    return next(
        (
            folder
            for folder in (here, *here.parents)
            if (folder / "config/games.json").is_file()
        ),
        here,
    )


def read_json(path: Path) -> dict:
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"Expected an object in {path.name}.")
    return data


def project_path(root: Path, relative: str) -> Path:
    path = root / relative
    if not path.resolve().is_relative_to(root):
        raise ValueError("Game and arc paths must stay inside the checkout.")
    return path


def load_games(root: Path) -> dict[str, Game]:
    registry = read_json(root / "config/games.json")
    if registry["schema_version"] != 1:
        raise ValueError("Unsupported version in config/games.json.")
    games = {}
    for item in registry["games"]:
        game_id = item["id"]
        if game_id in games:
            raise ValueError(f"Duplicate game ID: {game_id}.")
        games[game_id] = Game(
            item["name"],
            project_path(root, item["folder"]),
            item["arcs"],
            project_path(root, item["mini_games"]),
        )
    return games


def list_cases(root: Path, game: Game) -> dict[str, Case]:
    registered = {
        entry["id_prefix"]: entry["path"]
        for entry in read_json(root / "config/arcs.json")["arcs"]
    }
    cases = {}
    for arc in game.arcs:
        arc_path = project_path(root, registered[arc]).resolve()
        if "cases" in arc_path.relative_to(root).parts:
            raise ValueError(f"Arc {arc} points inside the case folder.")
        # Read arc metadata only. Case discovery uses filenames and existence.
        relative = read_json(arc_path).get("case_file")
        file = project_path(root, relative) if relative else None
        name = file.stem if file else arc
        if name in cases:
            raise ValueError(f"Duplicate case name {name} in the arc registry.")
        cases[name] = Case(arc, file is None or file.is_file())
    for path in sorted((game.folder / "cases/local").glob("*.json")):
        if path.is_file():
            cases.setdefault(path.stem, Case())
    return cases


def list_minigames(root: Path, games: dict[str, Game]) -> dict[str, Path]:
    packages = [
        (game_id, manifest.parent)
        for game_id, game in games.items()
        for manifest in sorted(game.mini_games.glob("*/manifest.json"))
        if not manifest.parent.name.startswith("_")
        and manifest.is_file()
        and manifest.resolve().is_relative_to(root)
    ]
    counts = Counter(path.name for _, path in packages)
    return {
        f"{game_id}/{path.name}" if counts[path.name] > 1 else path.name: path
        for game_id, path in packages
    }


def choose(
    label: str,
    choices: dict[str, str],
    value: str | None,
    interactive: bool,
    flags: str,
) -> str:
    if not choices:
        raise StartError(
            4,
            "no_choices",
            f"No {label} choices found.",
            "Check the game registry and local files.",
        )
    if value is None and interactive:
        keys = list(choices)
        while True:
            print(f"\nChoose {label}:")
            for index, choice in enumerate(keys, 1):
                print(f"  {index}. {choices[choice]}")
            answer = input("Enter a number or name: ").strip()
            if answer in choices:
                return answer
            if answer.isdecimal() and len(answer) <= len(str(len(keys))):
                index = int(answer)
                if 1 <= index <= len(keys):
                    return keys[index - 1]
            print("Choose one of the listed options.")
    if value in choices:
        return value
    names = ", ".join(choices)
    message = f"Unknown {label} '{value}'." if value else f"Missing {label} choice."
    raise StartError(2, "bad_input", message, f"Use {flags}. Valid choices: {names}.")


def launch(root: Path, script: Path, args: list[str], *, as_json: bool) -> int:
    entry = root / script
    if not entry.is_file():
        raise OSError(f"Launcher missing: {script.as_posix()}.")
    with subprocess.Popen(
        [sys.executable, str(entry), *args],
        cwd=root,
        stdout=sys.stderr if as_json else None,
    ) as process:
        try:
            return process.wait()
        except KeyboardInterrupt:
            # The console also signals the launcher. Give it time to stop its room.
            return process.wait()


def start(options: argparse.Namespace) -> dict[str, str]:
    root = checkout_root(options.root)
    games = load_games(root)
    interactive = sys.stdin.isatty() and not options.json
    game_selected = options.game is not None or options.case is not None
    if options.minigame is not None and game_selected:
        raise StartError(
            2,
            "bad_input",
            "Choose one type of playtest.",
            "Use --game and --case, or use --minigame.",
        )
    kind = "game" if game_selected else None
    if options.minigame is not None:
        kind = "mini-game"
    kind = choose(
        "playtest type",
        {"game": "Game", "mini-game": "Mini-game"},
        kind,
        interactive,
        "--game and --case, or --minigame",
    )
    if kind == "game":
        if options.port is not None:
            raise StartError(
                2,
                "bad_input",
                "--port is for mini-game rooms.",
                "Remove --port to start a full game.",
            )
        game = choose(
            "game",
            {key: game.name for key, game in games.items()},
            options.game,
            interactive,
            "--game",
        )
        cases = list_cases(root, games[game])
        labels = {
            name: name if case.available else f"{name} (unavailable)"
            for name, case in cases.items()
        }
        name = choose("case", labels, options.case, interactive, "--case")
        case = cases[name]
        if case.arc is None:
            raise StartError(
                2,
                "unregistered_case",
                f"Case '{name}' has no registered arc.",
                "Register its arc in config/arcs.json and config/games.json.",
            )
        if not case.available:
            raise StartError(
                4,
                "missing_case",
                f"Case '{name}' is missing on this PC.",
                "Put the local case file at the location configured in its arc.",
            )
        script, args = HOST_SCRIPT, ["--arc", case.arc]
        result = {"kind": kind, "game": game, "case": name}
    else:
        packages = list_minigames(root, games)
        name = choose(
            "mini-game",
            {key: key for key in packages},
            options.minigame,
            interactive,
            "--minigame",
        )
        script, args = (
            MINIGAME_SCRIPT,
            ["play", packages[name].relative_to(root).as_posix()],
        )
        if options.port is not None:
            args.extend(["--port", str(options.port)])
        result = {"kind": kind, "minigame": name}
    if launch(root, script, args, as_json=options.json):
        raise StartError(
            1,
            "launch_failed",
            "The launcher could not complete the playtest.",
            "Follow the launcher messages, then retry.",
        )
    return result


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    parser = StartParser(
        description="Start a game or a mini-game playtest.",
        epilog="Example: python scripts/arcwright.py start --minigame battle-of-wits",
        add_help=False,
        allow_abbrev=False,
    )
    parser.add_argument("command", choices=["start"], nargs="?", default="start")
    parser.add_argument("--game", help="Game ID")
    parser.add_argument("--case", help="Case name")
    parser.add_argument("--minigame", help="Mini-game package name")
    parser.add_argument(
        "--port", type=int, help="Use a specific port for the mini-game room"
    )
    parser.add_argument("--root", type=Path, help="Path to the Arcwright checkout")
    parser.add_argument(
        "--json", action="store_true", help="Write one machine-readable result"
    )
    parser.add_argument(
        "-h", "--help", action="store_true", help="Show usage and an example"
    )
    data = None
    error = None
    try:
        options = parser.parse_args(argv)
        if options.help:
            if not options.json:
                parser.print_help()
                return 0
            data = {"help": parser.format_help()}
        elif options.port is not None and not 1 <= options.port <= 65535:
            raise StartError(
                2,
                "bad_input",
                "--port must be from 1 to 65535.",
                "Choose a free port or omit --port.",
            )
        else:
            data = start(options)
    except StartError as exc:
        error = exc
    except (EOFError, KeyboardInterrupt):
        error = StartError(
            2,
            "cancelled",
            "Playtest selection cancelled.",
            "Run the start command when you are ready.",
        )
    except (OSError, KeyError, TypeError, ValueError) as exc:
        error = StartError(
            4,
            "setup",
            str(exc),
            "Run from an Arcwright checkout and check config/games.json and config/arcs.json.",
        )

    if "--json" in argv:
        print(
            json.dumps(
                {
                    "schema_version": 1,
                    "ok": error is None,
                    "data": data,
                    "errors": [error.error] if error else [],
                }
            )
        )
    elif error:
        print(f"{error}\nNext: {error.error['next_step']}", file=sys.stderr)
    return error.status if error else 0


if __name__ == "__main__":
    raise SystemExit(main())
