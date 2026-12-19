"""Stage and validate local mini-game package changes."""

from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import re
import shutil
from collections.abc import Iterator
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Any

CHANGE_VERBS = ("edit", "variant", "add-asset", "new-version")
SIGN_OFFS_FILENAME = "readiness-sign-offs.json"
EDITABLE_FIELDS = {"duration_seconds", "min_players", "max_players"}
ASSET_SUFFIXES = {
    ".avif",
    ".gif",
    ".jpeg",
    ".jpg",
    ".mp3",
    ".ogg",
    ".png",
    ".svg",
    ".wav",
    ".webp",
    ".woff",
    ".woff2",
}
MISSING_PROVENANCE = {
    "",
    "unknown",
    "unsure",
    "unlicensed",
    "n a",
    "none",
    "tbd",
    "not sure",
    "don t know",
    "i don t know",
    "no idea",
}
VAGUE_SOURCES = {
    "internet",
    "online",
    "web",
    "google",
    "google images",
    "social media",
    "found online",
    "found it online",
    "somewhere on the internet",
    "unsourced",
}
VAGUE_LICENCES = {"free", "free to use", "royalty free", "public"}


def write_json(path: Path, value: dict[str, Any]) -> None:
    path.write_text(
        json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )


def safe_path(path: Path) -> Path:
    resolved = path.resolve()
    if any(part.casefold() == "cases" for part in (*path.parts, *resolved.parts)):
        raise ValueError("Choose a file or folder outside case directories.")
    return resolved


def read_object(path: Path) -> dict[str, Any]:
    value = json.loads(safe_path(path).read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"{path.name} must contain a JSON object.")
    return value


def package_files(package: Path, *, history: bool = True) -> Iterator[Path]:
    for path in sorted(package.iterdir()):
        if path.name in {".git", "node_modules", "__pycache__"}:
            raise ValueError(f"Move {path.name} out of the package before editing.")
        if not history and path.name == "versions":
            continue
        if safe_path(path) != path or path.is_symlink():
            raise ValueError(
                "Remove linked files or folders from the mini-game package."
            )
        if path.is_dir():
            yield from package_files(path)
        elif path.is_file():
            yield path


def fingerprint(package: Path) -> str:
    digest = hashlib.sha256()
    for file in package_files(package):
        entry = [
            file.relative_to(package).as_posix(),
            hashlib.sha256(file.read_bytes()).hexdigest(),
        ]
        digest.update(json.dumps(entry).encode())
    return digest.hexdigest()


def copy_package(source: Path, destination: Path, *, history: bool) -> None:
    destination.mkdir()
    for file in package_files(source, history=history):
        relative = file.relative_to(source)
        copy = destination / relative
        copy.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(file, copy)


def check_question_bank(content: dict[str, Any]) -> None:
    """Report authoring mistakes before the toolkit runs its trial game."""
    questions = content.get("questions")
    if not isinstance(questions, list) or not questions:
        raise ValueError("The game needs at least one question.")
    seen = set()
    for index, question in enumerate(questions, 1):
        if not isinstance(question, dict):
            raise ValueError(f"Question {index}: write the question.")
        prompt = question.get("prompt")
        if not isinstance(prompt, str) or not prompt.strip():
            raise ValueError(f"Question {index}: write the question.")
        key = (question.get("kind"), prompt.strip().casefold())
        if key in seen:
            raise ValueError(f"Question {index}: this question is already in the list.")
        seen.add(key)
        options = question.get("options")
        if not isinstance(options, list) or len(options) != 4:
            raise ValueError(f"Question {index}: fill in all four answers.")
        labels = [
            option.get("label") if isinstance(option, dict) else None
            for option in options
        ]
        if not all(isinstance(label, str) and label.strip() for label in labels):
            raise ValueError(f"Question {index}: fill in all four answers.")
        if len({label.strip().casefold() for label in labels}) != len(labels):
            raise ValueError(f"Question {index}: two answers are the same.")
        if question.get("kind") == "choice" and not question.get("answer"):
            raise ValueError(f"Question {index}: mark the right answer.")


