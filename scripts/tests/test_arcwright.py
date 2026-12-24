import json
from pathlib import Path

import pytest

from scripts import arcwright


def write(root, name, data):
    path = root / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data), encoding="utf-8")


@pytest.fixture
def project(tmp_path):
    write(
        tmp_path,
        "config/games.json",
        {
            "schema_version": 1,
            "games": [
                {
                    "id": game,
                    "name": game.title(),
                    "folder": game,
                    "arcs": [f"{game}-arc"],
                    "mini_games": f"{game}/mini_games",
                }
                for game in ("garden", "island")
            ],
        },
    )
    write(
        tmp_path,
        "config/arcs.json",
        {
            "arcs": [
                {"id_prefix": f"{game}-arc", "path": f"{game}/game.arc.json"}
                for game in ("garden", "island")
            ]
        },
    )
    for game in ("garden", "island"):
        case = f"{game}/cases/local/demo.json"
        write(tmp_path, f"{game}/game.arc.json", {"case_file": case})
        write(tmp_path, case, "a private value outside the real project")
        write(tmp_path, f"{game}/mini_games/maze/manifest.json", {})
    write(tmp_path, "island/cases/local/extra.json", "also private")
    return tmp_path


@pytest.fixture
def cli(project, monkeypatch):
    calls = []

    def launch(root, script, args, *, as_json):
        calls.append((script, args, as_json))
        assert root == project
        return 0

    monkeypatch.setattr(arcwright, "launch", launch)
    monkeypatch.setattr(arcwright.sys.stdin, "isatty", lambda: False)
    return calls


@pytest.mark.parametrize(
    ("answers", "script", "args"),
    [
        (["1", "2", "1"], arcwright.HOST_SCRIPT, ["--arc", "island-arc"]),
        (["2", "2"], arcwright.MINIGAME_SCRIPT, ["play", "island/mini_games/maze"]),
    ],
)
def test_interactive_routes(project, cli, monkeypatch, capsys, answers, script, args):
    monkeypatch.setattr(arcwright.sys.stdin, "isatty", lambda: True)
    responses = iter(answers)
    monkeypatch.setattr("builtins.input", lambda _: next(responses))
    assert arcwright.main(["--root", str(project)]) == 0
    assert cli == [(script, args, False)]
    if script == arcwright.HOST_SCRIPT:
        assert "extra (not registered)" in capsys.readouterr().out


def test_checkout_root_resolves_the_working_directory(project, monkeypatch):
    alias = project / "config" / ".."
    monkeypatch.setattr(Path, "cwd", classmethod(lambda _: alias))
    assert arcwright.checkout_root(None) == project.resolve()


def test_flags_select_case_without_opening_case_files(project, cli, monkeypatch):
    original = Path.open

    def guarded_open(path, *args, **kwargs):
        assert "cases" not in path.parts
        return original(path, *args, **kwargs)

    monkeypatch.setattr(Path, "open", guarded_open)
    assert (
        arcwright.main(
            ["start", "--root", str(project), "--game", "island", "--case", "demo"]
        )
        == 0
    )
    assert cli == [(arcwright.HOST_SCRIPT, ["--arc", "island-arc"], False)]


def test_comparison_flag_is_forwarded_for_full_evening(project, cli):
    assert (
        arcwright.main(
            [
                "start",
                "--root",
                str(project),
                "--game",
                "island",
                "--case",
                "demo",
                "--compare",
                "3=steady-hands",
            ]
        )
        == 0
    )
    assert cli == [
        (
            arcwright.HOST_SCRIPT,
            ["--arc", "island-arc", "--compare", "3=steady-hands"],
            False,
        )
    ]


@pytest.mark.parametrize(
    ("args", "code", "hint"),
    [
        ([], 2, "--minigame"),
        (["--game", "island"], 2, "demo"),
        (["--game", "ocean", "--case", "demo"], 2, "garden, island"),
        (["--game", "island", "--case", "extra"], 2, "config/arcs.json"),
        (["--minigame", "maze"], 2, "garden/maze, island/maze"),
        (["--minigame", "island/maze"], 0, None),
        (["--unknown"], 2, "--help"),
    ],
)
def test_json_flags_and_errors(project, cli, capsys, args, code, hint):
    assert arcwright.main(["--root", str(project), "--json", *args]) == code
    result = json.loads(capsys.readouterr().out)
    assert result["schema_version"] == 1
    assert result["ok"] is (code == 0)
    if hint is not None:
        assert not cli
        assert hint in str(result["errors"])
    else:
        assert result["errors"] == []
        assert cli == [
            (arcwright.MINIGAME_SCRIPT, ["play", "island/mini_games/maze"], True)
        ]


