"""Prepare a draft pull request for an explicit set of worktree files."""

from __future__ import annotations

import json
import re
import subprocess
import sys
from contextlib import suppress
from hashlib import sha256
from pathlib import Path, PurePosixPath
from tempfile import TemporaryDirectory

from scripts.playtest_catalog import load_catalog, validate_catalog
from scripts.toolkit_command import preview, safe_location
from scripts.toolkit_publishing import CATALOG, STATE, origin, run


def shareable_paths(root: Path, selected: list[str], cli) -> list[Path]:
    paths = []
    mini_game_roots = None
    for name in sorted(set(selected)):
        relative = PurePosixPath(name.replace("\\", "/"))
        if (
            not relative.parts
            or relative.is_absolute()
            or any(
                re.fullmatch(r"[a-zA-Z0-9_][a-zA-Z0-9_. -]*", part) is None
                or part.casefold() == "cases"
                or part.startswith("_toolkit-")
                for part in relative.parts
            )
        ):
            raise ValueError(
                "Choose an exact shareable file outside case and private folders."
            )
        if not (
            relative.is_relative_to("docs/toolkit")
            and relative.suffix == ".md"
            or relative.is_relative_to("playtests")
            and not PurePosixPath(relative.as_posix().casefold()).is_relative_to(
                "playtests/site"
            )
        ):
            if mini_game_roots is None:
                config = root / "config/games.json"
                mini_game_roots = (
                    [game.mini_games for game in cli.load_games(root).values()]
                    if config.is_file()
                    else []
                )
            if not any(
                (root / relative).is_relative_to(folder) for folder in mini_game_roots
            ):
                raise ValueError(
                    "Choose a shareable mini-game file or toolkit guide. Use the publishing commands for public pages."
                )
        path = safe_location(root / relative)
        if not path.is_file():
            raise ValueError(
                f"Shareable file not found: {relative}. Choose a regular file."
            )
        paths.append(path)
    return paths


def check_draft_share(root: Path, base: str, snapshot: dict[str, bytes]) -> None:
    paths = [PurePosixPath(name) for name in snapshot if name.startswith("playtests/")]
    if not paths:
        return
    baseline = json.loads(run(root, "git", "show", f"{base}:{CATALOG.as_posix()}"))
    selected_catalog = snapshot.get(CATALOG.as_posix())
    proposed = (
        json.loads(selected_catalog) if selected_catalog is not None else baseline
    )
    if selected_catalog is not None:

        def source_exists(name: str) -> bool:
            tree_entry = run(
                root, "git", "--literal-pathspecs", "ls-tree", base, "--", name
            )
            if tree_entry:
                return tree_entry.startswith("040000 tree ")
            return any(PurePosixPath(name) in path.parents for path in paths)

        errors = validate_catalog(proposed, root, source_exists=source_exists)
        if errors:
            raise ValueError(
                "Fix the catalog or select a file under each new source directory: "
                + "; ".join(errors)
            )
    for book in (baseline, proposed):
        if not isinstance(book.get("entries"), list):
            raise ValueError("Invalid playtest catalog. Run arcwright playtest check.")
    before = {row["id"]: row for row in baseline["entries"]}
    after = {row["id"]: row for row in proposed["entries"]}
    if (
        {key: value for key, value in baseline.items() if key != "entries"}
        != {key: value for key, value in proposed.items() if key != "entries"}
        or not before.keys() <= after.keys()
        or [row for row in before.values() if row["status"] != "draft"]
        != [row for row in after.values() if row["status"] != "draft"]
        or any(
            before.get(name) != row
            and (
                row["status"] != "draft"
                or (name in before and before[name]["status"] != "draft")
            )
            for name, row in after.items()
        )
    ):
        raise ValueError(
            "Save only shares draft changes. Use the publishing commands for public pages."
        )
    directories = [
        (PurePosixPath(row["source_dir"].casefold()), row["status"])
        for row in (*before.values(), *after.values())
    ]
    for path in paths:
        if path == PurePosixPath(CATALOG.as_posix()):
            continue
        normalized = PurePosixPath(path.as_posix().casefold())
        statuses = {
            status
            for directory, status in directories
            if normalized.is_relative_to(directory)
        }
        if statuses != {"draft"}:
            raise ValueError(
                "Share only registered draft playtest files. Public playtest files use the publishing flow."
            )


def contents(root: Path, paths: list[Path]) -> dict[str, bytes]:
    return {
        path.relative_to(root).as_posix(): safe_location(path).read_bytes()
        for path in paths
    }


