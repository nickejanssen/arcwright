"""Local mini-game readiness checks and version-specific play evidence."""

from __future__ import annotations

import asyncio
import gzip
import hashlib
import json
import re
import subprocess
from datetime import UTC, datetime
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import Any
from urllib.parse import urlsplit

from engine.mini_games.loader import LoadedMiniGame, load_mini_game_package
from engine.mini_games.resolver import _authored_content
from engine.safety.l1 import evaluate_l1_hard_stops
from scripts.toolkit_authoring import (
    MISSING_PROVENANCE,
    SIGN_OFFS_FILENAME,
    VAGUE_LICENCES,
    VAGUE_SOURCES,
    package_files,
    read_object,
    safe_path,
)

EVIDENCE = ".arcwright-toolkit"
FORMAT = 1
MANUAL_CHECKS = (
    "screen_privacy",
    "accessibility",
    "test_results",
    "content_review",
    "rights",
)


def digest(value: Any) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()


def version_fingerprint(loaded: LoadedMiniGame) -> str:
    """Hash the current playable inputs, allowing line endings and labels to change."""
    files: dict[str, str] = {}
    for file in package_files(loaded.package_path, history=False):
        relative = file.relative_to(loaded.package_path).as_posix()
        if relative == SIGN_OFFS_FILENAME:
            continue  # The approval documents the inputs and is not one of them.
        contents = file.read_bytes()
        if file.suffix.lower() in {
            ".json",
            ".js",
            ".ts",
            ".css",
            ".html",
            ".md",
            ".svg",
        }:
            contents = contents.replace(b"\r\n", b"\n")
        if relative == "manifest.json":
            manifest = loaded.manifest.model_dump(mode="json", exclude={"lifecycle"})
            contents = json.dumps(manifest, sort_keys=True).encode()
        elif (
            relative.startswith("definitions/")
            and relative != loaded.manifest.definition_path
        ):
            continue
        files[relative] = hashlib.sha256(contents).hexdigest()
    return digest(files)


def evidence_path(root: Path, package: Path, suffix: str) -> Path:
    key = digest(safe_path(package).relative_to(root).as_posix())
    path = root / EVIDENCE / key / suffix
    if safe_path(path) != path:
        raise ValueError(
            "Toolkit evidence must stay in its ignored folder without links."
        )
    return path


