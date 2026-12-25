"""The case 1 home-game launcher (AW-367).

Every case file here is invented. Nothing needs Docker, Node or the internet.
"""

import http.client
import io
import json
import os
import socket
from pathlib import Path
from types import SimpleNamespace

import pytest

from scripts import host_game, host_net

REAL_ROOT = Path(__file__).resolve().parents[2]
SECRETS = ("invented-api-key", "invented-web-key", "invented-refresh-token")


def test_comparison_is_selected_from_the_arc_registry():
    base = "nightcap-agency-race-1a"
    assert (
        host_game.comparison_arc_id(REAL_ROOT, base, "3=steady-hands")
        == f"{base}+compare=3=steady-hands"
    )
    with pytest.raises(ValueError, match="Available: 3=steady-hands"):
        host_game.comparison_arc_id(REAL_ROOT, base, "2=steady-hands")


def make_root(tmp_path: Path, *, case: bool = True) -> Path:
    """A throwaway checkout holding one invented arc and, usually, its case."""
    files = {
        "config/arcs.json": json.dumps(
            {"arcs": [{"id_prefix": "toy-arc", "path": "toy/toy.arc.json"}]}
        ),
        "toy/toy.arc.json": json.dumps({"case_file": "toy/local/invented.json"}),
        "dashboard/node_modules/vite/bin/vite.js": "",
        "dashboard/node_modules/@arcwright/sdk/package.json": "{}",
        "sdk/dist/index.js": "",
        ".env": "\n".join(
            f"{key}={env_values().get(key, 'set')}" for key in host_game.REQUIRED_KEYS
        )
        + "\nLLM_KEY=set\n",
    }
    if case:
        files["toy/local/invented.json"] = "not read by the launcher"
    for name, text in files.items():
        path = tmp_path / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    return tmp_path


def env_values() -> dict[str, str]:
    return {
        "ARCWRIGHT_API_KEY": "invented-api-key",
        "FIREBASE_WEB_API_KEY": "invented-web-key",
    }


def healthy_probes(**changes) -> host_game.Probes:
    values = {
        "python_version": (3, 11, 0),
        "has_module": lambda name: True,
        "which": lambda name: f"/usr/bin/{name}",
        "docker_running": lambda: True,
        "port_busy": lambda port: False,
        "lan_ip": lambda: "192.168.1.20",
        "credentials": lambda: [("LLM_KEY",)],
    }
    values.update(changes)
    return host_game.Probes(**values)


def problems(root: Path, **changes) -> str:
    found = host_game.preflight(root, "toy-arc", healthy_probes(**changes))
    return "\n".join(f"{p.what} | {p.fix}" for p in found)


# --- checks before anything starts ------------------------------------------


def test_a_ready_checkout_has_no_problems(tmp_path):
    assert problems(make_root(tmp_path)) == ""


def test_a_missing_case_file_is_reported_by_path(tmp_path):
    report = problems(make_root(tmp_path, case=False))

    assert "toy/local/invented.json" in report


@pytest.mark.parametrize(
    ("change", "expected"),
    [
        ({"python_version": (3, 10, 9)}, "3.11"),
        ({"has_module": lambda name: name != "uvicorn"}, "pip install -r"),
        ({"which": lambda name: None if name == "docker" else name}, "Docker"),
        ({"docker_running": lambda: False}, "Docker Desktop"),
        ({"which": lambda name: None if name == "node" else name}, "Node"),
        ({"port_busy": lambda port: port == 8000}, "port 8000"),
        ({"port_busy": lambda port: port == 5173}, "port 5173"),
        ({"lan_ip": lambda: "127.0.0.1"}, "Wi-Fi"),
        ({"credentials": lambda: [("OTHER_KEY",)]}, "OTHER_KEY"),
    ],
)
def test_each_failed_check_says_what_to_fix(tmp_path, change, expected):
    assert expected in problems(make_root(tmp_path), **change)


@pytest.mark.parametrize(
    "missing",
    ["dashboard/node_modules/vite/bin/vite.js", "sdk/dist/index.js"],
)
def test_screen_packages_that_are_not_installed_are_reported(tmp_path, missing):
    root = make_root(tmp_path)
    (root / missing).unlink()

    assert "npm ci --prefix" in problems(root)


def test_blank_env_keys_are_named_without_showing_any_value(tmp_path):
    root = make_root(tmp_path)
    (root / ".env").write_text(
        "ARCWRIGHT_API_KEY=invented-api-key\nFIREBASE_WEB_API_KEY=\nLLM_KEY=x\n",
        encoding="utf-8",
    )

    report = problems(root)

    assert "FIREBASE_WEB_API_KEY" in report
    assert "invented-api-key" not in report


def test_a_missing_env_file_is_reported(tmp_path):
    root = make_root(tmp_path)
    (root / ".env").unlink()

    assert ".env" in problems(root)


