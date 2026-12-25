"""The site plan over HTTP (AW-399 M2): the menu's plan fields, the share route,
and the privacy rule that the shared screen never learns an unshared finding.

The room view is public and unsigned, so it is what the TV reads. It must carry
pin positions and, for findings a player chose to show the room, a label and a
drawing key; never a finding's text, and nothing at all for an unshared finding.
Made-up arc and case only.
"""

from __future__ import annotations

from collections.abc import AsyncIterator, Iterator
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from uuid import UUID, uuid4

import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker
from starlette.testclient import TestClient

from api.auth import (
    JwtClaims,
    optional_player_or_host_jwt,
    require_host_jwt,
    require_player_jwt,
    require_player_or_host_jwt,
)
from api.auth.seat import require_host_control, require_seated_or_host
from api.main import app
from engine.arc.models import ArcDefinition
from engine.case.authored import parse_authored_case
from engine.db import get_async_session
from engine.db.testing import make_sqlite_session_factory
from engine.session.phases import host_move_on, tick
from engine.session.service import SessionService
from engine.tests.rounds_support import phased_arc, timer_race_registry

CASE = (
    Path(__file__).resolve().parents[2]
    / "engine"
    / "tests"
    / "fixtures"
    / "authored_case"
    / "valid_case_with_plan.json"
)


def _now() -> datetime:
    return datetime.now(tz=timezone.utc)


class Who:
    def __init__(self) -> None:
        self.session_id: UUID = uuid4()
        self.player_id: UUID = uuid4()
        self.host_id: UUID = uuid4()


@pytest_asyncio.fixture()
async def db_factory() -> AsyncIterator[async_sessionmaker[AsyncSession]]:
    engine, factory = await make_sqlite_session_factory()
    try:
        yield factory
    finally:
        await engine.dispose()


@pytest.fixture()
def who() -> Who:
    return Who()


