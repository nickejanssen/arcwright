"""AW-468: one call opens any case as a game at a chosen round.

Everything here uses the committed invented case. No model is called, nothing
signs in, and the database is in memory.
"""

from __future__ import annotations

import json
import shutil
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

import pytest
from sqlalchemy import select

from api.routers.events import _get_or_create_session_state
from engine.db.orm import Decision
from engine.session import choices
from engine.session.phases import current_phase, tick
from scripts import story_play
from scripts.evening_driver import invented_case, utc
from scripts.host_net import port_busy


def _case(tmp_path: Path, **changes: Any) -> Path:
    path = invented_case(tmp_path)
    data = json.loads(path.read_text(encoding="utf-8"))
    data.update(changes)
    path.write_text(json.dumps(data), encoding="utf-8")
    return path


def _with_brief(tmp_path: Path, summary: str) -> Path:
    path = invented_case(tmp_path)
    data = json.loads(path.read_text(encoding="utf-8"))
    person = next(c for c in data["cast"] if c.get("nameable"))
    data["briefing"] = ["An invented opening line."]
    data["brief_page"] = {
        "summary": summary,
        "where": "Nowhere",
        "when": "Never",
        "people": [{"cast_id": person["cast_id"], "description": "x", "line": 0}],
    }
    path.write_text(json.dumps(data), encoding="utf-8")
    return path


async def test_a_case_that_fails_the_check_says_why(tmp_path: Path) -> None:
    path = _case(tmp_path, opening=["no_such_clue"])

    with pytest.raises(story_play.StoryPlayError) as refused:
        async with story_play.built_game(path, 1):
            pass

    assert "fails the check" in str(refused.value)
    assert "no_such_clue" in str(refused.value)


def test_a_missing_file_or_round_is_refused_before_anything_starts(
    tmp_path: Path,
) -> None:
    with pytest.raises(story_play.StoryPlayError, match="no case file"):
        story_play.start(tmp_path / "nothing.json")
    with pytest.raises(story_play.StoryPlayError, match="round from 1 to 4"):
        story_play.start(_case(tmp_path), 5)
    assert story_play._game is None and story_play._screens is None


def test_the_game_gets_no_database_address_or_model_key(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    env_file = tmp_path / ".env"
    env_file.write_text(
        "FIREBASE_PROJECT_ID=p\nFIREBASE_TOKEN_SIGNING_SERVICE_ACCOUNT=s\n"
        "FIREBASE_WEB_API_KEY=w\nSOME_MODEL_API_KEY=m\nPOSTGRES_HOST=h\n",
        encoding="utf-8",
    )
    monkeypatch.setenv(story_play.ENV_FILE_VARIABLE, str(env_file))
    monkeypatch.setenv("DATABASE_URL", "postgresql://a-real-game")
    monkeypatch.delenv("SOME_MODEL_API_KEY", raising=False)

    env = story_play._game_env()

    assert "DATABASE_URL" not in env
    assert "POSTGRES_HOST" not in env
    assert "SOME_MODEL_API_KEY" not in env
    assert env["VITE_FIREBASE_WEB_API_KEY"] == "w"


@pytest.mark.parametrize("round_number", [1, 3])
async def test_robots_play_up_to_the_chosen_round(
    tmp_path: Path, round_number: int
) -> None:
    async with story_play.built_game(invented_case(tmp_path), round_number) as game:
        async with game.factory() as db:
            state = await current_phase(db, game.session_id)
            looked = (
                await db.scalars(
                    select(Decision).where(
                        Decision.session_id == game.session_id,
                        Decision.decision_type == choices.CHOICE_DECISION,
                    )
                )
            ).all()

    assert state is not None
    assert (state.beat_id, state.phase) == (f"round_{round_number}", "scene")
    # Entered now, so the countdown on the screens is right.
    seconds_left = utc(state.deadline_at) - datetime.now(timezone.utc)
    assert timedelta(0) < seconds_left < timedelta(minutes=5)
    assert len(game.robots.seats) == 3  # your seat is left to you
    assert bool(looked) == (round_number > 1)


async def test_robots_carry_the_game_to_the_ending(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """You never touch your phone. Time is moved instead of waited for."""
    clock = [datetime.now(timezone.utc)]
    monkeypatch.setattr(story_play, "now", lambda: clock[0])

    async with story_play.built_game(invented_case(tmp_path), 3) as game:
        publish = _get_or_create_session_state(game.session_id)[0].publish
        seen: dict[str, Any] = {}
        phases_seen: set[tuple[str, str]] = set()
        for _ in range(1000):
            clock[0] += timedelta(seconds=10)
            await game.robots_look(seen)
            async with game.factory() as db:
                await tick(db, game.session_id, clock[0], publish)
                await db.commit()
                state = await current_phase(db, game.session_id)
            assert state is not None
            phases_seen.add((state.beat_id, state.phase))
            if state.status == "ended":
                break

    assert state.status == "ended"
    assert state.beat_id == "closing"
    assert sum(seat.choices["mini-game moves"] for seat in game.robots.seats) > 0
    assert ("finale", "commit") in phases_seen


@pytest.mark.skipif(
    shutil.which("node") is None or not story_play.VITE.is_file(),
    reason="the screen packages are not installed here",
)
def test_one_call_serves_the_case_and_stop_leaves_nothing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # Stand-in values: the screens open without signing anybody in.
    env_file = tmp_path / ".env"
    env_file.write_text(
        "FIREBASE_PROJECT_ID=p\nFIREBASE_TOKEN_SIGNING_SERVICE_ACCOUNT=s\n"
        "FIREBASE_WEB_API_KEY=w\n",
        encoding="utf-8",
    )
    monkeypatch.setenv(story_play.ENV_FILE_VARIABLE, str(env_file))

    def get(url: str) -> str:
        with urllib.request.urlopen(url, timeout=20) as response:
            return response.read().decode("utf-8")

    def opening_of(urls: dict) -> str:
        base, _, rest = urls["tv_url"].partition("/display/")
        return get(f"{base}/v1/sessions/{rest.split('?')[0]}/case-brief")

    try:
        first = story_play.start(_with_brief(tmp_path, "Summary one"), 2)
        ports = story_play._ports
        assert ports is not None
        assert not {8000, 5173}.intersection(ports)
        assert "Summary one" in opening_of(first)
        assert "joinLobby" in get(first["phone_url"])

        second = story_play.start(_with_brief(tmp_path, "Summary two"), 2)
        assert "Summary two" in opening_of(second)

        running = [story_play._game, story_play._screens]
    finally:
        story_play.stop()

    assert all(
        process is not None and process.poll() is not None for process in running
    )
    assert not any(port_busy(port) for port in ports)
