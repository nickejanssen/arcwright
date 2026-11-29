"""The room for any authored package: what it reads and what it refuses."""

import asyncio
import json
import socket
from pathlib import Path
from shutil import copytree

import httpx
import pytest

from scripts import host_net
from scripts import mini_game_room as room

FIXTURE = (
    Path(__file__).resolve().parents[1]
    / "engine/tests/fixtures/mini_games/battle-of-wits"
)
DEFINITION = "definitions/0.1.0.json"
BANK = "server/questions-0.1.0.json"


def package(tmp_path: Path) -> Path:
    target = tmp_path / "package"
    copytree(FIXTURE, target)
    return target


def edit(path: Path, change) -> None:
    data = json.loads(path.read_text(encoding="utf-8"))
    change(data)
    path.write_text(json.dumps(data), encoding="utf-8")


def no_manifest(path):
    (path / "manifest.json").unlink()


def bad_setting(path):
    edit(path / DEFINITION, lambda d: d.update(min_players="many"))


def hybrid(path):
    edit(
        path / DEFINITION,
        lambda d: d.update(content_mode="hybrid", generation_constraints={}),
    )


def unknown_rules(path):
    edit(path / DEFINITION, lambda d: d.update(mechanic_type="replace-me"))


def placeholder_rules(path):
    edit(
        path / DEFINITION,
        lambda d: d.update(mechanic_type="evidence-locker-breach"),
    )


def no_screen(path):
    (path / "client/renderer.ts").unlink()


def short_limit(path):
    edit(path / DEFINITION, lambda d: d["rules"].update(choice_seconds=30))


def no_bank(path):
    (path / BANK).unlink()


def json_typo(path):
    (path / BANK).write_text('{"questions": [,]}', encoding="utf-8")


def no_questions(path):
    (path / BANK).write_text("{}", encoding="utf-8")


def three_options(path):
    edit(path / BANK, lambda d: d["questions"][0]["options"].pop())


@pytest.mark.parametrize(
    ("damage", "message"),
    [
        (no_manifest, "missing package file"),
        (bad_setting, "min_players"),
        (hybrid, "needs a paid model call"),
        (unknown_rules, "no rules are registered"),
        (placeholder_rules, "placeholder"),
        (no_screen, "client/renderer.ts is missing"),
        (short_limit, "phase times exceed its duration"),
        (no_bank, "could not load package server content"),
        (json_typo, "Expecting value, line 1"),
        (no_questions, "trial round did not start. Input should be a valid list"),
        (three_options, "entry 1 options"),
    ],
)
def test_check_names_the_missing_piece_in_one_line(tmp_path, damage, message):
    target = package(tmp_path)
    damage(target)
    with pytest.raises(room.NotPlayable) as refused:
        asyncio.run(room.check_playable(target))
    assert message in str(refused.value)
    assert "\n" not in str(refused.value)


def test_check_reports_the_first_missing_piece(tmp_path):
    target = package(tmp_path)
    for damage in (no_screen, unknown_rules, hybrid):
        damage(target)
    with pytest.raises(room.NotPlayable, match="needs a paid model call"):
        asyncio.run(room.check_playable(target))


def test_check_accepts_the_fixture():
    loaded = asyncio.run(room.check_playable(FIXTURE))
    assert loaded.definition.game_id == "battle-of-wits"


def test_a_port_in_use_is_reported_before_anything_is_built(monkeypatch):
    monkeypatch.setattr(
        room, "build_screens", lambda *args: pytest.fail("built the screen")
    )
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as other:
        other.bind(("0.0.0.0", 0))
        other.listen()
        port = other.getsockname()[1]
        with pytest.raises(room.NotPlayable, match=f"port {port} is busy"):
            room.serve(FIXTURE, port)


@pytest.mark.parametrize(("platform", "reused"), [("linux", True), ("win32", False)])
def test_the_port_probe_reuses_addresses_except_on_windows(
    monkeypatch, platform, reused
):
    # On Unix a just-stopped room leaves closing connections that must not count.
    # On Windows the same option would let the probe take a port that is in use.
    options = []

    class Probe(socket.socket):
        def setsockopt(self, *args):
            options.append(args)

        def bind(self, address):
            pass

    monkeypatch.setattr(host_net.socket, "socket", Probe)
    monkeypatch.setattr(host_net.sys, "platform", platform)
    assert room.port_busy(8765) is False
    wanted = (socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    assert (wanted in options) is reused


@pytest.mark.asyncio
async def test_room_title_and_player_limit_come_from_the_package(tmp_path):
    target = package(tmp_path)
    edit(target / "manifest.json", lambda d: d.update(title="Wits & <Odds>"))
    edit(target / DEFINITION, lambda d: d.update(max_players=2))
    (tmp_path / "index.html").write_text("<h1>__GAME_TITLE__</h1>", encoding="utf-8")
    app = room.create_app(tmp_path, package=target)
    async with app.router.lifespan_context(app):
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app), base_url="http://test"
        ) as client:
            page = (await client.get("/")).text
            assert page == "<h1>Wits &amp; &lt;Odds&gt;</h1>"
            for name in ("Ada", "Kit"):
                reply = await client.post("/api/join", json={"name": name})
                assert reply.status_code == 201
            third = await client.post("/api/join", json={"name": "Ari"})
            assert third.status_code == 409
            assert third.json()["detail"] == "The room is full."


@pytest.mark.asyncio
async def test_phones_get_a_plain_message_and_the_pc_gets_the_reason(tmp_path, capsys):
    target = package(tmp_path)
    (tmp_path / "index.html").write_text("<h1>__GAME_TITLE__</h1>", encoding="utf-8")
    edit(target / DEFINITION, lambda d: d.update(min_players=2))
    app = room.create_app(tmp_path, package=target)
    async with app.router.lifespan_context(app):
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app), base_url="http://test"
        ) as client:

            async def join(name):
                reply = await client.post("/api/join", json={"name": name})
                return {"Authorization": f"Bearer {reply.json()['token']}"}

            first = await join("Ada")
            short = await client.post("/api/start", json={}, headers=first)
            assert short.status_code == 409
            assert short.json()["detail"] == "This game needs 2 to 8 players."
            await join("Kit")
            json_typo(target)
            broken = await client.post("/api/start", json={}, headers=first)
            assert broken.status_code == 503
            assert broken.json()["detail"] == (
                "The server could not load the Battle of Wits content. "
                "Check the terminal on the PC."
            )
    assert "Expecting value, line 1" in capsys.readouterr().err


def test_missing_node_setup_names_both_install_commands(monkeypatch, tmp_path):
    monkeypatch.setattr(room.shutil, "which", lambda name: None)
    with pytest.raises(room.NotPlayable) as refused:
        room.build_screens(room.load_mini_game_package(FIXTURE), tmp_path)
    message = str(refused.value)
    # The dashboard install fails on a fresh copy unless the SDK goes first.
    assert message.index("npm ci --prefix sdk") < message.index(
        "npm ci --prefix dashboard"
    )
