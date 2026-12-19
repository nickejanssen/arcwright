"""Repository-level toolkit commands and playtest draft operations."""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from contextlib import redirect_stdout, suppress
from hashlib import sha256
from importlib.util import find_spec
from pathlib import Path
from tempfile import TemporaryDirectory

from scripts import playtest_tool
from scripts.arcwright_entry import HELP
from scripts.build_playtest_site import artifact_files
from scripts.playtest_catalog import load_catalog, validate_catalog
from scripts.playtest_catalog import write_json_atomically as atomic_json
from scripts.toolkit_publishing import (
    CATALOG,
    STATE,
    acquire_preview_lock,
    release_preview_lock,
)

EXAMPLES = {
    "start": "start --sample",
    "minigame": "minigame play <name> --simulate 2",
    "playtest": "playtest list",
    "doctor": "doctor --phones",
    "status": "status",
    "resume": "resume",
    "undo": "undo",
    "save": "save --file docs/toolkit/play-a-mini-game.md",
    "help": "help playtest",
    "list": "playtest list",
    "check": "playtest check <id>",
    "new": "playtest new <id> --help",
    "register": "playtest register <id> --help",
    "archive": "playtest archive <id> --archived-on 2026-12-03",
}
SETUP_STEPS = {
    "worktree": "Run from an Arcwright worktree or pass --root.",
    "git": "Install Git and put it on PATH.",
    "gh": "Install GitHub CLI and put it on PATH.",
    "node": "Install Node.js and put it on PATH.",
    "npm": "Install npm with Node.js and put it on PATH.",
}


def fingerprint(value) -> str:
    return sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()


def safe_location(path: Path) -> Path:
    if path.resolve() != path:
        raise ValueError(
            "A toolkit path is linked. Use a regular path inside this worktree."
        )
    return path


def doctor(root: Path, phones: bool) -> dict:
    checks = {
        "worktree": "found"
        if (root / "config/games.json").is_file()
        else "missing config/games.json",
        "python": sys.version.split()[0],
        **{
            tool: "found" if shutil.which(tool) else "missing"
            for tool in ("git", "gh", "node", "npm")
        },
        **{
            module: "found" if find_spec(module) else "missing"
            for module in ("fastapi", "uvicorn", "pydantic")
        },
    }
    if phones:
        from scripts.host_net import lan_ip

        address = lan_ip()
        checks["lan"] = (
            address if not address.startswith("127.") else "no LAN address detected"
        )
        checks["wifi_and_firewall"] = (
            "Put both devices on the same Wi-Fi. If the phone cannot open the room's "
            "player link, check the Windows private-network firewall for Python."
        )
        checks["phone_reachability"] = "Manual check: open the player link on a phone."
    return {
        "checks": checks,
        "message": "Computer checks complete.",
        "missing": [
            name for name, result in checks.items() if result.startswith("missing")
        ],
    }


def status(root: Path) -> dict:
    state = safe_location(root / STATE)
    pending = []
    for path in sorted(state.glob("pending-*.json")):
        safe_location(path)
        entry = load_catalog(path)
        name = path.stem.removeprefix("pending-")
        baseline = entry.get("baseline")
        stale = baseline is not None and baseline != fingerprint(
            load_catalog(safe_location(root / CATALOG))
        )
        pending.append(
            {
                "id": name,
                "stale": stale,
                "next_step": (
                    "The catalog changed. Make and review a fresh preview."
                    if stale
                    else f"Review the saved PR for {name} on GitHub."
                    if entry.get("pr_url")
                    else f"Rerun arcwright playtest {entry.get('verb', 'publish')} {name} to review the preview."
                ),
            }
        )
    page_preview = safe_location(state / "draft-preview.json")
    if page_preview.is_file():
        saved = load_catalog(page_preview)
        stale = saved["baseline"] != fingerprint(
            load_catalog(safe_location(root / CATALOG))
        )
        pending.append(
            {
                "id": saved["id"],
                "stale": stale,
                "next_step": "The catalog changed. Make a fresh draft preview."
                if stale
                else "Rerun the draft command and review the preview before applying it.",
            }
        )
    receipt = safe_location(state / "undo.json")
    if receipt.is_file():
        saved = load_catalog(receipt)
        if saved["kind"] == "package":
            from scripts.toolkit_authoring import fingerprint as package_fingerprint

            package = package_location(root, saved)
            stale = (
                not package.is_dir() or package_fingerprint(package) != saved["after"]
            )
        else:
            catalog = load_catalog(safe_location(root / CATALOG))
            stale = fingerprint(catalog) != saved["after"]
        pending.append(
            {
                "id": saved["id"],
                "stale": stale,
                "next_step": "This changed after the toolkit saved it. Review it manually."
                if stale
                else "Review the last local draft change with arcwright undo.",
            }
        )
    return {
        "pending": pending,
        "message": "Local work in this worktree."
        if pending
        else "No unfinished toolkit work in this worktree.",
    }


