"""The wanted board of the search race (AW-415), through the engine and runtime."""

from __future__ import annotations

import json
import math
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


PLAYERS = [(uuid4(), uuid4()) for _ in range(4)]
START = aware(T0)
PLUGIN = EvidenceSearchRacePlugin()


PRACTICE = "nightcap/mini_games/search-and-find/scenes/practice/hotspots.json"


def board(players: int = 2, now: datetime = START, **rules):
    snapshot = race_snapshot()
    # Always the committed practice picture, never a local one on this machine.
    rules = {"hotspot_files": [PRACTICE], **rules}
    snapshot = snapshot.model_copy(update={"rules": {**snapshot.rules, **rules}})
    progress = PLUGIN.initialize_state(
        snapshot, participants=PLAYERS[:players], now=now
    )
    return snapshot, progress.state


def tap(snapshot, state, who, x, y, at):
    """One tap, `at` seconds into play (after the 3-2-1)."""
    submission = type(
        "S",
        (),
        {"payload": {"action": "tap", "x": x, "y": y}, "character_id": who},
    )()
    return PLUGIN.on_submission(
        snapshot,
        state=state,
        participants=[],
        submission=submission,
        accepted_submissions=[],
        now=START + timedelta(seconds=3 + at),
    )


def spot(state, item_id):
    x, y, _ = state["spots"][item_id][0]
    return x, y


def empty_spot(state):
    """A point on the board nowhere near any object."""
    for gx in range(1, 40):
        for gy in range(1, 20):
            x, y = gx / 40, gy / 20
            if all(
                math.hypot((x - cx) * state["aspect"], y - cy) > reach * 1.5
                for areas in state["spots"].values()
                for cx, cy, reach in areas
            ):
                return x, y
    raise AssertionError("no empty spot")


def decoy_id(state):
    return next(i["id"] for i in state["items"] if i["id"] not in state["wanted"])


def test_every_object_has_its_own_hotspot_and_three_are_wanted():
    _, state = board(4)
    assert len(state["items"]) == 22
    assert len(state["wanted"]) == 3 and len(set(state["wanted"])) == 3
    assert set(state["wanted"]).isdisjoint(state["deck"])
    # Phones are told names only; where things are stays on the server.
    assert all(set(item) == {"id", "label"} for item in state["items"])
    spots = state["spots"]
    assert set(spots) == {i["id"] for i in state["items"]}
    for cx, cy, reach in (a for areas in spots.values() for a in areas):
        assert 0 <= cx <= 1 and 0 <= cy <= 1 and 0 < reach <= 0.06
    centres = [
        (cx * state["aspect"], cy, r) for areas in spots.values() for cx, cy, r in areas
    ]
    # Hit circles never overlap, so a tap names one object.
    for n, (ax, ay, ar) in enumerate(centres):
        for bx, by, br in centres[n + 1 :]:
            assert math.dist((ax, ay), (bx, by)) > ar + br
    audience = PLUGIN.audience_rule
    assert "spots" not in audience.public_state and "deck" not in audience.public_state
    # The same picture gives the same board.
    assert board(4)[1]["spots"] == state["spots"]
    assert board(4, now=START + timedelta(seconds=9))[1]["wanted"] != state["wanted"]


def test_a_missing_hotspot_file_or_a_missing_hotspot_is_refused(tmp_path):
    with pytest.raises(ValueError, match="no hotspot file"):
        board(hotspot_files=["nowhere/at/all.json"])
    short = tmp_path / "short.json"
    short.write_text('{"hotspots": [{"id": "duck", "x": 0.5, "y": 0.5}]}')
    from engine.mini_games.plugins import _evidence_search_race as race

    race._ROOT, kept = tmp_path.parent, race._ROOT
    try:
        with pytest.raises(ValueError, match="no hotspot for"):
            board(hotspot_files=[f"{tmp_path.name}/short.json"])
    finally:
        race._ROOT = kept


