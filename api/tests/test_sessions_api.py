"""Integration tests for the session lifecycle REST API endpoints
(AW-217 + AW-220).

Exercises routes at the HTTP level via starlette.testclient.TestClient
against an in-memory SQLite-backed AsyncSession. The ``_session_service``
singleton is preserved (it is now stateless); the DB owns all state.

Firebase is mocked so tests run without GCP credentials.
"""

from __future__ import annotations

import asyncio
import json
import sqlite3
from collections.abc import AsyncIterator, Iterator, MutableMapping
from contextlib import closing
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path
from secrets import token_hex
from types import SimpleNamespace
from typing import Any
from unittest.mock import AsyncMock, patch
from uuid import UUID, uuid4

import pytest
import pytest_asyncio
from sqlalchemy import select
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from starlette.testclient import TestClient

from api.auth import (
    ApiCaller,
    FirebaseAccount,
    JwtClaims,
    require_api_key,
    require_api_key_or_host_jwt,
    require_firebase_account,
    require_host_jwt,
    require_player_or_host_jwt,
)
from api.auth.seat import require_host_control, require_seated_or_host
from api.main import app
from engine.db import get_async_session
from engine.db.orm import ArcBeatState, Base, Event, GenerationLog
from engine.db.orm import Session as OrmSession
from engine.db.testing import patch_metadata_for_sqlite
from engine.session.host_seat import current_host
from engine.session.models import SessionStatus
from engine.session.service import _session_service
from engine.tests.rounds_support import closing_arc

_FAKE_TOKEN = b"fake-firebase-custom-token"


patch_metadata_for_sqlite()


@pytest_asyncio.fixture()
async def db_factory() -> AsyncIterator[async_sessionmaker[AsyncSession]]:
    engine = create_async_engine("sqlite+aiosqlite:///:memory:", echo=False)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    factory = async_sessionmaker(engine, expire_on_commit=False)
    try:
        yield factory
    finally:
        await engine.dispose()


@pytest.fixture()
def client(
    db_factory: async_sessionmaker[AsyncSession],
) -> Iterator[TestClient]:
    """TestClient with auth dependencies overridden, Firebase mocked, DB shared."""

    async def _override_db() -> AsyncIterator[AsyncSession]:
        async with db_factory() as session:
            try:
                yield session
                await session.commit()
            except Exception:
                await session.rollback()
                raise

    with (
        patch("api.routers.sessions._ensure_firebase_app"),
        patch("api.routers.lobby._ensure_firebase_app"),
        patch("firebase_admin.auth.create_custom_token", return_value=_FAKE_TOKEN),
    ):
        app.dependency_overrides[require_api_key] = lambda: ApiCaller(
            api_key="test-key"
        )
        app.dependency_overrides[require_host_jwt] = lambda: JwtClaims(
            uid="host-uid", session_id=None, player_id=uuid4(), role="host"
        )
        app.dependency_overrides[require_host_control] = lambda: JwtClaims(
            uid="host-uid", session_id=None, player_id=uuid4(), role="host"
        )
        app.dependency_overrides[require_seated_or_host] = lambda: JwtClaims(
            uid="host-uid", session_id=None, player_id=uuid4(), role="host"
        )
        app.dependency_overrides[require_api_key_or_host_jwt] = lambda: ApiCaller(
            api_key="test-key"
        )
        app.dependency_overrides[require_firebase_account] = lambda: FirebaseAccount(
            uid="firebase-host-default", email="host@example.com"
        )
        app.dependency_overrides[get_async_session] = _override_db
        with TestClient(app) as c:
            yield c
        app.dependency_overrides.clear()


def _create_session(client: TestClient) -> UUID:
    resp = client.post("/v1/sessions", json={"arc_id": "nightcap-v1"})
    assert resp.status_code == 201, resp.text
    return UUID(resp.json()["session_id"])


