import json
import os
from pathlib import Path
from shutil import copytree

import pytest

from scripts import arcwright, playtest_tool, toolkit_publishing
from scripts.tests.test_build_playtest_site import (
    catalog,
    entry,
    read_generated_catalog,
    write_catalog,
    write_fixture,
)

REPO = Path(__file__).resolve().parents[1]
CURRENT = "nightcap-paper-test-02-v2.2"
DRAFT = "invented-draft"
WITHDRAWN = "invented-withdrawn"


@pytest.fixture
def project(tmp_path):
    project = tmp_path / "project"
    copytree(REPO / "playtests/site", project / "playtests/site")
    rows = [
        entry(),
        entry(
            id=DRAFT,
            status="draft",
            published=None,
            version="3.1",
            title="Hidden draft",
            route="/nightcap/invented/draft/",
            source_dir=f"playtests/{DRAFT}",
        ),
        entry(
            id=WITHDRAWN,
            status="withdrawn",
            version="3.2",
            title="Hidden withdrawn",
            route="/nightcap/invented/withdrawn/",
            source_dir=f"playtests/{WITHDRAWN}",
        ),
    ]
    for row in rows:
        write_fixture(project / row["source_dir"])
    book = catalog(*rows)
    write_catalog(project / toolkit_publishing.CATALOG, book)
    return project, book


def invoke(capsys, project, *args):
    code = arcwright.main(["playtest", *args, "--root", str(project), "--json"])
    return code, json.loads(capsys.readouterr().out)


def apply(capsys, project, verb, name):
    status, preview = invoke(capsys, project, verb, name)
    assert status == 3, preview
    status, result = invoke(
        capsys, project, verb, name, "--apply", preview["data"]["preview_id"]
    )
    assert status == 0, result
    return result["data"]


def test_build_excludes_drafts_and_withdrawn_routes(capsys, project):
    root, _ = project
    code, result = invoke(capsys, root, "build")
    assert code == 0, result
    site = Path(result["data"]["preview_path"]) / "arcwright"
    catalog_js = read_generated_catalog(
        (site / "catalog.js")
        .read_text(encoding="utf-8")
        .removeprefix("/* global window */\n")
    )
    assert [item["id"] for item in catalog_js["entries"]] == [CURRENT]
    assert (site / CURRENT / "index.html").is_file()
    assert not (site / DRAFT).exists()
    assert not (site / WITHDRAWN).exists()
    assert not (site / "nightcap/invented").exists()


@pytest.mark.parametrize("name", [DRAFT, WITHDRAWN])
def test_legacy_archive_cannot_make_a_hidden_test_public(capsys, project, name):
    root, book = project
    before = toolkit_publishing.checked_catalog(root)
    status = playtest_tool.main(
        [
            "--repo-root",
            str(root),
            "--json",
            "archive",
            name,
            "--archived-on",
            "2026-12-02",
        ]
    )
    assert status == 2
    assert "Only a public playtest" in capsys.readouterr().out
    assert toolkit_publishing.checked_catalog(root) == before == book


def test_publish_checks_source_and_built_preview_before_opening_pr(
    capsys, project, monkeypatch
):
    root, baseline = project
    calls = []
    url = "https://github.com/example/repo/pull/7"
    monkeypatch.setattr(
        toolkit_publishing, "open_pr", lambda *args: calls.append(args) or url
    )
    monkeypatch.setattr(toolkit_publishing, "pull_request_state", lambda *_: "OPEN")
    served = []
    monkeypatch.setattr(
        toolkit_publishing, "serve_preview", lambda *args: served.append(args)
    )
    status, result = invoke(capsys, root, "publish", DRAFT, "--serve", "--port", "8900")
    assert status == 3, result
    assert served[0][1] == 8900 and calls == []
    command = result["errors"][0]["next_step"]
    assert "--serve" not in command and "--port" not in command
    data = result["data"]
    assert "No paid" in data["changes"]["cost"]
    page = Path(data["changes"]["preview_path"]) / "arcwright" / DRAFT / "index.html"
    assert page.is_file()
    stamp = data["preview_id"]
    page.write_text("Changed after preview", encoding="utf-8")
    assert invoke(capsys, root, "publish", DRAFT, "--apply", stamp)[0] == 2
    assert calls == []
    source = root / f"playtests/{DRAFT}/index.html"
    source.write_text("Changed since prior preview", encoding="utf-8")
    assert invoke(capsys, root, "publish", DRAFT, "--apply", stamp)[0] == 2
    assert calls == []

    applied = apply(capsys, root, "publish", DRAFT)
    assert applied["next_step"] == url
    assert len(calls) == 1
    proposed = calls[0][-2]
    assert proposed["entries"][1]["status"] == "published"
    assert (
        json.loads((root / toolkit_publishing.CATALOG).read_text(encoding="utf-8"))
        == baseline
    )
    assert (
        invoke(capsys, root, "publish", DRAFT, "--apply", applied["preview_id"])[0] == 0
    )
    assert len(calls) == 1