def test_a_tap_must_land_on_the_painted_object_not_beside_it():
    snapshot, state = board()
    who = str(PLAYERS[0][0])
    target = state["wanted"][0]
    cx, cy, reach = state["spots"][target][0]
    # Just outside its reach is a miss that freezes; just inside is a find.
    outside = tap(snapshot, state, who, cx + (reach * 1.3) / state["aspect"], cy, 5)
    assert state["wanted"] == outside.state["wanted"]
    assert who in outside.state["frozen_until"]
    inside = tap(snapshot, state, who, cx + (reach * 0.8) / state["aspect"], cy, 5)
    assert target in inside.state["claims"]
    # A find shows its place to everybody, and only that one.
    assert inside.state["found"] == {target: [cx, cy]}


@pytest.mark.parametrize("players", [2, 3, 4])
async def test_the_board_fits_the_table(db, players):  # noqa: F811
    session_id, _ = await _setup_session_with_participants(db, players)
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
    roster = await runtime._run_roster(run, ranked=True)
    assert state["seats"] == {str(part): str(char) for char, part in roster}
    assert len(state["items"]) == 22
    # A 3-2-1 opens the board, ninety seconds of play follow, and the last
    # fifteen pay double.
    opens = datetime.fromisoformat(state["opens_at"])
    assert opens == aware(run.started_at) + timedelta(seconds=3)
    assert aware(run.deadline) - opens == timedelta(seconds=90)
    assert datetime.fromisoformat(state["double_at"]) == aware(
        run.deadline
    ) - timedelta(seconds=15)


async def test_a_tap_wins_a_miss_freezes_and_points_rank(db):  # noqa: F811
    session_id, (ann, bo) = await _setup_session_with_participants(db, 2)
    runtime = make_runtime(db)
    run = await runtime.create_run(session_id, race_snapshot())
    await runtime.start_run(run.run_id)
    state = runtime._mechanic_state(run)
    first, second, third = state["wanted"]
    nowhere = empty_spot(state)

    async def press(who, key, where, at=0.0):
        clock = make_runtime(db, clock_time=T0 + timedelta(seconds=3 + at))
        x, y = where
        await clock.submit_action(
            run.run_id, key, who, {"action": "tap", "x": x, "y": y}
        )

    # During the 3-2-1 nothing counts.
    with pytest.raises(RunStateError):
        await press(ann, "a0", spot(state, first), at=-0.5)
    await press(ann, "a1", spot(state, first))
    # Somebody already has it: refused, and not a miss.
    with pytest.raises(RunStateError):
        await press(bo, "b1", spot(state, first), at=1)
    assert "misses" not in make_runtime(db)._mechanic_state(run) or (
        make_runtime(db)._mechanic_state(run)["misses"] == {}
    )
    await press(bo, "b2", nowhere, at=1)
    with pytest.raises(RunStateError):
        await press(bo, "b3", spot(state, second), at=2)
    await press(bo, "b4", spot(state, second), at=3)
    await press(ann, "a2", spot(state, third), at=3)

    # The wrong tap shows on every screen, so the TV can tease it.
    assert make_runtime(db)._mechanic_state(run)["misses"] == {str(bo): 1}

    late = make_runtime(db, clock_time=T0 + timedelta(seconds=94))
    ended = await late.check_timeout(run.run_id)
    assert ended is not None and ended.status == "timed_out"
    assert ended.outcome["claim-counts"] == {str(ann): 2, str(bo): 1}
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


def test_a_tap_near_enough_to_a_wanted_object_takes_it_and_a_new_one_is_wanted():
    snapshot, state = board()
    target = state["wanted"][0]
    x, y = spot(state, target)
    progress = tap(snapshot, state, str(PLAYERS[0][0]), x + 0.01, y - 0.01, 0)
    after = progress.state
    assert after["claims"] == {target: [str(PLAYERS[0][0])]}
    assert len(after["wanted"]) == 3 and target not in after["wanted"]
    assert after["wanted"][-1] == state["deck"][0]
    assert after["points"] == {str(PLAYERS[0][0]): 1}
    assert [e.event_type for e in progress.events] == ["mini_game_claim"]


def test_a_decoy_or_empty_board_is_a_miss_that_freezes_the_player():
    snapshot, state = board()
    who = str(PLAYERS[0][0])
    for where in (spot(state, decoy_id(state)), empty_spot(state)):
        after = tap(snapshot, state, who, *where, 0).state
        assert after["misses"] == {who: 1}
        assert datetime.fromisoformat(after["frozen_until"][who]) == START + timedelta(
            seconds=3 + 1.5
        )
        with pytest.raises(ValueError, match="frozen"):
            tap(snapshot, after, who, *spot(state, state["wanted"][0]), 1.0)
        # Once the freeze is over the player takes things again.
        assert tap(snapshot, after, who, *spot(state, state["wanted"][0]), 1.6).state[
            "points"
        ] == {who: 1}


