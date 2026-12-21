"""The room view, seat, survey and hand-over routes (AW-331, spec 0095).

Each route's happy path, wrong role, wrong session and the privacy rule. The
rules are tested in ``engine/tests``; the handlers only call one engine
function. ``require_player_or_host_jwt`` and ``require_player_jwt`` are
overridden with whoever the test says is signed in; the host-seat check itself
runs for real. Made-up arc and case only.
"""

from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator, Iterator
from datetime import datetime, timezone
from pathlib import Path
from threading import Event
from uuid import UUID, uuid4

import pytest
import pytest_asyncio
from firebase_admin import auth as firebase_auth
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker
from starlette.testclient import TestClient

from api.auth import JwtClaims, require_player_jwt, require_player_or_host_jwt
from api.main import app
from engine.case.authored import AuthoredCase
from engine.db import get_async_session
from engine.db.testing import make_sqlite_session_factory
from engine.session import case_seating
from engine.session.models import Session, SessionParticipant
from engine.session.phases import tick
from engine.session.service import SessionService
from engine.tests.rounds_support import closing_arc, timer_race_registry


def _now() -> datetime:
    return datetime.now(tz=timezone.utc)


class Signed:
    """Who the overridden sign-in dependencies speak for."""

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
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


async def seed(
    factory: async_sessionmaker[AsyncSession],
    signed: Signed,
    *,
    names: tuple[str, ...] = ("Ada", "Bo", "Cy"),
    start: bool = True,
) -> list[UUID]:
    """A session with seated players (the first is the host seat). The sign-in
    speaks for the first player. Returns the participant IDs."""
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
            for name in names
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


class TestRoom:
    @pytest.mark.asyncio
    async def test_the_room_needs_no_sign_in_and_carries_the_public_facts(
        self,
        client: TestClient,
        db_factory: async_sessionmaker[AsyncSession],
        signed: Signed,
    ) -> None:
        ids = await seed(db_factory, signed)
        app.dependency_overrides.pop(require_player_or_host_jwt)
        app.dependency_overrides.pop(require_player_jwt)
        response = client.get(url(signed, "/room"))
        assert response.status_code == 200
        body = response.json()
        assert body["session_status"] == "active"
        assert body["phase"] and body["round_title"]
        assert body["paused"] is False and body["over"] is False
        assert {p["participant_id"] for p in body["players"]} == {str(i) for i in ids}
        hosts = [p for p in body["players"] if p["is_host"]]
        assert [h["participant_id"] for h in hosts] == [str(ids[0])]
        assert {"ready", "locked", "answered_survey"} <= set(body["players"][0])

    @pytest.mark.asyncio
    async def test_a_signed_in_caller_gets_the_same_answer(
        self,
        client: TestClient,
        db_factory: async_sessionmaker[AsyncSession],
        signed: Signed,
    ) -> None:
        await seed(db_factory, signed)
        signed_in = client.get(url(signed, "/room")).json()
        app.dependency_overrides.pop(require_player_or_host_jwt)
        app.dependency_overrides.pop(require_player_jwt)
        unsigned = client.get(url(signed, "/room")).json()
        # The clock moves between the two reads; everything else is identical.
        signed_in.pop("seconds_left")
        unsigned.pop("seconds_left")
        assert unsigned == signed_in

    @pytest.mark.asyncio
    async def test_an_unknown_session_is_404(self, client: TestClient) -> None:
        assert client.get(f"/v1/sessions/{uuid4()}/room").status_code == 404

    @pytest.mark.asyncio
    async def test_a_survey_answer_shows_only_as_yes_or_no(
        self,
        client: TestClient,
        db_factory: async_sessionmaker[AsyncSession],
        signed: Signed,
    ) -> None:
        ids = await seed(db_factory, signed)
        saved = client.put(
            url(signed, "/me/survey"),
            json={"answers": {"fun": 5}, "comment": "a secret opinion"},
        )
        assert saved.status_code == 200
        room = client.get(url(signed, "/room"))
        assert "secret opinion" not in room.text
        flags = {
            p["participant_id"]: p["answered_survey"] for p in room.json()["players"]
        }
        assert flags[str(ids[0])] is True
        assert list(flags.values()).count(True) == 1