def test_all_problems_are_listed_together(tmp_path):
    report = problems(
        make_root(tmp_path, case=False),
        docker_running=lambda: False,
        port_busy=lambda port: True,
    )

    for expected in ("invented.json", "Docker Desktop", "port 8000", "port 5173"):
        assert expected in report


def test_an_unknown_arc_is_reported(tmp_path):
    found = host_game.preflight(make_root(tmp_path), "nope", healthy_probes())

    assert any("nope" in p.what for p in found)


def test_the_default_arc_is_case_1a_and_points_at_its_local_case():
    assert host_game.DEFAULT_ARC_ID == "nightcap-agency-race-1a"
    assert (
        host_game.case_file_for(REAL_ROOT, host_game.DEFAULT_ARC_ID)
        == "nightcap/cases/local/agency-race-1a.json"
    )


def test_env_values_lose_surrounding_quotes(tmp_path):
    path = tmp_path / ".env"
    path.write_text("# note\nA=\"one\"\nB='two'\nC=three=3\n", encoding="utf-8")

    assert host_game.read_env(path) == {"A": "one", "B": "two", "C": "three=3"}


def test_a_failed_check_starts_nothing(tmp_path, capsys):
    root = make_root(tmp_path, case=False)
    commands = []

    code = host_game.run(
        ["--arc", "toy-arc"],
        root=root,
        probes=healthy_probes(),
        run_command=lambda *args, **kwargs: commands.append(args) or 0,
    )

    assert code == 1
    assert commands == []
    assert "invented.json" in capsys.readouterr().out


def test_a_busy_port_is_seen_by_the_real_probe():
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        listener.listen()

        assert host_net.port_busy(listener.getsockname()[1])


# --- the game and the typed commands ----------------------------------------


class FakeServer:
    def __init__(self, fail_on: str = ""):
        self.calls: list[tuple[str, str, dict]] = []
        self.fail_on = fail_on
        self.status = "created"
        self.games = 0
        self.arcs: dict[str, str] = {}
        self.statuses: dict[str, str] = {}  # a game's own status, if it differs
        self.retries: dict[str, str] = {}  # old game -> the one Try again made
        self.phases: dict[str, tuple[str, str]] = {}  # game -> phase, its status
        self.terminal: set[str] = set()  # games on the story's last part

    def __call__(self, method, url, *, headers=None, body=None, form=None, timeout=15):
        self.calls.append((method, url, {"headers": headers, "body": body or form}))
        if self.fail_on and self.fail_on in url:
            raise host_game.HostError("HTTP 409: refused")
        if "signInWithCustomToken" in url:
            game = body["token"].removeprefix("invented-custom-token-")
            return {"refreshToken": f"invented-refresh-token-{game}"}
        if "securetoken" in url:
            game = form["refresh_token"].removeprefix("invented-refresh-token-")
            return {"id_token": f"invented-id-token-{game}"}
        if headers and "Authorization" in headers:
            game = url.split("/v1/sessions/")[1].split("/")[0]
            if headers["Authorization"] != f"Bearer invented-id-token-{game}":
                raise host_game.HostError("HTTP 403: wrong game")
        if url.endswith("/retry/host-token"):
            new = self.retries[url.split("/")[-3]]
            return {"session_id": new, "host_token": f"invented-custom-token-{new}"}
        if url.endswith("/v1/sessions"):
            self.games += 1
            self.arcs[f"game-{self.games}"] = body["arc_id"]
            return {
                "session_id": f"game-{self.games}",
                "host_token": f"invented-custom-token-game-{self.games}",
            }
        if url.endswith("/lobby"):
            game = url.split("/")[-2]
            codes = {"game-1": "ALFA", "game-2": "BRVO", "game-3": "CHRL"}
            return {
                "session_id": game,
                "join_code": codes[game],
                "is_terminal": game in self.terminal,
                "retry_session_id": self.retries.get(game),
            }
        if url.endswith("/round"):
            phase, status = self.phases.get(url.split("/")[-2], ("choices", "running"))
            return {"phase": phase, "status": status}
        if url.endswith("/superseded-by"):
            previous = url.split("/")[-2]
            if self.arcs[previous] != self.arcs[body["session_id"]]:
                raise host_game.HostError("HTTP 409: different arc")
        game = url.split("/")[-1]
        status = self.statuses.get(game, self.status)
        return {"status": status, "arc_id": self.arcs.get(game)}

    def finish(self, game):
        """The story ran out: the awards are up, and nobody typed end."""
        self.statuses[game] = "active"
        self.terminal.add(game)
        self.phases[game] = ("recap", "ended")

    def try_again(self, old, *, status="created"):
        """What the host's phone does: the engine ends ``old`` and makes a room."""
        self.games += 1
        new = f"game-{self.games}"
        self.arcs[new] = self.arcs[old]
        self.statuses[old], self.statuses[new] = "completed", status
        self.retries[old] = new
        return new

    def paths(self):
        return [url.split("8000", 1)[1] for _, url, _ in self.calls if ":8000" in url]


