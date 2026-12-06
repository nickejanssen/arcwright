"""Conversations over HTTP (AW-399 M3): talking, asking, showing a finding, and
the privacy rule that the shared screen learns only who made which subject react.

The room view is public and unsigned, so it is what the TV reads. It must never
carry a question, an answer, a reaction line, a shrug, a finding's text or label,
or a hidden marker. Made-up arc and case only.
"""

from __future__ import annotations

import json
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
from engine.session.phases import current_phase, host_move_on, tick
from engine.session.service import SessionService
from engine.tests.rounds_support import phased_arc, timer_race_registry

CASE = (
    Path(__file__).resolve().parents[2]
    / "engine"
    / "tests"
    / "fixtures"
    / "authored_case"
    / "valid_case_with_conversation.json"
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
    arc = phased_arc(case_path=CASE)
    for target in (
        "engine.session.service.load_arc_definition",
        "engine.session.phases.load_arc_definition",
        "engine.session.choices.load_arc_definition",
        "engine.session.site_plan.load_arc_definition",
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
    arc: ArcDefinition = phased_arc(case_path=CASE)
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


def show(client: TestClient, who: Who, concept: str) -> Any:
    return client.post(
        url(who, "/me/conversation/show"),
        json={"subject_id": "s_porter", "concept_id": concept},
    )


def conversation(client: TestClient, who: Who) -> dict[str, Any]:
    response = client.get(url(who, "/me/conversation/s_porter"))
    assert response.status_code == 200, response.text
    body: dict[str, Any] = response.json()
    return body


class TestTheConversation:
    @pytest.mark.asyncio
    async def test_the_menu_opens_a_conversation_and_does_not_list_its_questions(
        self, client: TestClient, db_factory: async_sessionmaker[AsyncSession], who: Who
    ) -> None:
        await seed_choices(db_factory, who)
        items = {
            i["opportunity_id"]: i
            for i in client.get(url(who, "/me/menu")).json()["items"]
        }
        assert items["o_porter_talk"]["talks"] is True
        assert items["o_porter_talk"]["cost"] == 1
        assert not [i for i in items if i.startswith("q_")]
        assert items["o_shed"]["talks"] is False

    @pytest.mark.asyncio
    async def test_two_orders_of_questions_give_different_answers_over_http(
        self, client: TestClient, db_factory: async_sessionmaker[AsyncSession], who: Who
    ) -> None:
        ids = await seed_choices(db_factory, who)
        choose(client, who, "o_porter_talk")
        choose(client, who, "q_greet_warm")
        warm = choose(client, who, "q_night_warm")
        who.player_id = ids[1]
        choose(client, who, "o_porter_talk")
        choose(client, who, "q_night_cold")
        cold = conversation(client, who)
        assert "lantern burned" in warm["content"]
        assert warm["content"] not in [e["reply"] for e in cold["exchanges"]]
        assert [q["opportunity_id"] for q in cold["questions"]] == [
            "q_greet_cold",
            "q_ledger",
        ]

    @pytest.mark.asyncio
    async def test_a_catch_unlocks_the_fourth_question_and_a_shrug_does_not(
        self, client: TestClient, db_factory: async_sessionmaker[AsyncSession], who: Who
    ) -> None:
        ids = await seed_choices(db_factory, who)
        choose(client, who, "o_ledger")
        choose(client, who, "o_porter_talk")
        caught = show(client, who, "c_ledger")
        assert caught.status_code == 200
        assert caught.json()["caught"] is True
        assert "q_why" in {
            q["opportunity_id"] for q in conversation(client, who)["questions"]
        }
        who.player_id = ids[1]
        choose(client, who, "o_porter_talk")
        shrug = show(client, who, "c_open_a")
        assert shrug.status_code == 200 and shrug.json()["caught"] is False
        assert "q_why" not in {
            q["opportunity_id"] for q in conversation(client, who)["questions"]
        }

    @pytest.mark.asyncio
    async def test_a_second_show_in_one_conversation_is_refused(
        self, client: TestClient, db_factory: async_sessionmaker[AsyncSession], who: Who
    ) -> None:
        await seed_choices(db_factory, who)
        choose(client, who, "o_porter_talk")
        assert show(client, who, "c_open_a").status_code == 200
        again = show(client, who, "c_open_b")
        assert again.status_code == 409
        assert again.json()["detail"]["code"] == "already_shown"

    @pytest.mark.asyncio
    async def test_a_conversation_belongs_to_the_player_who_had_it(
        self, client: TestClient, db_factory: async_sessionmaker[AsyncSession], who: Who
    ) -> None:
        ids = await seed_choices(db_factory, who)
        choose(client, who, "o_porter_talk")
        choose(client, who, "q_ledger")
        who.player_id = ids[1]
        other = conversation(client, who)
        assert other["started"] is False
        assert other["exchanges"] == [] and other["greeting"] is None
        assert "Never touched it" not in json.dumps(other)

    @pytest.mark.asyncio
    async def test_a_subject_with_no_conversation_is_refused(
        self, client: TestClient, db_factory: async_sessionmaker[AsyncSession], who: Who
    ) -> None:
        await seed_choices(db_factory, who)
        response = client.get(url(who, "/me/conversation/s_shed"))
        assert response.status_code == 409
        assert response.json()["detail"]["code"] == "no_conversation"

    @pytest.mark.asyncio
    async def test_hidden_markers_are_in_no_phone_answer(
        self, client: TestClient, db_factory: async_sessionmaker[AsyncSession], who: Who
    ) -> None:
        await seed_choices(db_factory, who)
        texts = [
            json.dumps(choose(client, who, "o_porter_talk")),
            json.dumps(choose(client, who, "q_greet_warm")),
            client.get(url(who, "/me/menu")).text,
            client.get(url(who, "/me/holdings")).text,
            json.dumps(conversation(client, who)),
        ]
        for text in texts:
            assert "tk_" not in text

    @pytest.mark.asyncio
    async def test_showing_and_sharing_are_refused_outside_the_choices_phase(
        self, client: TestClient, db_factory: async_sessionmaker[AsyncSession], who: Who
    ) -> None:
        await seed_choices(db_factory, who)
        choose(client, who, "o_porter_talk")
        choose(client, who, "o_shed")
        async with db_factory() as db:
            await host_move_on(db, who.session_id, _now())
            await db.commit()
        refused = show(client, who, "c_open_a")
        assert refused.status_code == 409
        assert refused.json()["detail"]["code"] == "not_in_choices_phase"
        shared = client.post(url(who, "/me/share"), json={"opportunity_id": "o_shed"})
        assert shared.status_code == 409
        assert shared.json()["detail"]["code"] == "not_in_choices_phase"


class TestTheRoomNeverLearnsWhatWasSaid:
    @pytest.mark.asyncio
    async def test_the_room_names_who_made_whom_squirm_and_nothing_more(
        self, client: TestClient, db_factory: async_sessionmaker[AsyncSession], who: Who
    ) -> None:
        ids = await seed_choices(db_factory, who)
        choose(client, who, "o_ledger")
        choose(client, who, "o_porter_talk")
        choose(client, who, "q_ledger")
        choose(client, who, "q_greet_warm")
        assert show(client, who, "c_ledger").status_code == 200
        choose(client, who, "q_why")
        room = client.get(url(who, "/room"))
        assert room.status_code == 200
        (squirm,) = room.json()["plan"]["squirms"]
        assert squirm["participant_id"] == str(ids[0])
        assert squirm["subject_id"] == "s_porter"
        assert set(squirm) == {
            "seq",
            "participant_id",
            "subject_id",
            "subject_label",
            "subject_name",
        }

    @pytest.mark.asyncio
    async def test_the_room_holds_no_question_answer_reaction_shrug_or_marker(
        self, client: TestClient, db_factory: async_sessionmaker[AsyncSession], who: Who
    ) -> None:
        ids = await seed_choices(db_factory, who)
        choose(client, who, "o_ledger")
        choose(client, who, "o_porter_talk")
        choose(client, who, "q_greet_warm")
        choose(client, who, "q_night_warm")
        choose(client, who, "q_ledger")
        show(client, who, "c_ledger")
        choose(client, who, "q_why")
        who.player_id = ids[1]
        choose(client, who, "o_porter_talk")
        show(client, who, "c_open_a")
        room = client.get(url(who, "/room")).text
        case = parse_authored_case(json.loads(CASE.read_text(encoding="utf-8")))
        forbidden = [
            "colour of old paper",
            "goes back to his boots",
            "Never touched it",
            "I moved it",
            "lantern burned",
            "Ask about the ledger",
            "Ask where he was",
            "Ask about the weather",
            "tk_",
            "q_why",
            "q_ledger",
        ]
        for text in forbidden:
            assert text not in room, text
        for concept in case.concepts:
            assert concept.text not in room
            assert concept.label not in room
        (squirm,) = json.loads(room)["plan"]["squirms"]
        assert squirm["participant_id"] == str(ids[0])

    @pytest.mark.asyncio
    async def test_a_shrug_leaves_the_room_unchanged(
        self, client: TestClient, db_factory: async_sessionmaker[AsyncSession], who: Who
    ) -> None:
        await seed_choices(db_factory, who)
        choose(client, who, "o_porter_talk")
        before = client.get(url(who, "/room")).json()["plan"]
        show(client, who, "c_open_a")
        after = client.get(url(who, "/room")).json()["plan"]
        assert before == after and after["squirms"] == []
