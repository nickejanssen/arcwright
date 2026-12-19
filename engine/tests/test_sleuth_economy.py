"""Approved catch-up rules exercised through the real phase and choice ledger."""

from __future__ import annotations

import json
from collections.abc import AsyncIterator, Callable
from datetime import timedelta
from pathlib import Path

import pytest
import pytest_asyncio
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from engine.arc.models import ArcDefinition
from engine.db.orm import Decision
from engine.db.testing import make_sqlite_session_factory
from engine.events.models import AudienceTarget
from engine.knowledge.holdings import concepts_held
from engine.session.choices import (
    FREE_LOOK_BATCH,
    choose,
    grant_free_looks,
    remaining_budget,
)
from engine.session.mini_game_reward import REWARD_SOURCE
from engine.session.phases import current_phase, session_lock, tick
from engine.tests.mini_game_reward_support import (
    ranked_registry,
    reward_binding,
    runtime,
)
from engine.tests.rounds_support import (
    VALID_CASE,
    Recorder,
    at,
    phased_arc,
    reach_phase,
    round_phases,
    seat_session,
)


@pytest_asyncio.fixture
async def db() -> AsyncIterator[AsyncSession]:
    engine, factory = await make_sqlite_session_factory()
    try:
        async with factory() as session:
            yield session
    finally:
        await engine.dispose()


def catch_up_arc(tmp_path: Path) -> ArcDefinition:
    raw = json.loads(VALID_CASE.read_text(encoding="utf-8"))
    for opportunity in raw["opportunities"]:
        if opportunity["opportunity_id"] in {"o_shed", "o_attic", "o_cellar"}:
            opportunity["beats"].append("beat_two")
    attic = next(o for o in raw["opportunities"] if o["opportunity_id"] == "o_attic")
    raw["subjects"].append(
        {"subject_id": "s_room", "kind": "place", "label": "Spare room"}
    )
    raw["opportunities"].append(
        {**attic, "opportunity_id": "o_room", "subject_id": "s_room"}
    )
    path = tmp_path / "case.json"
    path.write_text(json.dumps(raw), encoding="utf-8")
    arc = phased_arc(case_path=path)
    return arc.model_copy(
        update={
            "choice_config": arc.choice_config.model_copy(
                update={"free_look_beats": ["beat_two", "beat_three"]}
            )
        }
    )


@pytest.mark.asyncio
@pytest.mark.parametrize("leader", [True, False])
async def test_free_look_is_random_unsearched_private_and_once_per_hunt(
    db: AsyncSession,
    registered: Callable[[ArcDefinition], None],
    no_model_calls: None,
    tmp_path: Path,
    leader: bool,
) -> None:
    arc = catch_up_arc(tmp_path)
    registered(arc)
    seated = await seat_session(db, arc, players=3)
    rec = Recorder()
    await tick(db, seated.session_id, at(0), rec)
    await reach_phase(db, seated, "beat_one", "choices", at(100), rec)
    first = seated.participants[0]
    await choose(db, seated.session_id, first, "searched", "o_shed", at(101), rec)
    # A past paid mini-game win, or an all-level table.
    if leader:
        db.add(
            Decision(
                session_id=seated.session_id,
                timestamp=at(102),
                decision_type="budget_grant",
                context={
                    "participant_id": str(first),
                    "source": REWARD_SOURCE,
                    "beat_id": "beat_one",
                    "run_id": "past",
                },
                outcome={"amount": 1, "kind": "investigation", "told": True},
            )
        )
        await db.flush()
    await reach_phase(db, seated, "beat_two", "choices", at(200), rec)
    rows = list(
        (
            await db.scalars(
                select(Decision).where(Decision.session_id == seated.session_id)
            )
        ).all()
    )
    free = [row for row in rows if row.context.get("source") == "free_look"]
    assert {row.context["opportunity_id"] for row in free} == {"o_attic", "o_room"}
    assert len({row.context["participant_id"] for row in free}) == 2
    assert len(free) == 2
    assert all(row.outcome["cost"] == 0 and row.outcome["first_time"] for row in free)
    if leader:
        assert {row.context["participant_id"] for row in free} == {
            str(p) for p in seated.participants[1:]
        }
    for index, player in enumerate(seated.participants):
        expected = 5 if index == 0 and not leader else 6
        assert await remaining_budget(db, seated.session_id, player) == expected
        held = await concepts_held(
            db, session_id=seated.session_id, character_id=seated.characters[index]
        )
        granted = {
            concept
            for row in free
            if row.context["participant_id"] == str(player)
            for concept in row.outcome["gave"]
        }
        assert granted <= held
        if not granted:
            assert not any(
                concept in held for row in free for concept in row.outcome["gave"]
            )
    events = [
        event for event in rec.of_type("choice_result") if event.payload["cost"] == 0
    ]
    assert len(events) == 2
    assert all(
        event.target_audience == AudienceTarget.specific_player for event in events
    )
    assert {str(event.target_player_id) for event in events} == {
        row.context["participant_id"] for row in free
    }
    # Retrying the phase entry and revisiting the next hunt with no accessible
    # unsearched places cannot grant or publish anything again.
    state = await current_phase(db, seated.session_id)
    assert state is not None
    async with session_lock(db, seated.session_id) as orm:
        assert orm is not None
        await grant_free_looks(db, orm, arc, state, at(201), rec)
    await reach_phase(db, seated, "beat_three", "choices", at(300), rec)
    rows = list(
        (
            await db.scalars(
                select(Decision).where(Decision.session_id == seated.session_id)
            )
        ).all()
    )
    assert len([r for r in rows if r.context.get("source") == "free_look"]) == 2
    assert len([r for r in rows if r.decision_type == FREE_LOOK_BATCH]) == 2
    assert (
        len(
            [
                event
                for event in rec.of_type("choice_result")
                if event.payload["cost"] == 0
            ]
        )
        == 2
    )