def make_host(tmp_path, server, *, arc_id="toy-arc"):
    said: list[str] = []
    opened: list[str] = []
    game = host_game.Game(
        env=env_values(),
        arc_id=arc_id,
        state_file=tmp_path / ".host-game" / "game.json",
        http=server,
    )
    host = host_game.Host(
        game=game,
        supervisor=FakeSupervisor(),
        advice=host_game.Advice([("Engine crashed", "Do X.", "Y.")]),
        address="192.168.1.20",
        say=said.append,
        open_page=opened.append,
    )
    return host, said, opened


class FakeSupervisor:
    def __init__(self):
        self.restarted: list[str] = []

    def restart(self, name):
        self.restarted.append(name)


def test_new_game_creates_it_prints_the_addresses_and_opens_the_tv(tmp_path):
    server = FakeServer()
    host, said, opened = make_host(tmp_path, server)

    host.new_game()

    method, url, sent = server.calls[0]
    assert (method, url) == ("POST", "http://127.0.0.1:8000/v1/sessions")
    assert sent["headers"] == {"X-Api-Key": "invented-api-key"}
    assert sent["body"] == {"arc_id": "toy-arc"}
    assert opened == [
        "http://127.0.0.1:5173/display/game-1?join_base_url=http://192.168.1.20:5173"
    ]
    text = "\n".join(said)
    assert "http://192.168.1.20:5173/join?code=ALFA" in text
    assert opened[0] in text


def test_a_fresh_game_prints_its_own_phone_link_after_continuing_the_first(tmp_path):
    server = FakeServer()
    first, first_said, first_tv = make_host(tmp_path, server)
    first.new_game()

    server.status = "active"
    resumed, resumed_said, resumed_tv = make_host(tmp_path, server)
    resumed.continue_game()

    fresh, fresh_said, fresh_tv = make_host(tmp_path, server)
    server.status = "completed"
    fresh.new_game()

    def phone_line(messages):
        return next(
            line
            for line in "\n".join(messages).splitlines()
            if line.startswith("Phones:")
        )

    assert resumed_tv == first_tv
    assert "/display/game-2?" in fresh_tv[0]
    assert phone_line(fresh_said) != phone_line(first_said)
    assert phone_line(resumed_said) == phone_line(first_said)
    assert "http://192.168.1.20:5173/join?code=ALFA" in phone_line(first_said)
    assert "http://192.168.1.20:5173/join?code=BRVO" in phone_line(fresh_said)


def test_the_host_uses_the_tv_qr_when_the_lobby_link_is_unavailable(tmp_path):
    host, said, opened = make_host(tmp_path, FakeServer(fail_on="/lobby"))

    host.new_game()

    assert opened and "/display/game-1?" in opened[0]
    assert "scan the QR code on the TV" in "\n".join(said)
    assert ":5173/join" not in "\n".join(said)


@pytest.mark.parametrize(
    ("typed", "path"),
    [
        ("start", "/v1/sessions/game-1/start"),
        ("pause", "/v1/sessions/game-1/pause"),
        ("resume", "/v1/sessions/game-1/resume"),
        ("move-on", "/v1/sessions/game-1/round/move-on"),
        ("  Move-On ", "/v1/sessions/game-1/round/move-on"),
    ],
)
def test_host_commands_reach_the_engine_with_a_fresh_sign_in(tmp_path, typed, path):
    server = FakeServer()
    host, _, _ = make_host(tmp_path, server)
    host.new_game()
    server.calls.clear()

    host.handle(typed)

    assert "securetoken" in server.calls[1][1]
    assert server.paths() == ["/v1/sessions/game-1/lobby", path]
    assert server.calls[-1][2]["headers"] == {
        "Authorization": "Bearer invented-id-token-game-1"
    }


@pytest.mark.parametrize("command", ["end", "new"])
def test_commands_that_lose_the_game_need_typing_twice(tmp_path, command):
    server = FakeServer()
    host, _, _ = make_host(tmp_path, server)
    host.new_game()
    server.calls.clear()

    host.handle(command)
    assert server.calls == []

    host.handle("help")
    host.handle(command)
    assert server.calls == []

    host.handle(command)
    assert server.calls


def test_a_refused_command_is_explained_and_nothing_stops(tmp_path):
    host, said, _ = make_host(tmp_path, FakeServer(fail_on="/pause"))
    host.new_game()

    host.handle("pause")

    assert "HTTP 409: refused" in said[-1]


def test_a_command_before_any_game_says_to_type_new(tmp_path):
    host, said, _ = make_host(tmp_path, FakeServer())

    host.handle("start")

    assert "new" in said[-1]


def test_restart_and_help(tmp_path):
    host, said, _ = make_host(tmp_path, FakeServer())

    host.handle("restart engine")
    host.handle("restart screens")
    host.handle("help")
    assert "1. Engine crashed" in "\n".join(said)
    host.handle("1")

    assert host.supervisor.restarted == ["engine", "screens"]
    assert "Do X." in said[-1]


