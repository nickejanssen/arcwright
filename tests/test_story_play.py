"""AW-468: one call opens any case as a game at a chosen round.

Everything here uses the committed invented case. No model is called, nothing
signs in, and the database is in memory.
"""

from __future__ import annotations

import asyncio
import json
import shutil
import urllib.request
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import httpx
import pytest
from sqlalchemy import select

from api.main import app
from api.routers.events import _get_or_create_session_state
from api.routers.mini_games import require_valid_participant
from api.tick_loop import _publisher_for
from engine.db.orm import Decision, MiniGameRun, MiniGameSubmission
from engine.mini_games.runtime import MiniGameRuntime
from engine.session import choices
from engine.session.phases import current_phase, tick, tick_active_sessions
from engine.session.service import SessionService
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


def test_the_reason_a_case_was_refused_reaches_the_caller(tmp_path: Path) -> None:
    ready = tmp_path / "ready.json"
    ready.write_text('{"refused": "The case fails the check"}', encoding="utf-8")
    ended = SimpleNamespace(poll=lambda: 2)  # the game process, after refusing

    with pytest.raises(story_play.StoryPlayError, match="fails the check"):
        story_play._wait_for_game(ended, ready)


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


async def test_the_key_in_the_phone_link_opens_your_seat(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv(story_play.SEAT_KEY_VARIABLE, "a" * 64)

    async with story_play.built_game(invented_case(tmp_path), 2) as game:
        async with game.factory() as db:
            seat = await SessionService().lobby_join(
                db,
                join_code=game.join_code,
                display_name=story_play.YOU,
                join_attempt_key="a" * 64,
            )

    assert seat.display_name == "The Writer"
    assert seat.participant_id not in [s.participant for s in game.robots.seats]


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
        # The seat's key travels only in the phone link. Any web page open in
        # the browser can read what this game serves.
        base, _, key = first["phone_url"].partition("/v1/story/phone#")
        assert len(key) == 64
        assert "joinLobby" in get(first["phone_url"])
        assert key not in get(first["phone_url"].partition("#")[0])
        assert key not in get(f"{base}/v1/story/seat")

        second = story_play.start(_with_brief(tmp_path, "Summary two"), 2)
        assert "Summary two" in opening_of(second)

        running = [story_play._game, story_play._screens]
    finally:
        story_play.stop()

    assert all(
        process is not None and process.poll() is not None for process in running
    )
    assert not any(port_busy(port) for port in ports)


async def test_a_phone_request_and_the_tick_never_wait_on_each_other(
    tmp_path: Path,
) -> None:
    """The tick takes the delivery lock and then the database. A request takes
    the database first. With two separate locks both would wait for ever."""
    async with story_play.built_game(invented_case(tmp_path), 2) as game:
        player = game.robots.seats[0].participant
        who = SimpleNamespace(claims=SimpleNamespace(player_id=player))
        async with game.factory() as db:
            state = await current_phase(db, game.session_id)
        assert state is not None

        holding = asyncio.Event()
        opened = 0

        @asynccontextmanager
        async def slow_factory() -> AsyncIterator[Any]:
            nonlocal opened
            opened += 1
            if opened == 2:  # the tick now holds the delivery lock
                holding.set()
                await asyncio.sleep(0.3)
            async with game.factory() as db:
                yield db

        app.dependency_overrides[require_valid_participant] = lambda: who
        try:
            async with httpx.AsyncClient(
                transport=httpx.ASGITransport(app=app), base_url="http://test"
            ) as phone:
                ticking = asyncio.create_task(
                    tick_active_sessions(
                        slow_factory,  # type: ignore[arg-type]
                        datetime.now(timezone.utc),
                        _publisher_for,
                    )
                )
                await holding.wait()
                asked = asyncio.create_task(
                    phone.post(
                        f"/v1/sessions/{game.session_id}/me/ready",
                        json={"phase_entry": state.entry},
                    )
                )
                ticked, reply = await asyncio.wait_for(
                    asyncio.gather(ticking, asked), timeout=10
                )
        finally:
            app.dependency_overrides.pop(require_valid_participant)

    assert ticked == 1
    assert reply.status_code in (200, 409), reply.text


@pytest.mark.parametrize("round_number", [1, 2, 3, 4])
async def test_robots_play_each_live_mini_game(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, round_number: int
) -> None:
    """One look a second, as in a real game. Every robot move must be one the
    engine takes, at the time it is made."""
    began = datetime.now(timezone.utc)
    clock = [began]
    monkeypatch.setattr(story_play, "now", lambda: clock[0])

    async with story_play.built_game(invented_case(tmp_path), round_number) as game:
        publish = _get_or_create_session_state(game.session_id)[0].publish
        seen: dict[str, Any] = {}
        run = None
        for _ in range(600):
            async with game.factory() as db:
                state = await current_phase(db, game.session_id)
                run = await db.scalar(
                    select(MiniGameRun)
                    .where(MiniGameRun.started_at >= began)
                    .order_by(MiniGameRun.started_at.desc())
                )
            assert state is not None
            if run is not None and run.status in ("completed", "timed_out"):
                break
            playing = state.phase == "mini_game" and not (
                state.briefing or state.result_run_id
            )
            clock[0] += timedelta(seconds=1 if playing else 10)
            await game.robots_look(seen)
            async with game.factory() as db:
                await tick(db, game.session_id, clock[0], publish)
                await db.commit()

        assert run is not None, "the round's mini-game never started"
        async with game.factory() as db:
            moves = (
                await db.scalars(
                    select(MiniGameSubmission).where(
                        MiniGameSubmission.run_id == run.run_id
                    )
                )
            ).all()
        board = MiniGameRuntime._mechanic_state(run)

    assert moves, "no robot made a move"
    assert [m.rejection_reason for m in moves if not m.is_accepted] == []
    if "wanted" not in board and "jam_until" not in board:
        return
    # A race: nobody before your head start is over.
    head_start = utc(run.started_at) + timedelta(seconds=story_play.RACE_HEAD_START)
    assert min(utc(m.submitted_at) for m in moves) >= head_start
    if "jam_until" in board:
        assert board["finish"], "no robot opened its lock"
