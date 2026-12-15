"""The most-claims shape of the search race (AW-399 M5), through the runtime."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest
from sqlalchemy import select

from engine.db.orm import Character, SessionParticipant
from engine.mini_games.plugins._evidence_search_race import EvidenceSearchRacePlugin
from engine.mini_games.runtime import RunStateError
from engine.session.winner import run_winners
from engine.tests.test_scene_sweep_runtime_integration import (
    PACKAGE_PATH,
    T0,
    _setup_session_with_participants,
    db,  # noqa: F401
    load_snapshot,
    make_runtime,
)


def aware(moment: datetime) -> datetime:
    return moment if moment.tzinfo else moment.replace(tzinfo=timezone.utc)


def race_snapshot():
    from engine.mini_games.loader import load_mini_game_package

    definition = load_mini_game_package(
        PACKAGE_PATH.parent / "search-and-find"
    ).definition
    return load_snapshot(run_seed="unused").model_copy(
        update={
            "game_id": definition.game_id,
            "min_players": definition.min_players,
            "duration_seconds": definition.duration_seconds,
            "rules": definition.rules,
            "resolved_content": dict(definition.authored_content or {}),
        }
    )


@pytest.mark.parametrize("players,wanted", [(2, 8), (3, 10), (4, 10)])
async def test_the_floor_fits_the_table(db, players, wanted):  # noqa: F811
    session_id, _ = await _setup_session_with_participants(db, players)
    # The session's own host seat is not a racer.
    host = uuid4()
    db.add(Character(character_id=host, behavior_profile={}))
    await db.flush()
    db.add(
        SessionParticipant(
            session_id=session_id,
            character_id=host,
            join_token=f"tok-{host}",
            surface_type="host",
            is_ai_controlled=False,
        )
    )
    await db.flush()
    runtime = make_runtime(db)
    run = await runtime.create_run(session_id, race_snapshot())
    run = await runtime.start_run(run.run_id)
    state = runtime._mechanic_state(run)
    assert len(state["racers"]) == players
    # The standing names participants; each seat says whose finds are whose.
    roster = await runtime._run_roster(run, ranked=True)
    assert state["seats"] == {str(part): str(char) for char, part in roster}
    assert len(state["items"]) == wanted
    assert len(state["floor"]) == 30
    assert {item["id"] for item in state["items"]} <= {t["id"] for t in state["floor"]}
    # A 3-2-1 opens the floor, and sixty seconds of play follow it.
    opens = datetime.fromisoformat(state["opens_at"])
    assert opens == aware(run.started_at) + timedelta(seconds=3)
    assert aware(run.deadline) - opens == timedelta(seconds=60)


async def test_first_claim_wins_a_miss_freezes_and_most_claims_ranks(db):  # noqa: F811
    session_id, (ann, bo) = await _setup_session_with_participants(db, 2)
    runtime = make_runtime(db)
    run = await runtime.create_run(session_id, race_snapshot())
    await runtime.start_run(run.run_id)

    # Seconds after the count-in, which the floor waits out before anything counts.
    async def press(who, key, payload, at=0.0):
        clock = make_runtime(db, clock_time=T0 + timedelta(seconds=3 + at))
        await clock.submit_action(run.run_id, key, who, payload)

    claim = {"action": "claim", "object_id": "duck"}
    # During the 3-2-1 neither a claim nor a miss counts.
    with pytest.raises(RunStateError):
        await press(ann, "a0", claim, at=-0.5)
    with pytest.raises(RunStateError):
        await press(bo, "b0", {"action": "miss"}, at=-0.5)
    await press(ann, "a1", claim)
    with pytest.raises(RunStateError):
        await press(bo, "b1", claim)
    await press(bo, "b2", {"action": "miss"}, at=1)
    with pytest.raises(RunStateError):
        await press(bo, "b3", {"action": "claim", "object_id": "key"}, at=2)
    await press(bo, "b4", {"action": "claim", "object_id": "key"}, at=3)
    await press(ann, "a2", {"action": "claim", "object_id": "tooth"}, at=3)

    # The junk tap shows on every screen, so the TV can tease it.
    assert make_runtime(db)._mechanic_state(run)["misses"] == {str(bo): 1}

    late = make_runtime(db, clock_time=T0 + timedelta(seconds=64))
    ended = await late.check_timeout(run.run_id)
    assert ended is not None and ended.status == "timed_out"
    assert ended.outcome["claim-counts"] == {str(ann): 2, str(bo): 1}
    # Standings name the seats, not the characters.
    seats = {
        row.character_id: str(row.participant_id)
        for row in await db.scalars(
            select(SessionParticipant).where(
                SessionParticipant.session_id == session_id
            )
        )
    }
    assert ended.outcome["standing"] == [[seats[ann]], [seats[bo]]]
    assert run_winners(ended.outcome["standing"]) == [seats[ann]]


@pytest.mark.parametrize(
    "counts,tiers",
    [
        ({"a": 1, "b": 3}, [["b"], ["a"]]),
        ({"a": 2, "b": 2}, [["a", "b"]]),
        ({"a": 0, "b": 4}, [["b"], ["a"]]),
        ({"a": 0, "b": 0}, []),
    ],
)
def test_the_most_claims_wins_and_a_tie_wins_nothing(counts, tiers):
    standing = EvidenceSearchRacePlugin().standing(
        race_snapshot(), [], {"claim-counts": counts}
    )
    assert standing == tiers
    assert run_winners(standing) == (tiers[0] if len(tiers) > 1 else [])


def test_the_one_real_object_shape_refuses_a_miss():
    plugin = EvidenceSearchRacePlugin()
    with pytest.raises(ValueError):
        plugin.on_submission(
            load_snapshot(run_seed="s"),
            state={},
            participants=[],
            submission=type("S", (), {"payload": {"action": "miss"}})(),
            accepted_submissions=[],
            now=T0,
        )


async def test_a_pause_in_the_count_in_keeps_what_is_left_of_it(db):  # noqa: F811
    session_id, (ann, _) = await _setup_session_with_participants(db, 2)
    runtime = make_runtime(db)
    run = await runtime.create_run(session_id, race_snapshot())
    await runtime.start_run(run.run_id)

    def at(seconds: float):
        return make_runtime(db, clock_time=T0 + timedelta(seconds=seconds))

    # Paused a second into the 3-2-1, resumed ten seconds later: two are left.
    await at(1).pause_run(run.run_id)
    run = await at(11).resume_run(run.run_id)
    state = at(11)._mechanic_state(run)
    assert datetime.fromisoformat(state["opens_at"]) == aware(T0) + timedelta(
        seconds=13
    )
    claim = {"action": "claim", "object_id": "duck"}
    with pytest.raises(RunStateError):
        await at(12.5).submit_action(run.run_id, "a1", ann, claim)
    await at(13.1).submit_action(run.run_id, "a2", ann, claim)
    # Sixty seconds of play still follow the count-in.
    assert aware(run.deadline) - datetime.fromisoformat(state["opens_at"]) == timedelta(
        seconds=60
    )


async def test_a_junk_tap_tells_every_screen(db):  # noqa: F811
    session_id, (_, bo) = await _setup_session_with_participants(db, 2)
    runtime = make_runtime(db)
    run = await runtime.create_run(session_id, race_snapshot())
    await runtime.start_run(run.run_id)
    state = runtime._mechanic_state(run)
    submission = type("S", (), {"payload": {"action": "miss"}, "character_id": bo})()
    progress = EvidenceSearchRacePlugin().on_submission(
        race_snapshot(),
        state=state,
        participants=[],
        submission=submission,
        accepted_submissions=[],
        now=aware(T0) + timedelta(seconds=4),
    )
    assert [event.event_type for event in progress.events] == ["mini_game_miss"]
    assert progress.state["misses"] == {str(bo): 1}