def test_unknown_words_point_to_help(tmp_path):
    host, said, _ = make_host(tmp_path, FakeServer())

    host.handle("frobnicate")

    assert "help" in said[-1]


def test_no_key_or_token_reaches_the_terminal(tmp_path):
    host, said, _ = make_host(tmp_path, FakeServer(fail_on="/pause"))
    host.new_game()
    for typed in ("start", "pause", "help"):
        host.handle(typed)

    text = "\n".join(said)
    for secret in (*SECRETS, "invented-custom-token", "invented-id-token"):
        assert secret not in text


def test_continue_reconnects_to_the_saved_game(tmp_path):
    server = FakeServer()
    first, _, _ = make_host(tmp_path, server)
    first.new_game()
    server.status = "active"
    server.calls.clear()

    second, _, opened = make_host(tmp_path, server)
    second.continue_game()
    second.handle("move-on")

    assert opened and "/display/game-1" in opened[0]
    assert "/v1/sessions" not in server.paths()
    assert server.paths()[-1] == "/v1/sessions/game-1/round/move-on"


def test_continue_refuses_a_finished_game(tmp_path):
    server = FakeServer()
    first, _, _ = make_host(tmp_path, server)
    first.new_game()
    server.status = "completed"
    second, said, opened = make_host(tmp_path, server)

    second.continue_game()

    assert opened == []
    assert "new" in said[-1]


def test_continue_with_nothing_saved_says_to_type_new(tmp_path):
    host, said, _ = make_host(tmp_path, FakeServer())

    host.continue_game()

    assert "new" in said[-1]


def test_web_errors_never_include_the_address_that_holds_the_key(monkeypatch):
    def refuse(request, timeout):
        raise OSError(f"cannot open {request.full_url}")

    monkeypatch.setattr(host_game.urllib.request, "urlopen", refuse)

    with pytest.raises(host_game.HostError) as caught:
        host_game.http_json("POST", "https://example.invalid/x?key=invented-web-key")

    assert "invented-web-key" not in str(caught.value)


# --- the repair advice has one home: the cheat sheet ------------------------


def test_every_problem_the_launcher_reports_has_cheat_sheet_advice():
    advice = host_game.Advice.load(REAL_ROOT / host_game.CHEAT_SHEET)

    for key in host_game.supervisor_module.ADVICE_KEYS:
        text = advice.text(key)
        assert text and "Do this:" in text, key


def test_advice_is_printed_without_markdown(tmp_path):
    sheet = tmp_path / "sheet.md"
    sheet.write_text(
        "## When it breaks\n\n| What you see | What to do | Give up when |\n"
        "| --- | --- | --- |\n"
        "| **Engine crashed** (x) | Type `restart engine`, see "
        "[#1](https://example.invalid/1). | **Never.** |\n\n## Next\n| a | b | c |\n",
        encoding="utf-8",
    )

    advice = host_game.Advice.load(sheet)

    assert advice.titles() == ["Engine crashed (x)"]
    assert advice.text("Engine crashed") == (
        "Engine crashed (x)\n  Do this: Type restart engine, see #1.\n"
        "  Give up when: Never."
    )


def test_a_missing_cheat_sheet_does_not_stop_the_launcher(tmp_path):
    advice = host_game.Advice.load(tmp_path / "gone.md")

    assert advice.titles() == []
    assert "gone.md" in advice.text("Engine crashed")


# --- the whole run, with the processes faked --------------------------------


class RunRig:
    def __init__(self, monkeypatch, *, ready=True, interrupt=True, migrate=0):
        self.commands: list[list[str]] = []
        self.events: list[str] = []
        self.migrate = migrate
        rig = self

        class Parts:
            def start_all(self):
                rig.events.append("start")

            def wait_ready(self, name, timeout_s):
                rig.events.append(f"ready? {name}")
                return ready

            def stop(self):
                rig.events.append("stop")

        def watch(*args, **kwargs):
            rig.events.append("watch")
            if interrupt:
                raise KeyboardInterrupt

        monkeypatch.setattr(host_game, "build_supervisor", lambda *a: Parts())
        monkeypatch.setattr(host_game, "watch", watch)
        monkeypatch.setattr(
            host_game.Host, "new_game", lambda self: rig.events.append("new game")
        )
        monkeypatch.setattr(host_game, "keep_awake", lambda on: None)

    def run_command(self, command, **kwargs):
        self.commands.append(list(command))
        return self.migrate if "alembic" in command else 0

    def run(self, root):
        return host_game.run(
            ["--arc", "toy-arc"],
            root=root,
            probes=healthy_probes(),
            run_command=self.run_command,
        )


def test_ctrl_c_stops_the_parts_then_the_database_and_keeps_saved_games(
    tmp_path, monkeypatch
):
    rig = RunRig(monkeypatch)

    assert rig.run(make_root(tmp_path)) == 0

    assert rig.commands[0] == ["docker", "compose", "up", "-d", "--wait"]
    assert rig.commands[-1] == ["docker", "compose", "stop"]
    assert not any("-v" in c or "down" in c for c in rig.commands)
    assert rig.events == [
        "start",
        "ready? engine",
        "ready? screens",
        "new game",
        "watch",
        "stop",
    ]