def edit(
    package: Path, definition: dict[str, Any], args: argparse.Namespace
) -> dict[str, Any]:
    changes: dict[str, Any] = {}
    for setting in args.set:
        key, separator, raw = setting.partition("=")
        section, _, rule = key.partition(".")
        if section == "rules" and rule in definition["rules"]:
            target, item = definition["rules"], rule
        elif key in EDITABLE_FIELDS:
            target, item = definition, key
        else:
            raise ValueError(f"'{key}' is not an existing rule or an editable setting.")
        if not separator or key in changes:
            raise ValueError(f"Use one --set {key}=VALUE with a JSON value.")
        after = json.loads(raw)
        before = target[item]
        if before is not None and type(after) is not type(before):
            raise ValueError(f"'{key}' needs a {type(before).__name__} value.")
        changes[key] = {"before": before, "after": after}
        target[item] = after
    if args.content is not None:
        content = read_object(args.content)
        if definition["content_mode"] != "authored" or "server_content_path" in content:
            raise ValueError(
                "Use a JSON object of authored content without a file reference."
            )
        if definition["mechanic_type"] == "battle-of-wits":
            check_question_bank(content)
        current = definition["authored_content"]
        reference = current.get("server_content_path")
        if reference:
            server = safe_path(package / reference)
            if not server.is_relative_to(package / "server"):
                raise ValueError(
                    "Authored content must stay in the package server folder."
                )
            if (current.keys() - {"server_content_path"}) & content.keys():
                raise ValueError(
                    "The replacement repeats a key already in the definition."
                )
            before_content = read_object(server)
            write_json(server, content)
        else:
            before_content = current
            definition["authored_content"] = content
        changes["content"] = {"before": before_content, "after": content}
    return changes


def add_asset(
    package: Path, manifest: dict[str, Any], args: argparse.Namespace
) -> dict[str, Any]:
    if args.file is None or not args.source or not args.licence:
        raise ValueError("Supply --file, --source and --licence for the asset.")
    source, licence = args.source.strip(), args.licence.strip()
    source_label, licence_label = (
        re.sub(r"[\W_]+", " ", value.casefold()).strip() for value in (source, licence)
    )
    source_label = source_label.removeprefix("from ").removeprefix("the ")
    if (
        source_label in MISSING_PROVENANCE | VAGUE_SOURCES
        or licence_label in MISSING_PROVENANCE | VAGUE_LICENCES
        or source_label.startswith("unknown ")
        or licence_label.startswith("unknown ")
    ):
        raise ValueError(
            "Give a specific source and licence. Name the creator or link to the asset, "
            "and use a licence name or the permission you received."
        )
    file = safe_path(args.file)
    if not file.is_file() or file.suffix.lower() not in ASSET_SUFFIXES:
        raise ValueError("Choose an existing image, audio, or web font file.")
    relative = f"assets/{file.name}"
    target = package / relative
    if target.exists() or relative in manifest["asset_paths"]:
        raise ValueError(f"{relative} already exists. Give your asset a distinct name.")
    target.parent.mkdir(exist_ok=True)
    shutil.copyfile(file, target)
    register = package / "asset-sources.json"
    sources = read_object(register) if register.exists() else {}
    sources[relative] = {"source": source, "licence": licence}
    write_json(register, sources)
    manifest["asset_paths"].append(relative)
    return {"asset": relative, **sources[relative]}


def write_change(staged: Path, args: argparse.Namespace) -> dict[str, Any]:
    from engine.mini_games.loader import load_mini_game_package
    from engine.mini_games.models import MiniGameDefinition, MiniGameManifest

    loaded = load_mini_game_package(staged)
    manifest = loaded.manifest.model_dump(mode="json")
    definition = read_object(staged / loaded.manifest.definition_path)
    if args.verb == "new-version":
        old = manifest["current_version"]
        requested = args.to
        if requested is None:
            major, minor, patch = re.split(r"[+-]", old, maxsplit=1)[0].split(".")
            next_patch = int(patch) + 1
            requested = f"{major}.{minor}.{next_patch}"
            while (staged / "versions" / requested).exists() or (
                staged / "definitions" / f"{requested}.json"
            ).exists():
                next_patch += 1
                requested = f"{major}.{minor}.{next_patch}"
        manifest.update(
            current_version=requested,
            definition_path=f"definitions/{requested}.json",
            lifecycle="draft",
        )
        MiniGameManifest.model_validate(manifest)
        archive = staged / "versions" / old
        if (
            archive.exists()
            or (staged / "versions" / requested).exists()
            or (staged / manifest["definition_path"]).exists()
            or requested == old
        ):
            raise ValueError(
                "Choose a version number that this package has never used."
            )
        archive.parent.mkdir(exist_ok=True)
        copy_package(staged, archive, history=False)
        definition["version"] = requested
        changes = {"version": {"before": old, "after": requested}, "status": "draft"}
    elif args.verb == "add-asset":
        changes = add_asset(staged, manifest, args)
    else:
        changes = edit(staged, definition, args)
        if not changes:
            raise ValueError("Provide --set or --content to change the mini-game.")
        if args.verb == "variant":
            title = args.title or args.to.replace("-", " ").title()
            manifest.update(game_id=args.to, title=title, lifecycle="draft")
            definition["game_id"] = args.to
            (staged / SIGN_OFFS_FILENAME).unlink(missing_ok=True)
            changes["variant"] = {"id": args.to, "title": title}
    MiniGameManifest.model_validate(manifest)
    MiniGameDefinition.model_validate(definition)
    write_json(staged / "manifest.json", manifest)
    write_json(staged / manifest["definition_path"], definition)
    load_mini_game_package(staged)
    if args.verb in {"edit", "variant"}:
        from scripts.mini_game_room import check_playable

        asyncio.run(check_playable(staged))
    return changes


