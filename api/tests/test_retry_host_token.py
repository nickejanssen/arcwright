"""The host's sign-in for the game Try again made (AW-444).

Only Firebase's signing and checking calls are replaced, so a token carries
exactly the claims the routes signed into it and every role and game check runs
for real. Made-up arc only.
"""

from __future__ import annotations

from collections.abc import AsyncIterator
from dataclasses import dataclass
from typing import Any
from uuid import UUID

import pytest
import pytest_asyncio
from firebase_admin import auth as firebase_auth
from httpx import ASGITransport, AsyncClient, Response
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from api import auth
from api.main import app
from api.routers import events, lobby, sessions
from engine.db import get_async_session
from engine.db.orm import Decision
from engine.db.testing import make_sqlite_session_factory
from engine.events.bus import SessionEventBus
from engine.events.fanout import SessionConnectionRegistry
from engine.session.closing import RESULT_DECISION
from engine.session.service import SessionService
from engine.tests.rounds_support import fixture_arc_registered, phased_arc


class SignIns:
    """Stands in for Firebase: a signed token maps back to its own claims."""

    def __init__(self) -> None:
        self.claims: dict[str, dict[str, Any]] = {}

    def create_custom_token(self, uid: str, claims: dict[str, Any]) -> bytes:
        token = f"token-{len(self.claims)}"
        self.claims[token] = {"uid": uid, **claims}
        return token.encode("utf-8")

    def decode(self, token: str) -> dict[str, Any]:
        return self.claims[token]


@dataclass
class Room:
    """One game made with the API key, with its host's sign-in and a player's."""

    id: str
    host: str
    player: str
    seat: str  # the player's join token