def test_a_part_that_never_starts_stops_everything_before_any_game(
    tmp_path, monkeypatch
):
    rig = RunRig(monkeypatch, ready=False)

    assert rig.run(make_root(tmp_path)) == 1

    assert "new game" not in rig.events
    assert rig.events[-1] == "stop"
    assert rig.commands[-1] == ["docker", "compose", "stop"]


def test_a_failed_database_update_starts_no_part(tmp_path, monkeypatch, capsys):
    rig = RunRig(monkeypatch, migrate=1)

    assert rig.run(make_root(tmp_path)) == 1

    assert rig.events == []
    assert rig.commands[-1] == ["docker", "compose", "stop"]
    assert "database update" in capsys.readouterr().out.lower()


# --- nothing unexpected may take a running game down ------------------------


def test_a_command_that_breaks_does_not_end_the_watch(monkeypatch):
    class Done(Exception):
        pass

    class Parts:
        checks = 0

        def check(self):
            self.checks += 1
            if self.checks == 3:
                raise Done

    class BrokenHost:
        address = "192.168.1.20"
        handled = 0

        def handle(self, typed):
            self.handled += 1
            raise OSError("disk is full")

    said = []
    monkeypatch.setattr(host_game.sys, "stdin", ["new\n", "help\n"])
    monkeypatch.setattr(host_game, "say", said.append)
    broken = BrokenHost()

    with pytest.raises(Done):
        host_game.watch(broken, Parts(), lambda: "192.168.1.20")

    assert broken.handled == 2
    assert "disk is full" in "\n".join(said)


def test_a_changed_address_is_announced_with_advice(monkeypatch):
    class Done(Exception):
        pass

    class Parts:
        checks = 0

        def check(self):
            self.checks += 1
            if self.checks == 2:
                raise Done

    class Watched:
        address = "192.168.1.20"
        advice = host_game.Advice([("PC restarted or Wi-Fi changed", "Type new.", "-")])

    said = []
    monkeypatch.setattr(host_game.sys, "stdin", [])
    monkeypatch.setattr(host_game, "say", said.append)
    watched = Watched()

    with pytest.raises(Done):
        host_game.watch(watched, Parts(), lambda: "192.168.1.99")

    assert watched.address == "192.168.1.99"
    assert "Type new." in "\n".join(said)


@pytest.mark.parametrize("function", ["http_json", "_answers"])
def test_a_garbled_web_answer_is_not_a_crash(monkeypatch, function):
    def garble(*args, **kwargs):
        raise http.client.BadStatusLine("nonsense")

    monkeypatch.setattr(host_game.urllib.request, "urlopen", garble)

    if function == "_answers":
        assert host_game._answers("http://127.0.0.1:1/") is False
    else:
        with pytest.raises(host_game.HostError):
            host_game.http_json("GET", "http://127.0.0.1:1/")


# AW-426: phones left in the old room are told where the new one is.


def superseded_calls(server):
    return [
        (url.split("8000", 1)[1], sent)
        for _, url, sent in server.calls
        if url.endswith("/superseded-by")
    ]


def test_new_tells_the_engine_the_old_room_was_replaced(tmp_path):
    server = FakeServer()
    host, _, _ = make_host(tmp_path, server)

    host.new_game()
    assert superseded_calls(server) == [], "a first game replaces nothing"

    host.new_game()
    assert superseded_calls(server) == [
        (
            "/v1/sessions/game-1/superseded-by",
            {
                "headers": {"X-Api-Key": "invented-api-key"},
                "body": {"session_id": "game-2", "allow_running": True},
            },
        )
    ]


def test_a_new_launcher_finds_the_old_room_in_the_saved_file(tmp_path):
    server = FakeServer()
    first, _, _ = make_host(tmp_path, server)
    first.new_game()

    fresh, _, _ = make_host(tmp_path, server)
    fresh.new_game()

    assert [path for path, _ in superseded_calls(server)] == [
        "/v1/sessions/game-1/superseded-by"
    ]


def test_reopening_with_a_different_arc_leaves_the_old_lobby_open(tmp_path):
    server = FakeServer()
    first, _, _ = make_host(tmp_path, server)
    first.new_game()

    fresh, said, opened = make_host(tmp_path, server, arc_id="other-arc")
    fresh.new_game()

    assert superseded_calls(server) == []
    assert server.arcs["game-2"] == "other-arc"
    assert fresh.game.session_id == "game-2"
    saved = json.loads((tmp_path / ".host-game" / "game.json").read_text())
    assert saved["session_id"] == "game-2"
    assert "/display/game-2?" in opened[-1]
    assert any("old lobby" in line and "TV" in line for line in said)


