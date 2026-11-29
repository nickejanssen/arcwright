import importlib.util
import json
from dataclasses import dataclass
from pathlib import Path
from types import SimpleNamespace
from uuid import UUID

import pytest

from engine.mini_games.authoring import LocalAuthoringWorkspace, ReadinessState

REPO_ROOT = Path(__file__).resolve().parents[2]
TOOL = (
    REPO_ROOT
    / "docs"
    / "skills"
    / "arcwright-minigame"
    / "scripts"
    / "minigame_tool.py"
)
SOURCE = Path(__file__).parent / "fixtures" / "browser_minigames" / "tmst-canary"
DESTINATION = "nightcap-couch-race-v1"

TOOL_SPEC = importlib.util.spec_from_file_location("arcwright_minigame_tool", TOOL)
assert TOOL_SPEC is not None and TOOL_SPEC.loader is not None
MINIGAME_TOOL = importlib.util.module_from_spec(TOOL_SPEC)
TOOL_SPEC.loader.exec_module(MINIGAME_TOOL)


@dataclass(frozen=True)
class ToolResult:
    returncode: int
    stdout: str
    stderr: str

    @property
    def json(self) -> dict:
        return json.loads(self.stdout)


@pytest.fixture
def run_tool(capsys: pytest.CaptureFixture[str]):
    def run(*args: str) -> ToolResult:
        try:
            returncode = MINIGAME_TOOL.main([*map(str, args)])
        except SystemExit as exc:
            returncode = int(exc.code)
        captured = capsys.readouterr()
        return ToolResult(
            returncode=returncode,
            stdout=captured.out,
            stderr=captured.err,
        )

    return run


def test_onboard_browser_defaults_to_managed_destination_first(run_tool, tmp_path):
    result = run_tool(
        "onboard-browser",
        SOURCE,
        "--destination",
        DESTINATION,
        "--workspace",
        tmp_path / "workspace",
        "--json",
    )

    assert result.returncode == 0
    assert result.json["hosting_preference"] == "managed"
    assert result.json["recommended_path"] == "destination_first"
    assert result.json["state_label"] == "Imported"
    assert result.json["state_explanation"]
    assert result.json["blockers"]
    assert result.json["next_action"]
    assert result.json["permission_prompt"]
    assert len(result.json["adaptation_alternatives"]) == 3


def test_generation_requires_explicit_permission(run_tool, tmp_path):
    result = run_tool(
        "onboard-browser",
        SOURCE,
        "--destination",
        DESTINATION,
        "--workspace",
        tmp_path / "workspace",
        "--non-interactive",
    )

    assert result.returncode == 2
    assert "generation permission required" in result.stderr
    assert "State: Imported" in result.stdout


def test_non_interactive_accepts_versioned_answers_and_persists_confirmations(
    run_tool,
    tmp_path,
):
    workspace = tmp_path / "workspace"
    answers = tmp_path / "answers.json"
    answers.write_text(
        json.dumps(
            {
                "schema_version": "1.0",
                "confirmations": {
                    "story_affordance": "A social opener that reveals player preferences.",
                    "participation_model": "All players answer one prompt privately.",
                    "result_meaning": "Answers are preview-only social context.",
                    "placement_authority": "The authored destination policy decides.",
                },
                "generation_permission": {
                    "approved_categories": ["code", "configuration"],
                    "denied_asset_refs": ["source/index.html"],
                    "remember_for_project": False,
                    "approved_by": "task-4-test",
                },
            }
        ),
        encoding="utf-8",
    )

    started = run_tool(
        "onboard-browser",
        SOURCE,
        "--destination",
        DESTINATION,
        "--workspace",
        workspace,
        "--non-interactive",
        "--answers",
        answers,
        "--json",
    )
    resumed = run_tool(
        "resume",
        started.json["session_id"],
        "--workspace",
        workspace,
        "--json",
    )

    assert started.returncode == 0
    assert started.json["state_label"] == "Imported"
    assert started.json["pending_questions"] == []
    assert started.json["generation_permission"]["approved_categories"] == [
        "code",
        "configuration",
    ]
    assert resumed.returncode == 0
    assert resumed.json == started.json


def test_non_interactive_rejects_missing_high_impact_confirmations(
    run_tool,
    tmp_path,
):
    answers = tmp_path / "answers.json"
    answers.write_text(
        json.dumps(
            {
                "schema_version": "1.0",
                "confirmations": {"story_affordance": "A social opener."},
                "generation_permission": {
                    "approved_categories": [],
                    "approved_by": "task-4-test",
                },
            }
        ),
        encoding="utf-8",
    )

    result = run_tool(
        "onboard-browser",
        SOURCE,
        "--destination",
        DESTINATION,
        "--workspace",
        tmp_path / "workspace",
        "--non-interactive",
        "--answers",
        answers,
    )

    assert result.returncode == 2
    assert "high-impact confirmations required" in result.stderr


def test_status_reports_saved_session_without_advancing_it(run_tool, tmp_path):
    workspace = tmp_path / "workspace"
    started = run_tool(
        "onboard-browser",
        SOURCE,
        "--destination",
        DESTINATION,
        "--workspace",
        workspace,
        "--json",
    )

    status = run_tool(
        "status",
        started.json["session_id"],
        "--workspace",
        workspace,
        "--json",
    )

    assert status.returncode == 0
    assert status.json == started.json
    assert "play_hint" not in status.json