def page_options(
    parser: argparse.ArgumentParser, verb: str, fields: tuple[str, ...]
) -> None:
    if verb != "list":
        parser.add_argument("id")
    if verb in {"new", "register"}:
        for name in fields:
            parser.add_argument(f"--{name}", required=True)
        parser.add_argument("--apply", metavar="PREVIEW_ID")
        parser.set_defaults(
            catalog=CATALOG, published=None, use_existing_source=verb == "register"
        )


def page_command(root: Path, verb: str, args: argparse.Namespace) -> dict:
    catalog_path = safe_location(root / CATALOG)
    catalog = load_catalog(catalog_path)
    if verb == "list":
        entries = playtest_tool._entry_summaries(catalog)
        return {
            "entries": entries,
            "message": "Playtests in this catalog."
            if entries
            else "No playtest entries.",
        }
    if verb == "check":
        entry = playtest_tool._find_entry(catalog["entries"], args.id)
        if entry is None:
            raise ValueError("Unknown playtest ID. Run arcwright playtest list.")
        page = safe_location(root / entry["source_dir"] / "index.html")
        if not page.is_relative_to(root / "playtests") or "cases" in {
            part.casefold() for part in page.relative_to(root).parts
        }:
            raise ValueError("Invalid playtest source directory.")
        problems = validate_catalog(catalog, root)
        page_exists = page.is_file()
        markup = page.read_text(encoding="utf-8") if page_exists else ""
        instrument = str(entry["instrument_id"])
        survey = (
            "The configured instrument ID appears in index.html."
            if instrument in markup
            else "The catalog has an instrument ID. Its link was not verified in index.html."
        )
        return {
            "message": f"Local checks for {args.id}.",
            "check_passed": not problems and page_exists,
            "checks": {
                "catalog": "valid" if not problems else problems,
                "page": "index.html found" if page_exists else "index.html is missing",
                "survey": f"{survey} Open the survey on a device and confirm the link and version.",
                "telemetry": (
                    "A telemetry marker appears in index.html. "
                    if "telemetry" in markup.casefold()
                    else ""
                )
                + "Manual check: submit a test response and verify the expected telemetry arrives.",
            },
        }
    args.repo_root = root
    proposed, entry, source = playtest_tool.plan_new(args)
    safe_location(source)
    if "cases" in {part.casefold() for part in source.relative_to(root).parts}:
        raise ValueError("Choose a playtest directory outside case folders.")
    problems = validate_catalog(
        proposed, root, planned_source=args.source_dir if verb == "new" else None
    )
    if problems:
        raise ValueError("; ".join(problems))
    source_files = (
        [
            (file.relative_to(source).as_posix(), sha256(file.read_bytes()).hexdigest())
            for file in artifact_files(source)
        ]
        if verb == "register"
        else []
    )
    result = preview(
        args.id,
        [verb, str(root), catalog, proposed, source_files],
        {
            "entry": entry,
            "source": "Keep the existing files"
            if verb == "register"
            else "Create a metadata-only scaffold",
            "public_effect": "The draft is excluded from public builds.",
        },
    )
    state = safe_location(root / STATE)
    pending = safe_location(state / "draft-preview.json")
    if args.apply == result["preview_id"]:
        state.mkdir(parents=True, exist_ok=True)
        lock = state / "preview.lock"
        acquire_preview_lock(lock)
        try:
            if (
                playtest_tool.plan_new(args)[0] != proposed
                or verb == "register"
                and source_files
                != [
                    (
                        file.relative_to(source).as_posix(),
                        sha256(file.read_bytes()).hexdigest(),
                    )
                    for file in artifact_files(source)
                ]
            ):
                raise ValueError("The catalog changed. Review a fresh preview.")
            receipt = safe_location(state / "undo.json")
            saved = load_catalog(receipt) if receipt.is_file() else None
            atomic_json(
                receipt, {"kind": "page", "id": args.id, "after": fingerprint(proposed)}
            )
            try:
                with redirect_stdout(sys.stderr):
                    playtest_tool._command_new(args)
            except BaseException:
                restore_receipt(receipt, saved)
                raise
            discard_package_backup(state, saved)
            with suppress(OSError):
                pending.unlink(missing_ok=True)
            result["applied"] = True
        finally:
            release_preview_lock(lock)
    elif not args.apply:
        state.mkdir(parents=True, exist_ok=True)
        atomic_json(pending, {"id": args.id, "baseline": fingerprint(catalog)})
    return result


