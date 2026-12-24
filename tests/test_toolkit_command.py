import json
import re
import shlex
import subprocess
import sys
import tomllib
from pathlib import Path
from shutil import copytree

import pytest

from scripts import arcwright, arcwright_entry, toolkit_publishing, toolkit_save
from scripts.tests.test_build_playtest_site import (
    catalog,
    entry,
    write_catalog,
    write_fixture,
)


def invoke(capsys, root, *args):
    code = arcwright.main([*args, "--root", str(root), "--json"])
    result = json.loads(capsys.readouterr().out)
    assert set(result) == {"schema_version", "ok", "data", "errors"}
    assert result["schema_version"] == 1
    return code, result


def test_help_and_unknown_command(capsys, tmp_path):
    code, result = invoke(capsys, tmp_path, "help", "playtest", "register")
    assert code == 0 and "register" in result["data"]["help"]
    code, result = invoke(capsys, tmp_path, "doctr")
    assert code == 2 and "doctor" in result["errors"][0]["next_step"]


def test_console_help_uses_same_json_contract(capsys, monkeypatch):
    monkeypatch.setattr(sys, "argv", ["arcwright", "help", "--json"])
    assert arcwright_entry.main() == 0
    result = json.loads(capsys.readouterr().out)
    assert result == {
        "schema_version": 1,
        "ok": True,
        "data": {"help": arcwright_entry.HELP},
        "errors": [],
    }


def test_doctor_phones_is_read_only(capsys, tmp_path):
    code, result = invoke(capsys, tmp_path, "doctor", "--phones")
    assert code == 4
    assert "firewall" in json.dumps(result).lower()
    assert list(tmp_path.iterdir()) == []


def test_doctor_fails_setup_when_dependencies_are_missing(
    capsys, tmp_path, monkeypatch
):
    from scripts import toolkit_command

    (tmp_path / "config").mkdir()
    (tmp_path / "config/games.json").write_text("{}", encoding="utf-8")
    monkeypatch.setattr(
        toolkit_command.shutil, "which", lambda name: None if name == "gh" else name
    )
    monkeypatch.setattr(
        toolkit_command,
        "find_spec",
        lambda name: None if name == "fastapi" else object(),
    )
    code, result = invoke(capsys, tmp_path, "doctor")
    assert code == 4 and not result["ok"]
    assert result["data"]["missing"] == ["gh", "fastapi"]
    assert "GitHub CLI" in result["errors"][0]["next_step"]
    assert "requirements.txt" in result["errors"][0]["next_step"]


def test_status_resume_and_undo_without_local_work(capsys, tmp_path):
    for verb in ("status", "resume", "undo"):
        code, result = invoke(capsys, tmp_path, verb)
        assert code == 0 and result["data"]["pending"] == []
    assert list(tmp_path.iterdir()) == []


def test_save_refuses_cases_before_reading_them(capsys, tmp_path):
    code, result = invoke(capsys, tmp_path, "save", "--file", "nightcap/cases/x.json")
    assert code == 2 and "shareable" in result["errors"][0]["message"]


def test_installed_entry_point_targets_caller_worktree(monkeypatch, tmp_path):
    root = tmp_path / "checkout"
    (root / "config").mkdir(parents=True)
    (root / "config/games.json").write_text("{}", encoding="utf-8")
    launcher = root / "scripts/arcwright.py"
    launcher.parent.mkdir()
    launcher.write_text("raise SystemExit(37)", encoding="utf-8")
    monkeypatch.chdir(launcher.parent)
    monkeypatch.setattr(sys, "argv", ["arcwright", "doctor"])
    assert arcwright.installed_main() == 37


def test_sample_uses_existing_room_with_join_code(capsys, tmp_path, monkeypatch):
    game = arcwright.Game("Sample Game", tmp_path, [], tmp_path / "mini_games")
    monkeypatch.setattr(arcwright, "load_games", lambda _: {"sample": game})
    monkeypatch.setattr(
        arcwright,
        "list_minigames",
        lambda *_: {
            "battle-of-wits": game.mini_games / "battle-of-wits",
        },
    )

    def launch(root, script, args, *, as_json):
        assert root == tmp_path and script == arcwright.MINIGAME_SCRIPT and as_json
        assert args == ["play", "mini_games/battle-of-wits", "--join-code"]
        return 0

    monkeypatch.setattr(arcwright, "launch", launch)
    code, result = invoke(capsys, tmp_path, "start", "--sample")
    assert code == 0 and result["data"]["minigame"] == "battle-of-wits"


