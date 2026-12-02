import json
import subprocess
from pathlib import Path

import pytest
from test_toolkit_authoring import checkout as checkout
from test_toolkit_authoring import invoke

from engine.tests.test_arc_models import valid_arc_payload
from scripts import arcwright, toolkit_readiness
from scripts.toolkit_authoring import read_object, write_json

REVIEW = "https://github.com/example/toolkit/issues/1#issuecomment-123"
SIGNOFF = "https://github.com/example/toolkit/issues/1#issuecomment-124"
QUOTE = "Approved for playtest at this fingerprint."


@pytest.fixture
def github_origin(checkout):
    root, _ = checkout
    subprocess.run(["git", "init", "-q"], cwd=root, check=True)
    subprocess.run(
        ["git", "remote", "add", "origin", "git@github.com:Example/Toolkit.git"],
        cwd=root,
        check=True,
    )


def apply(checkout, capsys, verb, *args, name="battle-of-wits"):
    status, before = invoke(checkout, capsys, verb, *args, name=name)
    assert status == 3, before
    status, after = invoke(
        checkout,
        capsys,
        verb,
        *args,
        "--apply",
        before["data"]["preview_id"],
        name=name,
    )
    assert status == 0, after
    assert after["data"]["applied"] is True
    return after["data"]["changes"]


def checked(checkout, capsys):
    status, report = invoke(checkout, capsys, "check")
    assert status == 1, report
    assert report["data"]["checks"]["accessibility"]["status"] == "review"
    fingerprint = report["data"]["fingerprint"]
    status, report = invoke(
        checkout, capsys, "check", "--review", REVIEW, "--fingerprint", fingerprint
    )
    assert status == 0, report
    return fingerprint


def test_readiness_requires_current_checks_real_record_and_signoff(
    checkout, capsys, github_origin, monkeypatch
):
    root, package = checkout
    fingerprint = checked(checkout, capsys)
    assert invoke(checkout, capsys, "check")[0] == 0
    flags = (
        "--to",
        "playtest",
        "--fingerprint",
        fingerprint,
        "--sign-off",
        SIGNOFF,
        "--sign-off-quote",
        QUOTE,
    )
    assert invoke(checkout, capsys, "promote", *flags)[0] == 2
    assert (
        invoke(checkout, capsys, "record", "--players", "2", "--verdict", "pass")[0]
        == 2
    )
    record = ("--played", "--players", "2", "--verdict", "pass")
    assert invoke(checkout, capsys, "record", *record, "--note", "Feedback")[0] == 2
    assert (
        invoke(
            checkout,
            capsys,
            "record",
            *record,
            "--redacted",
            "--note",
            "mail someone@example.com",
        )[0]
        == 2
    )
    apply(
        checkout, capsys, "record", *record, "--redacted", "--note", "Rules were clear."
    )
    records = toolkit_readiness.evidence_path(root, package, "records")
    saved = read_object(next(records.glob("*.json")))
    assert set(saved) == {
        "schema_version",
        "tool_version",
        "item",
        "version",
        "fingerprint",
        "time",
        "source",
        "date",
        "players",
        "verdict",
        "note",
    }
    assert saved["players"] == 2 and saved["note"] == "Rules were clear."
    status, preview = invoke(checkout, capsys, "promote", *flags)
    assert status == 3, preview
    assert read_object(package / "manifest.json")["lifecycle"] == "draft"

    screen = package / "client/renderer.ts"
    original = screen.read_bytes()
    screen.write_bytes(original + b"\n// changed after review\n")
    assert (
        invoke(
            checkout, capsys, "check", "--review", REVIEW, "--fingerprint", fingerprint
        )[0]
        == 2
    )
    assert (
        invoke(
            checkout,
            capsys,
            "promote",
            *flags,
            "--apply",
            preview["data"]["preview_id"],
        )[0]
        == 2
    )
    assert read_object(package / "manifest.json")["lifecycle"] == "draft"
    screen.write_bytes(original)

    assert invoke(checkout, capsys, "promote", *flags[:-2])[0] == 2
    assert (
        invoke(
            checkout,
            capsys,
            "promote",
            *flags[:-3],
            SIGNOFF.replace("/example/", "/outside/"),
            *flags[-2:],
        )[0]
        == 2
    )
    original_rename = Path.rename

    def fail_swap(source, destination):
        if source.name == "staged" and destination == package:
            raise PermissionError("File is in use")
        return original_rename(source, destination)

    path = package / "readiness-sign-offs.json"
    with monkeypatch.context() as patch:
        patch.setattr(Path, "rename", fail_swap)
        failed, _ = invoke(
            checkout,
            capsys,
            "promote",
            *flags,
            "--apply",
            preview["data"]["preview_id"],
        )
    assert failed == 1
    assert not path.exists()
    assert read_object(package / "manifest.json")["lifecycle"] == "draft"

    status, applied = invoke(
        checkout, capsys, "promote", *flags, "--apply", preview["data"]["preview_id"]
    )
    assert status == 0, applied
    assert "pull request for the founder to review" in applied["data"]["next_step"]
    assert read_object(path) == {
        "schema_version": 1,
        "sign_offs": [
            {
                "link": SIGNOFF,
                "founder_quote": QUOTE,
                "version": "0.1.0",
                "fingerprint": fingerprint,
                "lifecycle": "playtest",
            }
        ],
    }
    assert read_object(package / "manifest.json")["lifecycle"] == "playtest"
    status, current = invoke(checkout, capsys, "check")
    assert status == 0 and current["data"]["fingerprint"] == fingerprint

    apply(checkout, capsys, "copy", "--to", "copy-without-signoff")
    assert not (package.with_name("copy-without-signoff") / path.name).exists()
    apply(checkout, capsys, "demote", "--to", "0.2.0")
    assert read_object(package / "manifest.json")["lifecycle"] == "draft"
    assert (
        read_object(package / "versions/0.1.0/manifest.json")["lifecycle"] == "playtest"
    )