def test_ready_onboarding_status_offers_the_phone_room(run_tool, tmp_path):
    workspace = tmp_path / "workspace"
    started = run_tool("onboard-browser", SOURCE, "--workspace", workspace, "--json")
    session_id = UUID(started.json["session_id"])
    store = LocalAuthoringWorkspace()
    session = store.load(session_id, workspace)
    store.save(
        session.model_copy(
            update={
                "state": ReadinessState.playtest_ready,
                "revision": session.revision + 1,
            }
        ),
        workspace,
    )

    status = run_tool("status", session_id, "--workspace", workspace, "--json")

    assert status.returncode == 0
    assert "play <package-folder> --check" in status.json["play_hint"]


def test_room_selects_another_port_only_for_the_default(monkeypatch, capsys):
    room = MINIGAME_TOOL._room()
    monkeypatch.setattr(room, "port_busy", lambda port: port in {8765, 8766})

    assert room.select_room_port(None) == 8767
    assert "8765 is in use" in capsys.readouterr().out
    assert room.select_room_port(8800) == 8800
    with pytest.raises(room.NotPlayable, match="port 8766 is busy"):
        room.select_room_port(8766)


def test_room_reports_when_automatic_ports_are_all_busy(monkeypatch):
    room = MINIGAME_TOOL._room()
    monkeypatch.setattr(room, "port_busy", lambda _: True)

    with pytest.raises(room.NotPlayable, match="8765 to 8774.*--port"):
        room.select_room_port(None)


@pytest.mark.parametrize(
    ("state", "label"),
    [
        (ReadinessState.imported, "Imported"),
        (ReadinessState.reusable, "Reusable"),
        (ReadinessState.playtest_ready, "Playtest-ready"),
        (ReadinessState.production_ready, "Production-ready"),
    ],
)
def test_progressive_states_use_plain_labels(run_tool, tmp_path, state, label):
    workspace_root = tmp_path / "workspace"
    started = run_tool(
        "onboard-browser",
        SOURCE,
        "--destination",
        DESTINATION,
        "--workspace",
        workspace_root,
        "--json",
    )
    session = LocalAuthoringWorkspace().load(
        UUID(started.json["session_id"]),
        workspace_root,
    )

    payload = MINIGAME_TOOL._session_payload(
        session.model_copy(update={"state": state})
    )

    assert payload["state_label"] == label


def test_resume_asks_and_saves_one_focused_question_at_a_time(
    run_tool,
    tmp_path,
    monkeypatch,
):
    workspace = tmp_path / "workspace"
    started = run_tool(
        "onboard-browser",
        SOURCE,
        "--destination",
        DESTINATION,
        "--workspace",
        workspace,
        "--json",
    )
    prompts: list[str] = []

    def answer_once(prompt: str) -> str:
        prompts.append(prompt)
        if len(prompts) == 1:
            return "A social opener."
        raise EOFError

    monkeypatch.setattr("builtins.input", answer_once)
    resumed = run_tool(
        "resume",
        started.json["session_id"],
        "--workspace",
        workspace,
    )
    status = run_tool(
        "status",
        started.json["session_id"],
        "--workspace",
        workspace,
        "--json",
    )

    assert resumed.returncode == 0
    assert prompts == [
        "What story purpose should this mini-game serve?\n> ",
        "How should players participate?\n> ",
    ]
    assert status.json["revision"] == started.json["revision"] + 1
    assert status.json["pending_questions"][0]["key"] == "participation_model"


def test_help_keeps_legacy_commands_and_lists_guided_commands(run_tool):
    result = run_tool("--help")

    assert result.returncode == 0
    for command in (
        "scaffold",
        "validate",
        "onboard-browser",
        "resume",
        "status",
        "playtest",
    ):
        assert command in result.stdout


def test_playtest_delegates_to_local_preview_harness(run_tool, tmp_path, monkeypatch):
    calls: list[list[str]] = []

    def fake_run(cmd, **kwargs):
        calls.append([str(item) for item in cmd])
        assert kwargs["cwd"] == REPO_ROOT / "nightcap-web"
        return SimpleNamespace(
            returncode=0,
            stdout=json.dumps(
                {
                    "authority": "NON_AUTHORITATIVE_PREVIEW",
                    "state_label": "Playtest-ready",
                    "production_consequence_applied": False,
                    "players": 4,
                    "replay_file": "nightcap-web/.mini-game-playtests/replay.json",
                    "evidence_file": "nightcap-web/.mini-game-playtests/evidence.json",
                }
            ),
            stderr="",
        )

    monkeypatch.setattr(MINIGAME_TOOL.subprocess, "run", fake_run)
    result = run_tool(
        "playtest",
        "--session",
        "session-tool-playtest",
        "--scenario",
        "happy-path",
        "--players",
        "4",
        "--out",
        tmp_path / "playtests",
        "--json",
    )

    assert result.returncode == 0
    payload = result.json
    assert payload["authority"] == "NON_AUTHORITATIVE_PREVIEW"
    assert payload["state_label"] == "Playtest-ready"
    assert payload["production_consequence_applied"] is False
    assert payload["players"] == 4
    assert str(payload["replay_file"]).endswith("replay.json")
    assert str(payload["evidence_file"]).endswith("evidence.json")
    assert calls
    assert "--session" in calls[0]
    assert "--json" in calls[0]