@pytest.mark.asyncio
@pytest.mark.parametrize("players", [2, 4])
async def test_four_paid_games_follow_the_approved_simulation_preset(
    db: AsyncSession,
    registered: Callable[[ArcDefinition], None],
    monkeypatch: pytest.MonkeyPatch,
    no_model_calls: None,
    players: int,
) -> None:
    # The four-game lineup belongs to L3b/L4b. Model four paid slots in the
    # test fixture, using the actual saved reward path for each game.
    preset_path = (
        Path(__file__).resolve().parents[2] / "nightcap/economy/case-1a-presets.json"
    )
    presets = json.loads(preset_path.read_text(encoding="utf-8"))
    approved = next(
        option["set"] for option in presets["options"] if option["id"] == "S-on"
    )
    base = presets["defaults"]["economy"]["starting_budget"]
    prizes = approved["economy.prizes"]
    assert (
        base == 6
        and prizes == [1, 1, 1, 1]
        and approved["economy.tie_pays"] == "nobody"
    )
    bindings = []
    for index, amount in enumerate(prizes):
        binding = reward_binding(amount)
        binding["binding_id"] = f"fixture-game-{index}"
        binding["reward"]["to"] = "sole_winner"
        bindings.append(binding)
    three = round_phases("beat_three")
    three.insert(3, dict(three[2]))
    arc = phased_arc(
        budget=base,
        phases={"beat_three": three},
        mini_games={
            "beat_one": [bindings[0]],
            "beat_two": [bindings[1]],
            "beat_three": bindings[2:],
        },
    )
    registered(arc)
    monkeypatch.setattr(
        "engine.session.mini_game_phase.build_registry", ranked_registry
    )
    seated = await seat_session(db, arc, players=players)
    rec = Recorder()
    await tick(db, seated.session_id, at(0), rec)
    for index, beat in enumerate(["beat_one", "beat_two", "beat_three", "beat_three"]):
        start = 100 + index * 100
        await reach_phase(db, seated, beat, "mini_game", at(start), rec)
        state = await current_phase(db, seated.session_id)
        assert state is not None and state.deadline_at is not None
        # The prior tick enters the second slot immediately. Use its actual
        # phase clock for the action and end rather than advancing past it.
        deadline = state.deadline_at
        if deadline.tzinfo is None:
            deadline = deadline.replace(tzinfo=at(0).tzinfo)
        received = deadline - timedelta(seconds=25)
        seconds = (received - at(0)).total_seconds()
        game = runtime(db, seconds, rec)
        run = await game.get_active_run(seated.session_id)
        assert run is not None
        for seat, character in enumerate(seated.characters):
            await game.submit_action(
                run.run_id,
                f"slot-{index}-{seat}",
                character,
                {"done": True, "place": seat + 1},
            )
        await tick(db, seated.session_id, deadline, rec)
        assert await remaining_budget(
            db, seated.session_id, seated.participants[0]
        ) == base + sum(prizes[: index + 1])
        assert all(
            [
                await remaining_budget(db, seated.session_id, player) == base
                for player in seated.participants[1:]
            ]
        )
    assert len(rec.of_type("mini_game_reward_granted")) == 4