class TestSeat:
    @pytest.mark.asyncio
    async def test_the_first_seat_is_host_and_the_others_are_players(
        self,
        client: TestClient,
        db_factory: async_sessionmaker[AsyncSession],
        signed: Signed,
    ) -> None:
        ids = await seed(db_factory, signed)
        first = client.get(url(signed, "/me/seat")).json()
        assert first == {
            "participant_id": str(ids[0]),
            "display_name": "Ada",
            "role": "host",
        }
        signed.participant_id = ids[1]
        second = client.get(url(signed, "/me/seat")).json()
        assert second["role"] == "player" and second["display_name"] == "Bo"

    @pytest.mark.asyncio
    async def test_someone_not_seated_here_is_403(
        self,
        client: TestClient,
        db_factory: async_sessionmaker[AsyncSession],
        signed: Signed,
    ) -> None:
        await seed(db_factory, signed)
        signed.participant_id = uuid4()
        assert client.get(url(signed, "/me/seat")).status_code == 403

    @pytest.mark.asyncio
    async def test_a_token_for_another_session_is_403(
        self,
        client: TestClient,
        db_factory: async_sessionmaker[AsyncSession],
        signed: Signed,
    ) -> None:
        await seed(db_factory, signed)
        real = signed.session_id
        signed.session_id = uuid4()
        assert client.get(f"/v1/sessions/{real}/me/seat").status_code == 403


class TestSurvey:
    @pytest.mark.asyncio
    async def test_save_read_and_replace(
        self,
        client: TestClient,
        db_factory: async_sessionmaker[AsyncSession],
        signed: Signed,
    ) -> None:
        await seed(db_factory, signed)
        assert client.get(url(signed, "/me/survey")).json() == {
            "answered": False,
            "answers": {},
            "comment": None,
        }
        first = client.put(url(signed, "/me/survey"), json={"answers": {"fun": 2}})
        assert first.status_code == 200 and first.json()["answered"] is True
        client.put(
            url(signed, "/me/survey"),
            json={"answers": {"fun": 5, "length": "long"}, "comment": "good"},
        )
        read = client.get(url(signed, "/me/survey")).json()
        assert read == {
            "answered": True,
            "answers": {"fun": 5, "length": "long"},
            "comment": "good",
        }

    @pytest.mark.asyncio
    async def test_nobody_else_can_read_it(
        self,
        client: TestClient,
        db_factory: async_sessionmaker[AsyncSession],
        signed: Signed,
    ) -> None:
        ids = await seed(db_factory, signed)
        client.put(url(signed, "/me/survey"), json={"answers": {"fun": 1}})
        signed.participant_id = ids[1]
        other = client.get(url(signed, "/me/survey")).json()
        assert other["answered"] is False and other["answers"] == {}

    @pytest.mark.asyncio
    async def test_a_bad_shape_is_422_and_a_stranger_is_403(
        self,
        client: TestClient,
        db_factory: async_sessionmaker[AsyncSession],
        signed: Signed,
    ) -> None:
        await seed(db_factory, signed)
        bad = client.put(url(signed, "/me/survey"), json={"answers": {"fun": 9}})
        assert bad.status_code == 422
        assert bad.json()["detail"]["code"] == "invalid_survey"
        signed.participant_id = uuid4()
        stranger = client.put(url(signed, "/me/survey"), json={"answers": {"fun": 3}})
        assert stranger.status_code == 403

    @pytest.mark.asyncio
    async def test_before_the_start_it_is_409(
        self,
        client: TestClient,
        db_factory: async_sessionmaker[AsyncSession],
        signed: Signed,
    ) -> None:
        await seed(db_factory, signed, start=False)
        early = client.put(url(signed, "/me/survey"), json={"answers": {"fun": 3}})
        assert early.status_code == 409
        assert early.json()["detail"]["code"] == "game_not_started"