def restore_receipt(path: Path, saved: dict | None) -> None:
    if saved is None:
        path.unlink(missing_ok=True)
    else:
        atomic_json(path, saved)


def package_location(root: Path, receipt: dict) -> Path:
    path = Path(receipt["path"])
    if path.anchor or any(part.casefold() in {"..", "cases"} for part in path.parts):
        raise ValueError("Invalid saved mini-game path.")
    return safe_location(root / path)


def package_backup(state: Path, before: str) -> Path:
    if (
        not isinstance(before, str)
        or len(before) != 64
        or any(character not in "0123456789abcdef" for character in before)
    ):
        raise ValueError("Invalid saved mini-game fingerprint.")
    return safe_location(state / f"undo-package-{before}")


def discard_package_backup(
    state: Path, receipt: dict | None, *, keep: str | None = None
) -> None:
    if receipt and receipt.get("kind") == "package" and receipt.get("before") != keep:
        with suppress(KeyError, ValueError, OSError):
            shutil.rmtree(package_backup(state, receipt["before"]))


def save_package_edit(
    root: Path, package: Path, staged: Path, package_lock: Path, before: str
) -> None:
    from scripts.toolkit_authoring import copy_package, swap_package
    from scripts.toolkit_authoring import fingerprint as package_fingerprint

    state = safe_location(root / STATE)
    state.mkdir(parents=True, exist_ok=True)
    lock = state / "preview.lock"
    acquire_preview_lock(lock)
    try:
        backup = package_backup(state, before)
        if not backup.is_dir():
            with TemporaryDirectory(prefix="_toolkit-undo-", dir=state) as temporary:
                copy = Path(temporary) / "package"
                copy_package(package, copy, history=True)
                if package_fingerprint(copy) != before:
                    raise ValueError(
                        "The draft changed while copying it. Review a fresh preview."
                    )
                copy.rename(backup)
        if package_fingerprint(backup) != before:
            raise ValueError("The previous draft backup has changed.")
        receipt = safe_location(state / "undo.json")
        saved = load_catalog(receipt) if receipt.is_file() else None
        atomic_json(
            receipt,
            {
                "kind": "package",
                "id": package.name,
                "path": package.relative_to(root).as_posix(),
                "before": before,
                "after": package_fingerprint(staged),
            },
        )
        try:
            if package_fingerprint(package) != before:
                raise ValueError(
                    "The draft changed during apply. Review a fresh preview."
                )
            swap_package(staged, package, package_lock / "original")
        except BaseException:
            restore_receipt(receipt, saved)
            raise
        discard_package_backup(state, saved, keep=before)
    finally:
        release_preview_lock(lock)