def test_check_all_and_safety_failure(checkout, capsys, monkeypatch, github_origin):
    root, package = checkout
    status = arcwright.main(
        ["minigame", "check", "--all", "--root", str(root), "--json"]
    )
    report = json.loads(capsys.readouterr().out)
    assert status == 1
    assert len(report["data"]["reports"]) == 1
    fingerprint = report["data"]["reports"][0]["fingerprint"]
    assert (
        invoke(
            checkout,
            capsys,
            "check",
            "--review",
            REVIEW.replace("/toolkit/", "/other-repo/"),
            "--fingerprint",
            fingerprint,
        )[0]
        == 2
    )
    monkeypatch.setattr(toolkit_readiness, "evaluate_l1_hard_stops", lambda _: object())
    status, report = invoke(
        checkout, capsys, "check", "--review", REVIEW, "--fingerprint", fingerprint
    )
    assert status == 1
    assert report["data"]["checks"]["content_safety"]["status"] == "fail"
    assert (
        invoke(
            checkout,
            capsys,
            "promote",
            "--to",
            "active",
            "--fingerprint",
            fingerprint,
            "--sign-off",
            SIGNOFF,
            "--sign-off-quote",
            QUOTE,
        )[0]
        == 2
    )
    definition_path = package / "definitions/0.1.0.json"
    definition = read_object(definition_path)
    definition["mechanic_type"] = "unregistered-rules"
    write_json(definition_path, definition)
    status, report = invoke(checkout, capsys, "check")
    assert status == 1
    assert report["data"]["checks"]["rules_and_timing"]["status"] == "fail"


def test_copy_rename_delete_and_played_guard(checkout, capsys):
    root, package = checkout
    assert invoke(checkout, capsys, "delete")[0] == 2
    apply(checkout, capsys, "copy", "--to", "copied-quiz")
    apply(checkout, capsys, "rename", "--to", "renamed-quiz", name="copied-quiz")
    assert not package.with_name("copied-quiz").exists()
    assert (
        read_object(package.with_name("renamed-quiz") / "manifest.json")["game_id"]
        == "renamed-quiz"
    )
    status, preview = invoke(checkout, capsys, "delete", name="renamed-quiz")
    assert status == 3 and package.with_name("renamed-quiz").exists()
    apply(checkout, capsys, "delete", name="renamed-quiz")
    assert not package.with_name("renamed-quiz").exists()
    apply(checkout, capsys, "copy", "--to", "used-quiz")
    toolkit_readiness.remember_use(package.with_name("used-quiz"))
    assert invoke(checkout, capsys, "delete", name="used-quiz")[0] == 2


def test_placement_requires_ready_in_released_arcs_and_blocks_retirement(
    checkout, capsys
):
    root, package = checkout
    settings = root / "config/games.json"
    games = read_object(settings)
    games["games"][0]["arcs"] = ["example"]
    write_json(settings, games)
    registry = root / "config/arcs.json"
    entry = {"id_prefix": "example", "path": "example/arc.json"}
    write_json(registry, {"arcs": [entry]})
    arc_path = root / "example/arc.json"
    arc = valid_arc_payload()
    arc["mini_game_root"] = "example/mini_games"
    for beat in arc["beats"]:
        beat["phases"] = [{"kind": "mini_game", "seconds": 60}]
    beat_id = arc["beats"][0]["beat_id"]
    write_json(arc_path, arc)
    flags = ("--game", "example", "--arc", "example", "--beat", beat_id)
    assert invoke(checkout, capsys, "add", *flags)[0] == 2
    entry["test_only"] = True
    write_json(registry, {"arcs": [entry]})
    status, preview = invoke(checkout, capsys, "add", *flags)
    assert status == 3, preview
    assert "Draft" in preview["data"]["changes"]["warning"]
    arc["name"] = "Changed after preview"
    write_json(arc_path, arc)
    assert (
        invoke(
            checkout, capsys, "add", *flags, "--apply", preview["data"]["preview_id"]
        )[0]
        == 3
    )
    assert not read_object(arc_path)["beats"][0]["mini_games"]
    apply(checkout, capsys, "add", *flags)
    assert read_object(arc_path)["beats"][0]["mini_games"][0]["version"] == "0.1.0"
    assert invoke(checkout, capsys, "retire")[0] == 2
    apply(checkout, capsys, "remove", *flags)
    apply(checkout, capsys, "retire")
    assert read_object(package / "manifest.json")["lifecycle"] == "retired"