class TestCreateSession:
    def test_returns_201_with_required_fields(self, client: TestClient) -> None:
        resp = client.post("/v1/sessions", json={"arc_id": "nightcap-v1"})

        assert resp.status_code == 201
        body = resp.json()
        assert "session_id" in body
        assert "host_token" in body
        assert "host_join_token" in body
        assert "join_url" in body

    def test_room_code_exhaustion_returns_clear_error(
        self, client: TestClient, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setattr(
            "engine.session.service._generate_join_code", lambda: "ABC123"
        )
        assert (
            client.post("/v1/sessions", json={"arc_id": "nightcap-v1"}).status_code
            == 201
        )
        reply = client.post("/v1/sessions", json={"arc_id": "nightcap-v1"})
        assert reply.status_code == 503
        assert (
            reply.json()["detail"]
            == "Unable to allocate a unique room code after 5 attempts"
        )

    def test_missing_arc_id_returns_422(self, client: TestClient) -> None:
        resp = client.post("/v1/sessions", json={})
        assert resp.status_code == 422

    def test_lobby_join_returns_player_token_for_device_session(
        self, client: TestClient
    ) -> None:
        created = client.post("/v1/sessions", json={"arc_id": "nightcap-couch-race-v1"})
        assert created.status_code == 201, created.text
        session_id = created.json()["session_id"]
        lobby = client.get(f"/v1/sessions/{session_id}/lobby")
        assert lobby.status_code == 200, lobby.text
        assert lobby.json()["current_beat_id"] == "pour"
        assert lobby.json()["is_terminal"] is False
        assert lobby.json()["min_players"] == 2

        join_code = lobby.json()["join_code"]
        with patch("firebase_admin.auth.create_custom_token") as create_token:
            create_token.return_value = _FAKE_TOKEN
            joined = client.post(
                "/v1/lobby-join",
                json={"name": "Smoke One", "join_code": join_code},
            )
            second = client.post(
                "/v1/lobby-join",
                json={"name": "Smoke Two", "join_code": join_code},
            )

        assert joined.status_code == 201, joined.text
        assert joined.json()["player_token"] == "fake-firebase-custom-token"
        first_participant_id = joined.json()["participant_id"]
        first_character_id = joined.json()["character_id"]
        second_character_id = second.json()["character_id"]
        create_token.assert_any_call(
            f"session:{session_id}:player:{first_participant_id}",
            {
                "arcwright_role": "player",
                "arcwright_session_id": session_id,
                "arcwright_player_id": first_participant_id,
            },
        )
        assert second.status_code == 201, second.text

        public_players = client.get(f"/v1/sessions/{session_id}/lobby").json()[
            "players"
        ]
        by_name = {
            player["display_name"]: player["character_id"] for player in public_players
        }
        assert by_name["Smoke One"] == first_character_id
        assert by_name["Smoke Two"] == second_character_id

        started = client.post(f"/v1/sessions/{session_id}/start")
        assert started.status_code == 200, started.text
        assert started.json()["status"] == "active"

        app.dependency_overrides[require_player_or_host_jwt] = lambda: JwtClaims(
            uid="player-uid",
            session_id=UUID(session_id),
            player_id=UUID(first_participant_id),
            role="player",
        )
        first_submitted = client.post(
            f"/v1/sessions/{session_id}/characters/{first_character_id}/input",
            json={"kind": "action", "content": "Inspect the scene."},
        )
        assert first_submitted.status_code == 201, first_submitted.text

        before_second_player = client.get(f"/v1/sessions/{session_id}/lobby")
        assert before_second_player.json()["current_beat_id"] == "pour"

        app.dependency_overrides[require_player_or_host_jwt] = lambda: JwtClaims(
            uid="second-player-uid",
            session_id=UUID(session_id),
            player_id=UUID(second.json()["participant_id"]),
            role="player",
        )
        second_submitted = client.post(
            f"/v1/sessions/{session_id}/characters/{second_character_id}/input",
            json={"kind": "action", "content": "Check the glasses."},
        )
        assert second_submitted.status_code == 201, second_submitted.text

        app.dependency_overrides[require_player_or_host_jwt] = lambda: JwtClaims(
            uid="player-uid",
            session_id=UUID(session_id),
            player_id=UUID(first_participant_id),
            role="player",
        )

        wrong_character = client.post(
            f"/v1/sessions/{session_id}/characters/{second_character_id}/input",
            json={"kind": "action", "content": "Impersonate another player."},
        )
        assert wrong_character.status_code == 403, wrong_character.text

        after_action = client.get(f"/v1/sessions/{session_id}/lobby")
        assert after_action.status_code == 200, after_action.text
        assert after_action.json()["current_beat_id"] == "scene"

    def test_lobby_reports_minimum_players_from_registered_arc(
        self, client: TestClient
    ) -> None:
        created = client.post("/v1/sessions", json={"arc_id": "nightcap-v1"})
        assert created.status_code == 201, created.text

        lobby = client.get(f"/v1/sessions/{created.json()['session_id']}/lobby")
        assert lobby.status_code == 200, lobby.text
        assert lobby.json()["min_players"] == 4


class TestCreateHostSession:
    """POST /v1/sessions/host — Firebase-account-authenticated host path."""

    def test_returns_201_with_required_fields(self, client: TestClient) -> None:
        resp = client.post("/v1/sessions/host", json={"arc_id": "nightcap-v1"})

        assert resp.status_code == 201, resp.text
        body = resp.json()
        assert "session_id" in body
        assert "host_token" in body
        assert "host_join_token" in body
        assert "join_url" in body

    def test_missing_authorization_header_returns_401(self, client: TestClient) -> None:
        del app.dependency_overrides[require_firebase_account]
        try:
            resp = client.post("/v1/sessions/host", json={"arc_id": "nightcap-v1"})
            assert resp.status_code == 401
        finally:
            app.dependency_overrides[require_firebase_account] = lambda: (
                FirebaseAccount(uid="firebase-host-default", email="host@example.com")
            )

    def test_reuses_stable_account_across_sessions(
        self,
        client: TestClient,
        db_factory: async_sessionmaker[AsyncSession],
    ) -> None:
        """Two sessions created by the same Firebase uid share one host_account_id."""
        app.dependency_overrides[require_firebase_account] = lambda: FirebaseAccount(
            uid="firebase-host-stable", email="host@example.com"
        )

        first = client.post("/v1/sessions/host", json={"arc_id": "nightcap-v1"})
        second = client.post("/v1/sessions/host", json={"arc_id": "nightcap-v1"})
        assert first.status_code == 201, first.text
        assert second.status_code == 201, second.text

        async def _load_host_account_ids() -> tuple[UUID, UUID]:
            async with db_factory() as db:
                first_orm = await db.get(OrmSession, UUID(first.json()["session_id"]))
                second_orm = await db.get(OrmSession, UUID(second.json()["session_id"]))
                assert first_orm is not None
                assert second_orm is not None
                return first_orm.host_account_id, second_orm.host_account_id

        import asyncio

        first_account_id, second_account_id = (
            asyncio.get_event_loop().run_until_complete(_load_host_account_ids())
        )
        assert first_account_id == second_account_id

    def test_distinct_firebase_uids_get_distinct_accounts(
        self,
        client: TestClient,
        db_factory: async_sessionmaker[AsyncSession],
    ) -> None:
        app.dependency_overrides[require_firebase_account] = lambda: FirebaseAccount(
            uid="firebase-host-a", email="a@example.com"
        )
        first = client.post("/v1/sessions/host", json={"arc_id": "nightcap-v1"})
        assert first.status_code == 201, first.text

        app.dependency_overrides[require_firebase_account] = lambda: FirebaseAccount(
            uid="firebase-host-b", email="b@example.com"
        )
        second = client.post("/v1/sessions/host", json={"arc_id": "nightcap-v1"})
        assert second.status_code == 201, second.text

        async def _load_host_account_ids() -> tuple[UUID, UUID]:
            async with db_factory() as db:
                first_orm = await db.get(OrmSession, UUID(first.json()["session_id"]))
                second_orm = await db.get(OrmSession, UUID(second.json()["session_id"]))
                assert first_orm is not None
                assert second_orm is not None
                return first_orm.host_account_id, second_orm.host_account_id

        import asyncio

        first_account_id, second_account_id = (
            asyncio.get_event_loop().run_until_complete(_load_host_account_ids())
        )
        assert first_account_id != second_account_id

    def test_host_token_session_claim_mismatch_is_rejected(
        self, client: TestClient
    ) -> None:
        """The session-scoped host_token from /sessions/host still enforces
        session matching — a token minted for session A cannot control
        session B, exactly like the developer-API-key-created path."""
        created = client.post("/v1/sessions/host", json={"arc_id": "nightcap-v1"})
        assert created.status_code == 201, created.text
        own_session_id = UUID(created.json()["session_id"])

        other_session_id = uuid4()
        app.dependency_overrides[require_host_jwt] = lambda: JwtClaims(
            uid="firebase-host-default",
            session_id=own_session_id,
            player_id=uuid4(),
            role="host",
        )
        app.dependency_overrides[require_host_control] = lambda: JwtClaims(
            uid="firebase-host-default",
            session_id=own_session_id,
            player_id=uuid4(),
            role="host",
        )
        app.dependency_overrides[require_seated_or_host] = lambda: JwtClaims(
            uid="firebase-host-default",
            session_id=own_session_id,
            player_id=uuid4(),
            role="host",
        )
        try:
            resp = client.post(f"/v1/sessions/{other_session_id}/start")
            assert resp.status_code == 403
        finally:
            app.dependency_overrides[require_host_jwt] = lambda: JwtClaims(
                uid="host-uid", session_id=None, player_id=uuid4(), role="host"
            )
            app.dependency_overrides[require_host_control] = lambda: JwtClaims(
                uid="host-uid", session_id=None, player_id=uuid4(), role="host"
            )
            app.dependency_overrides[require_seated_or_host] = lambda: JwtClaims(
                uid="host-uid", session_id=None, player_id=uuid4(), role="host"
            )


class TestGetSession:
    def test_known_session_returns_200(self, client: TestClient) -> None:
        session_id = _create_session(client)
        resp = client.get(f"/v1/sessions/{session_id}")

        assert resp.status_code == 200
        assert resp.json()["session_id"] == str(session_id)

    def test_known_session_reports_logged_cost(
        self,
        client: TestClient,
        db_factory: async_sessionmaker[AsyncSession],
    ) -> None:
        session_id = _create_session(client)

        async def _seed_generation_log() -> None:
            async with db_factory() as db:
                db.add(
                    GenerationLog(
                        session_id=session_id,
                        timestamp=datetime.now(tz=timezone.utc),
                        task_type="character_dialogue",
                        quality_tier="standard",
                        model_used="test-model",
                        latency_ms=120,
                        input_tokens=100,
                        output_tokens=40,
                        cost_usd=Decimal("0.125"),
                    )
                )
                await db.commit()

        import asyncio

        asyncio.get_event_loop().run_until_complete(_seed_generation_log())

        resp = client.get(f"/v1/sessions/{session_id}")

        assert resp.status_code == 200
        assert resp.json()["cost_consumed_usd"] == pytest.approx(0.125)

    def test_unknown_session_returns_404(self, client: TestClient) -> None:
        resp = client.get(f"/v1/sessions/{uuid4()}")
        assert resp.status_code == 404


class TestStartSession:
    def test_start_returns_active_status(self, client: TestClient) -> None:
        session_id = _create_session(client)
        resp = client.post(f"/v1/sessions/{session_id}/start")

        assert resp.status_code == 200
        assert resp.json()["status"] == "active"

    def test_unknown_session_returns_404(self, client: TestClient) -> None:
        resp = client.post(f"/v1/sessions/{uuid4()}/start")
        assert resp.status_code == 404

    def test_double_start_returns_409(self, client: TestClient) -> None:
        session_id = _create_session(client)
        client.post(f"/v1/sessions/{session_id}/start")
        resp = client.post(f"/v1/sessions/{session_id}/start")
        assert resp.status_code == 409

    def test_unsupported_alternate_opening_does_not_start_session(
        self, client: TestClient
    ) -> None:
        session_id = _create_session(client)
        resp = client.post(
            f"/v1/sessions/{session_id}/start", json={"alternate_opening": True}
        )
        assert resp.status_code == 409
        assert client.post(f"/v1/sessions/{session_id}/start").status_code == 200


class TestPauseResumeSession:
    def test_resume_emits_narrator_bridge_event(self, client: TestClient) -> None:
        """AW-221 AC1: resume publishes a narrator_bridge ContentEvent to the bus."""
        from unittest.mock import AsyncMock, MagicMock, patch

        from engine.events.bus import SessionEventBus
        from engine.events.models import AudienceTarget, ContentEvent, EventCategory

        session_id = _create_session(client)
        client.post(f"/v1/sessions/{session_id}/start")
        client.post(f"/v1/sessions/{session_id}/pause")

        mock_bus = MagicMock(spec=SessionEventBus)
        mock_bus.publish = AsyncMock()

        def _l2_allowed() -> MagicMock:
            msg = MagicMock()
            msg.content = (
                '{"blocked": false, "confidence": 0.05, "category": "permitted"}'
            )
            choice = MagicMock()
            choice.message = msg
            usage = MagicMock()
            usage.prompt_tokens = 10
            usage.completion_tokens = 5
            resp = MagicMock()
            resp.choices = [choice]
            resp.usage = usage
            return resp

        def _narrator_response() -> MagicMock:
            msg = MagicMock()
            msg.content = "The investigation continues."
            choice = MagicMock()
            choice.message = msg
            usage = MagicMock()
            usage.prompt_tokens = 80
            usage.completion_tokens = 30
            resp = MagicMock()
            resp.choices = [choice]
            resp.usage = usage
            return resp

        with (
            patch(
                "api.routers.sessions._get_or_create_session_state",
                return_value=(mock_bus, MagicMock()),
            ),
            patch(
                "engine.routing.router.litellm.acompletion",
                new_callable=AsyncMock,
            ) as mock_completion,
        ):
            mock_completion.side_effect = [_l2_allowed(), _narrator_response()]
            resp = client.post(f"/v1/sessions/{session_id}/resume")

        assert resp.status_code == 200
        mock_bus.publish.assert_awaited_once()
        published: ContentEvent = mock_bus.publish.call_args[0][0]
        assert published.event_type == "narrator_bridge"
        assert published.category == EventCategory.narrative
        assert published.target_audience == AudienceTarget.all

    def test_pause_returns_paused_status(self, client: TestClient) -> None:
        session_id = _create_session(client)
        client.post(f"/v1/sessions/{session_id}/start")
        resp = client.post(f"/v1/sessions/{session_id}/pause")

        assert resp.status_code == 200
        assert resp.json()["status"] == "paused"

    def test_resume_returns_active_status(self, client: TestClient) -> None:
        from unittest.mock import AsyncMock, MagicMock, patch

        from engine.events.bus import SessionEventBus

        session_id = _create_session(client)
        client.post(f"/v1/sessions/{session_id}/start")
        client.post(f"/v1/sessions/{session_id}/pause")

        mock_bus = MagicMock(spec=SessionEventBus)
        mock_bus.publish = AsyncMock()
        with (
            patch(
                "api.routers.sessions._get_or_create_session_state",
                return_value=(mock_bus, MagicMock()),
            ),
            patch(
                "api.routers.sessions.generate_narrator_bridge",
                new_callable=AsyncMock,
                return_value=MagicMock(),
            ),
        ):
            resp = client.post(f"/v1/sessions/{session_id}/resume")

        assert resp.status_code == 200
        assert resp.json()["status"] == "active"

    def test_pause_writes_snapshot_and_interruption_event(
        self,
        client: TestClient,
        db_factory: async_sessionmaker[AsyncSession],
    ) -> None:
        """AW-220 AC1 at the HTTP layer: pause persists arc_beat_states +
        session_interrupted event without any in-process state."""
        session_id = _create_session(client)
        client.post(f"/v1/sessions/{session_id}/start")
        resp = client.post(f"/v1/sessions/{session_id}/pause")
        assert resp.status_code == 200

        async def _read() -> tuple[int, int]:
            async with db_factory() as db:
                snaps = (
                    (
                        await db.execute(
                            select(ArcBeatState).where(
                                ArcBeatState.session_id == session_id
                            )
                        )
                    )
                    .scalars()
                    .all()
                )
                events = (
                    (
                        await db.execute(
                            select(Event).where(
                                Event.session_id == session_id,
                                Event.event_type == "session_interrupted",
                            )
                        )
                    )
                    .scalars()
                    .all()
                )
                return len(snaps), len(events)

        import asyncio

        snap_count, event_count = asyncio.get_event_loop().run_until_complete(_read())
        assert snap_count == 1
        assert event_count == 1

    def test_resume_via_http_restores_status_from_db_only(
        self,
        client: TestClient,
        db_factory: async_sessionmaker[AsyncSession],
    ) -> None:
        """AW-220 AC2 at the HTTP layer: resume reads status + beat from
        the DB (the service holds no in-process session state)."""
        from unittest.mock import AsyncMock, MagicMock, patch

        from engine.events.bus import SessionEventBus

        session_id = _create_session(client)
        client.post(f"/v1/sessions/{session_id}/start")

        async def _set_beat() -> None:
            async with db_factory() as db:
                orm = await db.get(OrmSession, session_id)
                assert orm is not None
                orm.current_beat_id = "dig"
                await db.commit()

        import asyncio

        asyncio.get_event_loop().run_until_complete(_set_beat())

        client.post(f"/v1/sessions/{session_id}/pause")

        mock_bus = MagicMock(spec=SessionEventBus)
        mock_bus.publish = AsyncMock()
        with (
            patch(
                "api.routers.sessions._get_or_create_session_state",
                return_value=(mock_bus, MagicMock()),
            ),
            patch(
                "api.routers.sessions.generate_narrator_bridge",
                new_callable=AsyncMock,
                return_value=MagicMock(),
            ),
        ):
            resp = client.post(f"/v1/sessions/{session_id}/resume")

        assert resp.status_code == 200
        body = resp.json()
        assert body["status"] == "active"
        assert body["current_beat_id"] == "dig"


class TestEndSession:
    def test_end_returns_completed_status(self, client: TestClient) -> None:
        session_id = _create_session(client)
        client.post(f"/v1/sessions/{session_id}/start")
        resp = client.post(f"/v1/sessions/{session_id}/end")

        assert resp.status_code == 200
        assert resp.json()["status"] == "completed"

    def test_unknown_session_returns_404(self, client: TestClient) -> None:
        resp = client.post(f"/v1/sessions/{uuid4()}/end")
        assert resp.status_code == 404

    def test_end_with_body_writes_completion_type_and_killer_flag(
        self,
        client: TestClient,
        db_factory: async_sessionmaker[AsyncSession],
    ) -> None:
        import asyncio

        session_id = _create_session(client)
        client.post(f"/v1/sessions/{session_id}/start")
        resp = client.post(
            f"/v1/sessions/{session_id}/end",
            json={"completion_type": "interrupted", "killer_identified": True},
        )
        assert resp.status_code == 200
        assert resp.json()["status"] == "completed"

        async def _check_event() -> None:
            async with db_factory() as db:
                result = await db.execute(
                    select(Event).where(
                        Event.session_id == session_id,
                        Event.event_type == "session_completed",
                    )
                )
                event = result.scalars().first()
                assert event is not None
                assert event.payload["completion_type"] == "interrupted"
                assert event.payload["killer_identified"] is True

        asyncio.get_event_loop().run_until_complete(_check_event())

    def test_end_with_invalid_completion_type_returns_422(
        self, client: TestClient
    ) -> None:
        session_id = _create_session(client)
        resp = client.post(
            f"/v1/sessions/{session_id}/end",
            json={"completion_type": "nonsense"},
        )
        assert resp.status_code == 422


class TestReplayIntent:
    def test_replay_intent_writes_event_without_ending_session(
        self,
        client: TestClient,
        db_factory: async_sessionmaker[AsyncSession],
    ) -> None:
        import asyncio

        session_id = _create_session(client)
        client.post(f"/v1/sessions/{session_id}/start")

        resp = client.post(
            f"/v1/sessions/{session_id}/replay-intent",
            json={
                "intent": "yes",
                "collection_method": "host_report",
            },
        )
        assert resp.status_code == 204

        active_resp = client.get(f"/v1/sessions/{session_id}")
        assert active_resp.status_code == 200
        assert active_resp.json()["status"] == "active"

        async def _event_counts() -> tuple[int, int]:
            async with db_factory() as db:
                replay_rows = (
                    (
                        await db.execute(
                            select(Event).where(
                                Event.session_id == session_id,
                                Event.event_type == "replay_intent",
                            )
                        )
                    )
                    .scalars()
                    .all()
                )
                completed_rows = (
                    (
                        await db.execute(
                            select(Event).where(
                                Event.session_id == session_id,
                                Event.event_type == "session_completed",
                            )
                        )
                    )
                    .scalars()
                    .all()
                )
                return len(replay_rows), len(completed_rows)

        replay_count, completed_count = asyncio.get_event_loop().run_until_complete(
            _event_counts()
        )
        assert replay_count == 1
        assert completed_count == 0

        end_resp = client.post(f"/v1/sessions/{session_id}/end")
        assert end_resp.status_code == 200

        replay_count, completed_count = asyncio.get_event_loop().run_until_complete(
            _event_counts()
        )
        assert replay_count == 1
        assert completed_count == 1


class TestAddPlayer:
    def test_returns_201_with_join_token(self, client: TestClient) -> None:
        session_id = _create_session(client)
        resp = client.post(f"/v1/sessions/{session_id}/players")

        assert resp.status_code == 201
        body = resp.json()
        assert "participant_id" in body
        assert "join_token" in body
        assert "join_url" in body

    def test_unknown_session_returns_404(self, client: TestClient) -> None:
        resp = client.post(f"/v1/sessions/{uuid4()}/players")
        assert resp.status_code == 404


class TestJoinSession:
    """Both GET (documented contract, docs/architecture/09-developer-api.md
    §9.2) and POST (what nightcap-web's Worker actually sends) must work —
    the endpoint is an idempotent lookup either way."""

    def test_valid_token_returns_player_token_via_post(
        self, client: TestClient
    ) -> None:
        session_id = _create_session(client)
        add = client.post(f"/v1/sessions/{session_id}/players")
        join_token = add.json()["join_token"]
        resp = client.post(f"/v1/sessions/{session_id}/join?token={join_token}")

        assert resp.status_code == 200
        assert "player_token" in resp.json()

    def test_valid_token_returns_player_token_via_get(self, client: TestClient) -> None:
        session_id = _create_session(client)
        add = client.post(f"/v1/sessions/{session_id}/players")
        join_token = add.json()["join_token"]
        resp = client.get(f"/v1/sessions/{session_id}/join?token={join_token}")

        assert resp.status_code == 200
        assert "player_token" in resp.json()

    def test_invalid_token_returns_403_via_post(self, client: TestClient) -> None:
        session_id = _create_session(client)
        resp = client.post(f"/v1/sessions/{session_id}/join?token=not-a-real-token")
        assert resp.status_code == 403

    def test_invalid_token_returns_403_via_get(self, client: TestClient) -> None:
        session_id = _create_session(client)
        resp = client.get(f"/v1/sessions/{session_id}/join?token=not-a-real-token")
        assert resp.status_code == 403


# Reference the singleton so test imports are checked even though state
# lives in the DB.
assert _session_service is not None
assert SessionStatus is not None


@pytest.mark.asyncio
async def test_lobby_replays_one_private_attempt_at_capacity_and_after_start(
    client: TestClient,
    db_factory: async_sessionmaker[AsyncSession],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    arc = closing_arc().model_copy(update={"max_players": 4})
    for target in (
        "engine.session.service.load_arc_definition",
        "api.routers.lobby.load_arc_definition",
    ):
        monkeypatch.setattr(target, lambda _: arc)
    async with db_factory() as db:
        created, _ = await _session_service.create_session(
            db, arc_id=arc.arc_id, host_account_id=uuid4()
        )
        await db.commit()
    session_id = created.session_id
    first_attempt = token_hex(32)
    params = {"name": "Ada", "join_code": created.join_code}

    with patch("firebase_admin.auth.create_custom_token") as mint:
        mint.side_effect = [b"first-exchange", b"retry-exchange"]
        first = client.post(
            "/v1/lobby-join", json={**params, "join_attempt_key": first_attempt}
        )
        replay = client.post(
            "/v1/lobby-join",
            json={**params, "name": "Edited", "join_attempt_key": first_attempt},
        )
    assert first.status_code == replay.status_code == 201
    assert first.json()["participant_id"] == replay.json()["participant_id"]
    assert first.json()["character_id"] == replay.json()["character_id"]
    assert replay.json()["display_name"] == "Ada"
    assert first.json()["player_token"] != replay.json()["player_token"]
    assert mint.call_args_list[0] == mint.call_args_list[1]
    participant_id = UUID(first.json()["participant_id"])
    async with db_factory() as db:
        assert await current_host(db, session_id) == participant_id
        session = await _session_service.get_session(db, session_id)
        assert session is not None and session.player_count == 1
        participants = await _session_service.list_participants(db, session_id)
        assert [
            p.participant_id for p in participants if p.surface_type == "player"
        ] == [participant_id]

    for name in ("Bo", "Cy", "Dee"):
        joined = client.post(
            "/v1/lobby-join",
            json={**params, "name": name, "join_attempt_key": token_hex(32)},
        )
        assert joined.status_code == 201
        assert joined.json()["participant_id"] != first.json()["participant_id"]
    full = client.post("/v1/lobby-join", json=params)
    assert full.status_code == 409
    assert full.json()["detail"]["code"] == "room_full"

    replay_params = {**params, "join_attempt_key": first_attempt}
    at_capacity = client.post("/v1/lobby-join", json=replay_params)
    assert at_capacity.status_code == 201
    assert at_capacity.json()["participant_id"] == first.json()["participant_id"]
    async with db_factory() as db:
        await _session_service.start_session(db, session_id)
        await db.commit()
    existing = client.post("/v1/lobby-join", json=replay_params)
    assert existing.status_code == 201
    assert existing.json()["participant_id"] == first.json()["participant_id"]
    late = client.post("/v1/lobby-join", json=params)
    assert late.status_code == 409
    assert late.json()["detail"]["code"] == "game_started"
    async with db_factory() as db:
        session = await _session_service.get_session(db, session_id)
        assert session is not None and session.player_count == 4
        assert await current_host(db, session_id) == participant_id
        await _session_service.end_session(db, session_id)
        await db.commit()
    finished = client.post("/v1/lobby-join", json=replay_params)
    assert finished.status_code == 409
    assert finished.json()["detail"]["code"] == "game_over"


class TestTypedNames:
    """AW-399: a typed name is checked before any screen can show it."""

    @pytest.mark.parametrize(
        "name, code",
        [
            ("Seventeen letters", "name_too_long"),
            ("www.example", "name_link"),
            ("   ", "name_empty"),
        ],
    )
    def test_a_refused_name_takes_no_seat(
        self, client: TestClient, name: str, code: str
    ) -> None:
        created = client.post("/v1/sessions", json={"arc_id": "nightcap-couch-race-v1"})
        session_id = created.json()["session_id"]
        join_code = client.get(f"/v1/sessions/{session_id}/lobby").json()["join_code"]
        refused = client.post(
            "/v1/lobby-join", json={"name": name, "join_code": join_code}
        )
        assert refused.status_code == 422
        assert refused.json()["detail"]["code"] == code
        lobby = client.get(f"/v1/sessions/{session_id}/lobby").json()
        assert lobby["player_count"] == 0

    def test_a_name_is_tidied_before_it_is_saved(self, client: TestClient) -> None:
        created = client.post("/v1/sessions", json={"arc_id": "nightcap-couch-race-v1"})
        session_id = created.json()["session_id"]
        join_code = client.get(f"/v1/sessions/{session_id}/lobby").json()["join_code"]
        with patch("firebase_admin.auth.create_custom_token") as create_token:
            create_token.return_value = _FAKE_TOKEN
            joined = client.post(
                "/v1/lobby-join", json={"name": "  Ada   B  ", "join_code": join_code}
            )
        assert joined.status_code == 201, joined.text
        assert joined.json()["display_name"] == "Ada B"

    def test_the_reply_never_falls_back_to_the_unchecked_name(
        self, client: TestClient
    ) -> None:
        """Only a name the engine checked and saved may be sent back."""
        unnamed = SimpleNamespace(
            participant_id=uuid4(),
            session_id=uuid4(),
            display_name=None,
            character_id=uuid4(),
            surface_type="mobile",
            join_token="invented-join-token",
        )
        with (
            patch(
                "api.routers.lobby._session_service.lobby_join",
                new=AsyncMock(return_value=unnamed),
            ),
            patch("api.routers.lobby._ensure_firebase_app"),
            patch("firebase_admin.auth.create_custom_token") as create_token,
        ):
            create_token.return_value = _FAKE_TOKEN
            joined = client.post(
                "/v1/lobby-join",
                json={"name": "raw typed text", "join_code": "ABCDEF"},
            )
        assert joined.status_code == 201, joined.text
        assert joined.json()["display_name"] == ""


class TestJoinAfterTheStart:
    """AW-331, spec 0095 M2: no new seat once the game has started."""

    def test_a_join_after_the_start_is_409_with_game_started(
        self, client: TestClient
    ) -> None:
        created = client.post("/v1/sessions", json={"arc_id": "nightcap-couch-race-v1"})
        session_id = created.json()["session_id"]
        join_code = client.get(f"/v1/sessions/{session_id}/lobby").json()["join_code"]
        with patch("firebase_admin.auth.create_custom_token") as create_token:
            create_token.return_value = _FAKE_TOKEN
            first = client.post(
                "/v1/lobby-join", json={"name": "One", "join_code": join_code}
            )
            assert first.status_code == 201, first.text
            started = client.post(f"/v1/sessions/{session_id}/start")
            assert started.status_code == 200, started.text
            late = client.post(
                "/v1/lobby-join", json={"name": "Late", "join_code": join_code}
            )
        assert late.status_code == 409
        assert late.json()["detail"]["code"] == "game_started"
        lobby = client.get(f"/v1/sessions/{session_id}/lobby").json()
        assert lobby["player_count"] == 1
        assert [p["display_name"] for p in lobby["players"]] == ["One"]

    def test_a_join_to_a_finished_game_is_409_with_game_over(
        self, client: TestClient
    ) -> None:
        created = client.post("/v1/sessions", json={"arc_id": "nightcap-couch-race-v1"})
        session_id = created.json()["session_id"]
        join_code = client.get(f"/v1/sessions/{session_id}/lobby").json()["join_code"]
        assert client.post(f"/v1/sessions/{session_id}/start").status_code == 200
        assert client.post(f"/v1/sessions/{session_id}/end").status_code == 200
        with patch("firebase_admin.auth.create_custom_token") as create_token:
            create_token.return_value = _FAKE_TOKEN
            late = client.post(
                "/v1/lobby-join", json={"name": "Late", "join_code": join_code}
            )
        assert late.status_code == 409
        assert late.json()["detail"]["code"] == "game_over"


# AW-401: a caller that reads straight after a create or a join must find the row.
# Since FastAPI 0.118 the code after a dependency's ``yield`` runs after the
# response has gone, so the route has to commit before it returns.


async def _rows_visible_as_the_response_leaves(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    path: str,
    body: dict[str, Any],
    query: str,
) -> tuple[int, list[tuple[Any, ...]]]:
    """POST ``body`` to ``path`` over raw ASGI with the real session dependency,
    and run ``query`` on a second connection at the moment the body is sent."""
    database = tmp_path / "commit.db"
    engine = create_async_engine(f"sqlite+aiosqlite:///{database.as_posix()}")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    factory = async_sessionmaker(engine, expire_on_commit=False)
    monkeypatch.setattr("engine.db.session.get_session_factory", lambda: factory)
    if path == "/v1/lobby-join":
        async with factory() as db:
            created, _ = await _session_service.create_session(
                db, arc_id="nightcap-couch-race-v1", host_account_id=uuid4()
            )
            await db.commit()
        body = {**body, "join_code": created.join_code}

    payload = json.dumps(body).encode()
    scope = {
        "type": "http",
        "asgi": {"version": "3.0"},
        "http_version": "1.1",
        "method": "POST",
        "scheme": "http",
        "path": path,
        "raw_path": path.encode(),
        "query_string": b"",
        "root_path": "",
        "headers": [
            (b"host", b"testserver"),
            (b"content-type", b"application/json"),
            (b"content-length", str(len(payload)).encode()),
        ],
        "client": ("127.0.0.1", 50000),
        "server": ("testserver", 80),
    }
    requests = [{"type": "http.request", "body": payload, "more_body": False}]
    finished = asyncio.Event()

    async def receive() -> dict[str, Any]:
        if requests:
            return requests.pop()
        await finished.wait()
        return {"type": "http.disconnect"}

    seen: dict[str, Any] = {}

    async def send(message: MutableMapping[str, Any]) -> None:
        if message["type"] == "http.response.start":
            seen["status"] = message["status"]
        elif message["type"] == "http.response.body" and "rows" not in seen:
            with closing(sqlite3.connect(database)) as other:
                seen["rows"] = other.execute(query).fetchall()
        if message["type"] == "http.response.body" and not message.get("more_body"):
            finished.set()

    app.dependency_overrides[require_api_key] = lambda: ApiCaller(api_key="test-key")
    try:
        with (
            patch("api.routers.sessions._ensure_firebase_app"),
            patch("api.routers.lobby._ensure_firebase_app"),
            patch("firebase_admin.auth.create_custom_token", return_value=_FAKE_TOKEN),
        ):
            await app(scope, receive, send)
    finally:
        app.dependency_overrides.clear()
        await engine.dispose()
    return seen["status"], seen["rows"]


@pytest.mark.asyncio
async def test_created_session_is_committed_before_the_response_is_sent(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    status, rows = await _rows_visible_as_the_response_leaves(
        tmp_path,
        monkeypatch,
        "/v1/sessions",
        {"arc_id": "nightcap-couch-race-v1"},
        "SELECT status FROM sessions",
    )
    assert status == 201
    assert rows == [("created",)]


@pytest.mark.asyncio
async def test_joined_seat_is_committed_before_the_response_is_sent(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    status, rows = await _rows_visible_as_the_response_leaves(
        tmp_path,
        monkeypatch,
        "/v1/lobby-join",
        {"name": "Ada"},
        "SELECT display_name FROM session_participants WHERE display_name IS NOT NULL",
    )
    assert status == 201
    assert rows == [("Ada",)]


class TestSupersededRooms:
    """AW-426: phones in a room that was replaced are told the new room's code."""

    ARC = "nightcap-couch-race-v1"

    def _room(self, client: TestClient, path: str = "/v1/sessions") -> tuple[str, str]:
        created = client.post(path, json={"arc_id": self.ARC})
        assert created.status_code == 201, created.text
        session_id = created.json()["session_id"]
        code = client.get(f"/v1/sessions/{session_id}/lobby").json()["join_code"]
        return session_id, code

    @staticmethod
    def _replace(
        client: TestClient, old: str, new: str, *, allow_running: bool = False
    ) -> Any:
        response = client.post(
            f"/v1/sessions/{old}/superseded-by",
            json={"session_id": new, "allow_running": allow_running},
        )
        return response

    @staticmethod
    def _lobby(client: TestClient, session_id: str) -> dict[str, Any]:
        body: dict[str, Any] = client.get(f"/v1/sessions/{session_id}/lobby").json()
        return body

    def test_a_superseded_room_reports_the_new_join_code(
        self, client: TestClient
    ) -> None:
        old, _ = self._room(client)
        new, new_code = self._room(client)
        before = self._lobby(client, old)
        assert before["successor_join_code"] is None

        replaced = self._replace(client, old, new)
        assert replaced.status_code == 204, replaced.text

        after = self._lobby(client, old)
        assert after == {
            **before,
            "status": "abandoned",
            "successor_join_code": new_code,
        }
        assert new not in json.dumps(after), "only the code is given out"
        assert self._lobby(client, new)["status"] == "created"

    def test_a_room_replaced_twice_points_at_the_newest(
        self, client: TestClient
    ) -> None:
        first, _ = self._room(client)
        second, _ = self._room(client)
        third, third_code = self._room(client)
        assert self._replace(client, first, second).status_code == 204
        assert self._replace(client, second, third).status_code == 204
        assert self._lobby(client, first)["successor_join_code"] == third_code

    def test_no_code_is_given_once_the_new_room_is_over(
        self, client: TestClient
    ) -> None:
        old, _ = self._room(client)
        new, _ = self._room(client)
        assert self._replace(client, old, new).status_code == 204
        assert client.post(f"/v1/sessions/{new}/end").status_code == 200
        assert self._lobby(client, old)["successor_join_code"] is None

    def test_a_finished_game_is_left_alone(self, client: TestClient) -> None:
        old, _ = self._room(client)
        new, _ = self._room(client)
        assert client.post(f"/v1/sessions/{old}/end").status_code == 200
        assert self._replace(client, old, new).status_code == 204
        after = self._lobby(client, old)
        assert after["status"] == "completed"
        assert after["successor_join_code"] is None

    def test_a_room_that_started_since_the_host_status_read_is_preserved(
        self, client: TestClient
    ) -> None:
        old, _ = self._room(client)
        assert client.get(f"/v1/sessions/{old}").json()["status"] == "created"
        new, _ = self._room(client)
        assert client.post(f"/v1/sessions/{old}/start").status_code == 200
        assert self._replace(client, old, new).status_code == 409
        after = self._lobby(client, old)
        assert after["status"] == "active"
        assert after["successor_join_code"] is None

    @pytest.mark.parametrize(
        ("started", "expected"), [(True, ["abandoned"]), (False, [])]
    )
    def test_only_a_game_that_started_is_logged_as_abandoned(
        self,
        client: TestClient,
        db_factory: async_sessionmaker[AsyncSession],
        started: bool,
        expected: list[str],
    ) -> None:
        old, _ = self._room(client)
        if started:
            assert client.post(f"/v1/sessions/{old}/start").status_code == 200
        new, _ = self._room(client)
        assert self._replace(client, old, new, allow_running=started).status_code == 204
        # A retry finds the room already closed and logs nothing more.
        assert self._replace(client, old, new).status_code == 204

        async def completion_types() -> list[str]:
            async with db_factory() as db:
                payloads: Any = await db.scalars(
                    select(Event.payload).where(
                        Event.session_id == UUID(old),
                        Event.event_type == "session_completed",
                    )
                )
                return [p["completion_type"] for p in payloads]

        logged = asyncio.get_event_loop().run_until_complete(completion_types())
        assert logged == expected

    def test_a_room_cannot_replace_itself_or_be_replaced_by_one_under_way(
        self, client: TestClient
    ) -> None:
        old, _ = self._room(client)
        running, _ = self._room(client)
        assert client.post(f"/v1/sessions/{running}/start").status_code == 200
        assert self._replace(client, old, old).status_code == 409
        assert self._replace(client, old, running).status_code == 409
        assert self._lobby(client, old)["status"] == "created"

    def test_an_unknown_room_is_404(self, client: TestClient) -> None:
        room, _ = self._room(client)
        assert self._replace(client, room, str(uuid4())).status_code == 404
        assert self._replace(client, str(uuid4()), room).status_code == 404
        assert self._lobby(client, room)["status"] == "created"

    def test_a_room_owned_by_a_signed_in_host_cannot_be_touched(
        self, client: TestClient
    ) -> None:
        mine, _ = self._room(client)
        theirs, _ = self._room(client, "/v1/sessions/host")
        assert self._replace(client, theirs, mine).status_code == 404
        assert self._replace(client, mine, theirs).status_code == 404
        for room in (mine, theirs):
            after = self._lobby(client, room)
            assert after["status"] == "created"
            assert after["successor_join_code"] is None


def test_supersede_needs_the_api_key(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    old = _create_session(client)
    new = _create_session(client)
    monkeypatch.setenv("ARCWRIGHT_API_KEY", "the-real-key")
    app.dependency_overrides.pop(require_api_key)
    path = f"/v1/sessions/{old}/superseded-by"
    body = {"session_id": str(new)}

    no_key = client.post(path, json=body)
    assert no_key.status_code in (401, 422)
    wrong = client.post(path, json=body, headers={"X-Api-Key": "guess"})
    assert wrong.status_code == 401
    host_phone = client.post(path, json=body, headers={"Authorization": "Bearer t"})
    assert host_phone.status_code in (401, 422)
    assert client.get(f"/v1/sessions/{old}/lobby").json()["status"] == "created"

    right = client.post(path, json=body, headers={"X-Api-Key": "the-real-key"})
    assert right.status_code == 204, right.text