def test_a_failure_to_close_the_old_room_does_not_block_the_new_game(tmp_path):
    server = FakeServer()
    host, said, opened = make_host(tmp_path, server)
    host.new_game()
    server.fail_on = "/superseded-by"

    host.new_game()

    assert "/display/game-2?" in opened[-1]
    warnings = [line for line in said if line.startswith("[!]")]
    assert len(warnings) == 1 and "\n" not in warnings[0]
    assert "old room" in warnings[0]


def test_no_new_game_leaves_the_old_room_open(tmp_path):
    server = FakeServer()
    host, _, _ = make_host(tmp_path, server)
    host.new_game()
    server.fail_on = "signInWithCustomToken"

    host.new_game()

    assert superseded_calls(server) == []


@pytest.mark.parametrize("status", ["active", "paused"])
@pytest.mark.parametrize("arc_id", ["toy-arc", "other-arc"])
def test_reopening_the_launcher_leaves_a_running_saved_game_alone(
    tmp_path, status, arc_id
):
    server = FakeServer()
    first, _, _ = make_host(tmp_path, server)
    first.new_game()
    server.status = status

    original = (tmp_path / ".host-game" / "game.json").read_bytes()
    fresh, said, opened = make_host(tmp_path, server, arc_id=arc_id)
    fresh.new_game()

    assert superseded_calls(server) == []
    assert server.games == 1
    assert not opened
    assert "--continue" in "\n".join(said)
    assert (tmp_path / ".host-game" / "game.json").read_bytes() == original
    fresh.continue_game()
    assert "/display/game-1?" in opened[-1]


def test_reopening_when_the_saved_status_cannot_be_read_preserves_the_game(tmp_path):
    server = FakeServer()
    first, _, _ = make_host(tmp_path, server)
    first.new_game()
    saved = tmp_path / ".host-game" / "game.json"
    original = saved.read_bytes()
    server.fail_on = "/v1/sessions/game-1"
    fresh, said, opened = make_host(tmp_path, server)
    fresh.new_game()

    assert server.games == 1
    assert not opened
    assert "--continue" in "\n".join(said)
    assert saved.read_bytes() == original


def test_a_game_that_starts_after_the_status_read_is_not_replaced(tmp_path):
    class StartingServer(FakeServer):
        def __call__(self, method, url, **kwargs):
            if url.endswith("/superseded-by"):
                assert kwargs["body"]["allow_running"] is False
                self.status = "active"
                raise host_game.HostError("HTTP 409: game already running")
            return super().__call__(method, url, **kwargs)

    server = StartingServer()
    first, _, _ = make_host(tmp_path, server)
    first.new_game()
    saved = tmp_path / ".host-game" / "game.json"
    original = saved.read_bytes()
    fresh, said, opened = make_host(tmp_path, server)
    fresh.new_game()

    assert not opened
    assert fresh.game.session_id is None
    assert "--continue" in "\n".join(said)
    assert saved.read_bytes() == original


def test_a_confirmed_new_still_replaces_a_running_game(tmp_path):
    server = FakeServer()
    host, _, _ = make_host(tmp_path, server)
    host.new_game()
    server.status = "active"

    host.handle("new")
    host.handle("new")

    assert [path for path, _ in superseded_calls(server)] == [
        "/v1/sessions/game-1/superseded-by"
    ]


# --- a second game on the same evening --------------------------------------


def launched_once(tmp_path):
    """One launcher made game-1 and was closed. A second one is about to start."""
    server = FakeServer()
    first, _, _ = make_host(tmp_path, server)
    first.new_game()
    return server


def test_a_finished_game_does_not_block_the_next_one(tmp_path):
    server = launched_once(tmp_path)
    server.finish("game-1")

    fresh, said, opened = make_host(tmp_path, server)
    fresh.new_game()

    assert "/display/game-2?" in opened[-1]
    assert "may still be running" not in "\n".join(said)
    assert superseded_calls(server) == [], "a finished game is left as it ended"


@pytest.mark.parametrize(
    ("status", "terminal", "phase"),
    [
        ("active", True, ("recap", "running")),
        ("active", False, ("recap", "ended")),
        ("active", True, ("winner", "ended")),
        ("paused", True, ("recap", "ended")),
    ],
)
def test_a_game_that_is_not_over_yet_stays_protected(tmp_path, status, terminal, phase):
    server = launched_once(tmp_path)
    server.statuses["game-1"] = status
    server.phases["game-1"] = phase
    if terminal:
        server.terminal.add("game-1")

    fresh, said, opened = make_host(tmp_path, server)
    fresh.new_game()

    assert server.games == 1 and not opened
    assert "--continue" in "\n".join(said)


@pytest.mark.parametrize("unreadable", ["/round", "/lobby"])
def test_a_game_whose_end_cannot_be_checked_stays_protected(tmp_path, unreadable):
    server = launched_once(tmp_path)
    server.finish("game-1")
    server.fail_on = unreadable

    fresh, said, opened = make_host(tmp_path, server)
    fresh.new_game()

    assert server.games == 1 and not opened
    assert "--continue" in "\n".join(said)


