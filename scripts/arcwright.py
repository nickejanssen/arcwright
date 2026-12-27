"""Pick a registered game or mini-game and run its existing launcher."""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import shlex
import subprocess
import sys
from collections import Counter
from dataclasses import dataclass
from difflib import get_close_matches
from pathlib import Path
from typing import Any

HOST_SCRIPT = Path("scripts/host_game.py")
EVENING_SCRIPT = Path("scripts/evening_simulation.py")
MINIGAME_SCRIPT = Path("docs/skills/arcwright-minigame/scripts/minigame_tool.py")
PUBLISH_VERBS = ("build", "publish", "cancel", "take-down", "set-current", "archive")
READINESS_VERBS = (
    "check",
    "record",
    "promote",
    "demote",
    "add",
    "remove",
    "retire",
    "copy",
    "rename",
    "delete",
)
READINESS_OPTIONS = (
    "all",
    "players",
    "played",
    "verdict",
    "date",
    "note",
    "redacted",
    "review",
    "fingerprint",
    "sign_off",
    "sign_off_quote",
    "arc",
    "beat",
)
TOOLKIT_COMMANDS = ("help", "doctor", "status", "resume", "undo", "save")
PAGE_COMMANDS = ("list", "new", "register", "check")
PAGE_FIELDS = (
    "game",
    "version",
    "title",
    "summary",
    "route",
    "source-dir",
    "instrument-id",
    "instrument-version",
)
MINIGAME_VERBS = (
    "play",
    "edit",
    "variant",
    "add-asset",
    "new-version",
    "preview",
    *READINESS_VERBS,
)
COMMAND_AREAS = (
    "start",
    "minigame",
    "playtest",
    "evening",
    "story",
    *TOOLKIT_COMMANDS,
)


def command_hint(word: str, choices: tuple[str, ...]) -> str:
    matches = get_close_matches(word, choices, n=1)
    if matches:
        return f"Did you mean '{matches[0]}'? Run arcwright help for examples."
    return "Run with --help to see examples."


class StartError(Exception):
    def __init__(self, status: int, code: str, message: str, next_step: str) -> None:
        super().__init__(message)
        self.status = status
        self.error = {"code": code, "message": message, "next_step": next_step}


class StartParser(argparse.ArgumentParser):
    def error(self, message: str) -> None:
        next_step = "Run with --help to see examples."
        if "invalid choice:" in message:
            word = message.partition("invalid choice:")[2].split(" (choose", 1)[0]
            next_step = command_hint(
                word.strip().strip("'\""),
                (*COMMAND_AREAS, *MINIGAME_VERBS, *PUBLISH_VERBS, *PAGE_COMMANDS),
            )
        raise StartError(2, "bad_input", message, next_step)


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
    here = Path.cwd().resolve()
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


def simulate(package: Path, players: int) -> dict[str, Any]:
    source_root = str(Path(__file__).resolve().parents[1])
    if source_root not in sys.path:
        sys.path.insert(0, source_root)
    try:
        from scripts import mini_game_simulation
    except ImportError as exc:
        raise StartError(
            4,
            "setup",
            "The room's Python packages are missing.",
            "Run python -m pip install -r requirements.txt.",
        ) from exc
    try:
        return asyncio.run(mini_game_simulation.simulate(package, players))
    except mini_game_simulation.InvalidPlayerCount as exc:
        raise StartError(
            2, "bad_input", str(exc), "Choose a supported player count for --simulate."
        ) from exc
    except mini_game_simulation.room.NotPlayable as exc:
        raise StartError(
            1,
            "simulation_failed",
            str(exc),
            "Check the mini-game package and player count, then retry.",
        ) from exc
    except Exception as exc:
        raise StartError(
            1,
            "internal_error",
            f"Simulation failed internally ({type(exc).__name__}).",
            "Retry the simulation. If it keeps failing, report the command and this error.",
        ) from exc