def undo_package(root: Path, state: Path, receipt: dict, apply: str | None) -> dict:
    from scripts.toolkit_authoring import copy_package, swap_package
    from scripts.toolkit_authoring import fingerprint as package_fingerprint

    package = package_location(root, receipt)
    before = receipt["before"]
    backup = package_backup(state, before)
    if (
        not package.is_dir()
        or not backup.is_dir()
        or package_fingerprint(package) != receipt["after"]
        or package_fingerprint(backup) != before
    ):
        raise ValueError("The draft or backup changed. Review it manually.")
    result = preview(
        receipt["id"],
        ["undo", str(root), receipt],
        {
            "package": f"Restore the previous local draft of {receipt['id']}.",
            "public_effect": "Public pages are unchanged by this command.",
        },
    )
    if apply == result["preview_id"]:
        package_lock = package.with_name(f"_toolkit-lock-{package.name}")
        try:
            package_lock.mkdir()
        except FileExistsError as exc:
            raise ValueError("A mini-game edit is already in progress.") from exc
        try:
            current = safe_location(state / "undo.json")
            if (
                load_catalog(current) != receipt
                or package_fingerprint(package) != receipt["after"]
            ):
                raise ValueError("The draft changed. Review a fresh preview.")
            with TemporaryDirectory(
                prefix="_toolkit-undo-", dir=package.parent
            ) as temporary:
                staged = Path(temporary) / "package"
                copy_package(backup, staged, history=True)
                if package_fingerprint(staged) != before:
                    raise ValueError("The backup changed. Review it manually.")
                if package_fingerprint(package) != receipt["after"]:
                    raise ValueError("The draft changed. Review a fresh preview.")
                swap_package(staged, package, package_lock / "original")
            with suppress(OSError):
                current.unlink(missing_ok=True)
                discard_package_backup(state, receipt)
            result["applied"] = True
        finally:
            if not (package_lock / "original").exists():
                with suppress(OSError):
                    package_lock.rmdir()
    return result


def preview(name: str, inputs, changes: dict) -> dict:
    return {
        "package": name,
        "changes": changes,
        "preview_id": fingerprint(inputs),
        "applied": False,
    }


def undo(root: Path, apply: str | None) -> dict:
    state = safe_location(root / STATE)
    receipt = safe_location(state / "undo.json")
    if not receipt.is_file():
        return {
            "pending": [],
            "message": "No saved draft change to undo. For a public page, review playtest take-down or set-current.",
        }
    lock = state / "preview.lock"
    if apply:
        acquire_preview_lock(lock)
    try:
        saved = load_catalog(receipt)
        if saved["kind"] == "package":
            return undo_package(root, state, saved, apply)
        path = safe_location(root / CATALOG)
        catalog = load_catalog(path)
        entry = playtest_tool._find_entry(catalog["entries"], saved["id"])
        if (
            fingerprint(catalog) != saved["after"]
            or not entry
            or entry["status"] != "draft"
        ):
            raise ValueError(
                "The catalog changed since this draft was saved. Review the changes manually."
            )
        result = preview(
            saved["id"],
            ["undo", str(root), saved],
            {
                "catalog": f"Remove draft {saved['id']} from the catalog.",
                "files": "Keep source files for review.",
                "public_effect": "Public changes require a separate publishing pull request.",
            },
        )
        if apply == result["preview_id"]:
            catalog["entries"].remove(entry)
            atomic_json(path, catalog)
            with suppress(OSError):
                receipt.unlink(missing_ok=True)
            result["applied"] = True
        return result
    finally:
        if apply:
            release_preview_lock(lock)


def help_text(topic: list[str], cli) -> str:
    if not topic:
        return HELP
    area, *verbs = topic
    areas = {
        "minigame": cli.MINIGAME_VERBS,
        "playtest": (*cli.PAGE_COMMANDS, *cli.PUBLISH_VERBS),
    }
    if area not in cli.COMMAND_AREAS:
        raise cli.StartError(
            2,
            "bad_input",
            f"Unknown help topic '{area}'.",
            cli.command_hint(area, cli.COMMAND_AREAS),
        )
    if not verbs:
        description = f"\nCommands: {', '.join(areas[area])}" if area in areas else ""
        return f"Arcwright {area}{description}\nExample: arcwright {EXAMPLES[area]}"
    choices = areas.get(area, ())
    if len(verbs) != 1 or verbs[0] not in choices:
        name = " ".join(verbs)
        raise cli.StartError(
            2,
            "bad_input",
            f"Unknown help topic '{area} {name}'.",
            cli.command_hint(name, choices),
        )
    verb = verbs[0]
    command = f"{area} {verb}"
    example = (
        EXAMPLES.get(verb, f"{command} --help")
        if area == "playtest"
        else f"{command} <name> --help"
    )
    return f"Arcwright {command}\nExample: arcwright {example}"


class ShowHelp(Exception):
    pass


class HelpAction(argparse.Action):
    def __call__(self, parser, namespace, values, option_string=None) -> None:
        raise ShowHelp