def write_private(path: Path, contents: dict[str, Any]) -> None:
    """Replace a complete evidence file or arc configuration in one operation."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(
        mode="w", encoding="utf-8", prefix="_toolkit-", dir=path.parent, delete=False
    ) as temporary:
        temp = Path(temporary.name)
        try:
            json.dump(contents, temporary, ensure_ascii=False, indent=2)
            temporary.write("\n")
            temporary.close()
            temp.replace(path)
        finally:
            temporary.close()
            temp.unlink(missing_ok=True)


def origin_repository(root: Path) -> str:
    try:
        result = subprocess.run(
            ["git", "-C", str(root), "remote", "get-url", "origin"],
            capture_output=True,
            text=True,
            timeout=10,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise ValueError(
            "Set a GitHub origin remote before recording a review."
        ) from exc
    remote = result.stdout.strip()
    if remote.startswith("git@github.com:"):
        remote = "ssh://git@github.com/" + remote.removeprefix("git@github.com:")
    link = urlsplit(remote)
    path = link.path.removeprefix("/").removesuffix("/").removesuffix(".git")
    if (
        result.returncode
        or link.scheme not in {"https", "ssh"}
        or link.hostname != "github.com"
        or not re.fullmatch(r"[\w.-]+/[\w.-]+", path)
    ):
        raise ValueError("Set a GitHub origin remote before recording a review.")
    return path.casefold()


def review_link(root: Path, value: str) -> str:
    link = urlsplit(value)
    if (
        link.scheme != "https"
        or link.netloc != "github.com"
        or not re.fullmatch(r"/[^/]+/[^/]+/(issues|pull)/[1-9][0-9]*", link.path)
        or not re.fullmatch(
            r"(issuecomment-|pullrequestreview-)[1-9][0-9]*", link.fragment
        )
        or link.query
    ):
        raise ValueError("Give the HTTPS link to the specific GitHub review comment.")
    if "/".join(link.path.split("/")[1:3]).casefold() != origin_repository(root):
        raise ValueError("Review comments must belong to this repository's origin.")
    return value


def packet(
    root: Path, package: Path, loaded: LoadedMiniGame, source: str
) -> dict[str, Any]:
    return {
        "schema_version": FORMAT,
        "tool_version": "M3",
        "item": package.relative_to(root).as_posix(),
        "version": loaded.definition.version,
        "fingerprint": version_fingerprint(loaded),
        "time": datetime.now(UTC).isoformat(timespec="seconds"),
        "source": source,
    }


def recorded_play(root: Path, package: Path, fingerprint: str) -> dict[str, Any] | None:
    records = evidence_path(root, package, "records")
    for path in records.glob("*.json"):
        entry = read_object(path)
        if (
            entry.get("schema_version") == FORMAT
            and entry.get("source") == "human"
            and entry.get("fingerprint") == fingerprint
            and entry.get("verdict") == "pass"
        ):
            return entry
    return None


def remember_use(package: Path, *, locked: bool = False) -> None:
    """Invalidate local proof of an unplayed copy before opening a real room."""
    package = safe_path(package)
    for root in package.parents:
        if (root / "config/games.json").is_file():
            proof = evidence_path(root, package, "unplayed.json")
            if locked or not proof.exists():
                proof.unlink(missing_ok=True)
                return
            lock = package.with_name(f"_toolkit-lock-{package.name}")
            try:
                lock.mkdir()
            except FileExistsError as exc:
                raise ValueError(
                    "A toolkit change is in progress. Wait for it before opening the room."
                ) from exc
            try:
                proof.unlink(missing_ok=True)
            finally:
                lock.rmdir()
            return


def strings(value: Any):
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for item in value.values():
            yield from strings(item)
    elif isinstance(value, list):
        for item in value:
            yield from strings(item)


def asset_proof(loaded: LoadedMiniGame) -> bool:
    inventory = set(loaded.manifest.asset_paths)
    files = {
        file.relative_to(loaded.package_path).as_posix()
        for file in package_files(loaded.package_path, history=False)
        if file.is_relative_to(loaded.package_path / "assets")
        and not file.name.startswith(".")
    }
    register = loaded.package_path / "asset-sources.json"
    sources = read_object(register) if register.is_file() else {}
    for relative in inventory | files:
        item = sources.get(relative)
        if not isinstance(item, dict):
            return False
        for key, vague in (("source", VAGUE_SOURCES), ("licence", VAGUE_LICENCES)):
            value = item.get(key)
            if not isinstance(value, str):
                return False
            normalized = re.sub(r"[\W_]+", " ", value.casefold()).strip()
            normalized = normalized.removeprefix("from ").removeprefix("the ")
            if normalized in MISSING_PROVENANCE | vague or normalized.startswith(
                "unknown "
            ):
                return False
    return True


def check_package(
    root: Path,
    package: Path,
    version: str | None,
    review: str | None,
    reviewed_fingerprint: str | None,
) -> dict[str, Any]:
    from scripts import mini_game_room as room

    checks: dict[str, dict[str, str]] = {}

    def result(key: str, status: str, message: str) -> None:
        checks[key] = {"status": status, "message": message}

    try:
        loaded = load_mini_game_package(package, version=version)
        report = packet(root, package, loaded, "toolkit")
    except (ValueError, OSError) as exc:
        result(
            "package", "fail", f"Fix the package before checking it: {room.reason(exc)}"
        )
        return {"item": package.name, "checks": checks, "check_passed": False}
    if review and reviewed_fingerprint != report["fingerprint"]:
        raise ValueError(
            "The reviewed fingerprint is stale. Check and review the current files."
        )
    location = evidence_path(root, package, f"check-{loaded.definition.version}.json")
    if not review and location.is_file():
        previous = read_object(location)
        if previous.get("fingerprint") == report["fingerprint"] and previous.get(
            "review"
        ):
            review = review_link(root, previous["review"])

    result("package", "pass", "Manifest, definition and declared files load.")
    try:
        playable = asyncio.run(room.check_playable(loaded.package_path))
    except room.NotPlayable as exc:
        result("rules_and_timing", "fail", str(exc))
    else:
        result(
            "rules_and_timing",
            "pass",
            "Registered rules started an offline trial round.",
        )
        if playable.definition.max_players != playable.definition.min_players:
            result(
                "player_limits",
                "pass",
                f"Supports {playable.definition.min_players} to {playable.definition.max_players} players in the validated definition.",
            )
        else:
            result(
                "player_limits",
                "pass",
                f"Supports {playable.definition.min_players} players.",
            )
    result("fallback", "pass", "The definition has a valid clue fallback.")
    try:
        authored = _authored_content(loaded)
        text = strings(authored)
        blocked = any(
            evaluate_l1_hard_stops([{"role": "user", "content": line}]) for line in text
        )
        if loaded.definition.content_mode.value != "authored":
            result(
                "content_safety",
                "fail",
                "Only authored content can be checked offline.",
            )
        elif blocked:
            result(
                "content_safety",
                "fail",
                "The engine safety rules blocked authored content. Review and revise the package.",
            )
        else:
            result(
                "content_safety",
                "pass",
                "Authored content passed the engine's offline hard-stop rules.",
            )
    except (ValueError, OSError) as exc:
        result(
            "content_safety",
            "fail",
            f"Could not check authored content: {room.reason(exc)}",
        )
    try:
        rights = asset_proof(loaded)
    except (ValueError, OSError):
        rights = False
    result(
        "asset_metadata",
        "pass" if rights else "fail",
        "Asset source and licence entries are complete."
        if rights
        else "Give all assets a specific source and licence.",
    )
    files = (
        file
        for file in package_files(loaded.package_path, history=False)
        if file.relative_to(loaded.package_path).parts[0] in {"client", "assets"}
    )
    total = sum(len(gzip.compress(file.read_bytes(), mtime=0)) for file in files)
    result(
        "size",
        "pass" if total < 30_000 else "fail",
        f"Screen and asset source footprint is {total:,} bytes gzipped. Keep it under 30,000 bytes.",
    )
    for name in MANUAL_CHECKS:
        result(
            name,
            "pass" if review else "review",
            review
            or "Provide a review comment confirming this check for the current version and fingerprint.",
        )

    report.update(
        checks=checks,
        review=review,
        check_passed=all(check["status"] == "pass" for check in checks.values()),
    )
    # Never carry a human review across input changes.
    if version_fingerprint(loaded) != report["fingerprint"]:
        raise ValueError("Package files changed during the check. Run it again.")
    write_private(location, report)
    return report