def print_bar(bar: dict[str, Any]) -> None:
    time = bar["total_time"]
    idle = bar["idle_players"]
    print(f"Mini-game bar, over {bar['rounds']} pretend rounds:")
    verdict = (
        f"over the {time['limit_seconds']}s bar"
        if time["over_limit"]
        else f"{time['limit_seconds']}s bar not proven, the briefing is not timed"
    )
    print(
        f"  Total time (M8): longest round {time['longest_seconds']}s from Start to "
        f"result; {verdict}. {time['note']}".rstrip()
    )
    waits = ", ".join(f"{n} {s}s" for n, s in idle["longest_wait_seconds"].items())
    print(f"  Longest wait with nothing to press (M6): {waits}.")
    if idle["waited_too_long"]:
        print(
            f"    Over {idle['limit_seconds']}s: {', '.join(idle['waited_too_long'])}."
        )
    if idle["never_acted"]:
        print(f"    Never acted: {', '.join(idle['never_acted'])}.")
    spread = ", ".join(f"{n} {count}" for n, count in bar["winners"].items())
    print(f"  Rounds won (M7): {spread}.")
    tie = bar["tie_run"]
    if tie:
        result = "shared first place" if tie["tie_for_first"] else "DID NOT TIE"
        print(f"  Tie round: {result}.")


