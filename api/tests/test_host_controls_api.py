"""Who may use which control (AW-331, spec 0095 Q1 and M6, D-133).

A seated player's sign-in may pause and resume. Only the host seat's sign-in
(or the session creator's host token) may start, end, move on, send mini-game
host commands and hand the role on. The seat check runs for real; only the
token's own verification is replaced. Made-up arc and case only.
"""

from __future__ import annotations

from collections.abc import AsyncIterator, Iterator
from datetime import datetime, timedelta, timezone
from unittest.mock import AsyncMock, patch
from uuid import UUID, uuid4

import pytest
import pytest_asyncio
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker
from starlette.testclient import TestClient

from api.auth import JwtClaims, require_player_jwt, require_player_or_host_jwt
from api.main import app
from api.tests.test_mini_games_api import _make_snapshot_dict
from engine.db import get_async_session
from engine.db.orm import MiniGameRun
from engine.db.orm import Session as OrmSession
from engine.db.testing import make_sqlite_session_factory
from engine.events.bus import SessionEventBus
from engine.narrator.bridge import generate_narrator_bridge
from engine.session.phases import current_phase, host_move_on, tick
from engine.session.service import SessionService
from engine.session.snapshots import load_current_snapshot
from engine.tests.rounds_support import closing_arc, timer_race_registry


def _now() -> datetime:
    return datetime.now(tz=timezone.utc)


class Signed:
    def __init__(self) -> None:
        self.session_id: UUID = uuid4()
        self.participant_id: UUID | None = None
        self.role: str = "player"

    def claims(self) -> JwtClaims:
        return JwtClaims(
            uid="u",
            session_id=self.session_id,
            player_id=self.participant_id,
            role=self.role,
        )


@pytest_asyncio.fixture()
async def db_factory() -> AsyncIterator[async_sessionmaker[AsyncSession]]:
    engine, factory = await make_sqlite_session_factory()
    try:
        yield factory
    finally:
        await engine.dispose()


@pytest.fixture()
def signed() -> Signed:
    return Signed()


@pytest.fixture()
def client(
    db_factory: async_sessionmaker[AsyncSession],
    signed: Signed,
    monkeypatch: pytest.MonkeyPatch,
) -> Iterator[TestClient]:
    arc = closing_arc()
    for target in (
        "engine.session.service.load_arc_definition",
        "engine.session.phases.load_arc_definition",
        "engine.session.choices.load_arc_definition",
        "engine.session.closing.load_arc_definition",
    ):
        monkeypatch.setattr(target, lambda _id, _arc=arc: _arc)
    monkeypatch.setattr(
        "engine.session.mini_game_phase.build_registry", timer_race_registry
    )

    async def _override_db() -> AsyncIterator[AsyncSession]:
        async with db_factory() as session:
            try:
                yield session
                await session.commit()
            except Exception:
                await session.rollback()
                raise

    app.dependency_overrides[require_player_jwt] = signed.claims
    app.dependency_overrides[require_player_or_host_jwt] = signed.claims
    app.dependency_overrides[get_async_session] = _override_db
    # Resuming asks the narrator for a bridge line; here it is a fixed stub.
    with (
        patch(
            "api.routers.sessions.generate_narrator_bridge",
            new=AsyncMock(side_effect=lambda *a, **k: _bridge(signed.session_id)),
        ),
        TestClient(app) as c,
    ):
        yield c
    app.dependency_overrides.clear()


def _bridge(session_id: UUID):  # type: ignore[no-untyped-def]
    from engine.events.models import (
        AudienceTarget,
        ContentEvent,
        EventCategory,
        PresentationHints,
    )

    return ContentEvent(
        session_id=session_id,
        timestamp=_now(),
        category=EventCategory.narrative,
        event_type="narrator_bridge",
        target_audience=AudienceTarget.all,
        payload={"text": "stub"},
        presentation_hints=PresentationHints(),
    )