def test_a_dead_heat_pays_both_in_either_order_and_a_late_tap_costs_nothing():
    snapshot, state = board()
    ann, bo = str(PLAYERS[0][0]), str(PLAYERS[1][0])
    target = state["wanted"][0]
    where = spot(state, target)

    def settle(first, second, gap):
        mid = tap(snapshot, state, first, *where, 5.0).state
        return tap(snapshot, mid, second, *where, 5.0 + gap).state

    # Within the grace, who arrived first does not matter.
    a_then_b = settle(ann, bo, 0.25)
    b_then_a = settle(bo, ann, 0.25)
    assert a_then_b["points"] == b_then_a["points"] == {ann: 1, bo: 1}
    assert set(a_then_b["claims"][target]) == {ann, bo}
    # The next wanted object came up once, not twice.
    assert a_then_b["wanted"] == tap(snapshot, state, ann, *where, 5.0).state["wanted"]
    # Past the grace the second player is told they were late, with no freeze.
    mid = tap(snapshot, state, ann, *where, 5.0).state
    with pytest.raises(ValueError, match="already has"):
        tap(snapshot, mid, bo, *where, 5.4)
    # And a racer cannot take the same object twice.
    with pytest.raises(ValueError, match="already has"):
        tap(snapshot, mid, ann, *where, 5.1)


def test_a_dead_heat_across_the_double_mark_pays_both_the_same():
    snapshot, state = board()
    ann, bo = str(PLAYERS[0][0]), str(PLAYERS[1][0])
    target = state["wanted"][0]
    where = spot(state, target)
    # Ann is just before the 75 s mark, Bo just after, inside the grace.
    mid = tap(snapshot, state, ann, *where, 74.9).state
    end = tap(snapshot, mid, bo, *where, 75.1).state
    assert end["points"] == {ann: 1, bo: 1}
    # And the other way round: the first taker was after the mark.
    mid = tap(snapshot, state, bo, *where, 75.0).state
    end = tap(snapshot, mid, ann, *where, 75.2).state
    assert end["points"] == {ann: 2, bo: 2}


def test_the_last_fifteen_seconds_pay_double():
    snapshot, state = board()
    who = str(PLAYERS[0][0])
    x, y = spot(state, state["wanted"][0])
    # Play runs 90 s; double starts at 75 s.
    assert tap(snapshot, state, who, x, y, 74.9).state["points"] == {who: 1}
    assert tap(snapshot, state, who, x, y, 75.0).state["points"] == {who: 2}


def test_the_board_ends_when_nothing_is_left_to_want():
    snapshot, state = board(wanted_count=3)
    # Trim the board to four objects: three wanted, one in the deck.
    keep = state["wanted"] + state["deck"][:1]
    state = {
        **state,
        "items": [i for i in state["items"] if i["id"] in keep],
        "deck": state["deck"][:1],
    }
    who = str(PLAYERS[0][0])
    for n, target in enumerate(list(state["wanted"])):
        progress = tap(snapshot, state, who, *spot(state, target), 10 + n * 2)
        state = progress.state
    assert progress.finalize_status is None
    for n, target in enumerate(list(state["wanted"])):
        progress = tap(snapshot, state, who, *spot(state, target), 20 + n * 2)
        state = progress.state
    assert progress.finalize_status == "completed"


def test_a_tap_that_is_not_a_place_on_the_board_is_refused():
    for bad in (
        {"action": "tap"},
        {"action": "tap", "x": 2, "y": 0.5},
        {"action": "tap", "x": True, "y": 0.5},
        {"action": "tap", "x": "a", "y": 0},
    ):
        with pytest.raises(ValueError):
            PLUGIN.validate_payload(bad)
    PLUGIN.validate_payload({"action": "tap", "x": 0, "y": 1})