def bearer(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


class Api:
    def __init__(
        self,
        client: AsyncClient,
        factory: async_sessionmaker[AsyncSession],
        signed: SignIns,
    ) -> None:
        self.client = client
        self.factory = factory
        self.signed = signed
        self.arc_id = phased_arc().arc_id

    async def room(self) -> Room:
        made = await self.client.post(
            "/v1/sessions",
            headers={"X-Api-Key": "invented-key"},
            json={"arc_id": self.arc_id},
        )
        assert made.status_code == 201, made.text
        session_id = made.json()["session_id"]
        state = await self.client.get(f"/v1/sessions/{session_id}/lobby")
        joined = await self.client.post(
            "/v1/lobby-join",
            json={"name": "Ada", "join_code": state.json()["join_code"]},
        )
        assert joined.status_code == 201, joined.text
        return Room(
            session_id,
            made.json()["host_token"],
            joined.json()["player_token"],
            joined.json()["join_token"],
        )

    async def try_again(self, room: Room) -> str:
        """End the game unsolved, then tap Try again on the host's phone."""
        ended = await self.client.post(
            f"/v1/sessions/{room.id}/end", headers=bearer(room.host)
        )
        assert ended.status_code == 200, ended.text
        async with self.factory() as db, db.begin():
            db.add(
                Decision(
                    session_id=UUID(room.id),
                    decision_type=RESULT_DECISION,
                    context={},
                    outcome={"public": {"solution_sealed": True}},
                )
            )
        retried = await self.client.post(
            f"/v1/sessions/{room.id}/host/retry",
            headers=bearer(room.player),
            json={"join_token": room.seat, "join_attempt_key": "a" * 64},
        )
        assert retried.status_code == 200, retried.text
        return str(retried.json()["session_id"])

    async def host_token(self, session_id: str, headers: dict[str, str]) -> Response:
        return await self.client.post(
            f"/v1/sessions/{session_id}/retry/host-token", headers=headers
        )


@pytest_asyncio.fixture()
async def api(monkeypatch: pytest.MonkeyPatch) -> AsyncIterator[Api]:
    engine, factory = await make_sqlite_session_factory()
    arc = phased_arc()
    signed = SignIns()

    async def request_session() -> AsyncIterator[AsyncSession]:
        async with factory() as db:
            try:
                yield db
                await db.commit()
            except Exception:
                await db.rollback()
                raise

    overrides: dict[Any, Any] = app.dependency_overrides
    monkeypatch.setitem(overrides, get_async_session, request_session)
    monkeypatch.setattr(lobby, "_ensure_firebase_app", lambda: None)
    monkeypatch.setattr(sessions, "_ensure_firebase_app", lambda: None)
    monkeypatch.setattr(
        firebase_auth, "create_custom_token", signed.create_custom_token
    )
    monkeypatch.setattr(auth, "_decode_bearer", signed.decode)
    monkeypatch.setattr(lobby, "load_arc_definition", lambda _: arc)
    monkeypatch.setattr(events, "_buses", _Making(SessionEventBus))
    monkeypatch.setattr(events, "_registries", _Making(SessionConnectionRegistry))
    monkeypatch.setenv("ARCWRIGHT_API_KEY", "invented-key")
    try:
        with fixture_arc_registered(arc):
            async with AsyncClient(
                transport=ASGITransport(app=app), base_url="http://test"
            ) as client:
                yield Api(client, factory, signed)
    finally:
        await engine.dispose()


class _Making(dict[UUID, Any]):
    def __init__(self, make: Any) -> None:
        super().__init__()
        self._make = make

    def __missing__(self, key: UUID) -> Any:
        self[key] = self._make()
        return self[key]


@pytest.mark.asyncio
async def test_the_old_host_gets_a_sign_in_that_works_on_the_new_game(api: Api) -> None:
    room = await api.room()
    new = await api.try_again(room)

    given = await api.host_token(room.id, bearer(room.host))

    assert given.status_code == 200, given.text
    assert given.json()["session_id"] == new
    token = given.json()["host_token"]
    claims = api.signed.claims[token]
    assert claims["arcwright_role"] == "host"
    assert claims["arcwright_session_id"] == new
    async with api.factory() as db:
        successor = await SessionService().get_session(db, UUID(new))
    assert successor is not None
    assert claims["arcwright_player_id"] == str(successor.host_account_id)
    ended = await api.client.post(f"/v1/sessions/{new}/end", headers=bearer(token))
    assert ended.status_code == 200, ended.text


@pytest.mark.asyncio
async def test_the_new_sign_in_works_on_no_third_game(api: Api) -> None:
    room, other = await api.room(), await api.room()
    await api.try_again(room)
    token = (await api.host_token(room.id, bearer(room.host))).json()["host_token"]

    for session_id in (other.id, room.id):
        refused = await api.client.post(
            f"/v1/sessions/{session_id}/end", headers=bearer(token)
        )
        assert refused.status_code == 403, refused.text


@pytest.mark.asyncio
async def test_only_that_games_own_host_is_given_it(api: Api) -> None:
    room, other = await api.room(), await api.room()
    await api.try_again(room)
    display = api.signed.create_custom_token(
        "tv", {"arcwright_role": "display", "arcwright_session_id": room.id}
    ).decode()
    unbound = api.signed.create_custom_token("any", {"arcwright_role": "host"}).decode()
    before = len(api.signed.claims)

    for headers, status in (
        (bearer(room.player), 403),
        (bearer(display), 403),
        (bearer(other.host), 403),
        (bearer(unbound), 403),
        ({"X-Api-Key": "invented-key"}, 401),
        ({}, 401),
    ):
        refused = await api.host_token(room.id, headers)
        assert refused.status_code == status, (headers, refused.text)

    assert len(api.signed.claims) == before, "nothing was signed"


@pytest.mark.asyncio
async def test_a_game_nobody_tried_again_has_none_to_give(api: Api) -> None:
    room, replacement = await api.room(), await api.room()

    none = await api.host_token(room.id, bearer(room.host))
    assert (none.status_code, none.json()["detail"]) == (404, "No retry game")

    # The launcher's own "new" replaces a game too, but that is not Try again.
    replaced = await api.client.post(
        f"/v1/sessions/{room.id}/superseded-by",
        headers={"X-Api-Key": "invented-key"},
        json={"session_id": replacement.id},
    )
    assert replaced.status_code == 204, replaced.text
    assert (await api.host_token(room.id, bearer(room.host))).status_code == 404