@pytest.fixture
def project(tmp_path):
    source_root = Path(arcwright.__file__).resolve().parents[1]
    copytree(source_root / "playtests/site", tmp_path / "playtests/site")
    row = entry(status="published")
    write_fixture(tmp_path / row["source_dir"])
    book = catalog(row)
    book["current_tests"] = {}
    write_catalog(tmp_path / toolkit_publishing.CATALOG, book)
    return tmp_path, row["id"]


def draft_args(verb, name):
    return [
        "playtest",
        verb,
        name,
        "--game",
        "nightcap",
        "--version",
        "9.0",
        "--title",
        "Nightcap Playtest v9.0",
        "--summary",
        "Metadata-only draft scaffold.",
        "--route",
        f"/nightcap/{name}/",
        "--source-dir",
        f"playtests/{name}",
        "--instrument-id",
        "123456789012345",
        "--instrument-version",
        "9.0",
    ]


def test_help_topics_are_scoped_and_offer_corrections(capsys, tmp_path):
    code, result = invoke(capsys, tmp_path, "help", "minigame", "check")
    assert code == 0 and "arcwright minigame check" in result["data"]["help"]
    for args, suggestion in [
        (["help", "doctr"], "doctor"),
        (["help", "playtest", "archve"], "archive"),
        (["playtest", "archve"], "archive"),
        (["minigame", "plai"], "play"),
    ]:
        code, result = invoke(capsys, tmp_path, *args)
        assert code == 2 and suggestion in result["errors"][0]["next_step"]
    assert invoke(capsys, tmp_path, "help", "nonexistent")[0] == 2


def test_help_flag_is_not_a_free_text_value(capsys, project):
    root, _ = project
    args = draft_args("new", "sample-draft")
    args[args.index("--summary") + 1] = "--help"
    assert invoke(capsys, root, *args)[0] == 2
    assert invoke(capsys, root, "playtest", "new", "--help")[0] == 0


def test_option_values_before_verb_do_not_route_as_commands(
    capsys, tmp_path, monkeypatch
):
    def publishing(options):
        return {"verb": options.verb, "reason": options.reason, "apply": options.apply}

    monkeypatch.setattr(arcwright, "publishing_command", publishing)
    code, result = invoke(
        capsys,
        tmp_path,
        "playtest",
        "--apply",
        "list",
        "--reason",
        "check",
        "archive",
        "sample-draft",
        "--archived-on",
        "2026-12-03",
    )
    assert code == 0 and result["data"] == {
        "verb": "archive",
        "reason": "check",
        "apply": "list",
    }


def test_draft_scaffold_list_check_resume_and_undo(capsys, project):
    root, existing = project
    args = draft_args("new", "sample-draft")
    source = root / "playtests/sample-draft"
    code, result = invoke(capsys, root, *args)
    assert code == 3 and not source.exists()
    key = result["data"]["preview_id"]
    code, result = invoke(capsys, root, "resume")
    assert code == 0 and result["data"]["pending"][0]["id"] == "sample-draft"
    code, result = invoke(capsys, root, *args, "--apply", key)
    assert code == 0 and (source / "README.md").is_file()
    code, result = invoke(capsys, root, "playtest", "list")
    assert code == 0 and {
        row["id"]: row["status"] for row in result["data"]["entries"]
    } == {
        existing: "published",
        "sample-draft": "draft",
    }
    code, result = invoke(capsys, root, "playtest", "check", "sample-draft")
    assert code == 1 and "missing" in result["data"]["checks"]["page"]
    code, result = invoke(capsys, root, "playtest", "check", existing)
    assert code == 0 and "device" in result["data"]["checks"]["survey"]
    code, result = invoke(capsys, root, "undo")
    assert code == 3 and (source / "README.md").exists()
    code, result = invoke(capsys, root, "undo", "--apply", result["data"]["preview_id"])
    assert code == 0 and (source / "README.md").exists()
    assert [
        row["id"] for row in toolkit_publishing.checked_catalog(root)["entries"]
    ] == [existing]


