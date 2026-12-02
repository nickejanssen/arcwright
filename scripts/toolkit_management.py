"""Guarded lifecycle and placement changes for local mini-game packages."""

from __future__ import annotations

import argparse
import re
from datetime import UTC, date, datetime
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Any
from uuid import uuid4

from engine.arc.models import ArcDefinition
from engine.mini_games.loader import LoadedMiniGame, load_mini_game_package
from engine.mini_games.models import MiniGameLifecycle
from scripts import toolkit_authoring as authoring
from scripts import toolkit_readiness as readiness


def configured_arcs(root: Path, games: dict) -> list[dict[str, Any]]:
    registry = root / "config/arcs.json"
    arc_ids = {arc for game in games.values() for arc in game.arcs}
    if not arc_ids:
        return []
    arcs = authoring.read_object(registry)["arcs"]
    if arc_ids - {entry["id_prefix"] for entry in arcs}:
        raise ValueError(
            "A configured game references an unregistered arc. Fix the registry before changing packages."
        )
    return [entry for entry in arcs if entry["id_prefix"] in arc_ids]


def arc_path(root: Path, entry: dict[str, Any]) -> Path:
    path = authoring.safe_path(root / entry["path"])
    if not path.is_relative_to(root):
        raise ValueError("Registered arc paths must remain inside the project.")
    return path


def dependencies(
    root: Path, games: dict, package: Path, loaded: LoadedMiniGame
) -> list[dict[str, str]]:
    uses = []
    for entry in configured_arcs(root, games):
        arc = authoring.read_object(arc_path(root, entry))
        directory = arc.get("mini_game_root")
        if not directory or authoring.safe_path(root / directory) != package.parent:
            continue
        for beat in arc["beats"]:
            for binding in beat.get("mini_games") or []:
                if binding["game_id"] == loaded.manifest.game_id:
                    uses.append(
                        {
                            "arc": entry["id_prefix"],
                            "beat": beat["beat_id"],
                            "version": binding["version"],
                        }
                    )
    return uses


def placement(
    root: Path,
    games: dict,
    package: Path,
    loaded: LoadedMiniGame,
    args: argparse.Namespace,
) -> tuple[Path, dict, dict]:
    if args.game not in games or not args.arc or not args.beat:
        raise ValueError("Name the placement with --game, --arc and --beat.")
    entries = [
        candidate
        for candidate in configured_arcs(root, games)
        if candidate["id_prefix"] == args.arc and args.arc in games[args.game].arcs
    ]
    if len(entries) != 1:
        raise ValueError("Choose one arc registered for that game.")
    entry = entries[0]
    path = arc_path(root, entry)
    arc = authoring.read_object(path)
    if authoring.safe_path(root / (arc.get("mini_game_root") or "")) != package.parent:
        raise ValueError(
            "The arc must already point to this mini-game's package folder."
        )
    beat = next((item for item in arc["beats"] if item["beat_id"] == args.beat), None)
    if beat is None:
        raise ValueError("Choose a beat in that arc.")
    selected = list(beat.get("mini_games") or [])
    before = list(selected)
    game_id, version = loaded.definition.game_id, loaded.definition.version
    matches = [
        index
        for index, item in enumerate(selected)
        if (item["game_id"], item["version"]) == (game_id, version)
    ]
    fitting = beat.get("mini_game_pick") == "fitting"
    if args.verb == "add":
        if matches:
            raise ValueError("This version is already in that beat.")
        acceptable = {MiniGameLifecycle.active}
        if entry.get("test_only") is True:
            acceptable.update({MiniGameLifecycle.draft, MiniGameLifecycle.playtest})
        if loaded.manifest.lifecycle not in acceptable:
            raise ValueError(
                "Released arcs require an active version. Use a registered test-only arc for a draft."
            )
        slots = sum(
            phase["kind"] == "mini_game" for phase in (beat.get("phases") or [])
        )
        if not slots or (not fitting and len(selected) >= slots):
            raise ValueError("Choose a beat with an available mini-game phase.")
        selected.append(
            {
                "binding_id": f"{game_id}-{len(selected) + 1}",
                "game_id": game_id,
                "version": version,
                "release_content": False,
            }
        )
    else:
        if len(matches) != 1:
            raise ValueError("Choose a beat with exactly one matching placement.")
        if not fitting and matches[0] != len(selected) - 1:
            raise ValueError(
                "Removing this entry would move another mini-game to a different slot. Review the arc layout first."
            )
        selected.pop(matches[0])
    beat["mini_games"] = selected
    ArcDefinition.model_validate(arc)
    changes = {"arc": args.arc, "beat": args.beat, "before": before, "after": selected}
    if args.verb == "add" and loaded.manifest.lifecycle == MiniGameLifecycle.draft:
        changes["warning"] = "Draft version in a test-only arc."
    return path, arc, changes


