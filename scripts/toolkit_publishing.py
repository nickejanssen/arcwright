"""Review and propose static Playtest Lab changes without deploying them."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import subprocess
import sys
from copy import deepcopy
from datetime import UTC, datetime
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from tempfile import TemporaryDirectory

from scripts.build_playtest_site import PAGES_BASE_PATH, artifact_files, build_site
from scripts.playtest_catalog import PUBLIC_STATUSES, load_catalog, validate_catalog

VERBS = ("build", "publish", "cancel", "take-down", "set-current")
CATALOG = Path("playtests/catalog.json")
TEMPLATES = Path("playtests/site")
STATE = Path(".arcwright-toolkit/publishing")


def write_json(path: Path, data: dict) -> None:
    path.write_text(
        json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )


def run(root: Path, *argv: str, timeout: int = 90) -> str:
    completed = subprocess.run(
        argv, cwd=root, capture_output=True, text=True, timeout=timeout, check=False
    )
    if completed.returncode:
        # Login errors can contain a credential-bearing remote URL.
        raise OSError(
            f"{argv[0]} {argv[1]} failed. Check Git and GitHub CLI access and retry."
        )
    return completed.stdout.strip()


def origin(root: Path) -> str:
    remote = run(root, "git", "remote", "get-url", "origin")
    match = re.fullmatch(
        r"(?:https://github\.com/|git@github\.com:|ssh://git@github\.com/)([\w.-]+/[\w.-]+?)(?:\.git)?/?",
        remote,
    )
    if not match:
        raise ValueError(
            "Set origin to this GitHub repository before opening a pull request."
        )
    return match[1]


def checked_catalog(root: Path) -> dict:
    catalog = load_catalog(root / CATALOG)
    problems = validate_catalog(catalog, root)
    if problems:
        raise ValueError("\n".join(problems))
    return catalog


def public_snapshot(root: Path, catalog: dict) -> tuple[str, list[str]]:
    manifest = []
    for directory in [
        TEMPLATES,
        *(
            Path(entry["source_dir"])
            for entry in catalog["entries"]
            if entry["status"] in PUBLIC_STATUSES
        ),
    ]:
        for file in artifact_files(root / directory):
            manifest.append(
                (
                    file.relative_to(root).as_posix(),
                    hashlib.sha256(file.read_bytes()).hexdigest(),
                )
            )
    manifest.sort()
    signature = hashlib.sha256(json.dumps(manifest).encode()).hexdigest()
    return signature, [path for path, _ in manifest]


def preview_fingerprint(path: Path) -> str:
    files = [
        (
            file.relative_to(path).as_posix(),
            hashlib.sha256(file.read_bytes()).hexdigest(),
        )
        for file in artifact_files(path)
    ]
    return hashlib.sha256(json.dumps(files).encode()).hexdigest()


def plan(catalog: dict, verb: str, name: str, root: Path) -> tuple[dict, dict]:
    proposed = deepcopy(catalog)
    entry = next((item for item in proposed["entries"] if item["id"] == name), None)
    if entry is None:
        raise ValueError("Unknown playtest. Use an ID from playtests/catalog.json.")
    before = entry["status"]
    game = entry["game"]
    previous = proposed["current_tests"].get(game)
    if verb == "publish":
        if (
            before != "draft"
            or not (root / entry["source_dir"] / "index.html").is_file()
        ):
            raise ValueError("Publish needs a draft with a playable index.html.")
        entry.update(status="published", published=datetime.now(UTC).date().isoformat())
    elif verb == "take-down":
        if before not in PUBLIC_STATUSES:
            raise ValueError("Only a public playtest can be taken down.")
        entry["status"] = "withdrawn"
        if previous == name:
            proposed["current_tests"].pop(game)
    else:
        if before not in {"published", "archived"}:
            raise ValueError("Choose a published or archived test to make current.")
        for item in proposed["entries"]:
            if item["id"] == previous:
                item["status"] = "archived"
        entry["status"] = "current"
        proposed["current_tests"][game] = name
    return proposed, {
        "status": {"before": before, "after": entry["status"]},
        "current_test": {
            "before": previous,
            "after": proposed["current_tests"].get(game),
        },
        "versioned_route": entry["route"],
        "legacy_route": "/" + Path(entry["source_dir"]).name + "/",
        "public_effect": "Public changes take effect only after the founder approves the PR, it merges, and the founder manually deploys. Existing downloads and cached copies may remain.",
    }


def build_preview(
    root: Path, state: Path, key: str, catalog: dict, signature: str, paths: list[str]
) -> Path:
    parent = state / "previews"
    destination = parent / key
    if destination.resolve() != destination or not destination.is_relative_to(state):
        raise ValueError("Refusing to write into a linked preview folder.")
    parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix="_toolkit-build-", dir=parent) as directory:
        workspace = Path(directory)
        for relative in paths:
            target = workspace / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(root / relative, target)
        for entry in catalog["entries"]:
            (workspace / entry["source_dir"]).mkdir(parents=True, exist_ok=True)
        manifest = workspace / CATALOG
        manifest.parent.mkdir(parents=True, exist_ok=True)
        write_json(manifest, catalog)
        if public_snapshot(workspace, catalog)[0] != signature:
            raise ValueError(
                "An artifact changed during the preview build. Run the preview again."
            )
        output = workspace / "_site"
        build_site(manifest, workspace / TEMPLATES, output, workspace)
        # Version-specific previews can be reused. The named local build is replaceable.
        if destination.exists():
            shutil.rmtree(destination)
        destination.mkdir()
        output.rename(destination / PAGES_BASE_PATH.strip("/"))
    return destination


def serve_preview(path: Path, port: int | None) -> None:
    with ThreadingHTTPServer(
        ("127.0.0.1", port or 0), partial(SimpleHTTPRequestHandler, directory=str(path))
    ) as server:
        print(
            f"Open local preview: http://127.0.0.1:{server.server_port}{PAGES_BASE_PATH}",
            file=sys.stderr,
            flush=True,
        )
        print(
            "Keep PowerShell open. Press Ctrl+C when done reviewing.",
            file=sys.stderr,
            flush=True,
        )
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


def open_pr(
    root: Path,
    state: Path,
    key: str,
    verb: str,
    name: str,
    baseline: dict,
    proposed: dict,
    signature: str,
) -> str:
    repository = origin(root)
    branch = f"codex/playtest-{verb}-{key[:16]}"
    run(root, "git", "fetch", "origin", "main")
    with TemporaryDirectory(prefix="_toolkit-pr-", dir=state) as directory:
        checkout = Path(directory) / "checkout"
        run(root, "git", "worktree", "add", "--detach", str(checkout), "origin/main")
        try:
            if (
                checked_catalog(checkout) != baseline
                or public_snapshot(checkout, proposed)[0] != signature
            ):
                raise ValueError(
                    "Main differs from the preview. Put the draft source on main first, then build a new preview."
                )
            ref = f"refs/heads/{branch}"
            if run(checkout, "git", "ls-remote", "--heads", "origin", ref):
                run(checkout, "git", "fetch", "origin", ref)
                if (
                    run(checkout, "git", "rev-parse", "FETCH_HEAD^")
                    != run(checkout, "git", "rev-parse", "HEAD")
                    or run(checkout, "git", "diff", "--name-only", "HEAD", "FETCH_HEAD")
                    != CATALOG.as_posix()
                    or json.loads(
                        run(checkout, "git", "show", f"FETCH_HEAD:{CATALOG.as_posix()}")
                    )
                    != proposed
                ):
                    raise ValueError(
                        "The existing publishing branch differs from this preview."
                    )
            else:
                write_json(checkout / CATALOG, proposed)
                run(checkout, "git", "add", "--", CATALOG.as_posix())
                if (
                    run(checkout, "git", "diff", "--cached", "--name-only")
                    != CATALOG.as_posix()
                ):
                    raise ValueError(
                        "The publishing branch must contain only the reviewed catalog change."
                    )
                print(
                    run(checkout, "git", "diff", "--cached", "--stat"), file=sys.stderr
                )
                run(
                    checkout,
                    "git",
                    "commit",
                    "-m",
                    f"chore(toolkit): {verb} playtest {name}",
                )
                run(checkout, "git", "push", "origin", f"HEAD:{ref}")
        finally:
            run(root, "git", "worktree", "remove", str(checkout))
    body = Path(directory).parent / f"pr-{key}.txt"
    body.write_text(
        f"Playtest: {name}\nAction: {verb}\nReviewed preview fingerprint: {key}\n"
        "D-166 requires the founder's own approval to merge. Public changes require a separate founder-approved manual deployment.\n",
        encoding="utf-8",
    )
    try:
        opened = json.loads(
            run(
                root,
                "gh",
                "pr",
                "list",
                "--repo",
                repository,
                "--head",
                branch,
                "--base",
                "main",
                "--state",
                "open",
                "--json",
                "url",
            )
        )
        if opened:
            return opened[0]["url"]
        return run(
            root,
            "gh",
            "pr",
            "create",
            "--repo",
            repository,
            "--base",
            "main",
            "--head",
            branch,
            "--title",
            f"Playtest: {verb} {name}",
            "--body-file",
            str(body),
        )
    finally:
        body.unlink(missing_ok=True)


def command(root: Path, args: argparse.Namespace) -> dict:
    state = root / STATE
    if state.resolve() != state:
        raise ValueError("Refusing to use a linked playtest preview folder.")
    state.mkdir(parents=True, exist_ok=True)
    lock = state / "preview.lock"
    try:
        lock.mkdir()
    except FileExistsError as exc:
        raise ValueError(
            "A playtest operation is already running. Stop its preview server before retrying."
        ) from exc
    try:
        return _command(root, state, args)
    finally:
        lock.rmdir()


def _command(root: Path, state: Path, args: argparse.Namespace) -> dict:
    if args.serve and args.apply:
        raise ValueError(
            "Serve the preview before applying. Omit --apply to review it."
        )
    if args.verb == "build":
        if args.package or args.apply:
            raise ValueError("Use playtest build without a test ID or apply ID.")
        baseline = checked_catalog(root)
        signature, paths = public_snapshot(root, baseline)
        path = build_preview(root, state, "local-build", baseline, signature, paths)
        if args.serve:
            serve_preview(path, args.port)
        return {
            "preview_path": str(path),
            "message": "Built the local preview and replaced the previous local build. Add --serve to open it in a browser.",
        }
    name = args.package or ""
    if not re.fullmatch(r"[a-z0-9][a-z0-9.-]*", name) or name.endswith("."):
        raise ValueError("Provide one playtest ID from the catalog.")
    baseline = checked_catalog(root)
    pending = state / f"pending-{name}.json"
    if pending.resolve() != pending:
        raise ValueError("Refusing to read a linked preview record.")
    saved = load_catalog(pending) if pending.is_file() else {}
    if args.verb == "cancel":
        if args.serve or not saved:
            raise ValueError("There is no pending local preview to cancel.")
        if saved.get("pr_url"):
            raise ValueError(
                f"A PR is already open for this preview. Close it on GitHub, or take down the test if it has merged: {saved['pr_url']}"
            )
        changes = {
            "cancel_preview": saved["preview_id"],
            "public_effect": "No public change. Any open publishing PR must be closed separately in GitHub.",
        }
        key = hashlib.sha256(json.dumps(changes, sort_keys=True).encode()).hexdigest()
        result = {
            "package": name,
            "changes": changes,
            "preview_id": key,
            "applied": args.apply == key,
        }
        if result["applied"]:
            pending.unlink()
        return result

    proposed, changes = plan(baseline, args.verb, name, root)
    signature, paths = public_snapshot(root, proposed)
    key = hashlib.sha256(
        json.dumps(
            [args.verb, name, baseline, proposed, signature], sort_keys=True
        ).encode()
    ).hexdigest()
    result = {
        "package": name,
        "changes": {
            **changes,
            "preview_files": paths,
            "cost": "No paid toolkit calls. A separate deployment may incur hosting costs.",
        },
        "preview_id": key,
        "applied": False,
    }
    if args.apply:
        if args.apply != key or saved.get("preview_id") != key:
            raise ValueError(
                "This preview changed or was cancelled. Run the command again without --apply and review the new preview."
            )
        if saved.get("pr_url"):
            result.update(applied=True, next_step=saved["pr_url"])
            return result
        path = state / "previews" / key
        if not path.is_dir() or preview_fingerprint(path) != saved.get("artifact"):
            raise ValueError(
                "The generated preview changed or is missing. Build it again before applying."
            )
        url = open_pr(root, state, key, args.verb, name, baseline, proposed, signature)
        write_json(pending, {**saved, "pr_url": url})
        result.update(applied=True, next_step=url)
        return result
    path = build_preview(root, state, key, proposed, signature, paths)
    previous = saved if saved.get("preview_id") == key else {}
    write_json(
        pending, {**previous, "preview_id": key, "artifact": preview_fingerprint(path)}
    )
    result["changes"]["preview_path"] = str(path)
    if args.serve:
        serve_preview(path, args.port)
    return result