def test_registration_does_not_apply_after_source_changes(capsys, project):
    root, _ = project
    source = root / "playtests/sample-draft"
    write_fixture(source)
    args = draft_args("register", "sample-draft")
    code, result = invoke(capsys, root, *args)
    assert code == 3
    key = result["data"]["preview_id"]
    (source / "index.html").write_text("<h1>A changed fixture</h1>", encoding="utf-8")
    code, result = invoke(capsys, root, *args, "--apply", key)
    assert code == 3 and not result["data"]["applied"]
    code, result = invoke(capsys, root, *args, "--apply", result["data"]["preview_id"])
    assert (
        code == 0
        and (source / "index.html").read_text(encoding="utf-8")
        == "<h1>A changed fixture</h1>"
    )


def test_public_archive_proposes_pr_without_changing_local_catalog(
    capsys, project, monkeypatch
):
    root, existing = project
    before = toolkit_publishing.checked_catalog(root)
    args = ["playtest", "archive", existing, "--archived-on", "2026-12-03"]
    code, result = invoke(capsys, root, *args)
    assert code == 3 and result["data"]["changes"]["status"]["after"] == "archived"

    def open_pr(_root, _state, _key, verb, name, baseline, proposed, _signature):
        assert verb == "archive" and name == existing and baseline == before
        assert proposed["entries"][0]["archived"] == "2026-12-03"
        return "https://github.com/example/repo/pull/17"

    monkeypatch.setattr(toolkit_publishing, "open_pr", open_pr)
    code, result = invoke(capsys, root, *args, "--apply", result["data"]["preview_id"])
    assert code == 0 and result["data"]["next_step"].endswith("/17")
    assert toolkit_publishing.checked_catalog(root) == before


def test_save_requires_a_matching_preview_before_proposing_pr(
    capsys, tmp_path, monkeypatch
):
    path = tmp_path / "docs/toolkit/guide.md"
    path.parent.mkdir(parents=True)
    path.write_bytes(b"First draft")
    monkeypatch.setattr(toolkit_save, "origin", lambda _: "example/repo")
    monkeypatch.setattr(
        toolkit_save,
        "run",
        lambda _root, *argv: "base" if argv[1] == "rev-parse" else "",
    )
    calls = []

    def propose(_root, _state, _repo, _base, _key, files):
        calls.append(files)
        return "https://github.com/example/repo/pull/18"

    monkeypatch.setattr(toolkit_save, "open_save_pr", propose)
    args = ["save", "--file", "docs/toolkit/guide.md"]
    code, result = invoke(capsys, tmp_path, *args)
    assert code == 3 and not calls
    key = result["data"]["preview_id"]
    path.write_bytes(b"Changed draft")
    code, result = invoke(capsys, tmp_path, *args, "--apply", key)
    assert code == 3 and not calls
    code, result = invoke(
        capsys, tmp_path, *args, "--apply", result["data"]["preview_id"]
    )
    assert code == 0 and calls == [{"docs/toolkit/guide.md": b"Changed draft"}]


def test_save_cannot_share_public_playtest_files(capsys, project, monkeypatch):
    root, _ = project
    before = toolkit_publishing.checked_catalog(root)
    entry = before["entries"][0]
    monkeypatch.setattr(toolkit_save, "origin", lambda _: "example/repo")

    def git(_root, *argv):
        assert argv[1] in {"rev-parse", "show"}
        return "base" if argv[1] == "rev-parse" else json.dumps(before)

    monkeypatch.setattr(toolkit_save, "run", git)
    code, result = invoke(
        capsys, root, "save", "--file", entry["source_dir"] + "/index.html"
    )
    assert code == 2 and "Public playtest" in result["errors"][0]["message"]