def play_record(args: argparse.Namespace, loaded: LoadedMiniGame) -> dict[str, Any]:
    if not args.played:
        raise ValueError(
            "Use --played only after people played this version. Pretend runs cannot count."
        )
    if (
        args.players is None
        or not loaded.definition.min_players
        <= args.players
        <= loaded.definition.max_players
    ):
        raise ValueError(
            "Give the real player count with --players, within the version's supported range."
        )
    if args.verdict not in {"pass", "needs-work"}:
        raise ValueError("Use --verdict pass or --verdict needs-work.")
    note = (args.note or "").strip()
    if len(note) > 280 or (note and not args.redacted):
        raise ValueError(
            "Keep the note under 280 characters and use --redacted to confirm it has no names or identifying details."
        )
    if re.search(r"[\w.+-]+@[\w.-]+|\bhttps?://|\b[0-9][0-9 .()+-]{6,}[0-9]\b", note):
        raise ValueError("Remove contact information and links from the play note.")
    played_on = date.fromisoformat(args.date) if args.date else datetime.now(UTC).date()
    if played_on > datetime.now(UTC).date():
        raise ValueError("Choose a play date that has already occurred.")
    return {
        "date": played_on.isoformat(),
        "players": args.players,
        "verdict": args.verdict,
        "note": note,
    }


def proof_of_unplayed(root: Path, package: Path, loaded: LoadedMiniGame) -> bool:
    proof = readiness.evidence_path(root, package, "unplayed.json")
    return proof.is_file() and authoring.read_object(proof).get(
        "fingerprint"
    ) == readiness.version_fingerprint(loaded)


def status_change(
    root: Path,
    package: Path,
    loaded: LoadedMiniGame,
    args: argparse.Namespace,
    uses: list,
) -> dict[str, Any]:
    before = loaded.manifest.lifecycle.value
    if args.verb == "retire":
        if uses:
            raise ValueError(
                "Remove the mini-game from these beats first: "
                + ", ".join(f"{use['arc']}/{use['beat']}" for use in uses)
            )
        return {"lifecycle": {"before": before, "after": "retired"}}
    if (
        args.to not in {"playtest", "active"}
        or before not in {"draft", "playtest"}
        or args.to == before
    ):
        raise ValueError(
            "Promote a draft to playtest or active, or a playtest version to active."
        )
    signoff = readiness.review_link(root, args.sign_off or "")
    quote = args.sign_off_quote or ""
    if not quote.strip():
        raise ValueError(
            "Give the founder's exact approved words with --sign-off-quote."
        )
    key = readiness.version_fingerprint(loaded)
    if args.fingerprint != key:
        raise ValueError(
            "Give the exact signed-off input fingerprint from check with --fingerprint."
        )
    report_path = readiness.evidence_path(
        root, package, f"check-{loaded.definition.version}.json"
    )
    check = authoring.read_object(report_path) if report_path.is_file() else {}
    if not (
        check.get("schema_version") == readiness.FORMAT
        and check.get("check_passed") is True
        and check.get("fingerprint") == key
    ):
        raise ValueError(
            "Run a passing readiness check with reviewed evidence for this exact version before promoting."
        )
    record = readiness.recorded_play(root, package, key)
    if record is None:
        raise ValueError(
            "Record a passing real playtest for this exact version before promoting."
        )
    return {
        "lifecycle": {"before": before, "after": args.to},
        "fingerprint": key,
        "sign_off": {
            "link": signoff,
            "founder_quote": quote,
            "version": loaded.definition.version,
            "fingerprint": key,
            "lifecycle": args.to,
        },
        "review": check.get("review"),
        "play_date": record["date"],
    }