async def seed(
    factory: async_sessionmaker[AsyncSession], signed: Signed, *, start: bool = True
) -> list[UUID]:
    """Three seated players; the first is the host seat. The sign-in speaks for
    the first player."""
    arc = closing_arc()
    svc = SessionService()
    async with factory() as db:
        created, _ = await svc.create_session(
            db, arc_id=arc.arc_id, host_account_id=uuid4()
        )
        ids = [
            (
                await svc.lobby_join(
                    db, join_code=str(created.join_code), display_name=name
                )
            ).participant_id
            for name in ("Ada", "Bo", "Cy")
        ]
        if start:
            await svc.start_session(db, created.session_id)
            await tick(db, created.session_id, _now())
        await db.commit()
    signed.session_id = created.session_id
    signed.participant_id = ids[0]
    return ids


def url(signed: Signed, path: str) -> str:
    return f"/v1/sessions/{signed.session_id}{path}"


async def tick_now(factory: async_sessionmaker[AsyncSession], session_id: UUID) -> None:
    """Enter the first phase of a started session, as the once-a-second loop does."""
    async with factory() as db:
        await tick(db, session_id, _now())
        await db.commit()


async def add_run(factory: async_sessionmaker[AsyncSession], session_id: UUID) -> UUID:
    """A real, active mini-game run row owned by ``session_id``."""
    run_id = uuid4()
    async with factory() as db:
        db.add(
            MiniGameRun(
                run_id=run_id,
                session_id=session_id,
                game_id="test-game",
                definition_version="0.1.0",
                definition_snapshot=_make_snapshot_dict(),
                status="active",
                revision=0,
                started_at=_now(),
                deadline=None,
                clue_unlock_record={},
            )
        )
        await db.commit()
    return run_id


async def run_status(factory: async_sessionmaker[AsyncSession], run_id: UUID) -> str:
    async with factory() as db:
        run = await db.get(MiniGameRun, run_id)
        assert run is not None
        return run.status


COMMANDS: list[tuple[str, dict[str, object], str]] = [
    ("cancel", {}, "cancelled"),
    ("resolve", {}, "completed"),
    (
        "release_fallback",
        {"clues": [{"clue_id": "c1", "variant": "full", "content": {"text": "x"}}]},
        "active",
    ),
]
SCORE = "engine.mini_games.plugins._match_3_clue_race.Match3ClueRacePlugin.score"


HOST_ONLY = ["/start", "/end", "/round/move-on", "/round/next-page"]