def minigame_command(options: argparse.Namespace) -> dict[str, Any]:
    root = checkout_root(options.root)
    if options.serve or options.verb in PUBLISH_VERBS:
        raise StartError(
            2, "bad_input", "This is a playtest-pages command.", "Run playtest --help."
        )
    if (options.join_code or options.local) and (
        options.verb != "play" or options.check
    ):
        raise StartError(
            2,
            "bad_input",
            "Use room access options with play.",
            "Omit --join-code and --local for other commands.",
        )
    if options.screen and (
        options.verb != "edit" or options.package != "battle-of-wits"
    ):
        raise ValueError("Use --screen with minigame edit battle-of-wits.")
    if options.verb in READINESS_VERBS:
        return readiness_command(root, options)
    if any(getattr(options, key) for key in READINESS_OPTIONS):
        raise StartError(
            2,
            "bad_input",
            "These options are for readiness commands.",
            "Run minigame check --help.",
        )
    if options.game or options.case or options.minigame:
        raise StartError(
            2, "bad_input", "Use one mini-game name.", "Run minigame --help."
        )
    if options.verb == "play" and not any(
        (
            options.version,
            options.check,
            options.apply,
            options.set,
            options.content,
            options.to,
            options.title,
            options.file,
            options.source,
            options.licence,
        )
    ):
        options.minigame = options.package
        return start(options)
    packages = list_minigames(root, load_games(root))
    name = choose(
        "mini-game", {key: key for key in packages}, options.package, False, "<name>"
    )
    package = packages[name]
    source_root = str(Path(__file__).resolve().parents[1])
    if source_root not in sys.path:
        sys.path.insert(0, source_root)
    try:
        from engine.mini_games.loader import load_mini_game_package
        from scripts.toolkit_authoring import CHANGE_VERBS, change, safe_path
    except ImportError as exc:
        raise StartError(
            4,
            "setup",
            "The toolkit's Python packages are missing.",
            "Run python -m pip install -r requirements.txt.",
        ) from exc
    try:
        package = safe_path(package)
        if options.screen:
            if any(
                (
                    options.version,
                    options.set,
                    options.content,
                    options.apply,
                    options.to,
                    options.title,
                    options.file,
                    options.source,
                    options.licence,
                    options.port,
                    options.check,
                    options.simulate,
                    options.reload,
                    options.json,
                )
            ):
                raise ValueError(
                    "Open the question editor without other edit or room options."
                )
            from scripts.toolkit_question_editor import launch

            return launch(root, package)
        if options.verb in CHANGE_VERBS:
            if (
                options.port is not None
                or options.simulate is not None
                or options.reload
                or options.check
            ):
                raise ValueError("Room options are only for play or preview.")
            if (options.set or options.content) and options.verb not in {
                "edit",
                "variant",
            }:
                raise ValueError("Use --set and --content with edit or variant.")
            if options.to and options.verb not in {"variant", "new-version"}:
                raise ValueError("Use --to with variant or new-version.")
            if options.title and options.verb != "variant":
                raise ValueError("Use --title with variant.")
            if (
                options.file or options.source or options.licence
            ) and options.verb != "add-asset":
                raise ValueError("Use --file, --source and --licence with add-asset.")
            try:
                return change(package, options, root=root)
            except OSError as exc:
                raise StartError(
                    1,
                    "package_write_failed",
                    f"A mini-game package file operation failed. {exc}",
                    "Close anything using the package, including sync tools, and check the file paths. "
                    "If a backup path is shown, restore the original from that path before retrying.",
                ) from exc
        if any(
            (
                options.apply,
                options.set,
                options.content,
                options.to,
                options.title,
                options.file,
                options.source,
                options.licence,
            )
        ):
            raise ValueError(
                "Use change options with edit, variant, add-asset, or new-version."
            )
        loaded = load_mini_game_package(package, version=options.version)
        if options.verb == "preview":
            if options.reload or options.simulate is not None:
                raise ValueError("Use --simulate or --reload with play.")
            from scripts.mini_game_preview import preview

            return preview(loaded.package_path, options.port, check=options.check)
        if options.check and (
            options.port is not None or options.reload or options.simulate is not None
        ):
            raise ValueError("Run play --check without other room options.")
        if options.simulate is not None:
            return simulate(loaded.package_path, options.simulate)
        args = ["play", str(loaded.package_path)]
        if options.port is not None:
            args.extend(["--port", str(options.port)])
        if options.reload:
            args.append("--reload")
        if options.join_code:
            args.append("--join-code")
        if options.local:
            args.append("--local")
        if options.check:
            args.append("--check")
        status = launch(root, MINIGAME_SCRIPT, args, as_json=options.json)
        if status:
            raise StartError(
                status,
                "launch_failed",
                "The room could not start.",
                "Check the launcher output and retry.",
            )
        return {
            "kind": "mini-game",
            "minigame": name,
            "version": loaded.definition.version,
        }
    except ValueError as exc:
        raise StartError(
            2,
            "bad_input",
            str(exc),
            "Check the package and options, then run the command again.",
        ) from exc
    except ImportError as exc:
        raise StartError(
            4,
            "setup",
            "The toolkit's Python packages are missing.",
            "Run python -m pip install -r requirements.txt.",
        ) from exc