def copy_or_rename(
    root: Path, loaded: LoadedMiniGame, target: Path, args: argparse.Namespace
) -> None:
    package = loaded.package_path
    with TemporaryDirectory(prefix="_toolkit-", dir=target.parent) as staging:
        staged = Path(staging) / "staged"
        authoring.copy_package(package, staged, history=False)
        (staged / authoring.SIGN_OFFS_FILENAME).unlink(missing_ok=True)
        manifest = authoring.read_object(staged / "manifest.json")
        manifest.update(
            game_id=target.name,
            lifecycle="draft",
            title=args.title or target.name.replace("-", " ").title(),
        )
        definition_path = staged / manifest["definition_path"]
        definition = authoring.read_object(definition_path)
        definition["game_id"] = target.name
        authoring.write_json(staged / "manifest.json", manifest)
        authoring.write_json(definition_path, definition)
        load_mini_game_package(staged)
        may_delete = args.verb == "copy" or proof_of_unplayed(root, package, loaded)
        if target.exists() or target.is_symlink():
            raise ValueError("That package ID is already in use.")
        if args.verb == "rename":
            original = package.with_name(f"_toolkit-rename-{package.name}")
            if original.exists() or original.is_symlink():
                raise ValueError("Resolve the previous rename backup before retrying.")
            package.rename(original)
            try:
                staged.rename(target)
            except OSError:
                try:
                    original.rename(package)
                except OSError as exc:
                    raise OSError(
                        f"The original is preserved at {original}. Restore it before retrying."
                    ) from exc
                raise
            original.rename(Path(staging) / "old")
        else:
            staged.rename(target)
        if may_delete:
            readiness.write_private(
                readiness.evidence_path(root, target, "unplayed.json"),
                {
                    "fingerprint": readiness.version_fingerprint(
                        load_mini_game_package(target)
                    )
                },
            )


def manage(
    root: Path, games: dict, package: Path, args: argparse.Namespace
) -> dict[str, Any]:
    package = authoring.safe_path(package)
    if not args.apply:
        return _manage(root, games, package, args)
    directory = root / readiness.EVIDENCE
    if authoring.safe_path(directory) != directory:
        raise ValueError("Toolkit state must stay in its ignored folder without links.")
    directory.mkdir(exist_ok=True)
    lock = directory / "management.lock"
    try:
        lock.mkdir()
    except FileExistsError as exc:
        raise ValueError(
            "Another toolkit change is in progress. Wait before applying."
        ) from exc
    try:
        return _manage(root, games, package, args)
    finally:
        lock.rmdir()