def test_a_game_made_by_try_again_is_protected_while_it_runs(tmp_path):
    server = launched_once(tmp_path)
    server.try_again("game-1", status="active")

    fresh, said, opened = make_host(tmp_path, server)
    fresh.new_game()

    assert server.games == 2 and not opened
    assert "--continue" in "\n".join(said)


def test_new_after_try_again_replaces_the_new_room_not_the_finished_one(tmp_path):
    server = FakeServer()
    host, _, _ = make_host(tmp_path, server)
    host.new_game()
    server.try_again("game-1")

    host.handle("new")
    host.handle("new")

    assert [path for path, _ in superseded_calls(server)] == [
        "/v1/sessions/game-2/superseded-by"
    ]


def test_continue_shows_the_game_try_again_made(tmp_path):
    server = launched_once(tmp_path)
    server.try_again("game-1", status="active")

    second, _, opened = make_host(tmp_path, server)
    second.continue_game()

    assert opened and "/display/game-2?" in opened[-1]


# --- one log for each launch, and what the night cost -----------------------


def model_call(cached: int, cost: float | None) -> str:
    """A line as the engine prints it, colours included. Written out here because
    this folder's tests run without the engine's packages."""
    fields = {
        "cached_tokens": cached,
        "est_cost_usd": cost,
        "outcome": "success",
        "task": "narrative_generation",
    }
    shown = " ".join(
        f"\x1b[36m{key}\x1b[0m=\x1b[35m{value}\x1b[0m" for key, value in fields.items()
    )
    return (
        f"[\x1b[32m\x1b[1minfo     \x1b[0m] \x1b[1m{'model_call':<30}\x1b[0m {shown}\n"
    )


def night(tmp_path, monkeypatch, lines: list[str]) -> Path:
    """One launch whose engine writes ``lines`` while the game is played."""
    rig = RunRig(monkeypatch)
    log = tmp_path / ".host-game" / "engine.log"

    def watch(*args, **kwargs):
        log.parent.mkdir(parents=True, exist_ok=True)
        with log.open("a", encoding="utf-8") as out:
            out.writelines(lines)
        raise KeyboardInterrupt

    monkeypatch.setattr(host_game, "watch", watch)
    assert rig.run(make_root(tmp_path)) == 0
    return log


def old_logs(tmp_path) -> dict[str, str]:
    return {
        path.name: path.read_text("utf-8")
        for path in (tmp_path / ".host-game").glob("engine*.log")
    }


def test_each_launch_starts_a_fresh_engine_log_and_keeps_five(tmp_path, monkeypatch):
    (tmp_path / ".host-game").mkdir()
    for n in range(1, 8):
        night(tmp_path, monkeypatch, [f"night {n}\n"])

    logs = old_logs(tmp_path)
    assert logs.pop("engine.log") == "night 7\n"
    assert logs == {f"engine.{7 - n}.log": f"night {n}\n" for n in range(2, 7)}


def test_a_log_that_cannot_be_moved_does_not_stop_the_launch(
    tmp_path, monkeypatch, capsys
):
    log = tmp_path / ".host-game" / "engine.log"
    log.parent.mkdir()
    log.write_text(model_call(0, 5.0), encoding="utf-8")

    def locked(*args, **kwargs):
        raise PermissionError("in use")

    monkeypatch.setattr(host_game.supervisor_module.os, "replace", locked)
    night(tmp_path, monkeypatch, [model_call(10, 0.02)])

    out = capsys.readouterr().out
    assert "engine.log" in out and "could not" in out.lower()
    assert "1 AI call, 1 used the cache, about $0.02" in out, "not the old night"


def test_one_locked_old_log_loses_nothing(tmp_path, monkeypatch, capsys):
    folder = tmp_path / ".host-game"
    folder.mkdir()
    (folder / "engine.log").write_text("last night\n", encoding="utf-8")
    for n in range(1, 6):
        (folder / f"engine.{n}.log").write_text(f"older {n}\n", encoding="utf-8")
    kept = old_logs(tmp_path)
    replace = os.replace

    def one_locked(source, target):
        if Path(source).name == "engine.1.log":
            raise PermissionError("in use")
        replace(source, target)

    monkeypatch.setattr(host_game.supervisor_module.os, "replace", one_locked)
    night(tmp_path, monkeypatch, ["tonight\n"])

    kept["engine.log"] = "last night\ntonight\n"
    assert old_logs(tmp_path) == kept
    assert "Adding to the old one" in capsys.readouterr().out


def test_a_log_left_half_moved_is_never_written_over(tmp_path, monkeypatch):
    folder = tmp_path / ".host-game"
    folder.mkdir()
    (folder / "engine.log.old").write_text("stranded\n", encoding="utf-8")
    (folder / "engine.log").write_text("last night\n", encoding="utf-8")

    night(tmp_path, monkeypatch, ["tonight\n"])

    assert (folder / "engine.log.old").read_text("utf-8") == "stranded\n"
    assert old_logs(tmp_path)["engine.1.log"] == "last night\n"