def readiness_command(root: Path, options: argparse.Namespace) -> dict[str, Any]:
    source_root = str(Path(__file__).resolve().parents[1])
    if source_root not in sys.path:
        sys.path.insert(0, source_root)
    os.environ.setdefault("LITELLM_LOCAL_MODEL_COST_MAP", "True")
    try:
        from scripts.toolkit_management import manage
    except ImportError as exc:
        raise StartError(
            4,
            "setup",
            "The toolkit's Python packages are missing.",
            "Run python -m pip install -r requirements.txt.",
        ) from exc
    try:
        allowed = {
            "check": {"all", "version", "review", "fingerprint"},
            "record": {
                "version",
                "players",
                "verdict",
                "note",
                "redacted",
                "played",
                "date",
            },
            "promote": {"to", "sign_off", "sign_off_quote", "fingerprint"},
            "demote": {"to"},
            "add": {"game", "arc", "beat"},
            "remove": {"game", "arc", "beat", "version"},
            "retire": set(),
            "copy": {"version", "to", "title"},
            "rename": {"to", "title"},
            "delete": set(),
        }[options.verb]
        allowed |= {"command", "verb", "package", "root", "json", "help"}
        if options.verb != "check":
            allowed.add("apply")
        unexpected = [
            key
            for key, value in vars(options).items()
            if value not in (None, False, []) and key not in allowed
        ]
        if unexpected:
            raise ValueError(
                "Unexpected options for this command: "
                + ", ".join("--" + key.replace("_", "-") for key in unexpected)
            )
        games = load_games(root)
        packages = list_minigames(root, games)
        if options.all:
            if (
                options.package
                or options.version
                or options.review
                or options.fingerprint
            ):
                raise ValueError(
                    "Use check --all without a package, version, or review."
                )
            reports = [
                manage(root, games, package, options) for package in packages.values()
            ]
            return {
                "reports": reports,
                "check_passed": bool(reports)
                and all(report["check_passed"] for report in reports),
            }
        if options.review and not options.fingerprint:
            raise ValueError(
                "Run check first, then give the reviewed fingerprint with --fingerprint."
            )
        name = choose(
            "mini-game",
            {key: key for key in packages},
            options.package,
            False,
            "<name>",
        )
        return manage(root, games, packages[name], options)
    except ValueError as exc:
        raise StartError(
            2,
            "bad_input",
            str(exc),
            "Check the requested package, evidence and options.",
        ) from exc
    except OSError as exc:
        raise StartError(
            1,
            "package_write_failed",
            str(exc),
            "Close anything using the package, then retry. Restore a reported backup before retrying.",
        ) from exc


def start(options: argparse.Namespace) -> dict[str, Any]:
    if any(getattr(options, key) for key in READINESS_OPTIONS):
        raise StartError(
            2,
            "bad_input",
            "Readiness options are for mini-game commands.",
            "Run minigame check --help.",
        )
    root = checkout_root(options.root)
    games = load_games(root)
    if options.sample:
        if options.game or options.case or options.minigame:
            raise StartError(
                2,
                "bad_input",
                "Choose the sample or a specific game.",
                "Run arcwright start --sample by itself.",
            )
        packages = list_minigames(root, games)
        sample = next(
            (name for name, path in packages.items() if path.name == "battle-of-wits"),
            None,
        )
        if sample is None:
            raise StartError(
                4,
                "missing_sample",
                "The sample mini-game is missing.",
                "Run arcwright doctor from the checkout.",
            )
        options.minigame = sample
        options.join_code = True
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
        if options.join_code or options.local:
            raise StartError(
                2,
                "bad_input",
                "These access options are for standalone mini-game rooms.",
                "Choose a mini-game or omit the access options.",
            )
        if options.simulate is not None or options.reload:
            raise StartError(
                2,
                "bad_input",
                "--simulate and --reload are for mini-games.",
                "Choose a mini-game or remove those options.",
            )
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
        labels = {}
        for name, case in cases.items():
            if case.arc is None:
                labels[name] = f"{name} (not registered)"
            elif not case.available:
                labels[name] = f"{name} (unavailable)"
            else:
                labels[name] = name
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
        if options.compare:
            args.extend(["--compare", options.compare])
        result = {"kind": kind, "game": game, "case": name}
    else:
        if options.compare:
            raise StartError(
                2,
                "bad_input",
                "Comparisons are for full evenings.",
                "Choose --game and --case.",
            )
        packages = list_minigames(root, games)
        name = choose(
            "mini-game",
            {key: key for key in packages},
            options.minigame,
            interactive,
            "--minigame",
        )
        if options.simulate is not None:
            return simulate(packages[name], options.simulate)
        script, args = (
            MINIGAME_SCRIPT,
            ["play", packages[name].relative_to(root).as_posix()],
        )
        if options.port is not None:
            args.extend(["--port", str(options.port)])
        if options.reload:
            args.append("--reload")
        if options.join_code:
            args.append("--join-code")
        if options.local:
            args.append("--local")
        result = {"kind": kind, "minigame": name}
    status = launch(root, script, args, as_json=options.json)
    if status:
        raise StartError(
            status,
            "launch_failed",
            "The launcher could not complete the playtest.",
            "Follow the launcher messages, then retry.",
        )
    return result