def input_fingerprints(args: argparse.Namespace) -> dict[str, str]:
    digests = {}
    for path in (args.content, args.file):
        if path is not None:
            file = safe_path(path)
            digests[str(file)] = hashlib.sha256(file.read_bytes()).hexdigest()
    return digests


def swap_package(staged: Path, package: Path, backup: Path) -> None:
    package.rename(backup)
    try:
        staged.rename(package)
    except OSError:
        try:
            backup.rename(package)
        except OSError as exc:
            raise OSError(
                f"Could not restore the package. It is preserved at {backup}."
            ) from exc
        raise
    else:
        shutil.rmtree(backup)


def change(
    package: Path, args: argparse.Namespace, *, root: Path | None = None
) -> dict[str, Any]:
    from engine.mini_games.loader import load_mini_game_package

    package = safe_path(package)
    baseline = fingerprint(package)
    inputs = input_fingerprints(args)
    loaded = load_mini_game_package(package, version=args.version)
    if args.verb in {"edit", "add-asset"} and (
        loaded.package_path != package or loaded.manifest.lifecycle != "draft"
    ):
        raise ValueError(
            "This version is locked. Use new-version to make an editable draft."
        )
    destination = package
    if args.verb == "variant":
        if not args.to or not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", args.to):
            raise ValueError(
                "Give the variant a new ID with --to, e.g. --to quick-quiz."
            )
        destination = package.with_name(args.to)
        if destination.exists() or destination.is_symlink():
            raise ValueError("The variant already exists. Choose a different --to ID.")
    if args.verb == "new-version" and loaded.package_path != package:
        raise ValueError(
            "Omit --version or select the current version to make its successor."
        )

    with TemporaryDirectory(prefix="_toolkit-", dir=package.parent) as temporary:
        temporary_path = Path(temporary)
        staged = temporary_path / "staged"
        copy_package(loaded.package_path, staged, history=args.verb != "variant")
        changes = write_change(staged, args)
        if fingerprint(package) != baseline or input_fingerprints(args) != inputs:
            raise ValueError(
                "An input changed while preparing the preview. Run it again."
            )
        receipt = [
            args.verb,
            str(package),
            str(destination),
            baseline,
            fingerprint(staged),
            args.version,
            args.to,
            args.set,
            args.title,
            args.source,
            args.licence,
            inputs,
        ]
        preview_id = hashlib.sha256(json.dumps(receipt).encode()).hexdigest()
        data = {
            "preview_id": preview_id,
            "applied": False,
            "package": destination.name,
            "changes": changes,
        }
        if args.apply != preview_id:
            return data
        lock = package.with_name(f"_toolkit-lock-{package.name}")
        try:
            lock.mkdir()
        except FileExistsError as exc:
            raise ValueError(
                "Another toolkit change is in progress. Try again after it finishes."
            ) from exc
        try:
            if fingerprint(package) != baseline or input_fingerprints(args) != inputs:
                raise ValueError(
                    "The package changed during apply. Run the preview again."
                )
            if root is not None and args.verb in {"edit", "add-asset"}:
                from scripts.toolkit_command import save_package_edit

                save_package_edit(root, package, staged, lock, baseline)
            elif destination == package:
                swap_package(staged, package, lock / "original")
            else:
                if destination.exists() or destination.is_symlink():
                    raise ValueError(
                        "The variant destination appeared during apply. Choose another ID."
                    )
                staged.rename(destination)
            data["applied"] = True
        finally:
            if not (lock / "original").exists():
                lock.rmdir()
        return data