def test_save_requires_a_source_file_for_new_drafts(capsys, project, monkeypatch):
    root, _ = project
    baseline = toolkit_publishing.checked_catalog(root)
    draft = entry(
        id="new-draft",
        version="9.1",
        route="/nightcap/new-draft/",
        source_dir="playtests/new-draft",
        status="draft",
        published=None,
    )
    write_fixture(root / draft["source_dir"])
    write_catalog(
        root / toolkit_publishing.CATALOG,
        {**baseline, "entries": [*baseline["entries"], draft]},
    )
    monkeypatch.setattr(toolkit_save, "origin", lambda _: "example/repo")

    def git(_root, *argv):
        if argv[1] == "rev-parse":
            return "base"
        if argv[1] == "show":
            return json.dumps(baseline)
        if argv[-1] == baseline["entries"][0]["source_dir"]:
            return "040000 tree object\t" + argv[-1]
        return ""

    monkeypatch.setattr(toolkit_save, "run", git)
    args = ["save", "--file", "playtests/catalog.json"]
    code, result = invoke(capsys, root, *args)
    assert code == 2 and "playtests/new-draft" in result["errors"][0]["message"]
    code, result = invoke(
        capsys, root, *args, "--file", "playtests/new-draft/index.html"
    )
    assert code == 3 and result["data"]["changes"]["files"] == [
        "playtests/catalog.json",
        "playtests/new-draft/index.html",
    ]


def test_save_stages_only_selected_files_in_isolated_checkout(
    capsys, tmp_path, monkeypatch
):
    root = tmp_path / "project"
    root.mkdir()
    git = toolkit_save.run
    git(root, "git", "init", "-b", "main")
    git(root, "git", "config", "user.name", "Toolkit Test")
    git(root, "git", "config", "user.email", "toolkit@example.invalid")
    git(root, "git", "config", "commit.gpgsign", "false")
    git(root, "git", "config", "core.autocrlf", "false")
    path = root / "docs/toolkit/guide.md"
    path.parent.mkdir(parents=True)
    path.write_bytes(b"Reviewed change\n")
    (root / ".gitattributes").write_text(
        "docs/toolkit/guide.md -text\n", encoding="utf-8"
    )
    git(root, "git", "add", "--", "docs/toolkit/guide.md", ".gitattributes")
    git(root, "git", "commit", "-m", "test(toolkit): create save fixture")
    base = git(root, "git", "rev-parse", "HEAD")
    git(root, "git", "update-ref", "refs/remotes/origin/main", base)
    path.write_bytes(b"Reviewed change\r\n")
    (root / "other.txt").write_text("Other staged work", encoding="utf-8")
    git(root, "git", "add", "--", "other.txt")
    monkeypatch.setattr(toolkit_save, "origin", lambda _: "example/repo")
    pushed = []

    def with_github_standin(directory, *argv):
        if argv[:2] == ("git", "ls-remote"):
            return f"{base}\trefs/heads/main" if argv[-1] == "refs/heads/main" else ""
        if argv[:2] == ("git", "push"):
            pushed.append((argv[-1], git(directory, "git", "rev-parse", "HEAD")))
            return ""
        if argv[:3] == ("gh", "pr", "list"):
            return "[]"
        if argv[:3] == ("gh", "pr", "create"):
            assert "--draft" in argv
            return "https://github.com/example/repo/pull/18"
        return git(directory, *argv)

    monkeypatch.setattr(toolkit_save, "run", with_github_standin)
    args = ["save", "--file", "docs/toolkit/guide.md"]
    code, result = invoke(capsys, root, *args)
    assert code == 3, result
    key = result["data"]["preview_id"]
    code, result = invoke(capsys, root, *args, "--apply", key)
    assert code == 0, result
    assert git(root, "git", "diff", "--cached", "--name-only") == "other.txt"
    [(refspec, commit)] = pushed
    assert refspec == f"HEAD:refs/heads/codex/toolkit-save-{key[:16]}"
    assert (
        git(root, "git", "diff-tree", "--no-commit-id", "--name-only", "-r", commit)
        == "docs/toolkit/guide.md"
    )
    assert (
        subprocess.check_output(
            ["git", "show", f"{commit}:docs/toolkit/guide.md"], cwd=root
        )
        == b"Reviewed change\r\n"
    )