class TestAPlayerSignIn:
    @pytest.mark.asyncio
    async def test_a_seated_player_can_pause_and_resume(
        self,
        client: TestClient,
        db_factory: async_sessionmaker[AsyncSession],
        signed: Signed,
    ) -> None:
        ids = await seed(db_factory, signed)
        signed.participant_id = ids[1]
        paused = client.post(url(signed, "/pause"))
        assert paused.status_code == 200, paused.text
        assert paused.json()["status"] == "paused"
        room = client.get(url(signed, "/room")).json()
        assert room["paused"] is True and room["paused_by"] == "Bo"
        resumed = client.post(url(signed, "/resume"))
        assert resumed.status_code == 200, resumed.text
        assert resumed.json()["status"] == "active"
        assert client.get(url(signed, "/room")).json()["paused"] is False

    @pytest.mark.asyncio
    async def test_resume_commits_thawed_phase_and_run_when_generation_raises(
        self,
        client: TestClient,
        db_factory: async_sessionmaker[AsyncSession],
        signed: Signed,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        await seed(db_factory, signed)
        session_id = signed.session_id
        async with db_factory() as db:
            now = _now()
            for _ in range(12):
                phase = await current_phase(db, session_id)
                if phase is not None and phase.phase == "mini_game":
                    break
                await host_move_on(db, session_id, now)
            else:
                pytest.fail("fixture did not reach its mini-game")
            await SessionService().pause_session(
                db, session_id, now=now + timedelta(seconds=3)
            )
            snapshot = await load_current_snapshot(db, session_id=session_id)
            assert snapshot is not None
            paused = await current_phase(db, session_id)
            run = await db.scalar(
                select(MiniGameRun).where(MiniGameRun.session_id == session_id)
            )
            assert paused is not None and paused.remaining_seconds
            assert run is not None and run.pause_deadline_remaining_seconds
            entry, phase_seconds = paused.entry, paused.remaining_seconds
            run_id, run_seconds = run.run_id, run.pause_deadline_remaining_seconds
            await db.commit()

        monkeypatch.setattr(
            "api.routers.sessions.generate_narrator_bridge", generate_narrator_bridge
        )
        with (
            patch(
                "engine.narrator.bridge.generate",
                side_effect=RuntimeError("generator offline"),
            ) as generate,
            patch.object(SessionEventBus, "publish", new_callable=AsyncMock) as publish,
        ):
            before = _now()
            response = client.post(url(signed, "/resume"))
            after = _now()
        assert response.status_code == 200
        assert response.json()["status"] == "active"
        generate.assert_awaited_once()
        publish.assert_awaited_once()
        assert publish.await_args is not None
        event = publish.await_args.args[0]
        assert event.event_type == "narrator_bridge"
        assert event.payload == {"text": "Let's pick up where we left off."}

        async with db_factory() as db:
            room = await db.get(OrmSession, session_id)
            resumed = await current_phase(db, session_id)
            run = await db.get(MiniGameRun, run_id)
            assert room is not None and room.status == "active"
            assert resumed is not None and resumed.status == "running"
            assert resumed.entry == entry and resumed.deadline_at is not None
            assert (
                run is not None and run.status == "active" and run.deadline is not None
            )
            assert run.pause_deadline_remaining_seconds is None
            run_deadline = run.deadline.replace(tzinfo=timezone.utc)
            assert (
                before
                <= resumed.deadline_at - timedelta(seconds=phase_seconds)
                <= after
            )
            assert before <= run_deadline - timedelta(seconds=run_seconds) <= after

    @pytest.mark.asyncio
    @pytest.mark.parametrize("path", HOST_ONLY)
    async def test_a_plain_player_is_refused_on_each_host_control(
        self,
        client: TestClient,
        db_factory: async_sessionmaker[AsyncSession],
        signed: Signed,
        path: str,
    ) -> None:
        ids = await seed(db_factory, signed)
        signed.participant_id = ids[2]
        refused = client.post(url(signed, path))
        assert refused.status_code == 403
        if path == "/start":
            assert (
                client.post(
                    url(signed, path), json={"alternate_opening": True}
                ).status_code
                == 403
            )
        assert client.get(url(signed, "/room")).json()["phase"] == "scene"

    @pytest.mark.asyncio
    async def test_a_plain_player_is_refused_on_host_commands_and_hand_over(
        self,
        client: TestClient,
        db_factory: async_sessionmaker[AsyncSession],
        signed: Signed,
    ) -> None:
        ids = await seed(db_factory, signed)
        signed.participant_id = ids[2]
        commands = client.post(
            url(signed, f"/mini-games/{uuid4()}/host-commands"),
            json={"command": "cancel", "params": {}},
        )
        assert commands.status_code == 403
        handed = client.post(
            url(signed, "/host/hand-over"), json={"to_participant_id": str(ids[2])}
        )
        assert handed.status_code == 403

    @pytest.mark.asyncio
    async def test_a_player_who_is_not_seated_is_refused_even_on_pause(
        self,
        client: TestClient,
        db_factory: async_sessionmaker[AsyncSession],
        signed: Signed,
    ) -> None:
        await seed(db_factory, signed)
        signed.participant_id = uuid4()
        assert client.post(url(signed, "/pause")).status_code == 403

    @pytest.mark.asyncio
    async def test_a_display_token_is_refused_everywhere(
        self,
        client: TestClient,
        db_factory: async_sessionmaker[AsyncSession],
        signed: Signed,
    ) -> None:
        await seed(db_factory, signed)
        signed.role = "display"
        for path in ["/pause", "/resume", *HOST_ONLY]:
            assert client.post(url(signed, path)).status_code == 403, path
        assert (
            client.post(
                url(signed, "/start"), json={"alternate_opening": True}
            ).status_code
            == 403
        )

    @pytest.mark.asyncio
    async def test_a_token_for_another_session_is_refused(
        self,
        client: TestClient,
        db_factory: async_sessionmaker[AsyncSession],
        signed: Signed,
    ) -> None:
        await seed(db_factory, signed)
        real = signed.session_id
        signed.session_id = uuid4()
        for path in ["/pause", "/resume", *HOST_ONLY]:
            refused = client.post(f"/v1/sessions/{real}{path}")
            assert refused.status_code == 403, path


class TestTurningPages:
    @pytest.mark.asyncio
    async def test_the_host_seat_turns_a_page_that_the_room_then_reads(
        self,
        client: TestClient,
        db_factory: async_sessionmaker[AsyncSession],
        signed: Signed,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        monkeypatch.setattr("engine.session.phases._host_paced", lambda *_: True)
        ids = await seed(db_factory, signed)
        room = client.get(url(signed, "/room")).json()
        assert room["host_page"] == 0
        body = {"phase_entry": room["phase_entry"], "from_page": 0}

        signed.participant_id = ids[2]
        assert (
            client.post(url(signed, "/round/next-page"), json=body).status_code == 403
        )

        signed.participant_id = ids[0]
        turned = client.post(url(signed, "/round/next-page"), json=body)
        assert turned.status_code == 200, turned.text
        assert turned.json() == {"phase_entry": room["phase_entry"], "page": 1}
        again = client.post(url(signed, "/round/next-page"), json=body)
        assert again.json()["page"] == 1
        assert client.get(url(signed, "/room")).json()["host_page"] == 1
        bad = client.post(
            url(signed, "/round/next-page"), json={**body, "from_page": -1}
        )
        assert bad.status_code == 422

    @pytest.mark.asyncio
    async def test_a_timed_step_refuses_to_turn(
        self,
        client: TestClient,
        db_factory: async_sessionmaker[AsyncSession],
        signed: Signed,
    ) -> None:
        await seed(db_factory, signed)
        room = client.get(url(signed, "/room")).json()
        refused = client.post(
            url(signed, "/round/next-page"),
            json={"phase_entry": room["phase_entry"], "from_page": 0},
        )
        assert refused.status_code == 409
        assert refused.json()["detail"]["code"] == "phase_not_host_paced"


class TestTheHostSeat:
    @pytest.mark.asyncio
    async def test_the_host_seat_starts_the_game_and_moves_on(
        self,
        client: TestClient,
        db_factory: async_sessionmaker[AsyncSession],
        signed: Signed,
    ) -> None:
        await seed(db_factory, signed, start=False)
        started = client.post(url(signed, "/start"))
        assert started.status_code == 200, started.text
        assert started.json()["status"] == "active"
        await tick_now(db_factory, signed.session_id)
        before = client.get(url(signed, "/room")).json()["phase"]
        moved = client.post(url(signed, "/round/move-on"))
        assert moved.status_code == 200, moved.text
        assert moved.json()["phase"] != before

    @pytest.mark.asyncio
    async def test_the_host_seat_can_end_the_game(
        self,
        client: TestClient,
        db_factory: async_sessionmaker[AsyncSession],
        signed: Signed,
    ) -> None:
        await seed(db_factory, signed)
        ended = client.post(url(signed, "/end"))
        assert ended.status_code == 200, ended.text
        assert client.get(url(signed, "/room")).json()["over"] is True

    @pytest.mark.asyncio
    @pytest.mark.parametrize(("command", "params", "expected"), COMMANDS)
    async def test_the_host_seat_runs_each_host_command_on_its_own_run(
        self,
        client: TestClient,
        db_factory: async_sessionmaker[AsyncSession],
        signed: Signed,
        command: str,
        params: dict[str, object],
        expected: str,
    ) -> None:
        await seed(db_factory, signed)
        run_id = await add_run(db_factory, signed.session_id)
        with patch(SCORE, return_value={}):
            response = client.post(
                url(signed, f"/mini-games/{run_id}/host-commands"),
                json={"command": command, "params": params},
            )
        assert response.status_code == 200, response.text
        assert response.json()["run_id"] == str(run_id)
        assert response.json()["status"] == expected
        assert await run_status(db_factory, run_id) == expected


class TestWhoReleasedTheClues:
    @pytest.mark.asyncio
    @pytest.mark.parametrize("role", ["player", "host"])
    async def test_the_log_names_a_seat_or_an_account_honestly(
        self,
        client: TestClient,
        db_factory: async_sessionmaker[AsyncSession],
        signed: Signed,
        role: str,
    ) -> None:
        await seed(db_factory, signed)
        run_id = await add_run(db_factory, signed.session_id)
        caller = signed.participant_id
        if role == "host":
            signed.role = "host"
            caller = signed.participant_id = uuid4()
        response = client.post(
            url(signed, f"/mini-games/{run_id}/host-commands"),
            json={"command": "release_fallback", "params": COMMANDS[2][1]},
        )
        assert response.status_code == 200, response.text
        async with db_factory() as db:
            run = await db.get(MiniGameRun, run_id)
            assert run is not None
            entry = run.clue_unlock_record["overrides"][0]
        key, other = (
            ("host_participant_id", "host_account_id")
            if role == "player"
            else ("host_account_id", "host_participant_id")
        )
        assert entry[key] == str(caller)
        assert other not in entry


class TestAnotherSessionsRun:
    """The run id is checked against the path session: a host seat of one game
    can never command another game's run, even with its id."""

    @pytest.mark.asyncio
    @pytest.mark.parametrize(("command", "params", "expected"), COMMANDS)
    @pytest.mark.parametrize("role", ["player", "host"])
    async def test_a_run_of_another_session_is_404_and_untouched(
        self,
        client: TestClient,
        db_factory: async_sessionmaker[AsyncSession],
        signed: Signed,
        command: str,
        params: dict[str, object],
        expected: str,
        role: str,
    ) -> None:
        await seed(db_factory, signed)  # session A: the sign-in is its host seat
        mine = signed.session_id
        my_seat = signed.participant_id
        await seed(db_factory, signed)  # session B
        others_run = await add_run(db_factory, signed.session_id)
        signed.session_id = mine
        signed.participant_id = my_seat
        if role == "host":
            signed.role = "host"
            signed.participant_id = uuid4()
        with patch(SCORE, return_value={}):
            response = client.post(
                url(signed, f"/mini-games/{others_run}/host-commands"),
                json={"command": command, "params": params},
            )
        assert response.status_code == 404, response.text
        assert await run_status(db_factory, others_run) == "active"


class TestTheOperatorKey:
    @pytest.mark.asyncio
    async def test_the_session_creators_host_token_does_every_control(
        self,
        client: TestClient,
        db_factory: async_sessionmaker[AsyncSession],
        signed: Signed,
    ) -> None:
        await seed(db_factory, signed, start=False)
        signed.role = "host"
        signed.participant_id = uuid4()
        assert client.post(url(signed, "/start")).status_code == 200
        await tick_now(db_factory, signed.session_id)
        assert client.post(url(signed, "/pause")).status_code == 200
        assert client.post(url(signed, "/resume")).status_code == 200
        assert client.post(url(signed, "/round/move-on")).status_code == 200
        assert client.post(url(signed, "/end")).status_code == 200


class TestAfterAHandOver:
    @pytest.mark.asyncio
    async def test_the_menus_swap_at_once_without_a_new_sign_in(
        self,
        client: TestClient,
        db_factory: async_sessionmaker[AsyncSession],
        signed: Signed,
    ) -> None:
        ids = await seed(db_factory, signed)
        handed = client.post(
            url(signed, "/host/hand-over"), json={"to_participant_id": str(ids[1])}
        )
        assert handed.status_code == 200
        # The old host holds the same sign-in and is now a plain player.
        assert client.post(url(signed, "/round/move-on")).status_code == 403
        assert client.post(url(signed, "/pause")).status_code == 200
        client.post(url(signed, "/resume"))
        # The new host holds a sign-in minted before the hand-over.
        signed.participant_id = ids[1]
        assert client.post(url(signed, "/round/move-on")).status_code == 200
        back = client.post(
            url(signed, "/host/hand-over"), json={"to_participant_id": str(ids[0])}
        )
        assert back.status_code == 200
        assert client.post(url(signed, "/round/move-on")).status_code == 403