def test_stopping_says_what_the_night_cost(tmp_path, monkeypatch, capsys):
    night(tmp_path, monkeypatch, [model_call(0, 9.0)])
    capsys.readouterr()

    night(
        tmp_path,
        monkeypatch,
        [
            model_call(0, 0.014),
            "other line with model_call in it\n",
            model_call(1200, 0.011),
            model_call(0, None),
        ],
    )

    lines = [x for x in capsys.readouterr().out.splitlines() if "AI calls" in x]
    assert lines == [
        "[ok] Since this window opened: 3 AI calls, 1 used the cache, about $0.03."
    ]


def test_the_made_up_model_call_is_what_the_engine_really_writes(tmp_path, monkeypatch):
    """Skipped where the engine's packages are not installed."""
    structlog = pytest.importorskip("structlog")
    router = pytest.importorskip("engine.routing.router")
    out = io.StringIO()
    log = structlog.wrap_logger(
        structlog.PrintLogger(out),
        processors=[
            structlog.processors.add_log_level,
            structlog.dev.ConsoleRenderer(colors=True),
        ],
    )
    monkeypatch.setattr(router.structlog, "get_logger", lambda: log)
    usage = SimpleNamespace(
        prompt_tokens=2000, completion_tokens=100, cache_read_input_tokens=1500
    )
    model_key = router.resolve_model_key("narrative_generation", "standard")
    router._log_model_call(
        task_type="narrative_generation",
        quality_tier="standard",
        route="primary",
        model_key=model_key,
        latency_ms=12,
        response=SimpleNamespace(usage=usage),
    )
    path = tmp_path / "engine.log"
    path.write_text(out.getvalue(), encoding="utf-8")

    cost = float(router.compute_cost(model_key, 2000, 100))
    assert host_game.model_call_totals(path, 0) == (1, 1, pytest.approx(cost))


# --- the window controls the game Try again made ----------------------------


def saved_game(tmp_path) -> dict[str, str]:
    return json.loads((tmp_path / ".host-game" / "game.json").read_text())


@pytest.mark.parametrize("typed", ["start", "move-on", "pause", "resume"])
def test_a_command_after_try_again_reaches_the_new_game(tmp_path, typed):
    server = FakeServer()
    host, said, _ = make_host(tmp_path, server)
    host.new_game()
    server.try_again("game-1")

    host.handle(typed)

    assert said[-1].startswith(f"[ok] {typed}")
    path = "round/move-on" if typed == "move-on" else typed
    assert server.paths()[-1] == f"/v1/sessions/game-2/{path}"
    assert saved_game(tmp_path) == {
        "session_id": "game-2",
        "refresh_token": "invented-refresh-token-game-2",
    }


def test_the_window_follows_more_than_one_try_again(tmp_path):
    server = FakeServer()
    host, said, _ = make_host(tmp_path, server)
    host.new_game()
    server.try_again("game-1")
    server.try_again("game-2")

    host.handle("move-on")

    assert said[-1].startswith("[ok] move-on")
    assert server.paths()[-1] == "/v1/sessions/game-3/round/move-on"


def test_continue_after_try_again_controls_the_new_game(tmp_path):
    server = launched_once(tmp_path)
    server.try_again("game-1", status="active")

    second, said, _ = make_host(tmp_path, server)
    second.continue_game()
    second.handle("move-on")

    assert said[-1].startswith("[ok] move-on")
    assert saved_game(tmp_path)["session_id"] == "game-2"


def test_end_typed_twice_after_try_again_ends_the_new_game(tmp_path):
    server = FakeServer()
    host, said, _ = make_host(tmp_path, server)
    host.new_game()
    server.try_again("game-1")

    host.handle("end")
    host.handle("end")

    assert server.paths()[-1] == "/v1/sessions/game-2/end"
    assert said[-1].startswith("[ok] end")


def test_a_sign_in_that_cannot_be_had_loses_nothing_and_says_so(tmp_path):
    server = FakeServer()
    host, said, _ = make_host(tmp_path, server)
    host.new_game()
    server.try_again("game-1")
    server.fail_on = "/retry/host-token"
    before = saved_game(tmp_path)

    host.handle("move-on")

    assert said[-1].startswith("[X] move-on did not work.")
    assert saved_game(tmp_path) == before
    assert not any(path.endswith("/move-on") for path in server.paths())
    server.fail_on = ""
    host.handle("move-on")
    assert said[-1].startswith("[ok] move-on")
    for secret in (*SECRETS, "invented-custom-token", "invented-id-token"):
        assert secret not in "\n".join(said)


def test_continue_that_cannot_sign_in_to_the_new_game_holds_no_game(tmp_path):
    server = launched_once(tmp_path)
    server.try_again("game-1", status="active")
    server.fail_on = "/retry/host-token"

    second, said, opened = make_host(tmp_path, server)
    second.continue_game()

    assert not opened and second.game.session_id is None
    assert said[-1].startswith("[X]")