class TestHandOver:
    @pytest.mark.asyncio
    async def test_the_host_seat_hands_the_role_on(
        self,
        client: TestClient,
        db_factory: async_sessionmaker[AsyncSession],
        signed: Signed,
    ) -> None:
        ids = await seed(db_factory, signed)
        done = client.post(
            url(signed, "/host/hand-over"), json={"to_participant_id": str(ids[1])}
        )
        assert done.status_code == 200
        assert done.json() == {"host_participant_id": str(ids[1])}
        assert client.get(url(signed, "/me/seat")).json()["role"] == "player"
        signed.participant_id = ids[1]
        assert client.get(url(signed, "/me/seat")).json()["role"] == "host"

    @pytest.mark.asyncio
    async def test_a_plain_player_cannot(
        self,
        client: TestClient,
        db_factory: async_sessionmaker[AsyncSession],
        signed: Signed,
    ) -> None:
        ids = await seed(db_factory, signed)
        signed.participant_id = ids[1]
        refused = client.post(
            url(signed, "/host/hand-over"), json={"to_participant_id": str(ids[1])}
        )
        assert refused.status_code == 403

    @pytest.mark.asyncio
    async def test_the_operator_host_token_can(
        self,
        client: TestClient,
        db_factory: async_sessionmaker[AsyncSession],
        signed: Signed,
    ) -> None:
        ids = await seed(db_factory, signed)
        signed.role = "host"
        signed.participant_id = uuid4()
        done = client.post(
            url(signed, "/host/hand-over"), json={"to_participant_id": str(ids[2])}
        )
        assert done.status_code == 200

    @pytest.mark.asyncio
    async def test_a_bad_target_is_refused_with_a_named_reason(
        self,
        client: TestClient,
        db_factory: async_sessionmaker[AsyncSession],
        signed: Signed,
    ) -> None:
        ids = await seed(db_factory, signed)
        same = client.post(
            url(signed, "/host/hand-over"), json={"to_participant_id": str(ids[0])}
        )
        assert same.status_code == 409
        assert same.json()["detail"]["code"] == "already_host"
        stranger = client.post(
            url(signed, "/host/hand-over"), json={"to_participant_id": str(uuid4())}
        )
        assert stranger.status_code == 403
        assert stranger.json()["detail"]["code"] == "not_a_participant"

    @pytest.mark.asyncio
    async def test_a_token_for_another_session_or_a_display_is_403(
        self,
        client: TestClient,
        db_factory: async_sessionmaker[AsyncSession],
        signed: Signed,
    ) -> None:
        ids = await seed(db_factory, signed)
        real = signed.session_id
        signed.session_id = uuid4()
        other = client.post(
            f"/v1/sessions/{real}/host/hand-over",
            json={"to_participant_id": str(ids[1])},
        )
        assert other.status_code == 403
        signed.session_id = real
        signed.role = "display"
        display = client.post(
            url(signed, "/host/hand-over"), json={"to_participant_id": str(ids[1])}
        )
        assert display.status_code == 403


