"""The room for any authored package: what it reads and what it refuses."""

import asyncio
import json
import socket
from datetime import datetime, timedelta, timezone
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
async def test_protected_room_requires_code_and_only_host_can_start(tmp_path):
    target = package(tmp_path)
    app = room.create_app(
        tmp_path, package=target, host_token="test-host", join_code="ABCD234"
    )
    async with app.router.lifespan_context(app):
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app), base_url="http://test"
        ) as client:
            for wrong in ("", "wrong", "ééé"):
                assert (
                    await client.post(
                        "/api/join", json={"name": "Guest", "code": wrong}
                    )
                ).status_code == 403
            host_header = {"X-Room-Host": "test-host"}
            host = await client.post(
                "/api/join", json={"name": "Host"}, headers=host_header
            )
            guest = await client.post(
                "/api/join", json={"name": "Guest", "code": " abcd234 "}
            )
            guest2 = await client.post(
                "/api/join", json={"name": "Guest Two", "code": "ABCD234"}
            )
            assert all(result.status_code == 201 for result in (host, guest, guest2))
            guest_headers = {"Authorization": "Bearer " + guest.json()["token"]}
            host_headers = host_header | {
                "Authorization": "Bearer " + host.json()["token"]
            }
            assert not (await client.get("/api/room", headers=guest_headers)).json()[
                "canStart"
            ]
            assert (await client.get("/api/room", headers=host_headers)).json()[
                "canStart"
            ]
            assert (
                await client.post("/api/start", headers=guest_headers, json={})
            ).status_code == 403
            assert (
                await client.post("/api/start", headers=host_headers, json={})
            ).status_code == 200


@pytest.mark.asyncio
async def test_room_title_and_player_limit_come_from_the_package(tmp_path):
    target = package(tmp_path)
    edit(target / "manifest.json", lambda d: d.update(title="Wits & <Odds>"))
    edit(target / DEFINITION, lambda d: d.update(max_players=2))
    (tmp_path / "index.html").write_text(
        "<title>Mini-game room</title><h1>Mini-game room</h1>", encoding="utf-8"
    )
    app = room.create_app(tmp_path, package=target)
    async with app.router.lifespan_context(app):
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app), base_url="http://test"
        ) as client:
            page = (await client.get("/")).text
            assert (
                page
                == "<title>Wits &amp; &lt;Odds&gt;</title><h1>Wits &amp; &lt;Odds&gt;</h1>"
            )
            for name in ("Ada", "Kit"):
                reply = await client.post("/api/join", json={"name": name})
                assert reply.status_code == 201
            third = await client.post("/api/join", json={"name": "Ari"})
            assert third.status_code == 409
            assert third.json()["detail"] == "The room is full."


@pytest.mark.asyncio
async def test_reload_returns_existing_seats_to_the_lobby(
    tmp_path, monkeypatch, capsys
):
    target = package(tmp_path)
    (tmp_path / "index.html").write_text("__ROOM_REVISION__", encoding="utf-8")
    monkeypatch.setattr(room, "rebuild_screens", lambda *_: None, raising=False)
    app = room.create_app(tmp_path, package=target, reload=True)
    async with app.router.lifespan_context(app):
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app), base_url="http://test"
        ) as client:
            seats = []
            for name in ("Ada", "Kit"):
                reply = await client.post("/api/join", json={"name": name})
                seats.append({"Authorization": f"Bearer {reply.json()['token']}"})
            json_typo(target)
            async with asyncio.timeout(4):
                while "Reload skipped" not in capsys.readouterr().err:
                    await asyncio.sleep(0.05)
            unchanged = (await client.get("/api/room", headers=seats[0])).json()
            assert unchanged["revision"] == 0
            started = await client.post("/api/start", json={}, headers=seats[0])
            assert started.status_code == 200
            assert started.json()["game"]["status"] == "active"
            (target / BANK).write_bytes((FIXTURE / BANK).read_bytes())
            edit(target / DEFINITION, lambda d: d["rules"].update(choice_seconds=12))
            async with asyncio.timeout(4):
                while (await client.get("/")).text != "1":
                    await asyncio.sleep(0.05)
            for auth in seats:
                state = (await client.get("/api/room", headers=auth)).json()
                assert state["players"] == ["Ada", "Kit"]
                assert state["game"] is None
                assert state["revision"] == 1
            restarted = await client.post("/api/start", json={}, headers=seats[1])
            assert restarted.json()["game"]["status"] == "active"
            assert restarted.json()["definition"]["rules"]["choice_seconds"] == 12


@pytest.mark.asyncio
async def test_reload_scores_two_rounds_from_the_same_validated_snapshot(tmp_path):
    target = package(tmp_path)
    edit(target / DEFINITION, lambda d: d["rules"].update(max_questions=1))
    questions = {
        item["prompt"]: item
        for item in json.loads((target / BANK).read_text(encoding="utf-8"))["questions"]
    }
    now = datetime(2026, 1, 1, tzinfo=timezone.utc)
    app = room.create_app(tmp_path, package=target, reload=True, clock=lambda: now)
    async with (
        app.router.lifespan_context(app),
        httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app), base_url="http://test"
        ) as client,
    ):
        reply = await client.post("/api/join", json={"name": "Ada"})
        good = reply.json()
        auth = {"Authorization": f"Bearer {good['token']}"}
        second = await client.post("/api/join", json={"name": "Kit"})
        assert second.status_code == 201
        expected_standing = [
            [good["participant_id"]],
            [second.json()["participant_id"]],
        ]
        json_typo(target)
        previous = None
        for _ in range(2):
            started = await client.post(
                "/api/start", headers=auth, json={"previous_run": previous}
            )
            assert started.status_code == 200
            game = started.json()["game"]
            assert game["status"] == "active"
            assert game["runId"] != previous
            previous = game["runId"]
            stage = game["runtimeState"]["stage"]
            question = questions[stage["prompt"]]
            answer = {"action": stage["kind"], "question_index": stage["index"]}
            if stage["kind"] == "choice":
                answer["option_id"] = question["answer"][0]
            else:
                answer["order"] = question["answer"]
            submitted = await client.post(
                "/api/answer",
                headers=auth,
                json={
                    "run_id": previous,
                    "submission_id": "correct",
                    "payload": answer,
                },
            )
            assert submitted.json()["isAccepted"] is True
            for _ in range(2):
                now = datetime.fromisoformat(game["deadlineAt"]) + timedelta(
                    milliseconds=1
                )
                game = (await client.get("/api/room", headers=auth)).json()["game"]
            assert game["status"] == "completed"
            assert game["resultHold"]["standing"] == expected_standing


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