def test_cancel_revokes_preview_and_take_down_hides_both_routes(
    capsys, project, monkeypatch
):
    root, book = project
    monkeypatch.setattr(
        toolkit_publishing,
        "open_pr",
        lambda *_: pytest.fail("A preview must never open a PR"),
    )
    status, preview = invoke(capsys, root, "publish", DRAFT)
    assert status == 3
    apply(capsys, root, "cancel", DRAFT)
    assert (
        invoke(
            capsys, root, "publish", DRAFT, "--apply", preview["data"]["preview_id"]
        )[0]
        == 2
    )
    assert (root / f"playtests/{DRAFT}/index.html").is_file()

    status, take_down = invoke(capsys, root, "take-down", CURRENT)
    assert status == 3
    site = Path(take_down["data"]["changes"]["preview_path"]) / "arcwright"
    assert not (site / CURRENT).exists()
    assert not (site / "nightcap/paper-test-02/v2.2").exists()
    assert book["current_tests"]["nightcap"] == CURRENT

    book["entries"][1].update(status="published", published="2026-12-02")
    write_catalog(root / toolkit_publishing.CATALOG, book)
    code, result = invoke(capsys, root, "set-current", DRAFT)
    assert code == 3
    assert result["data"]["changes"]["current_test"] == {
        "before": CURRENT,
        "after": DRAFT,
    }


def test_closed_pr_can_be_cancelled_and_rebuilt(capsys, project, monkeypatch):
    root, _ = project
    urls = iter(
        [
            "https://github.com/example/repo/pull/7",
            "https://github.com/example/repo/pull/8",
        ]
    )
    monkeypatch.setattr(toolkit_publishing, "open_pr", lambda *_: next(urls))
    state = {"value": "OPEN"}

    def fake_git(root, *args):
        if args[:3] == ("git", "remote", "get-url"):
            return "https://github.com/example/repo.git"
        assert args == (
            "gh",
            "pr",
            "view",
            "7",
            "--repo",
            "example/repo",
            "--json",
            "state",
        )
        return json.dumps({"state": state["value"]})

    monkeypatch.setattr(toolkit_publishing, "run", fake_git)
    applied = apply(capsys, root, "publish", DRAFT)
    assert applied["next_step"].endswith("/7")
    assert invoke(capsys, root, "cancel", DRAFT)[0] == 2
    state["value"] = "MERGED"
    assert invoke(capsys, root, "cancel", DRAFT)[0] == 2
    state["value"] = "CLOSED"
    code, report = invoke(
        capsys, root, "publish", DRAFT, "--apply", applied["preview_id"]
    )
    assert code == 2 and "was closed" in report["errors"][0]["message"]
    assert apply(capsys, root, "cancel", DRAFT)["changes"]["closed_pr"].endswith("/7")
    assert apply(capsys, root, "publish", DRAFT)["next_step"].endswith("/8")


def test_a_dead_preview_owner_is_recovered(capsys, project, monkeypatch):
    root, _ = project
    lock = root / toolkit_publishing.STATE / "preview.lock"
    lock.mkdir(parents=True)
    owner = lock / "pid"
    owner.write_text("12345", encoding="ascii")
    probes = []
    monkeypatch.setattr(
        toolkit_publishing, "process_alive", lambda pid: probes.append(pid) or False
    )
    code, result = invoke(capsys, root, "build")
    assert code == 0, result
    assert probes == [12345]
    assert not lock.exists()
    assert not lock.with_name("preview.lock-recovery").exists()


def test_stale_preview_recovery_preserves_a_new_owner(capsys, project, monkeypatch):
    root, _ = project
    lock = root / toolkit_publishing.STATE / "preview.lock"
    lock.mkdir(parents=True)
    owner = lock / "pid"
    owner.write_text("12345", encoding="ascii")

    def replace_owner(pid):
        assert pid == 12345
        owner.write_text("23456", encoding="ascii")
        return False

    monkeypatch.setattr(toolkit_publishing, "process_alive", replace_owner)
    code, result = invoke(capsys, root, "build")
    assert code == 2 and str(lock) in result["errors"][0]["message"]
    assert owner.read_text(encoding="ascii") == "23456"
    assert not lock.with_name("preview.lock-recovery").exists()


