import json
import shutil
from pathlib import Path

import pytest

from engine.mini_games.loader import load_mini_game_package
from scripts import arcwright


@pytest.fixture
def checkout(tmp_path):
    root = tmp_path / "checkout"
    (root / "config").mkdir(parents=True)
    (root / "config/games.json").write_text(
        json.dumps(
            {
                "schema_version": 1,
                "games": [
                    {
                        "id": "example",
                        "name": "Example",
                        "folder": "example",
                        "arcs": [],
                        "mini_games": "example/mini_games",
                    }
                ],
            }
        ),
        encoding="utf-8",
    )
    fixture = (
        Path(__file__).resolve().parents[1]
        / "engine/tests/fixtures/mini_games/battle-of-wits"
    )
    package = root / "example/mini_games/battle-of-wits"
    shutil.copytree(fixture, package)
    return root, package


def invoke(checkout, capsys, verb, *options, name="battle-of-wits"):
    root, _ = checkout
    status = arcwright.main(
        ["minigame", verb, name, *options, "--root", str(root), "--json"]
    )
    return status, json.loads(capsys.readouterr().out)


def test_edit_preview_requires_matching_input_and_valid_rules(checkout, capsys):
    _, package = checkout
    settings = ("--set", "rules.choice_seconds=10")
    status, result = invoke(checkout, capsys, "edit", *settings)
    assert status == 3
    assert result["data"]["changes"]["rules.choice_seconds"] == {
        "before": 12,
        "after": 10,
    }
    preview = result["data"]["preview_id"]
    assert load_mini_game_package(package).definition.rules["choice_seconds"] == 12
    assert (
        invoke(
            checkout,
            capsys,
            "edit",
            "--set",
            "rules.choice_seconds=11",
            "--apply",
            preview,
        )[0]
        == 3
    )
    assert invoke(checkout, capsys, "edit", *settings, "--apply", preview)[0] == 0
    assert load_mini_game_package(package).definition.rules["choice_seconds"] == 10
    assert invoke(checkout, capsys, "edit", "--set", "rules.choice_seconds=0")[0] == 2
    assert invoke(checkout, capsys, "edit", "--set", "rules.unknown=1")[0] == 2


def test_version_archive_preserves_content_screens_and_playtest_lock(checkout, capsys):
    _, package = checkout
    manifest = package / "manifest.json"
    manifest.write_text(
        manifest.read_text(encoding="utf-8").replace('"draft"', '"playtest"'),
        encoding="utf-8",
    )
    assert invoke(checkout, capsys, "edit", "--set", "rules.lives=3")[0] == 2
    status, result = invoke(checkout, capsys, "new-version", "--to", "0.2.0")
    assert status == 3
    assert (
        invoke(
            checkout,
            capsys,
            "new-version",
            "--to",
            "0.2.0",
            "--apply",
            result["data"]["preview_id"],
        )[0]
        == 0
    )
    current = load_mini_game_package(package)
    old = load_mini_game_package(package, version="0.1.0")
    assert current.definition.version == "0.2.0"
    assert current.manifest.lifecycle == "draft"
    assert old.manifest.lifecycle == "playtest"
    assert (old.package_path / "client/renderer.ts").read_bytes() == (
        package / "client/renderer.ts"
    ).read_bytes()
    assert (old.package_path / "server/questions-0.1.0.json").is_file()
    assert (
        invoke(
            checkout, capsys, "edit", "--version", "0.1.0", "--set", "rules.lives=3"
        )[0]
        == 2
    )
    options = ("--set", "rules.lives=3")
    status, next_edit = invoke(checkout, capsys, "edit", *options)
    assert status == 3, next_edit
    assert (
        invoke(
            checkout,
            capsys,
            "edit",
            *options,
            "--apply",
            next_edit["data"]["preview_id"],
        )[0]
        == 0
    )
    assert load_mini_game_package(package).definition.rules["lives"] == 3
    assert (
        load_mini_game_package(package, version="0.1.0").definition.rules["lives"] == 9
    )
    assert (
        invoke(checkout, capsys, "play", "--version", "0.1.0", "--simulate", "2")[0]
        == 0
    )

    status, report = invoke(checkout, capsys, "play", "--simulate", "2")
    assert status == 0, report
    status, next_version = invoke(checkout, capsys, "new-version")
    assert status == 3
    assert next_version["data"]["changes"]["version"]["after"] == "0.2.1"