def save(root: Path, selected: list[str], apply: str | None, cli) -> dict:
    paths = shareable_paths(root, selected, cli)
    repository = origin(root)
    base = run(root, "git", "rev-parse", "origin/main")
    snapshot = contents(root, paths)
    check_draft_share(root, base, snapshot)
    changed = {}
    for name, data in snapshot.items():
        git_blob = run(root, "git", "ls-tree", base, "--", name)
        if git_blob:
            mode, kind, base_object = git_blob.split("\t", 1)[0].split()
            if kind != "blob" or mode not in {"100644", "100755"}:
                raise ValueError(
                    f"Main has a link or non-file at {name}. Choose a regular file."
                )
            # Compare the Git blob that would be staged, respecting text/binary attributes.
            staged_object = (
                subprocess.run(
                    ["git", "hash-object", f"--path={name}", "--stdin"],
                    cwd=root,
                    input=data,
                    capture_output=True,
                    check=True,
                    timeout=30,
                )
                .stdout.decode("ascii")
                .strip()
            )
            if base_object == staged_object:
                continue
        changed[name] = data
    if not changed:
        return {"message": "The selected files already match origin/main.", "files": []}
    result = preview(
        "save",
        [
            str(root),
            repository,
            base,
            {name: sha256(data).hexdigest() for name, data in changed.items()},
        ],
        {"files": list(changed), "destination": f"{repository} draft PR to main"},
    )
    if apply == result["preview_id"]:
        state = safe_location(root / STATE)
        state.mkdir(parents=True, exist_ok=True)
        url = open_save_pr(root, state, repository, base, result["preview_id"], changed)
        result.update(applied=True, next_step=url)
    return result


def open_save_pr(
    root: Path,
    state: Path,
    repository: str,
    base: str,
    key: str,
    files: dict[str, bytes],
) -> str:
    branch = f"codex/toolkit-save-{key[:16]}"
    ref = f"refs/heads/{branch}"
    if run(root, "git", "ls-remote", "--heads", "origin", "refs/heads/main").split()[
        :1
    ] != [base]:
        raise ValueError(
            "Main changed since the preview. Fetch origin and review a fresh preview."
        )
    # A temporary checkout keeps the caller's index, branch and worktree intact.
    with TemporaryDirectory(prefix="_toolkit-save-", dir=state) as directory:
        checkout = Path(directory) / "checkout"
        run(root, "git", "worktree", "add", "--detach", str(checkout), base)
        try:
            for name, data in files.items():
                target = safe_location(checkout / name)
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(data)
            if CATALOG.as_posix() in files:
                errors = validate_catalog(load_catalog(checkout / CATALOG), checkout)
                if errors:
                    raise ValueError(
                        "The proposed checkout has an invalid playtest catalog: "
                        + "; ".join(errors)
                    )
            run(checkout, "git", "--literal-pathspecs", "add", "--", *files)
            staged = run(
                checkout,
                "git",
                "-c",
                "core.quotePath=false",
                "diff",
                "--cached",
                "--name-only",
            )
            if staged.splitlines() != sorted(files):
                raise ValueError(
                    "The staged files differ from the preview. No changes were shared."
                )
            reviewed_tree = run(checkout, "git", "write-tree")
            print(run(checkout, "git", "diff", "--cached", "--stat"), file=sys.stderr)
            if run(checkout, "git", "ls-remote", "--heads", "origin", ref):
                run(checkout, "git", "fetch", "origin", ref)
                if (
                    run(checkout, "git", "rev-parse", "FETCH_HEAD^") != base
                    or run(checkout, "git", "rev-parse", "FETCH_HEAD^{tree}")
                    != reviewed_tree
                ):
                    raise ValueError(
                        "The existing save branch differs from this preview."
                    )
            else:
                run(
                    checkout,
                    "git",
                    "commit",
                    "-m",
                    "chore(toolkit): save reviewed files",
                )
                if run(checkout, "git", "rev-parse", "HEAD^{tree}") != reviewed_tree:
                    raise ValueError(
                        "The commit differs from the reviewed files. No changes were shared."
                    )
                run(checkout, "git", "push", "origin", f"HEAD:{ref}")
        finally:
            with suppress(OSError):
                run(root, "git", "worktree", "remove", "--force", str(checkout))
    existing = json.loads(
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
    if existing:
        return existing[0]["url"]
    return run(
        root,
        "gh",
        "pr",
        "create",
        "--draft",
        "--repo",
        repository,
        "--head",
        branch,
        "--base",
        "main",
        "--title",
        "chore(toolkit): save reviewed files",
        "--body",
        f"Review the selected toolkit files. Preview fingerprint: {key}.",
    )