def main(argv: list[str], words: list[int], cli) -> int:
    action = argv[words[0]]
    verb = argv[words[1]] if action == "playtest" else action
    consumed = words[:2] if action == "playtest" else words[:1]
    parser = cli.StartParser(
        prog=f"arcwright {action}" + (f" {verb}" if action == "playtest" else ""),
        epilog=f"Example: arcwright {EXAMPLES[verb]}",
        add_help=False,
        allow_abbrev=False,
    )
    parser.add_argument("--root", type=Path, help="Choose a different worktree")
    parser.add_argument("--json", action="store_true", help="Write one JSON result")
    parser.add_argument(
        "-h", "--help", action=HelpAction, nargs=0, help="Show usage and an example"
    )
    if action == "playtest":
        page_options(parser, verb, cli.PAGE_FIELDS)
    elif verb == "doctor":
        parser.add_argument(
            "--phones", action="store_true", help="Show phone connection checks"
        )
    elif verb == "help":
        parser.add_argument("topic", nargs="*")
    elif verb in {"undo", "save"}:
        parser.add_argument("--apply", metavar="PREVIEW_ID")
        if verb == "save":
            parser.add_argument(
                "--file",
                action="append",
                required=True,
                help="Exact repository-relative file to share",
            )
    args = [value for i, value in enumerate(argv) if i not in consumed]
    data = error = None
    try:
        try:
            options = parser.parse_intermixed_args(args)
        except ShowHelp:
            data = {"help": parser.format_help()}
        else:
            root = cli.checkout_root(options.root)
            if verb == "help":
                data = {"help": help_text(options.topic, cli)}
            elif verb == "doctor":
                data = doctor(root, options.phones)
                missing = data["missing"]
                if missing:
                    steps = [
                        SETUP_STEPS[name] for name in missing if name in SETUP_STEPS
                    ]
                    if any(name not in SETUP_STEPS for name in missing):
                        steps.append(
                            "In the Arcwright worktree, run python -m pip install -r requirements.txt."
                        )
                    error = cli.StartError(
                        4,
                        "setup",
                        f"Missing setup: {', '.join(missing)}.",
                        " ".join(steps),
                    )
            elif verb in {"status", "resume"}:
                data = status(root)
            elif verb == "undo":
                data = undo(root, options.apply)
            elif verb == "save":
                from scripts.toolkit_save import save

                data = save(root, options.file, options.apply, cli)
            else:
                data = page_command(root, verb, options)
            if data.get("applied") is False:
                error = cli.StartError(
                    3,
                    "confirmation_required",
                    "Review the proposed change."
                    if not options.apply
                    else "This preview ID no longer matches.",
                    "After reviewing, copy and run this command.\n"
                    + cli.apply_command(argv, data["preview_id"]),
                )
            elif data.get("check_passed") is False:
                error = cli.StartError(
                    1,
                    "check_failed",
                    "Playtest checks are incomplete.",
                    "Fix the reported catalog or page problems and check again.",
                )
    except playtest_tool.PlaytestToolError as exc:
        error = cli.StartError(
            exc.exit_code,
            "playtest_error",
            str(exc),
            "Review the playtest settings and run with --help for an example.",
        )
    except cli.StartError as exc:
        error = exc
    except (ValueError, KeyError) as exc:
        error = cli.StartError(
            2,
            "bad_input",
            str(exc),
            "Review the command and run with --help for an example.",
        )
    except (OSError, subprocess.SubprocessError) as exc:
        error = cli.StartError(
            1,
            "operation_failed",
            str(exc),
            "Check the local files and Git access, then retry.",
        )
    if "--json" in argv:
        cli.print_json(data, error)
    else:
        if data:
            if "help" in data:
                print(data["help"])
            elif "changes" in data:
                print(
                    f"{'Applied' if data['applied'] else 'Preview for'} {data['package']}:"
                )
                print(json.dumps(data["changes"], ensure_ascii=False, indent=2))
                if data.get("next_step"):
                    print(data["next_step"])
            else:
                print(data["message"])
                for key, value in data.get("checks", {}).items():
                    print(f"  {key.replace('_', ' ')}: {value}")
                for entry in data.get("entries", []):
                    print(f"  {entry['id']} ({entry['status']}) {entry['route']}")
                for entry in data.get("pending", []):
                    print(f"  {entry['id']}: {entry['next_step']}")
        if error:
            print(f"{error}\nNext: {error.error['next_step']}", file=sys.stderr)
    return error.status if error else 0