def test_variant_plays_on_two_pretend_phones_without_changing_rules_code(
    checkout, capsys
):
    _, package = checkout
    options = ("--to", "quick-quiz", "--set", "rules.max_questions=2")
    status, result = invoke(checkout, capsys, "variant", *options)
    assert status == 3
    assert (
        invoke(
            checkout,
            capsys,
            "variant",
            *options,
            "--apply",
            result["data"]["preview_id"],
        )[0]
        == 0
    )
    variant = package.with_name("quick-quiz")
    assert (variant / "client/renderer.ts").read_bytes() == (
        package / "client/renderer.ts"
    ).read_bytes()
    assert load_mini_game_package(variant).definition.mechanic_type == "battle-of-wits"
    status, result = invoke(
        checkout, capsys, "play", "--simulate", "2", name="quick-quiz"
    )
    assert status == 0
    assert len(result["data"]["players"]) == 2
    assert result["data"]["accepted_submissions"] > 0


def test_asset_requires_known_licence_and_refuses_case_paths(
    checkout, capsys, tmp_path
):
    _, package = checkout
    asset = tmp_path / "card.svg"
    asset.write_text('<svg xmlns="http://www.w3.org/2000/svg"/>', encoding="utf-8")
    options = (
        "--file",
        str(asset),
        "--source",
        "Made in-house",
        "--licence",
        "CC0-1.0",
    )
    assert (
        invoke(
            checkout,
            capsys,
            "add-asset",
            "--file",
            str(asset),
            "--source",
            "Unknown",
            "--licence",
            "Unknown",
        )[0]
        == 2
    )
    status, result = invoke(checkout, capsys, "add-asset", *options)
    assert status == 3
    assert (
        invoke(
            checkout,
            capsys,
            "add-asset",
            *options,
            "--apply",
            result["data"]["preview_id"],
        )[0]
        == 0
    )
    assert load_mini_game_package(package).manifest.asset_paths == ["assets/card.svg"]
    assert (
        json.loads((package / "asset-sources.json").read_text(encoding="utf-8"))[
            "assets/card.svg"
        ]["licence"]
        == "CC0-1.0"
    )
    assert (
        invoke(
            checkout,
            capsys,
            "edit",
            "--content",
            str(tmp_path / "cases/never-open.json"),
        )[0]
        == 2
    )


def test_authored_content_preview_refuses_stale_or_invalid_replacement(
    checkout, capsys, tmp_path
):
    _, package = checkout
    bank = package / "server/questions-0.1.0.json"
    content = tmp_path / "questions.json"
    original = json.loads(bank.read_text(encoding="utf-8"))
    replacement = json.loads(bank.read_text(encoding="utf-8"))
    replacement["questions"][0]["prompt"] = "An invented replacement question"
    content.write_text(json.dumps(replacement), encoding="utf-8")
    options = ("--content", str(content))
    status, result = invoke(checkout, capsys, "edit", *options)
    assert status == 3
    assert result["data"]["changes"]["content"] == {
        "before": original,
        "after": replacement,
    }
    preview_id = result["data"]["preview_id"]
    content.write_text(json.dumps(replacement, indent=4), encoding="utf-8")
    assert invoke(checkout, capsys, "edit", *options, "--apply", preview_id)[0] == 3
    assert json.loads(bank.read_text(encoding="utf-8")) == original
    content.write_text('{"questions": []}', encoding="utf-8")
    assert invoke(checkout, capsys, "edit", *options)[0] == 2


def test_preview_exposes_phone_and_tv_state_without_room_routes(checkout, tmp_path):
    import asyncio

    from fastapi.testclient import TestClient

    from scripts.mini_game_preview import collect_states, create_app

    _, package = checkout
    loaded, state = asyncio.run(collect_states(package))
    assets = tmp_path / "build"
    (assets / "assets").mkdir(parents=True)
    (assets / "index.html").write_text(
        '<meta name="room-mode" content="__ROOM_MODE__"><h1>Mini-game room</h1>',
        encoding="utf-8",
    )
    with TestClient(create_app(assets, loaded.manifest.title, state)) as client:
        page = client.get("/")
        assert 'content="preview"' in page.text
        assert f"{loaded.manifest.title} preview" in page.text
        result = client.get("/api/preview")
        assert result.headers["Cache-Control"] == "no-store"
        data = result.json()
        assert data["definition"]["authored_content"] is None
        opening, later = data["frames"]
        phone = opening["surfaces"]["phone"]["runtimeState"]
        tv = opening["surfaces"]["shared_display"]["runtimeState"]
        assert set(phone["player"]) == {data["characterId"]}
        assert "player" not in tv
        assert (
            later["surfaces"]["phone"]["runtimeState"]["stage"]["phase"]
            != phone["stage"]["phase"]
        )
        assert client.post("/api/join", json={"name": "Someone"}).status_code == 404
        assert client.post("/api/answer", json={}).status_code == 404