def publishing_command(options: argparse.Namespace) -> dict[str, Any]:
    allowed = {
        "command",
        "verb",
        "package",
        "root",
        "json",
        "help",
        "serve",
        "port",
        "apply",
        "archived_on",
        "reason",
    }
    if options.verb not in PUBLISH_VERBS or any(
        value not in (None, False, []) and key not in allowed
        for key, value in vars(options).items()
    ):
        raise StartError(
            2,
            "bad_input",
            "Choose a playtest-pages command and its options.",
            "Run playtest --help.",
        )
    if options.port is not None and not options.serve:
        raise StartError(
            2,
            "bad_input",
            "Choose a port only when serving a local preview.",
            "Add --serve or omit --port.",
        )
    source_root = str(Path(__file__).resolve().parents[1])
    if source_root not in sys.path:
        sys.path.insert(0, source_root)
    from scripts.toolkit_publishing import command

    try:
        return command(checkout_root(options.root), options)
    except ValueError as exc:
        raise StartError(
            2,
            "bad_input",
            str(exc),
            "Check the catalog and review the current preview.",
        ) from exc
    except (OSError, subprocess.SubprocessError) as exc:
        raise StartError(
            1,
            "publishing_failed",
            str(exc),
            "Check the local build and GitHub CLI access before retrying.",
        ) from exc


def apply_command(
    argv: list[str], preview_id: str, *, without_server: bool = False
) -> str:
    command = [sys.executable, str(Path(__file__).resolve())]
    remaining = iter(argv)
    for arg in remaining:
        if arg == "--apply":
            next(remaining)
        elif without_server and arg == "--port":
            next(remaining)
        elif not arg.startswith("--apply=") and not (
            without_server and (arg == "--serve" or arg.startswith("--port="))
        ):
            command.append(arg)
    command.extend(("--apply", preview_id))
    if os.name == "nt":
        return "& " + " ".join("'" + arg.replace("'", "''") + "'" for arg in command)
    return shlex.join(command)


def positionals(argv: list[str], parser: argparse.ArgumentParser) -> list[int]:
    value_flags = {f"--{name}" for name in PAGE_FIELDS}
    value_flags.update(
        flag
        for action in parser._actions
        if action.nargs != 0
        for flag in action.option_strings
    )
    words = []
    arguments = iter(enumerate(argv))
    for index, arg in arguments:
        if arg == "--":
            words.extend(i for i, _ in arguments)
            break
        if arg in value_flags:
            next(arguments, None)
        elif not arg.startswith("-"):
            words.append(index)
    return words


def installed_main() -> int:
    argv = sys.argv[1:]
    requested = None
    for index, arg in enumerate(argv):
        if arg.startswith("--root="):
            requested = Path(arg.partition("=")[2])
        elif arg == "--root" and index + 1 < len(argv):
            requested = Path(argv[index + 1])
    checkout_script = checkout_root(requested) / "scripts/arcwright.py"
    if (
        checkout_script.is_file()
        and checkout_script.resolve() != Path(__file__).resolve()
    ):
        return subprocess.call([sys.executable, str(checkout_script), *argv])
    return main(argv)


def print_json(data: Any, error: StartError | None) -> None:
    # Direct script execution adds the repository only when a command needs it.
    source_root = str(Path(__file__).resolve().parents[1])
    if source_root not in sys.path:
        sys.path.insert(0, source_root)
    from scripts.arcwright_entry import print_json as emit

    emit(data, [error.error] if error else [])