def test_undo_restores_the_saved_draft(capsys, tmp_path):
    from scripts.toolkit_authoring import fingerprint
    from scripts.toolkit_command import save_package_edit

    package = tmp_path / "mini_games/quiz"
    package.mkdir(parents=True)
    settings = package / "settings.json"
    settings.write_bytes(b'{"choice_seconds": 10}')
    staged = tmp_path / "staged"
    staged.mkdir()
    (staged / "settings.json").write_bytes(b'{"choice_seconds": 11}')
    lock = package.with_name("_toolkit-lock-quiz")
    lock.mkdir()
    save_package_edit(tmp_path, package, staged, lock, fingerprint(package))
    lock.rmdir()
    assert settings.read_bytes() == b'{"choice_seconds": 11}'
    code, result = invoke(capsys, tmp_path, "undo")
    assert code == 3, result
    assert (
        invoke(capsys, tmp_path, "undo", "--apply", result["data"]["preview_id"])[0]
        == 0
    )
    assert settings.read_bytes() == b'{"choice_seconds": 10}'
    assert list((tmp_path / toolkit_publishing.STATE).glob("undo-package-*")) == []


def test_new_edit_replaces_the_previous_undo_backup(tmp_path):
    from scripts.toolkit_authoring import fingerprint
    from scripts.toolkit_command import save_package_edit

    package = tmp_path / "quiz"
    package.mkdir()
    (package / "settings.json").write_bytes(b"original")
    lock = tmp_path / "_toolkit-lock-quiz"
    lock.mkdir()
    for number in range(2):
        staged = tmp_path / f"staged-{number}"
        staged.mkdir()
        (staged / "settings.json").write_bytes(str(number).encode())
        before = fingerprint(package)
        save_package_edit(tmp_path, package, staged, lock, before)
        assert [
            path.name
            for path in (tmp_path / toolkit_publishing.STATE).glob("undo-package-*")
        ] == [f"undo-package-{before}"]


def test_installed_command_guide_examples(capsys, project, monkeypatch):
    from scripts import toolkit_command

    root, existing = project
    checkout = Path(arcwright.__file__).resolve().parents[1]
    markdown = (checkout / "docs/toolkit/arcwright-command.md").read_text(
        encoding="utf-8"
    )
    fence = chr(96) * 3
    examples = [
        line
        for block in re.findall(rf"{fence}powershell\n(.*?){fence}", markdown, re.S)
        for line in block.strip().splitlines()
        if line
    ]
    assert examples
    (root / "config").mkdir()
    (root / "config/games.json").write_text("{}", encoding="utf-8")
    game = arcwright.Game("Sample", root, [], root / "mini_games")
    monkeypatch.setattr(arcwright, "load_games", lambda _: {"sample": game})
    monkeypatch.setattr(
        arcwright,
        "list_minigames",
        lambda *_: {"battle-of-wits": game.mini_games / "battle-of-wits"},
    )
    monkeypatch.setattr(toolkit_command.shutil, "which", lambda name: name)
    monkeypatch.setattr(toolkit_command, "find_spec", lambda name: object())
    monkeypatch.chdir(root)

    expected = {
        arcwright.MINIGAME_SCRIPT: [
            "play",
            "mini_games/battle-of-wits",
            "--join-code",
        ],
        arcwright.EVENING_SCRIPT: [],
    }

    def launch(_root, script, args, *, as_json):
        assert args == expected[script]
        return 0

    monkeypatch.setattr(arcwright, "launch", launch)
    for example in examples:
        if example == "python -m pip install --no-deps -e .":
            configuration = tomllib.loads(
                (checkout / "pyproject.toml").read_text(encoding="utf-8")
            )
            assert (
                configuration["project"]["scripts"]["arcwright"]
                == "scripts.arcwright_entry:main"
            )
            continue
        args = shlex.split(example)
        assert args.pop(0) == "arcwright", example
        if args[:2] == ["playtest", "check"]:
            assert args[2] == existing
        monkeypatch.setattr(sys, "argv", ["arcwright", *args, "--json"])
        assert arcwright_entry.main() == 0, (example, capsys.readouterr())
        assert json.loads(capsys.readouterr().out)["ok"], example