def _manage(
    root: Path, games: dict, package: Path, args: argparse.Namespace
) -> dict[str, Any]:
    loaded = load_mini_game_package(package, version=args.version)
    verb = args.verb
    if verb == "check":
        return readiness.check_package(
            root,
            package,
            args.version,
            readiness.review_link(root, args.review) if args.review else None,
            args.fingerprint,
        )
    if verb not in {"record", "copy", "remove"} and loaded.package_path != package:
        raise ValueError(
            "This change needs the current version. Open a new draft to make changes."
        )
    if verb == "demote":
        uses = dependencies(root, games, package, loaded)
        if uses:
            raise ValueError(
                "Remove dependent placements before opening a new draft: "
                + ", ".join(f"{use['arc']}/{use['beat']}" for use in uses)
            )
        if loaded.manifest.lifecycle == MiniGameLifecycle.draft:
            raise ValueError("This version is already a draft.")
        copy = argparse.Namespace(**vars(args))
        copy.verb = "new-version"
        return authoring.change(package, copy)

    inputs = {
        "files": authoring.fingerprint(package),
        "verb": verb,
        "package": str(package),
        "version": loaded.definition.version,
    }
    uses = [] if verb == "record" else dependencies(root, games, package, loaded)
    path = package
    arc: dict[str, Any] = {}
    if verb == "record":
        changes = {"record": play_record(args, loaded)}
    elif verb in {"add", "remove"}:
        path, arc, changes = placement(root, games, package, loaded, args)
        inputs["arc_before"] = readiness.digest(authoring.read_object(path))
    elif verb in {"promote", "retire"}:
        changes = status_change(root, package, loaded, args, uses)
    elif verb in {"copy", "rename"}:
        if not args.to or not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", args.to):
            raise ValueError("Give a new package ID with --to.")
        if verb == "rename" and (
            uses
            or loaded.manifest.lifecycle != MiniGameLifecycle.draft
            or (package / "versions").exists()
        ):
            raise ValueError(
                "Rename an unbound draft only, with no saved versions. Use copy to keep its history."
            )
        path = package.with_name(args.to)
        if path.exists() or path.is_symlink():
            raise ValueError("That package ID is already in use.")
        changes = {
            verb: {
                "from": package.name,
                "to": path.name,
                "title": args.title or path.name.replace("-", " ").title(),
            }
        }
    else:
        records = readiness.evidence_path(root, package, "records")
        if (
            uses
            or (package / "versions").exists()
            or loaded.manifest.lifecycle != MiniGameLifecycle.draft
            or any(records.glob("*.json"))
            or not proof_of_unplayed(root, package, loaded)
        ):
            raise ValueError(
                "Deletion is only available for an unbound draft with proof that it has never been played."
            )
        changes = {"delete": package.name}

    preview_id = readiness.digest([inputs, changes, uses])
    result = {
        "package": package.name,
        "changes": changes,
        "preview_id": preview_id,
        "applied": False,
    }
    if verb == "promote":
        result["next_step"] = (
            "Include the manifest and readiness-sign-offs.json in the same pull request for the founder to review."
        )
    if args.apply != preview_id:
        return result
    lock = package.with_name(f"_toolkit-lock-{package.name}")
    try:
        lock.mkdir()
    except FileExistsError as exc:
        raise ValueError(
            "Finish the other toolkit change before applying this one."
        ) from exc
    try:
        if authoring.fingerprint(package) != inputs["files"] or (
            verb != "record" and dependencies(root, games, package, loaded) != uses
        ):
            raise ValueError("Package inputs changed. Preview the command again.")
        if verb == "record":
            record = (
                readiness.packet(root, package, loaded, "human") | changes["record"]
            )
            target = readiness.evidence_path(
                root, package, f"records/{uuid4().hex}.json"
            )
            readiness.write_private(target, record)
            readiness.remember_use(package, locked=True)
        elif verb in {"add", "remove"}:
            if readiness.digest(authoring.read_object(path)) != inputs["arc_before"]:
                raise ValueError("The arc changed. Preview the command again.")
            if verb == "add":
                readiness.remember_use(package, locked=True)
            readiness.write_private(path, arc)
        elif verb in {"promote", "retire"}:
            if status_change(root, package, loaded, args, uses) != changes:
                raise ValueError(
                    "Readiness evidence changed. Preview the command again."
                )
            manifest = authoring.read_object(package / "manifest.json")
            manifest["lifecycle"] = changes["lifecycle"]["after"]
            if verb == "promote":
                with TemporaryDirectory(
                    prefix="_toolkit-promote-", dir=package.parent
                ) as temporary:
                    staged = Path(temporary) / "staged"
                    authoring.copy_package(package, staged, history=True)
                    path = staged / authoring.SIGN_OFFS_FILENAME
                    signoffs = (
                        authoring.read_object(path)
                        if path.is_file()
                        else {
                            "schema_version": readiness.FORMAT,
                            "sign_offs": [],
                        }
                    )
                    signoffs["sign_offs"].append(changes["sign_off"])
                    authoring.write_json(path, signoffs)
                    authoring.write_json(staged / "manifest.json", manifest)
                    load_mini_game_package(staged)
                    authoring.swap_package(staged, package, lock / "original")
            else:
                readiness.write_private(package / "manifest.json", manifest)
        elif verb in {"copy", "rename"}:
            copy_or_rename(root, loaded, path, args)
        else:
            if not proof_of_unplayed(root, package, loaded):
                raise ValueError("The play history changed. The draft was preserved.")
            with TemporaryDirectory(
                prefix="_toolkit-delete-", dir=package.parent
            ) as temporary:
                package.rename(Path(temporary) / "removed")
            readiness.evidence_path(root, package, "unplayed.json").unlink(
                missing_ok=True
            )
        result["applied"] = True
        return result
    finally:
        if not (lock / "original").exists():
            lock.rmdir()