def build_parser() -> StartParser:
    parser = StartParser(
        description="Start a playtest or work on a mini-game package. Run arcwright help for all commands.",
        epilog="Example: python scripts/arcwright.py start --minigame battle-of-wits",
        add_help=False,
        allow_abbrev=False,
    )
    parser.add_argument(
        "command", choices=["start", "minigame", "playtest"], nargs="?", default="start"
    )
    parser.add_argument(
        "verb",
        choices=[*MINIGAME_VERBS, *PUBLISH_VERBS],
        nargs="?",
    )
    parser.add_argument("package", nargs="?")
    parser.add_argument("--game", help="Game ID")
    parser.add_argument(
        "--sample",
        action="store_true",
        help="Open the sample mini-game with a phone join code",
    )
    parser.add_argument("--case", help="Case name")
    parser.add_argument(
        "--compare",
        metavar="SLOT=GAME",
        help="Select an authored mini-game comparison for the evening",
    )
    parser.add_argument("--minigame", help="Mini-game package name")
    parser.add_argument(
        "--all", action="store_true", help="Check all registered mini-games"
    )
    parser.add_argument("--players", type=int, help="Number of people who played")
    parser.add_argument(
        "--played", action="store_true", help="Confirm that people played this version"
    )
    parser.add_argument(
        "--verdict", choices=["pass", "needs-work"], help="Play record verdict"
    )
    parser.add_argument("--date", help="When the play happened (YYYY-MM-DD)")
    parser.add_argument(
        "--note", help="Optional short play note with no names or identifying details"
    )
    parser.add_argument(
        "--redacted",
        action="store_true",
        help="Confirm that the play note contains no identifying details",
    )
    parser.add_argument("--review", help="GitHub comment confirming manual checks")
    parser.add_argument("--fingerprint", help="Reviewed fingerprint printed by check")
    parser.add_argument(
        "--sign-off", help="GitHub comment with the founder's version-specific sign-off"
    )
    parser.add_argument(
        "--sign-off-quote", help="The founder's exact words approving this version"
    )
    parser.add_argument("--arc", help="Registered arc ID to place the mini-game in")
    parser.add_argument("--beat", help="Beat ID to place the mini-game in")
    parser.add_argument("--version", help="Select a saved mini-game version")
    parser.add_argument("--to", help="New variant ID or new version number")
    parser.add_argument("--title", help="Display name for a variant")
    parser.add_argument(
        "--set",
        action="append",
        default=[],
        metavar="KEY=VALUE",
        help="Change a setting such as rules.lives=3",
    )
    parser.add_argument(
        "--screen", action="store_true", help="Open the local question editor"
    )
    parser.add_argument(
        "--content", type=Path, help="JSON file with replacement authored content"
    )
    parser.add_argument("--file", type=Path, help="Asset file to add")
    parser.add_argument("--source", help="Where the asset came from")
    parser.add_argument("--licence", help="Licence or permission covering the asset")
    parser.add_argument(
        "--apply", metavar="PREVIEW_ID", help="Apply the exact change previously shown"
    )
    parser.add_argument(
        "--check", action="store_true", help="Check play or preview without serving"
    )
    parser.add_argument(
        "--simulate",
        type=int,
        metavar="PLAYERS",
        help="Play once with pretend players and write a report",
    )
    parser.add_argument(
        "--reload",
        action="store_true",
        help="Restart the mini-game on save and keep players seated",
    )
    parser.add_argument(
        "--port", type=int, help="Use a specific port for the mini-game room"
    )
    parser.add_argument(
        "--join-code", action="store_true", help="Give players a code to join"
    )
    parser.add_argument(
        "--local", action="store_true", help="Keep the room on this PC only"
    )
    parser.add_argument(
        "--serve", action="store_true", help="Serve the playtest preview on this PC"
    )
    parser.add_argument("--root", type=Path, help="Path to the Arcwright checkout")
    parser.add_argument("--archived-on", help="Date for playtest archive (YYYY-MM-DD)")
    parser.add_argument("--reason", help="Optional playtest archive reason")
    parser.add_argument(
        "--json", action="store_true", help="Write one machine-readable result"
    )
    parser.add_argument(
        "-h", "--help", action="store_true", help="Show usage and an example"
    )
    return parser