@pytest.mark.asyncio
async def test_health_and_other_room_respond_during_two_starts(
    client: TestClient,
    db_factory: async_sessionmaker[AsyncSession],
    signed: Signed,
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    arc = closing_arc()
    assert arc.case_file
    path = tmp_path / "slow.json"
    path.write_bytes(Path(arc.case_file).read_bytes() + b"  ")
    arc = closing_arc(path)
    monkeypatch.setattr("engine.session.service.load_arc_definition", lambda _: arc)
    other = Signed()
    await seed(db_factory, other, start=False)
    await seed(db_factory, signed, start=False)
    signed.role = "host"
    entered, release = Event(), Event()
    original = case_seating._validate
    calls = 0

    def slow(inputs: case_seating._CaseInputs) -> AuthoredCase:
        nonlocal calls
        calls += 1
        entered.set()
        assert release.wait(10), "validation blocked the API"
        return original(inputs)

    monkeypatch.setattr(case_seating, "_validate", slow)
    start = asyncio.create_task(asyncio.to_thread(client.post, url(signed, "/start")))
    try:
        assert await asyncio.to_thread(entered.wait, 5)
        retry = asyncio.create_task(
            asyncio.to_thread(client.post, url(signed, "/start"))
        )
        assert (await asyncio.to_thread(client.get, "/health")).status_code == 200
        room = await asyncio.to_thread(client.get, url(other, "/room"))
        assert room.status_code == 200 and room.json()["session_status"] == "created"
        assert not start.done() and not retry.done()
    finally:
        release.set()
    first, second = await asyncio.gather(start, retry)
    assert first.status_code == 200 and second.status_code == 409
    assert calls == 1


@pytest.mark.parametrize("count", [2, 3, 4])
def test_retry_finished_sealed_room(
    client: TestClient,
    db_factory: async_sessionmaker[AsyncSession],
    signed: Signed,
    monkeypatch: pytest.MonkeyPatch,
    count: int,
) -> None:
    from concurrent.futures import ThreadPoolExecutor

    from api.routers import lobby
    from engine.db.orm import Decision, Fact, KnowledgeState
    from engine.session.closing import RESULT_DECISION, WINNER_DECISION

    monkeypatch.setattr(lobby, "_ensure_firebase_app", lambda: None)
    monkeypatch.setattr(
        firebase_auth, "create_custom_token", lambda *args: b"fresh-player-token"
    )
    arc = closing_arc().model_copy(update={"max_players": count})
    monkeypatch.setattr("engine.session.service.load_arc_definition", lambda _: arc)

    ids = asyncio.run(
        seed(db_factory, signed, names=("Ada", "Bo", "Cy", "Dee")[:count], start=False)
    )
    previous = signed.session_id
    svc = SessionService()

    async def read_tokens() -> dict[UUID, str]:
        async with db_factory() as db:
            return {
                p.participant_id: p.join_token
                for p in await svc.list_participants(db, previous)
            }

    tokens = asyncio.run(read_tokens())

    def body_for(participant_id: UUID) -> dict[str, str]:
        return {
            "join_token": tokens[participant_id],
            "join_attempt_key": f"{ids.index(participant_id) + 1:064x}",
        }

    assert (
        client.post(url(signed, "/host/retry"), json=body_for(ids[0])).status_code
        == 409
    )

    async def finish(
        session_id: UUID, sealed: bool, winner: UUID
    ) -> tuple[Session, dict[UUID, str]]:
        async with db_factory() as db:
            old = await svc.get_session(db, session_id)
            assert old is not None
            participants = await svc.list_participants(db, session_id)
            await svc.end_session(db, session_id)
            player = next(p for p in participants if p.participant_id == winner)
            fact = Fact(
                session_id=session_id,
                fact_type="invented",
                fact_content={"text": "PRIVATE_OLD_FACT"},
            )
            db.add(fact)
            await db.flush()
            db.add(
                KnowledgeState(
                    session_id=session_id,
                    character_id=player.character_id,
                    fact_id=fact.fact_id,
                )
            )
            db.add(
                Decision(
                    session_id=session_id,
                    decision_type=RESULT_DECISION,
                    context={},
                    outcome={
                        "public": {
                            "solution_sealed": sealed,
                            "answer": "DO_NOT_SEND",
                            "count": 3,
                            "winners": [{"participant_id": str(winner)}],
                        }
                    },
                )
            )
            db.add(
                Decision(
                    session_id=session_id,
                    decision_type=WINNER_DECISION,
                    context={},
                    outcome={"public": {"winners": [{"participant_id": str(winner)}]}},
                )
            )
            await db.commit()
            return old, {p.participant_id: p.join_token for p in participants}

    old, tokens = asyncio.run(finish(previous, True, ids[0]))
    signed.participant_id = ids[1]
    assert (
        client.post(url(signed, "/host/retry"), json=body_for(ids[1])).status_code
        == 403
    )
    signed.participant_id = ids[0]
    assert (
        client.post(url(signed, "/host/retry"), json=body_for(ids[1])).status_code
        == 403
    )
    with ThreadPoolExecutor(max_workers=2) as pool:
        first, second = list(
            pool.map(
                lambda _: client.post(
                    url(signed, "/host/retry"), json=body_for(ids[0])
                ),
                range(2),
            )
        )
    assert first.status_code == second.status_code == 200, first.text
    assert first.json()["session_id"] == second.json()["session_id"]
    assert first.json()["join_code"] == second.json()["join_code"] != old.join_code
    response = first if first.json()["claim"] else second
    claim = response.json()["claim"]
    assert claim is not None
    assert sum(reply.json()["claim"] is not None for reply in (first, second)) == 1
    assert set(response.json()) == {"available", "session_id", "join_code", "claim"}
    state = {
        key: response.json()[key] for key in ("available", "session_id", "join_code")
    }
    assert client.get(url(signed, "/me/retry")).json() == state
    assert client.post(url(signed, "/host/retry"), json=body_for(ids[0])).json() == {
        **state,
        "claim": None,
    }
    successor = UUID(response.json()["session_id"])

    async def read_new() -> tuple[Session, list[SessionParticipant]]:
        async with db_factory() as db:
            session = await svc.get_session(db, successor)
            assert session is not None
            people = await svc.list_participants(db, successor)
            return session, people

    session, people = asyncio.run(read_new())
    assert session.status.value == "created" and session.arc_id == old.arc_id
    assert len(people) == session.player_count == 1
    assert people[0].participant_id == UUID(claim["participant_id"])
    from engine.session import host_seat

    async def assert_host() -> None:
        async with db_factory() as db:
            assert await host_seat.current_host(db, successor) == UUID(
                claim["participant_id"]
            )

    asyncio.run(assert_host())
    assert (
        client.get(
            f"/v1/sessions/{successor}/join", params={"token": tokens[ids[0]]}
        ).status_code
        == 403
    )
    old_lobby = client.get(f"/v1/sessions/{previous}/lobby").json()
    assert old_lobby["retry_session_id"] == str(successor)
    assert old_lobby["successor_join_code"] == response.json()["join_code"]
    assert [p["display_name"] for p in old_lobby["players"]] == [
        "Ada",
        "Bo",
        "Cy",
        "Dee",
    ][:count]
    assert "DO_NOT_SEND" not in str(old_lobby)

    assert (
        client.post(
            f"/v1/sessions/{successor}/me/claim-seat", json=body_for(ids[0])
        ).status_code
        == 403
    )
    assert set(claim) == {
        "session_id",
        "participant_id",
        "character_id",
        "display_name",
        "join_token",
        "player_token",
    }
    assert claim["join_token"] != tokens[ids[0]] and claim["display_name"] == "Ada"
    assert (
        client.post(url(signed, "/me/claim-seat"), json=body_for(ids[0])).status_code
        == 409
    )
    assert (
        client.post(
            "/v1/lobby-join", json={"join_code": old.join_code, "name": "Late"}
        ).status_code
        == 409
    )
    claims = [claim]
    present = list(reversed(ids[1:2] if count == 3 else ids[1:]))
    # Reusing the host's attempt key must never map two old seats to one new seat.
    reused = {
        **body_for(present[0]),
        "join_attempt_key": body_for(ids[0])["join_attempt_key"],
    }
    assert client.post(url(signed, "/me/claim-seat"), json=reused).status_code == 409
    session, people = asyncio.run(read_new())
    assert len(people) == session.player_count == 1
    # Duplicate phone requests are refused even in flight.
    with ThreadPoolExecutor(max_workers=2) as pool:
        replies = list(
            pool.map(
                lambda _: client.post(
                    url(signed, "/me/claim-seat"), json=body_for(present[0])
                ),
                range(2),
            )
        )
    assert sorted(reply.status_code for reply in replies) == [200, 409]
    claims.append(next(reply.json() for reply in replies if reply.status_code == 200))
    for participant_id in present[1:]:
        reply = client.post(
            url(signed, "/me/claim-seat"), json=body_for(participant_id)
        )
        assert reply.status_code == 200, reply.text
        claims.append(reply.json())
    asyncio.run(assert_host())
    # The host is already seated before the successor is exposed, and a non-host
    # cannot start even if other phones claim earlier than its response arrives.
    signed.session_id = successor
    signed.participant_id = UUID(claims[1]["participant_id"])
    assert client.post(url(signed, "/start"), json={}).status_code == 403
    signed.session_id = previous
    signed.participant_id = ids[0]
    # Simulate losing a successful claim response in a full room: normal join
    # using the stored attempt key recovers exactly the same seat, not a new one.
    if len(claims) == count:
        assert (
            client.post(
                "/v1/lobby-join",
                json={"join_code": state["join_code"], "name": "Stranger"},
            ).status_code
            == 409
        )
    recovered = client.post(
        "/v1/lobby-join",
        json={
            "join_code": state["join_code"],
            "name": "Ada",
            "join_attempt_key": body_for(ids[0])["join_attempt_key"],
        },
    )
    assert recovered.status_code == 201, recovered.text
    assert recovered.json()["participant_id"] == claim["participant_id"]
    assert recovered.json()["join_token"] == claim["join_token"]
    recovered_other = client.post(
        "/v1/lobby-join",
        json={
            "join_code": state["join_code"],
            "name": claims[1]["display_name"],
            "join_attempt_key": body_for(present[0])["join_attempt_key"],
        },
    )
    assert recovered_other.status_code == 201, recovered_other.text
    assert recovered_other.json()["participant_id"] == claims[1]["participant_id"]
    new_lobby = client.get(f"/v1/sessions/{successor}/lobby").json()
    expected_names = [
        p["display_name"]
        for p in old_lobby["players"]
        if p["display_name"] in {c["display_name"] for c in claims}
    ]
    assert [p["display_name"] for p in new_lobby["players"]] == expected_names
    assert (
        next(p for p in new_lobby["players"] if p["display_name"] == "Ada")["title"]
        == "closest"
    )
    assert "DO_NOT_SEND" not in str(new_lobby)
    assert new_lobby["player_count"] == len(claims)
    assert all(c["join_token"] not in tokens.values() for c in claims)

    # The only new-session rows before Start are the room, characters, seats
    # and carried-seat/host events. There is no game state from the old room.
    async def assert_empty_game() -> None:
        from sqlalchemy import func, select

        from engine.db.orm import (
            Accusation,
            ArcBeatState,
            Claim,
            Decision,
            Fact,
            KnowledgeState,
            MiniGameRun,
        )

        async with db_factory() as db:
            for table in (
                Fact,
                KnowledgeState,
                MiniGameRun,
                Decision,
                Accusation,
                Claim,
                ArcBeatState,
            ):
                assert (
                    await db.scalar(
                        select(func.count())
                        .select_from(table)
                        .where(table.session_id == successor)
                    )
                    == 0
                )

    asyncio.run(assert_empty_game())
    signed.session_id = successor
    signed.participant_id = UUID(claim["participant_id"])
    asyncio.run(finish(successor, True, signed.participant_id))
    second_body = {"join_token": claim["join_token"], "join_attempt_key": "f" * 64}
    next_room = client.post(url(signed, "/host/retry"), json=second_body)
    assert next_room.status_code == 200, next_room.text
    assert next_room.json()["join_code"] not in (
        old.join_code,
        response.json()["join_code"],
    )
    next_claim = next_room.json()["claim"]
    assert next_claim is not None
    signed.session_id = UUID(next_room.json()["session_id"])
    signed.participant_id = UUID(next_claim["participant_id"])
    asyncio.run(finish(signed.session_id, False, signed.participant_id))
    assert client.get(url(signed, "/me/retry")).json()["available"] is False
    assert (
        client.post(
            url(signed, "/host/retry"),
            json={"join_token": next_claim["join_token"], "join_attempt_key": "a" * 64},
        ).status_code
        == 409
    )


@pytest.mark.asyncio
async def test_retry_readds_ai_count_without_human_ghost_seats(
    db_factory: async_sessionmaker[AsyncSession], monkeypatch: pytest.MonkeyPatch
) -> None:
    from engine.db.orm import Decision
    from engine.session.closing import RESULT_DECISION

    arc = closing_arc()
    monkeypatch.setattr("engine.session.service.load_arc_definition", lambda _: arc)
    service = SessionService()
    async with db_factory() as db:
        old, _ = await service.create_session(
            db, arc_id=arc.arc_id, host_account_id=uuid4()
        )
        assert old.join_code is not None
        host = await service.lobby_join(db, join_code=old.join_code, display_name="Ada")
        await service.lobby_join(db, join_code=old.join_code, display_name="Absent")
        await service.add_ai_character(db, old.session_id, max_seats=arc.max_players)
        await service.end_session(db, old.session_id)
        db.add(
            Decision(
                session_id=old.session_id,
                decision_type=RESULT_DECISION,
                context={},
                outcome={"public": {"solution_sealed": True}},
            )
        )
        await db.flush()
        new = await service.create_successor(db, old.session_id, host.participant_id)
        before = await service.list_participants(db, new.session_id)
        assert len(before) == 1 and before[0].is_ai_controlled
        assert new.player_count == 0
        claimed = await service.claim_carried_seat(db, old.session_id, host.join_token)
        assert claimed.join_token != host.join_token
        after = await service.list_participants(db, new.session_id)
        assert len(after) == 2 and sum(p.is_ai_controlled for p in after) == 1
        assert len(after) <= arc.max_players