def test_child_output_stays_off_json_stdout(project, capfd):
    script = project / arcwright.HOST_SCRIPT
    script.parent.mkdir()
    script.write_text(
        "print('launcher progress')\nraise SystemExit(4)\n", encoding="utf-8"
    )
    args = ["--root", str(project), "--json", "--game", "garden", "--case", "demo"]
    assert arcwright.main(args) == 4
    stdout, stderr = capfd.readouterr()
    assert json.loads(stdout)["errors"][0]["code"] == "launch_failed"
    assert "launcher progress" in stderr


def test_missing_checkout_is_setup_failure(tmp_path, capsys):
    assert arcwright.main(["--root", str(tmp_path), "--json"]) == 4
    assert json.loads(capsys.readouterr().out)["errors"][0]["code"] == "setup"


def test_minigame_port_flag_is_forwarded(project, cli):
    args = ["--root", str(project), "--minigame", "island/maze", "--port", "8766"]
    assert arcwright.main(args) == 0
    assert cli == [
        (
            arcwright.MINIGAME_SCRIPT,
            ["play", "island/mini_games/maze", "--port", "8766"],
            False,
        )
    ]


def test_minigame_play_reload_uses_the_existing_room(project, cli):
    assert (
        arcwright.main(
            ["minigame", "play", "island/maze", "--reload", "--root", str(project)]
        )
        == 0
    )
    assert cli == [
        (
            arcwright.MINIGAME_SCRIPT,
            ["play", "island/mini_games/maze", "--reload"],
            False,
        )
    ]


@pytest.mark.parametrize("extra", [["--reload"], ["--port", "8766"]])
def test_simulate_rejects_room_only_options(project, cli, capsys, extra):
    assert (
        arcwright.main(
            [
                "minigame",
                "play",
                "island/maze",
                "--simulate",
                "4",
                "--root",
                str(project),
                *extra,
            ]
        )
        == 2
    )
    assert not cli
    assert "omit --port and --reload" in capsys.readouterr().err


@pytest.mark.parametrize("port", ["0", "65536"])
def test_invalid_minigame_port_is_rejected(project, cli, capsys, port):
    args = ["--root", str(project), "--minigame", "island/maze", "--port", port]
    assert arcwright.main(args) == 2
    assert not cli
    assert "1 to 65535" in capsys.readouterr().err


def test_launcher_waits_for_clean_shutdown_after_ctrl_c(project, monkeypatch):
    script = project / arcwright.MINIGAME_SCRIPT
    script.parent.mkdir(parents=True)
    script.touch()

    class StoppingRoom:
        waits = 0

        def __enter__(self):
            return self

        def __exit__(self, *_):
            pass

        def wait(self):
            self.waits += 1
            if self.waits == 1:
                raise KeyboardInterrupt
            return 0

    room = StoppingRoom()
    monkeypatch.setattr(arcwright.subprocess, "Popen", lambda *_, **__: room)

    assert (
        arcwright.launch(
            project, arcwright.MINIGAME_SCRIPT, ["play", "maze"], as_json=False
        )
        == 0
    )
    assert room.waits == 2


@pytest.mark.parametrize("status", [0, 1])
def test_evening_takes_the_shared_options_and_passes_the_rest(
    monkeypatch, capsys, tmp_path, status
):
    seen = {}

    def launch(root, script, args, *, as_json):
        seen.update(root=root, script=script, args=args, as_json=as_json)
        return status

    monkeypatch.setattr(arcwright, "checkout_root", lambda root: root)
    monkeypatch.setattr(arcwright, "launch", launch)
    argv = ["--root", str(tmp_path), "evening", "--full", "--out", "r.md", "--json"]
    assert arcwright.main(argv) == status
    assert seen == {
        "root": tmp_path,
        "script": arcwright.EVENING_SCRIPT,
        "args": ["--full", "--out", "r.md"],
        "as_json": True,
    }
    assert json.loads(capsys.readouterr().out)["ok"] is (status == 0)