def evening(args: list[str]) -> int:
    """Run the pretend-player report. ``--root`` and ``--json`` mean what they
    mean for every command; the report's own options pass through."""
    shared = argparse.ArgumentParser(add_help=False, allow_abbrev=False)
    shared.add_argument("--root", type=Path)
    shared.add_argument("--json", action="store_true")
    options, rest = shared.parse_known_args(args)
    error = None
    try:
        root = checkout_root(options.root)
        status = launch(root, EVENING_SCRIPT, rest, as_json=options.json)
        if status:
            error = StartError(
                status,
                "evening_failed",
                "The simulated evenings did not pass.",
                "Read the report and the messages above, then run it again.",
            )
    except (OSError, ValueError) as exc:
        error = StartError(
            4, "setup", str(exc), "Run from an Arcwright checkout and try again."
        )
    if options.json:
        data = {"kind": "evening", "simulated": True, "counts_as_playtest": False}
        print_json(None if error else data, error)
    elif error:
        print(f"{error}\nNext: {error.error['next_step']}", file=sys.stderr)
    return error.status if error else 0


def story(args: list[str]) -> int:
    """Open the story creator. Its own options and help pass through."""
    source_root = str(Path(__file__).resolve().parents[1])
    if source_root not in sys.path:
        sys.path.insert(0, source_root)
    from scripts.story_creator import main as story_main

    return story_main(args)


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    parser = build_parser()
    words = positionals(argv, parser)
    action = argv[words[0]] if words else None
    if action == "evening":  # pretend players; it has its own options and help
        return evening(argv[: words[0]] + argv[words[0] + 1 :])
    if action == "story":  # make and change cases in a local page
        return story(argv[: words[0]] + argv[words[0] + 1 :])
    if action in TOOLKIT_COMMANDS or (
        action == "playtest" and len(words) > 1 and argv[words[1]] in PAGE_COMMANDS
    ):
        source_root = str(Path(__file__).resolve().parents[1])
        if source_root not in sys.path:
            sys.path.insert(0, source_root)
        from scripts.toolkit_command import main as toolkit_main

        return toolkit_main(argv, words, sys.modules[__name__])
    data = None
    error = None
    try:
        options = parser.parse_intermixed_args(argv)
        if options.help:
            examples = {
                "play": "play battle-of-wits --simulate 2",
                "edit": "edit battle-of-wits --set rules.choice_seconds=12",
                "variant": "variant battle-of-wits --to quick-wits --set rules.max_questions=2",
                "add-asset": "add-asset quick-wits --file card.png --source Studio --licence CC0-1.0",
                "new-version": "new-version quick-wits --to 0.2.0",
                "preview": "preview quick-wits --version 0.1.0",
            }
            if options.command == "minigame":
                example = examples.get(options.verb, examples["play"])
                parser.epilog = (
                    f"Example: python scripts/arcwright.py minigame {example}"
                )
            elif options.command == "playtest":
                parser.epilog = {
                    "archive": "Example: arcwright playtest archive <id> --archived-on 2026-12-03"
                }.get(
                    options.verb,
                    "Example: arcwright playtest list or arcwright playtest build --serve",
                )
            if not options.json:
                parser.print_help()
                return 0
            data = {"help": parser.format_help()}
        elif options.screen and options.command != "minigame":
            raise ValueError("Use --screen with minigame edit battle-of-wits.")
        elif (options.archived_on or options.reason) and (
            options.command != "playtest" or options.verb != "archive"
        ):
            raise StartError(
                2,
                "bad_input",
                "These options are for archiving.",
                "Run arcwright playtest archive --help.",
            )
        elif options.sample and options.command != "start":
            raise StartError(
                2,
                "bad_input",
                "The sample uses the start command.",
                "Run arcwright start --sample.",
            )
        elif options.port is not None and not 1 <= options.port <= 65535:
            raise StartError(
                2,
                "bad_input",
                "--port must be from 1 to 65535.",
                "Choose a free port or omit --port.",
            )
        elif options.simulate is not None and (
            options.simulate < 1
            or options.reload
            or options.port is not None
            or options.join_code
            or options.local
        ):
            raise StartError(
                2,
                "bad_input",
                "Simulation needs a positive player count and no room options.",
                "Use --simulate with a player count and omit --port and --reload.",
            )
        else:
            if options.command == "playtest":
                data = publishing_command(options)
                if data.get("applied") is False:
                    error = StartError(
                        3,
                        "confirmation_required",
                        "Review the proposed playtest change.",
                        "After reviewing, copy and run this command.\n"
                        + apply_command(argv, data["preview_id"], without_server=True),
                    )
            elif options.command == "minigame":
                if not options.verb or (not options.package and not options.all):
                    raise StartError(
                        2,
                        "bad_input",
                        "Choose a mini-game command and name.",
                        "Run minigame --help, or use minigame play <name>.",
                    )
                data = minigame_command(options)
                if data.get("check_passed") is False:
                    error = StartError(
                        1,
                        "check_failed",
                        "Readiness is incomplete.",
                        "Fix or review the reported items and check again.",
                    )
                elif data.get("applied") is False:
                    error = StartError(
                        3,
                        "confirmation_required",
                        "The change is ready to review."
                        if not options.apply
                        else "The preview ID does not match this change.",
                        "After reviewing, copy and run this command.\n"
                        + apply_command(argv, data["preview_id"]),
                    )
            elif any(
                (
                    options.verb,
                    options.package,
                    options.version,
                    options.to,
                    options.title,
                    options.set,
                    options.content,
                    options.file,
                    options.source,
                    options.licence,
                    options.apply,
                    options.check,
                    options.serve,
                )
            ):
                raise StartError(
                    2,
                    "bad_input",
                    "Start takes mini-game names as flags.",
                    "Use start --minigame <name> or minigame play <name>.",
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
        print_json(data, error)
    elif data and "changes" in data:
        print(f"{'Applied' if data['applied'] else 'Preview for'} {data['package']}:")
        print(json.dumps(data["changes"], ensure_ascii=False, indent=2))
        if data["applied"] and data.get("next_step"):
            print(data["next_step"])
        if error:
            print(f"{error}\nNext: {error.error['next_step']}", file=sys.stderr)
    elif data and "check_passed" in data:
        reports = data.get("reports", [data])
        if not reports:
            print("No registered mini-games were found.")
        for report in reports:
            print(f"{report['item']} {report.get('version', '')}".rstrip())
            if report.get("fingerprint"):
                print(f"  Fingerprint: {report['fingerprint']}")
            for name, check in report["checks"].items():
                print(
                    f"  {name.replace('_', ' ')} [{check['status']}] {check['message']}"
                )
        if error:
            print(f"{error}\nNext: {error.error['next_step']}", file=sys.stderr)
    elif error:
        print(f"{error}\nNext: {error.error['next_step']}", file=sys.stderr)
    elif data and data.get("preview_path"):
        print(data["message"])
        print(data["preview_path"])
    elif data and data.get("preview_checked"):
        print(
            "Phone and TV preview built and checked. This does not count as a playtest."
        )
    elif data and data.get("simulated"):
        print(
            f"Simulated {data['minigame']} with {len(data['players'])} pretend players. This run does not count as a playtest."
        )
        print(
            f"Accepted answers: {data['accepted_submissions']}. Simulated time: {data['simulated_seconds']}s."
        )
        print("Final standings:")
        for place, group in enumerate(data["standings"], 1):
            print(f"  {place}. {', '.join(group)}")
        print_bar(data["bar"])
    return error.status if error else 0


if __name__ == "__main__":
    raise SystemExit(main())