@pytest.mark.parametrize(
    "counts,tiers",
    [
        ({"a": 1, "b": 3}, [["b"], ["a"]]),
        ({"a": 2, "b": 2}, []),
        ({"a": 2, "b": 2, "c": 0}, []),
        ({"a": 1, "b": 3, "c": 3, "d": 0}, []),
        ({"a": 3, "b": 2, "c": 2}, [["a"], ["b", "c"]]),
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
    # Nobody is paid when the lead is shared, however many trail it.
    if not tiers:
        assert run_winners(standing) == []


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


async def test_a_pause_keeps_what_is_left_of_the_count_in_and_the_double(db):  # noqa: F811
    session_id, (ann, _) = await _setup_session_with_participants(db, 2)
    runtime = make_runtime(db)
    run = await runtime.create_run(session_id, race_snapshot())
    await runtime.start_run(run.run_id)

    def at(seconds: float):
        return make_runtime(db, clock_time=T0 + timedelta(seconds=seconds))

    # Paused a second into the 3-2-1, resumed ten seconds later: two are left.
    before = datetime.fromisoformat(at(1)._mechanic_state(run)["double_at"])
    await at(1).pause_run(run.run_id)
    run = await at(11).resume_run(run.run_id)
    state = at(11)._mechanic_state(run)
    assert datetime.fromisoformat(state["opens_at"]) == aware(T0) + timedelta(
        seconds=13
    )
    assert datetime.fromisoformat(state["double_at"]) == before + timedelta(seconds=10)
    where = spot(state, state["wanted"][0])
    tapped = {"action": "tap", "x": where[0], "y": where[1]}
    with pytest.raises(RunStateError):
        await at(12.5).submit_action(run.run_id, "a1", ann, tapped)
    await at(13.1).submit_action(run.run_id, "a2", ann, tapped)
    assert aware(run.deadline) - datetime.fromisoformat(state["opens_at"]) == timedelta(
        seconds=90
    )


async def test_a_wrong_tap_tells_every_screen(db):  # noqa: F811
    session_id, (_, bo) = await _setup_session_with_participants(db, 2)
    runtime = make_runtime(db)
    run = await runtime.create_run(session_id, race_snapshot())
    await runtime.start_run(run.run_id)
    state = runtime._mechanic_state(run)
    submission = type(
        "S",
        (),
        {
            "payload": {
                "action": "tap",
                "x": 0.5,
                "y": 0.5,
                **dict(zip("xy", empty_spot(state))),
            },
            "character_id": bo,
        },
    )()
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


def lookalike_board(tmp_path):
    """A picture where the duck is painted twice and a decoy looks like the starfish."""
    from engine.mini_games.plugins import _evidence_search_race as race

    data = json.loads((race._ROOT / PRACTICE).read_text(encoding="utf-8"))
    hotspots = [h for h in data["hotspots"] if h["id"] != "duck"]
    hotspots += [
        {"id": "duck", "x": 0.30, "y": 0.30, "r": 0.03},
        {"id": "duck", "x": 0.70, "y": 0.30, "r": 0.03},
        {"id": "look-alike", "decoy": True, "x": 0.50, "y": 0.90, "r": 0.03},
    ]
    (tmp_path / "look.json").write_text(json.dumps({"hotspots": hotspots}))
    race._ROOT, kept = tmp_path.parent, race._ROOT
    try:
        return board(hotspot_files=[f"{tmp_path.name}/look.json"])
    finally:
        race._ROOT = kept


def test_an_object_painted_twice_is_found_at_either_painting(tmp_path):
    snapshot, state = lookalike_board(tmp_path)
    assert len(state["spots"]["duck"]) == 2
    state = {**state, "wanted": ["duck", *state["wanted"][1:]]}
    who = str(PLAYERS[0][0])
    for x in (0.30, 0.70):
        after = tap(snapshot, state, who, x, 0.30, 0).state
        assert after["points"] == {who: 1}
        assert after["found"]["duck"] == [x, 0.30]
        assert not after.get("misses")


def test_a_tap_on_a_look_alike_costs_nothing_and_freezes_nobody(tmp_path):
    snapshot, state = lookalike_board(tmp_path)
    who = str(PLAYERS[0][0])
    after = tap(snapshot, state, who, 0.50, 0.90, 0).state
    assert not after.get("misses")
    assert not after.get("frozen_until")
    assert after["points"] in ({}, {who: 0})
    # Where the look-alikes are stays on the server.
    assert "decoys" not in PLUGIN.audience_rule.public_state