@pytest.mark.parametrize("cleanup_failure", ["missing", "unlink", "rmdir"])
def test_preview_lock_cleanup_preserves_command_result(
    capsys, project, monkeypatch, cleanup_failure
):
    root, _ = project
    lock = root / toolkit_publishing.STATE / "preview.lock"
    owner = lock / "pid"
    original_command = toolkit_publishing._command
    original_unlink = Path.unlink
    original_rmdir = Path.rmdir

    def denied_unlink(path, *args, **kwargs):
        if path == owner:
            raise PermissionError("PID file is busy")
        return original_unlink(path, *args, **kwargs)

    def denied_rmdir(path):
        if path == lock:
            raise PermissionError("Lock folder is busy")
        return original_rmdir(path)

    def finish_command(*args):
        result = original_command(*args)
        if cleanup_failure == "missing":
            owner.unlink()
        elif cleanup_failure == "unlink":
            monkeypatch.setattr(Path, "unlink", denied_unlink)
        else:
            monkeypatch.setattr(Path, "rmdir", denied_rmdir)
        return result

    monkeypatch.setattr(toolkit_publishing, "_command", finish_command)
    code, result = invoke(capsys, root, "build")
    assert code == 0, result
    if cleanup_failure == "missing":
        assert not lock.exists()


def test_a_live_or_unknown_lock_is_preserved(capsys, project):
    root, _ = project
    lock = root / toolkit_publishing.STATE / "preview.lock"
    lock.mkdir(parents=True)
    owner = lock / "pid"
    owner.write_text(str(os.getpid()), encoding="ascii")
    assert toolkit_publishing.process_alive(os.getpid())
    code, result = invoke(capsys, root, "build")
    assert code == 2 and str(lock) in result["errors"][0]["message"]
    assert owner.read_text(encoding="ascii") == str(os.getpid())
    owner.unlink()
    code, result = invoke(capsys, root, "build")
    assert code == 2 and str(lock) in result["errors"][0]["message"]
    assert lock.is_dir()


def test_publish_pr_stages_only_catalog_from_verified_main(
    capsys, project, monkeypatch
):
    root, book = project
    calls = []
    url = "https://github.com/example/repo/pull/7"

    def git_or_gh(cwd, *args):
        calls.append(args)
        if args == ("git", "remote", "get-url", "origin"):
            return "https://github.com/example/repo.git"
        if args[:3] == ("git", "worktree", "add"):
            assert args[-1] == "origin/main"
            copytree(root / "playtests", Path(args[-2]) / "playtests")
        if args[:2] == ("git", "add"):
            assert args == ("git", "add", "--", "playtests/catalog.json")
            change = toolkit_publishing.checked_catalog(cwd)
            assert change["entries"][1]["status"] == "published"
        if args == ("git", "diff", "--cached", "--name-only"):
            return "playtests/catalog.json"
        if args[:3] == ("gh", "pr", "list"):
            return "[]"
        if args[:3] == ("gh", "pr", "create"):
            body = Path(args[-1]).read_text(encoding="utf-8")
            assert "founder's own approval to merge" in body
            return url
        return ""

    monkeypatch.setattr(toolkit_publishing, "run", git_or_gh)
    result = apply(capsys, root, "publish", DRAFT)
    assert result["next_step"] == url
    assert sum(line[:3] == ("gh", "pr", "create") for line in calls) == 1
    assert all(
        line[:3] not in {("gh", "pr", "merge"), ("gh", "workflow", "run")}
        for line in calls
    )
    assert toolkit_publishing.checked_catalog(root) == book


@pytest.mark.parametrize(
    "name", ["deploy-api.yml", "deploy-web.yml", "nightcap-playtest-pages.yml"]
)
def test_deploy_workflows_have_founder_only_manual_dispatch(name):
    workflow = (REPO / ".github/workflows" / name).read_text(encoding="utf-8")
    trigger = workflow.split('"on":', 1)[1].split("\npermissions:", 1)[0]
    assert "workflow_dispatch:" in trigger and "\n  push:" not in trigger
    assert "approve_deploy:" in trigger and "default: false" in trigger
    for guard in (
        "github.event_name == 'workflow_dispatch'",
        "github.ref == 'refs/heads/main'",
        "github.actor_id == '13890257'",
        "github.triggering_actor == github.actor",
        "inputs.approve_deploy",
    ):
        assert guard in workflow