@pytest.fixture()
def client(
    db_factory: async_sessionmaker[AsyncSession],
    who: Who,
    monkeypatch: pytest.MonkeyPatch,
) -> Iterator[TestClient]:
    arc = phased_arc(case_path=CASE, public_progress=True)
    for target in (
        "engine.session.service.load_arc_definition",
        "engine.session.phases.load_arc_definition",
        "engine.session.choices.load_arc_definition",
        "engine.session.site_plan.load_arc_definition",
        "engine.session.room_view.load_arc_definition",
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

    def player() -> JwtClaims:
        return JwtClaims(
            uid="p", session_id=who.session_id, player_id=who.player_id, role="player"
        )

    def host() -> JwtClaims:
        return JwtClaims(
            uid="h", session_id=who.session_id, player_id=who.host_id, role="host"
        )

    app.dependency_overrides[require_player_jwt] = player
    app.dependency_overrides[require_player_or_host_jwt] = player
    app.dependency_overrides[require_host_jwt] = host
    app.dependency_overrides[require_host_control] = host
    app.dependency_overrides[require_seated_or_host] = host
    app.dependency_overrides[optional_player_or_host_jwt] = lambda: None
    app.dependency_overrides[get_async_session] = _override_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


async def seed_choices(
    factory: async_sessionmaker[AsyncSession], who: Who
) -> list[UUID]:
    arc: ArcDefinition = phased_arc(case_path=CASE, public_progress=True)
    svc = SessionService()
    async with factory() as db:
        created, _ = await svc.create_session(
            db, arc_id=arc.arc_id, host_account_id=uuid4()
        )
        ids: list[UUID] = []
        for _ in range(2):
            participant, _ = await svc.add_player(db, created.session_id)
            ids.append(participant.participant_id)
        await svc.start_session(db, created.session_id)
        await tick(db, created.session_id, _now())
        from engine.session.phases import current_phase

        for _ in range(40):
            state = await current_phase(db, created.session_id)
            assert state is not None
            if (state.beat_id, state.phase) == ("beat_one", "choices"):
                break
            await host_move_on(db, created.session_id, _now())
        await db.commit()
    who.session_id = created.session_id
    who.player_id = ids[0]
    return ids


def url(who: Who, path: str) -> str:
    return f"/v1/sessions/{who.session_id}{path}"


def choose(client: TestClient, who: Who, opportunity: str) -> dict[str, Any]:
    response = client.post(
        url(who, "/me/choices"),
        json={"choice_id": f"c-{uuid4()}", "opportunity_id": opportunity},
    )
    assert response.status_code == 200, response.text
    body: dict[str, Any] = response.json()
    return body


class TestMenuAndChoice:
    @pytest.mark.asyncio
    async def test_the_menu_carries_each_places_position_and_number(
        self, client: TestClient, db_factory: async_sessionmaker[AsyncSession], who: Who
    ) -> None:
        await seed_choices(db_factory, who)
        items = {
            i["opportunity_id"]: i
            for i in client.get(url(who, "/me/menu")).json()["items"]
        }
        shed = items["o_shed"]
        assert (shed["plan_x"], shed["plan_y"]) == (20, 30)
        assert isinstance(shed["plan_number"], int)
        assert items["o_porter"]["plan_x"] is None
        assert items["o_shed"]["found"] == []
        assert items["o_shed"]["visited_by_anyone"] is False
        menu = client.get(url(who, "/me/menu")).json()
        assert menu["plan_order"][0] == "s_shed"
        assert {
            place["subject_id"]: place["opens_round"] for place in menu["locked_places"]
        } == {"s_gate": 2, "s_bench": 2, "s_attic": 3, "s_cellar": 3}
        assert all(
            item["subject_id"] not in {"s_gate", "s_bench", "s_attic", "s_cellar"}
            for item in menu["items"]
        )

    @pytest.mark.asyncio
    async def test_a_choice_returns_found_objects_with_drawing_keys(
        self, client: TestClient, db_factory: async_sessionmaker[AsyncSession], who: Who
    ) -> None:
        await seed_choices(db_factory, who)
        body = choose(client, who, "o_shed")
        found = {f["concept_id"]: f["drawing"] for f in body["found"]}
        assert found["c_shed_key"] == "key"
        menu = {
            i["opportunity_id"]: i
            for i in client.get(url(who, "/me/menu")).json()["items"]
        }
        assert {f["concept_id"] for f in menu["o_shed"]["found"]} == set(found)

    @pytest.mark.asyncio
    async def test_holdings_carry_the_drawing_key(
        self, client: TestClient, db_factory: async_sessionmaker[AsyncSession], who: Who
    ) -> None:
        await seed_choices(db_factory, who)
        choose(client, who, "o_shed")
        held = {
            c["concept_id"]: c
            for c in client.get(url(who, "/me/holdings")).json()["concepts"]
        }
        assert held["c_shed_key"]["drawing"] == "key"


class TestShare:
    @pytest.mark.asyncio
    async def test_sharing_what_you_found_returns_it_and_repeating_is_harmless(
        self, client: TestClient, db_factory: async_sessionmaker[AsyncSession], who: Who
    ) -> None:
        await seed_choices(db_factory, who)
        choose(client, who, "o_shed")
        first = client.post(url(who, "/me/share"), json={"opportunity_id": "o_shed"})
        again = client.post(url(who, "/me/share"), json={"opportunity_id": "o_shed"})
        assert first.status_code == again.status_code == 200
        assert first.json() == again.json()
        assert first.json()["opportunity_id"] == "o_shed"
        assert any(f["drawing"] == "key" for f in first.json()["found"])

    @pytest.mark.asyncio
    async def test_you_cannot_share_what_you_have_not_found(
        self, client: TestClient, db_factory: async_sessionmaker[AsyncSession], who: Who
    ) -> None:
        await seed_choices(db_factory, who)
        response = client.post(url(who, "/me/share"), json={"opportunity_id": "o_shed"})
        assert response.status_code == 409
        assert response.json()["detail"]["code"] == "not_found_yet"


class TestTheRoomNeverLeaksAnUnsharedFinding:
    @pytest.mark.asyncio
    async def test_the_room_shows_the_pin_but_not_what_was_found(
        self, client: TestClient, db_factory: async_sessionmaker[AsyncSession], who: Who
    ) -> None:
        ids = await seed_choices(db_factory, who)
        choose(client, who, "o_shed")
        room = client.get(url(who, "/room"))
        assert room.status_code == 200
        plan = room.json()["plan"]
        shed = next(p for p in plan["places"] if p["subject_id"] == "s_shed")
        assert shed["visitors"] == [str(ids[0])]
        assert plan["cards"] == []
        assert plan["activity"] == [{"seq": 1, "kind": "first_find"}]
        assert plan["visit_revision"] == 1
        assert "visited_subjects" not in plan
        player = next(
            p for p in room.json()["players"] if p["participant_id"] == str(ids[0])
        )
        assert (
            player["budget"]
            == client.get(url(who, "/me/menu")).json()["remaining_budget"]
        )
        assert player["wins"] == 0
        menu = client.get(url(who, "/me/menu")).json()
        assert (
            next(item for item in menu["items"] if item["opportunity_id"] == "o_shed")[
                "visited_by_anyone"
            ]
            is True
        )
        case = parse_authored_case(
            __import__("json").loads(CASE.read_text(encoding="utf-8"))
        )
        for concept in case.concepts:
            assert concept.text not in room.text
        # The unshared object's label and drawing key are not on the screen.
        assert "Shed key" not in room.text
        assert '"key"' not in room.text

    @pytest.mark.asyncio
    async def test_the_room_says_where_each_agent_is_but_not_a_visit_off_the_map(
        self, client: TestClient, db_factory: async_sessionmaker[AsyncSession], who: Who
    ) -> None:
        ids = await seed_choices(db_factory, who)
        choose(client, who, "o_porter")
        room = client.get(url(who, "/room"))
        plan = room.json()["plan"]
        assert plan["whereabouts"] == [] and plan["activity"] == []
        assert all(p["visitors"] == [] for p in plan["places"])
        assert "s_porter" not in room.text
        choose(client, who, "o_shed")
        plan = client.get(url(who, "/room")).json()["plan"]
        assert plan["whereabouts"] == [
            {"seq": 1, "participant_id": str(ids[0]), "subject_id": "s_shed"}
        ]

    @pytest.mark.asyncio
    async def test_the_room_shows_a_shared_finding_by_label_and_drawing_only(
        self, client: TestClient, db_factory: async_sessionmaker[AsyncSession], who: Who
    ) -> None:
        await seed_choices(db_factory, who)
        choose(client, who, "o_shed")
        assert (
            client.post(
                url(who, "/me/share"), json={"opportunity_id": "o_shed"}
            ).status_code
            == 200
        )
        room = client.get(url(who, "/room"))
        plan = room.json()["plan"]
        (shared,) = plan["cards"]
        assert shared["subject_id"] == "s_shed" and shared["number"] == 1
        assert {f["drawing"] for f in shared["found"]} >= {"key"}
        assert "Shed key" in {f["label"] for f in shared["found"]}
        case = parse_authored_case(
            __import__("json").loads(CASE.read_text(encoding="utf-8"))
        )
        for concept in case.concepts:
            assert concept.text not in room.text

    @pytest.mark.asyncio
    async def test_one_players_unshared_finding_stays_off_the_room_when_another_shares(
        self, client: TestClient, db_factory: async_sessionmaker[AsyncSession], who: Who
    ) -> None:
        ids = await seed_choices(db_factory, who)
        choose(client, who, "o_shed")
        who.player_id = ids[1]
        choose(client, who, "o_shed")
        client.post(url(who, "/me/share"), json={"opportunity_id": "o_shed"})
        plan = client.get(url(who, "/room")).json()["plan"]
        shed = next(p for p in plan["places"] if p["subject_id"] == "s_shed")
        assert [c["participant_id"] for c in plan["cards"]] == [str(ids[1])]
        assert set(shed["visitors"]) == {str(ids[0]), str(ids[1])}

    @pytest.mark.asyncio
    async def test_a_find_shown_at_a_person_reaches_the_room_as_a_named_card(
        self, client: TestClient, db_factory: async_sessionmaker[AsyncSession], who: Who
    ) -> None:
        await seed_choices(db_factory, who)
        choose(client, who, "o_porter")
        shared = client.post(url(who, "/me/share"), json={"opportunity_id": "o_porter"})
        assert shared.status_code == 200
        room = client.get(url(who, "/room"))
        (card,) = room.json()["plan"]["cards"]
        assert card["subject_id"] == "s_porter" and card["number"] is None
        assert "figure" not in room.text
