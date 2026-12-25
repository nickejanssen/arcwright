"""The registered 1a schedule, exercised with synthetic case content."""

from __future__ import annotations

import json
import shutil
from collections.abc import AsyncIterator, Callable
from datetime import timedelta
from math import ceil
from pathlib import Path
from uuid import uuid4

import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import AsyncSession

from engine.arc.models import ArcDefinition, PhaseDefinition, PhaseLine, reading_ms
from engine.arc.registry import load_arc_definition
from engine.db.orm import Decision
from engine.db.testing import make_sqlite_session_factory
from engine.events.bus import SessionEventBus
from engine.mini_games.loader import load_mini_game_package
from engine.mini_games.plugins import default_registry
from engine.mini_games.runtime import MiniGameRuntime
from engine.session import case_brief, timed_responses
from engine.session.choices import choose, remaining_budget, share_finding
from engine.session.phases import (
    RoundError,
    _phase_seconds,
    _with_duration,
    current_phase,
    freeze_phase,
    host_move_on,
    lock_theory,
    mark_ready,
    public_mini_game_result,
    round_view,
    save_theory_draft,
    thaw_phase,
    tick,
)
from engine.session.room_view import room_view
from engine.session.service import SessionService
from engine.tests.rounds_support import Recorder, at, seat_session, where
from engine.tests.test_battle_of_wits import aware, choice
from engine.tests.test_lock_race import find_hit
from engine.tests.test_spine_headless import entered_once, phase_order

# The robot evening report plays the same evening; the two share these.
from scripts.evening_driver import ARC_ID, ROUNDS, Clock
from scripts.evening_driver import invented_case as synthetic_case

MINI_GAMES = Path(__file__).resolve().parents[2] / "nightcap" / "mini_games"
OPENING = ["how_to_play", "briefing_room"]
# Player actions keep the long backstops from AW-399.
INVESTIGATION, LAST_CALL, HOST_STEP, BRIEFING, QUIZ_RESULT = 300, 240, 300, 180, 180
ENDING = [
    ("finale", "reveal"),
    ("resolution", "scene"),
    ("verdict", "result"),
    ("closing", "winner"),
    ("closing", "recap"),
]
HOSTED_ENDING = {("finale", "reveal"), ("verdict", "result"), ("closing", "winner")}


@pytest_asyncio.fixture()
async def db() -> AsyncIterator[AsyncSession]:
    engine, factory = await make_sqlite_session_factory()
    try:
        async with factory() as session:
            yield session
    finally:
        await engine.dispose()


def agency_arc() -> ArcDefinition:
    arc = load_arc_definition(ARC_ID)
    assert arc is not None and arc.arc_id == ARC_ID
    return arc


def staged_seconds(phase: PhaseDefinition) -> int:
    return ceil(
        sum(line.hints.duration_ms or reading_ms(line.text) for line in phase.lines)
        / 1000
    )


def test_registered_schedule():
    arc = agency_arc()
    assert (arc.min_players, arc.max_players, arc.choice_config.budget) == (2, 4, 6)
    assert arc.case_file == "nightcap/cases/local/agency-race-1a.json"
    assert [beat.beat_id for beat in arc.beats] == [
        *OPENING,
        *ROUNDS,
        "finale",
        "resolution",
        "verdict",
        "contest",
        "closing",
    ]
    # Every round of investigating is kept so the case stays solvable and fair. A
    # different mini-game plays in each of the first three (D-167).
    rounds = [
        beat
        for beat in arc.beats
        if any(phase.kind.value == "choices" for phase in beat.phases or [])
    ]
    assert [beat.beat_id for beat in rounds] == ROUNDS
    assert [beat.mini_game_slots for beat in rounds] == [1, 1, 1, 1]
    assert [[p.kind.value for p in beat.phases or []] for beat in rounds] == [
        ["scene", "choices", "mini_game", "bridge"],
        ["scene", "choices", "mini_game", "bridge"],
        ["scene", "choices", "mini_game", "bridge"],
        ["scene", "mini_game", "choices"],
    ]
    bound = []
    for beat in rounds:
        (binding,) = beat.mini_games or []
        bound.append(binding.game_id)
        assert not binding.release_content
        assert binding.reward is not None
        assert (binding.reward.kind, binding.reward.amount, binding.reward.to) == (
            "investigation",
            1,
            "sole_winner",
        )
        loaded = load_mini_game_package(MINI_GAMES / binding.game_id)
        assert loaded.definition.version == binding.version
        assert loaded.definition.min_players <= arc.min_players
        assert loaded.definition.max_players >= arc.max_players
    assert bound == ["search-and-find", "alibi-hour", "lock-race", "battle-of-wits"]
    for arc_id in ("nightcap", "nightcap-couch-race"):
        legacy = load_arc_definition(arc_id)
        assert legacy is not None and not legacy.is_phased


def test_narration_runs_on_time_and_player_actions_keep_long_backstops():
    arc = agency_arc()
    phases = {
        (beat.beat_id, phase.kind.value): phase
        for beat in arc.beats
        for phase in beat.phases or []
    }
    for (beat, kind), phase in phases.items():
        if kind == "choices":
            assert phase.advance is None
            assert phase.seconds == INVESTIGATION
        elif kind == "scene":
            if beat in (*OPENING, "finale"):
                assert (phase.advance, phase.seconds) == (
                    "timed",
                    staged_seconds(phase),
                ), beat
            elif beat in ROUNDS:
                assert (phase.advance, phase.seconds) == (
                    (None, 60) if beat == "round_4" else ("timed", 8)
                )
            else:
                assert (phase.advance, phase.seconds) == (
                    "timed",
                    60 if beat == "resolution" else 30,
                )
        elif kind == "bridge":
            assert (phase.advance, phase.seconds) == ("timed", 10)
        elif kind == "recap":
            assert (phase.advance, phase.seconds) == ("timed", 30)
    quiz = phases["round_4", "mini_game"]
    assert (quiz.briefing_seconds, quiz.result_hold_seconds) == (BRIEFING, QUIZ_RESULT)
    commit = phases["finale", "commit"]
    # Vesper explains Last Call on time, so no rules card waits on taps (AW-409).
    assert (commit.seconds, commit.briefing_seconds) == (LAST_CALL, None)
    paced = {
        key
        for key, phase in phases.items()
        if phase.advance == "host_only" and key[1] != "mini_game"
    }
    assert paced == HOSTED_ENDING
    assert all(phases[key].seconds == HOST_STEP for key in HOSTED_ENDING)


def test_every_written_line_is_the_employer_speaking():
    arc = agency_arc()
    lines = [
        (beat.beat_id, line)
        for beat in arc.beats
        for phase in beat.phases or []
        for line in [*phase.lines, *phase.unsolved_lines]
    ]
    # The tutorial's practice case has its own voices; everywhere else is one.
    assert {line.speaker for beat, line in lines if beat != "how_to_play"} == {"Vesper"}
    assert all(line.speaker for _, line in lines)
    assert not any("look into" in line.text.lower() for _, line in lines)


def test_an_unsolved_case_ends_when_its_few_lines_do_and_a_solved_one_keeps_its_time():
    (scene,) = [
        phase
        for beat in agency_arc().beats
        for phase in beat.phases or []
        if phase.unsolved_lines
    ]
    escape = [_with_duration(line) for line in scene.unsolved_lines]
    reading = sum(reading_ms(line.text) for line in scene.unsolved_lines)
    assert _phase_seconds(scene, escape) == ceil(reading / 1000)
    # A short escape (D-201), not the minute the whole truth is given.
    assert 10 <= _phase_seconds(scene, escape) <= 35
    solved = [PhaseLine(text="It was the gull.", speaker="Vesper")]
    assert _phase_seconds(scene, solved) == scene.seconds == 60


def test_the_tutorial_is_24_shots_each_with_a_staging_hint():
    beat = agency_arc().beats[0]
    assert beat.beat_id == "how_to_play"
    (phase,) = beat.phases or []
    assert len(phase.lines) == 24
    assert all(line.hints.scene_id and line.hints.scene_data for line in phase.lines)


def test_reading_time_is_never_under_the_floor_and_grows_with_words():
    assert reading_ms("Go.") == 3400
    assert reading_ms("word " * 31) == 11200


@pytest.mark.asyncio
@pytest.mark.parametrize("players", [2, 4])
async def test_1a_plays_the_whole_evening_and_uses_solver_sudden_death(
    db: AsyncSession,
    registered: Callable[[ArcDefinition], None],
    monkeypatch: pytest.MonkeyPatch,
    no_model_calls: None,
    tmp_path: Path,
    players: int,
):
    games = tmp_path / "mini_games"
    # The fixed quiz copy: this test submits one of its option IDs.
    shutil.copytree(
        Path(__file__).parent / "fixtures" / "mini_games" / "battle-of-wits",
        games / "battle-of-wits",
    )
    for game_id in ("search-and-find", "alibi-hour", "lock-race", "pin-precision"):
        shutil.copytree(MINI_GAMES / game_id, games / game_id)
    arc = agency_arc().model_copy(
        update={
            "case_file": str(synthetic_case(tmp_path)),
            "mini_game_root": str(games),
        }
    )
    registered(arc)
    monkeypatch.setattr(
        "engine.session.mini_game_phase.build_registry", default_registry
    )
    seated = await seat_session(db, arc, players=players)
    rec = Recorder()
    now = at(0)
    await tick(db, seated.session_id, now, rec)

    async def expect(beat: str, kind: str, *, briefing: bool = False):
        state = await current_phase(db, seated.session_id)
        assert state is not None
        assert (state.beat_id, state.phase, state.briefing) == (beat, kind, briefing)
        return state

    clock = Clock(db, seated.session_id, rec)

    async def run_out(state) -> None:
        nonlocal now
        await clock.run_out(state, check_early=True)
        now = clock.now

    for beat in OPENING:
        state = await expect(beat, "scene")
        # No player is waited for, so nothing asks for a tap (D-191, D-194).
        view = await round_view(db, seated.session_id, now)
        assert view.waiting_ids == ()
        assert view.ready_count == 0
        assert view.lines and all(line["hints"]["duration_ms"] for line in view.lines)
        await run_out(state)
    played = []

    async def play_game(round_id: str) -> None:
        nonlocal now
        await run_out(await expect(round_id, "mini_game", briefing=True))
        await expect(round_id, "mini_game")
        game = MiniGameRuntime(
            db, SessionEventBus(), default_registry(), clock=lambda: now
        )
        run = await game.get_active_run(seated.session_id)
        assert run is not None
        played.append(run)
        first = seated.characters[0]
        budget_before = await remaining_budget(
            db, seated.session_id, seated.participants[0]
        )
        if round_id == "round_1":
            board = game._mechanic_state(run)
            spot = board["spots"][board["wanted"][0]][0]
            now += timedelta(seconds=3)
            reply = await game.submit_action(
                run.run_id, "find", first, {"action": "tap", "x": spot[0], "y": spot[1]}
            )
            assert reply.is_accepted
        elif round_id == "round_3":
            snap = game._decode_snapshot(run)
            started = now
            offset = 3000
            for index in range(4):
                board = game._mechanic_state(run)
                offset = find_hit(snap, board, str(first), offset)
                now = started + timedelta(milliseconds=offset)
                reply = await game.submit_action(
                    run.run_id, f"pin-{index}", first, {"tap": True, "at_ms": offset}
                )
                assert reply.is_accepted
                offset += snap.rules["snap_ms"] + 5
        elif round_id == "round_4":
            now += timedelta(seconds=3)
            reply = await game.submit_action(
                run.run_id, "quiz", first, choice(0, "four")
            )
            assert reply.is_accepted
        for index in range(100):
            if run.status in ("completed", "timed_out"):
                break
            board = game._mechanic_state(run)
            if round_id == "round_2" and board["phase"] == "write":
                for player_index, character in enumerate(seated.characters):
                    reply = await game.submit_action(
                        run.run_id,
                        f"write-{board['turn']}-{player_index}",
                        character,
                        {
                            "turn": board["turn"],
                            "text": f"Invented answer {player_index}",
                        },
                    )
                    assert reply.is_accepted
                continue
            if (
                round_id == "round_2"
                and board["phase"] == "vote"
                and str(first) != board["subject"]
            ):
                truth = next(card for card in board["deck"] if card["truth"])
                reply = await game.submit_action(
                    run.run_id,
                    f"vote-{board['turn']}",
                    first,
                    {"turn": board["turn"], "card": truth["id"]},
                )
                assert reply.is_accepted
            now = aware(run.deadline) + timedelta(milliseconds=1)
            await tick(db, seated.session_id, now, rec)
        assert run.status in ("completed", "timed_out")
        assert run.outcome["standing"][0] == [str(seated.participants[0])]
        assert not run.clue_unlock_record["unlocked"]
        held = await current_phase(db, seated.session_id)
        assert held is not None and held.result_run_id == str(run.run_id)
        result = await public_mini_game_result(db, seated.session_id)
        assert result is not None and result["rewards"] == [
            {"participant_id": str(seated.participants[0]), "amount": 1}
        ]
        await run_out(held)
        assert (
            await remaining_budget(db, seated.session_id, seated.participants[0])
            == budget_before + 1
        )

    for round_id in ROUNDS:
        await run_out(await expect(round_id, "scene"))
        if round_id == "round_4":
            await play_game(round_id)
        state = await expect(round_id, "choices")
        for player in seated.participants:
            if round_id == "round_1":
                assert await remaining_budget(db, seated.session_id, player) == 6
            if round_id in ("round_2", "round_3"):
                opportunity = "o_bench" if round_id == "round_2" else "o_cellar"
                await choose(
                    db,
                    seated.session_id,
                    player,
                    str(player) + opportunity,
                    opportunity,
                    now,
                    rec,
                )
        if round_id == "round_4":
            assert (
                await remaining_budget(db, seated.session_id, seated.participants[0])
                == 8
            )
        await run_out(state)
        if round_id != "round_4":
            await play_game(round_id)
            await run_out(await expect(round_id, "bridge"))
    assert [run.game_id for run in played] == [
        "search-and-find",
        "alibi-hour",
        "lock-race",
        "battle-of-wits",
    ]
    await run_out(await expect("finale", "scene"))
    await expect("finale", "commit")
    assert await where(db, seated.session_id) == ("finale", "commit", "running")
    order = entered_once(await phase_order(db, seated.session_id))
    assert order[-3:] == [
        ("round_4", "choices"),
        ("finale", "scene"),
        ("finale", "commit"),
    ]
    contenders = seated.participants if players == 2 else seated.participants[:3]
    for player in seated.participants:
        await save_theory_draft(
            db,
            seated.session_id,
            player,
            {
                "slot_who": "marlowe" if player in contenders else "pinecone",
                "slot_how": "c_how_true",
            },
            "c_how_true",
            now,
            rec,
        )
        await lock_theory(db, seated.session_id, player, now, rec)
        if player != seated.participants[-1]:
            await expect("finale", "commit")
    for beat, kind in ENDING:
        state = await expect(beat, kind)
        if (beat, kind) not in HOSTED_ENDING:
            await run_out(state)
            continue
        for player in seated.participants:
            await mark_ready(db, seated.session_id, player, now, rec)
        await expect(beat, kind)  # only the host moves the ending
        await host_move_on(db, seated.session_id, now, rec, phase_entry=state.entry)
        if (beat, kind) == ("verdict", "result"):
            briefing = await expect("contest", "mini_game", briefing=True)
            assert set(briefing.result_eligible) == {
                str(player) for player in contenders
            }
            for player in contenders:
                await mark_ready(db, seated.session_id, player, now, rec)
            await expect("contest", "mini_game")
            game = MiniGameRuntime(
                db, SessionEventBus(), default_registry(), clock=lambda: now
            )
            run = await game.get_active_run(seated.session_id)
            assert run is not None
            start = now
            for player, offset in zip(contenders, (570, 1500, 1800)):
                now = start + timedelta(milliseconds=offset)
                index = seated.participants.index(player)
                reply = await game.submit_action(
                    run.run_id,
                    f"tie-{index}",
                    seated.characters[index],
                    {"tap": True, "offset_ms": offset},
                    participant_id=player,
                )
                assert reply.is_accepted
            await tick(db, seated.session_id, now, rec)
            held = await current_phase(db, seated.session_id)
            assert held is not None and held.result_run_id == str(run.run_id)
            await host_move_on(db, seated.session_id, now, rec, phase_entry=held.entry)
    verdict = rec.of_type("endgame_result")[0].payload
    assert verdict["decided_by"] == "solver_tie"
    assert verdict["winners"] == []
    assert set(verdict["contenders"]) == {str(player) for player in contenders}
    winner = rec.of_type("endgame_winner")[0].payload
    assert winner["decided_by"] == "duel"
    assert [player["participant_id"] for player in winner["winners"]] == [
        str(seated.participants[1])
    ]
    assert await where(db, seated.session_id) == ("closing", "recap", "ended")


def test_inline_timed_narration_fits_the_reading_budget() -> None:
    # Estimate for inline lines. The integrated run checks actual pagination.
    path = Path(__file__).parents[2] / "nightcap" / "agency-race-1a.arc.json"
    for beat in json.loads(path.read_text(encoding="utf-8"))["beats"]:
        for phase in beat.get("phases") or []:
            lines = phase.get("lines")
            if phase.get("advance") != "timed" or not lines:
                continue
            if (lines[0].get("hints") or {}).get("scene_id"):
                continue  # staged shots are checked against their own rule above
            first_pause = (lines[0].get("hints") or {}).get("pause_before_ms", 0)
            arriving = first_pause + sum(
                max((line.get("hints") or {}).get("pause_before_ms", 0), 2000)
                for line in lines[1:]
            )
            reading = max(8000, 45 * sum(len(line["text"]) for line in lines))
            assert arriving + reading <= phase["seconds"] * 1000, beat["beat_id"]


# Invented lines standing in for a case's private briefing.
BRIEFING_LINES = [
    "The lighthouse keeper is gone and the lamp is still warm.",
    "Your job is to say who put it out, and how you know.",
]


def briefing_arc(tmp_path: Path, briefing: list[str]) -> ArcDefinition:
    path = synthetic_case(tmp_path)
    case = json.loads(path.read_text(encoding="utf-8"))
    case["briefing"] = briefing
    path.write_text(json.dumps(case), encoding="utf-8")
    return agency_arc().model_copy(
        update={
            "case_file": str(path),
            "mini_game_root": "engine/tests/fixtures/mini_games",
        }
    )


@pytest.mark.asyncio
async def test_resume_mid_tutorial_replays_it_with_its_whole_time(
    db: AsyncSession,
    registered: Callable[[ArcDefinition], None],
    tmp_path: Path,
):
    arc = briefing_arc(tmp_path, [])
    registered(arc)
    seated = await seat_session(db, arc, players=2)
    rec = Recorder()
    await tick(db, seated.session_id, at(0), rec)
    # The voiced lines stretch it past the authored seconds.
    started = await current_phase(db, seated.session_id)
    assert started is not None
    total = (aware(started.deadline_at) - at(0)).total_seconds()
    assert total >= arc.beats[0].phases[0].seconds  # type: ignore[index]
    await freeze_phase(db, seated.session_id, at(100))
    with pytest.raises(RoundError, match="session_paused"):
        await timed_responses.submit(
            db,
            seated.session_id,
            seated.participants[0],
            started.entry,
            "hunch_nancy",
            "suspicious",
            uuid4(),
            at(100),
        )
    await thaw_phase(db, seated.session_id, at(500))
    state = await current_phase(db, seated.session_id)
    assert state is not None and state.beat_id == "how_to_play"
    assert aware(state.deadline_at) == at(500) + timedelta(seconds=total)


@pytest.mark.asyncio
async def test_returning_players_get_twenty_second_alternate_opening(
    db: AsyncSession,
    registered: Callable[[ArcDefinition], None],
    tmp_path: Path,
):
    arc = briefing_arc(tmp_path, [])
    registered(arc)
    seated = await seat_session(db, arc, players=2, start=False)
    await SessionService().start_session(db, seated.session_id, alternate_opening=True)
    rec = Recorder()
    await tick(db, seated.session_id, at(0), rec)
    view = await round_view(db, seated.session_id, at(0))
    assert view.seconds_left == 20
    assert len(view.lines) == 1
    assert "Previously" in view.lines[0]["text"]
    await tick(db, seated.session_id, at(20), rec)
    state = await current_phase(db, seated.session_id)
    assert state is not None and state.beat_id == "briefing_room"


@pytest.mark.asyncio
async def test_practice_has_a_phone_job_even_when_every_tap_is_missed(
    db, registered, tmp_path
):
    arc = briefing_arc(tmp_path, [])
    registered(arc)
    seated = await seat_session(db, arc, players=2)
    session_id, player = seated.session_id, seated.participants[0]
    rec = Recorder()
    await tick(db, session_id, at(0), rec)
    state = await current_phase(db, session_id)
    assert state is not None and state.deadline_at is not None
    definition = timed_responses._resolve_windows(arc.beats[0].phases[0])
    lines = (await round_view(db, session_id, at(0))).lines
    starts = [0]
    for line in lines:
        starts.append(starts[-1] + line["hints"]["duration_ms"])
    responses = {
        response.response_id: response for response in definition.timed_responses
    }
    investigation = responses["investigate"]
    sharing = responses["share"]
    assert investigation.retry_duration_ms is not None
    assert sharing.start_ms + sharing.duration_ms >= (
        investigation.retry_start_ms + investigation.retry_duration_ms + 10_000
    )
    for taps in (False, True):
        records = []
        last_job = 0
        last_open_action = None
        previous = None
        for elapsed in range(0, starts[-1], 1000):
            index = next(i for i in range(len(lines)) if elapsed < starts[i + 1])
            data = lines[index]["hints"]["scene_data"]
            panel = (data.get("label", "Practice case"), data.get("body"))
            view = timed_responses._view(definition, records, player, elapsed, True)
            open_actions = [action for action in view["responses"] if action["open"]]
            if not taps:
                if open_actions:
                    last_open_action = elapsed
                if last_open_action is None:
                    # The opening narration has an approved initial grace period.
                    assert elapsed <= 40_000
                else:
                    assert elapsed - last_open_action <= 20_000, elapsed
            if (
                panel != previous
                or open_actions
                or view["completed"]
                or view["findings"]
            ):
                last_job = elapsed
            assert elapsed - last_job <= 20_000, (taps, elapsed)
            previous = panel
            if taps:
                for action in open_actions:
                    if any(r.context["response_id"] == action["id"] for r in records):
                        continue
                    records.append(
                        Decision(
                            context={
                                "participant_id": str(player),
                                "response_id": action["id"],
                            },
                            outcome={"option": next(iter(action["options"]))},
                        )
                    )
    retry = await timed_responses.read(db, session_id, player, at(135))
    assert any(
        action["id"] == "investigate" and action["open"]
        for action in retry["responses"]
    )
    await tick(db, session_id, aware(state.deadline_at), rec)
    assert (await current_phase(db, session_id)).beat_id == "briefing_room"


@pytest.mark.asyncio
@pytest.mark.parametrize("players", [2, 4])
async def test_practice_actions_are_private_until_the_authored_reveal(
    db: AsyncSession,
    registered: Callable[[ArcDefinition], None],
    tmp_path: Path,
    players: int,
):
    arc = briefing_arc(tmp_path, []).model_copy(deep=True)
    for response in arc.beats[0].phases[0].timed_responses:
        if response.kind == "repeat":
            response.max_count = 2
    registered(arc)
    seated = await seat_session(db, arc, players=players)
    session_id = seated.session_id
    rec = Recorder()
    await tick(db, session_id, at(0), rec)
    state = await current_phase(db, session_id)
    assert state is not None
    definition = timed_responses._resolve_windows(arc.beats[0].phases[0])
    prompts = {prompt.response_id: prompt for prompt in definition.timed_responses}
    assert 39_000 <= prompts["hunch_nancy"].start_ms <= 41_000
    assert state.deadline_at is not None
    assert 170 <= (aware(state.deadline_at) - at(0)).total_seconds() <= 200
    opening = await round_view(db, session_id, at(0))
    assert max(line["hints"]["duration_ms"] for line in opening.lines) <= 20_000
    first, second = seated.participants[:2]

    async def tap(player, prompt_id, option, request=None):
        prompt = prompts[prompt_id]
        return await timed_responses.submit(
            db,
            session_id,
            player,
            state.entry,
            prompt_id,
            option,
            request or uuid4(),
            at(prompt.start_ms / 1000 + 0.1),
        )

    await tap(first, "hunch_nancy", "suspicious")
    with pytest.raises(RoundError, match="timed_response_recorded"):
        await tap(first, "hunch_nancy", "not_them")
    reloaded = await timed_responses.read(
        db, session_id, first, at(prompts["hunch_nancy"].start_ms / 1000 + 0.2)
    )
    assert reloaded["responses"][0]["selected"] == "suspicious"
    assert (
        await timed_responses.read(
            db, session_id, second, at(prompts["hunch_nancy"].start_ms / 1000 + 0.1)
        )
    )["responses"][0]["selected"] is None
    for prompt_id in ("hunch_nigel", "hunch_lula", "hunch_freddy"):
        for player in seated.participants:
            await tap(player, prompt_id, "not_them")
    for player in seated.participants:
        request = uuid4()
        investigate = prompts["investigate"]
        when = (
            at((investigate.retry_start_ms + 100) / 1000)
            if player == second
            else at((investigate.start_ms + 100) / 1000)
        )
        await timed_responses.submit(
            db,
            session_id,
            player,
            state.entry,
            "investigate",
            "practice_bathroom",
            request,
            when,
        )
        view = await timed_responses.submit(
            db,
            session_id,
            player,
            state.entry,
            "investigate",
            "practice_bathroom",
            request,
            when,
        )
        assert view["balance"] == 1 and len(view["findings"]) == 1
    await tap(first, "share", "keep")
    public = await round_view(
        db, session_id, at(prompts["share"].start_ms / 1000 + 0.1)
    )
    assert all(not line.get("public_responses") for line in public.lines)
    await tap(second, "share", "show")
    public = await round_view(
        db, session_id, at(prompts["share"].start_ms / 1000 + 0.1)
    )
    assert len(public.lines[0]["public_responses"]) == 1
    for player in seated.participants:
        await tap(player, "accuse", "cleaning_team")
    before = await round_view(db, session_id, at(prompts["accuse"].start_ms / 1000 + 1))
    assert all("picks" not in result for result in before.lines[0]["public_responses"])
    after = await round_view(
        db, session_id, at(prompts["accuse"].public_after_ms / 1000 + 0.1)
    )
    accusation = next(
        result for result in after.lines[0]["public_responses"] if result.get("picks")
    )
    assert accusation["correct_option"] is None
    after = await round_view(
        db, session_id, at(prompts["accuse"].public_after_ms / 1000 + 1.6)
    )
    accusation = next(
        result for result in after.lines[0]["public_responses"] if result.get("picks")
    )
    assert accusation["correct_count"] == players
    hunches = [
        result
        for result in after.lines[0]["public_responses"]
        if result["label"].startswith("Your first hunch")
    ]
    assert len(hunches) == 4
    assert sorted(result["response_count"] for result in hunches) == [
        1,
        players,
        players,
        players,
    ]
    summary = next(
        result
        for result in after.lines[0]["public_responses"]
        if result.get("kind") == "summary"
    )
    assert summary["response_count"] == 1 + 3 * players
    assert summary["correct_count"] == 3 * players
    await tap(first, "race", "flush")
    await tap(first, "race", "flush")
    with pytest.raises(RoundError, match="timed_response_limit"):
        await tap(first, "race", "flush")
    await tap(second, "race", "flush")
    if players == 4:
        await tap(second, "race", "flush")
    after_race = await timed_responses.read(
        db, session_id, first, at(prompts["race"].start_ms / 1000 + 10)
    )
    assert after_race["balance"] == (2 if players == 2 else 1)
    assert len(after_race["earned"]) == (1 if players == 2 else 0)
    assert await remaining_budget(db, session_id, first) == arc.choice_config.budget
    with pytest.raises(RoundError):
        await timed_responses.submit(
            db,
            session_id,
            first,
            state.entry,
            "investigate",
            "practice_bathroom",
            uuid4(),
            at(0),
        )


@pytest.mark.asyncio
async def test_a_case_briefing_is_read_to_seated_players_and_kept_out_of_the_arc(
    db: AsyncSession,
    registered: Callable[[ArcDefinition], None],
    tmp_path: Path,
):
    arc = briefing_arc(tmp_path, BRIEFING_LINES)
    registered(arc)
    seated = await seat_session(db, arc, players=2, start=False)
    lobby = await room_view(db, seated.session_id, at(0))
    assert "lighthouse" not in repr(lobby)

    seated = await seat_session(db, arc, players=2)
    rec = Recorder()
    await tick(db, seated.session_id, at(0), rec)
    state = await current_phase(db, seated.session_id)
    assert state is not None and state.deadline_at is not None
    await tick(db, seated.session_id, aware(state.deadline_at), rec)
    view = await room_view(db, seated.session_id, aware(state.deadline_at))
    assert [line["text"] for line in view.lines] == BRIEFING_LINES
    assert {line["speaker"] for line in view.lines} == {"Vesper"}
    assert {line["hints"]["scene_id"] for line in view.lines} == {"briefing"}
    sent = [
        event
        for event in rec.of_type("phase_line")
        if event.payload["beat_id"] == "briefing_room"
    ]
    assert [event.payload["text"] for event in sent] == BRIEFING_LINES
    assert {event.target_audience.value for event in sent} == {"shared_display"}

    # The public arc file holds none of it, and only its generic fallback.
    public = Path(__file__).parents[2] / "nightcap" / "agency-race-1a.arc.json"
    assert "lighthouse" not in public.read_text(encoding="utf-8")


@pytest.mark.asyncio
async def test_one_page_brief_and_pin_are_progressive_and_private(
    db: AsyncSession,
    registered: Callable[[ArcDefinition], None],
    tmp_path: Path,
):
    arc = briefing_arc(tmp_path, BRIEFING_LINES)
    path = Path(arc.case_file)
    written = json.loads(path.read_text(encoding="utf-8"))
    written["brief_page"] = {
        "summary": "An incident needs investigating.",
        "where": "A fictional lighthouse",
        "when": "At dusk",
        "people": [
            {"cast_id": "marlowe", "description": "A visitor", "line": 0},
            {"cast_id": "pinecone", "description": "A guest", "line": 1},
        ],
    }
    path.write_text(json.dumps(written), encoding="utf-8")
    registered(arc)
    seated = await seat_session(db, arc, players=2, start=False)
    await SessionService().start_session(db, seated.session_id, alternate_opening=True)
    rec = Recorder()
    await tick(db, seated.session_id, at(0), rec)
    assert await case_brief.public(db, seated.session_id, at(0)) is None
    await tick(db, seated.session_id, at(20), rec)
    first, second = seated.participants
    initial = await case_brief.public(db, seated.session_id, at(20))
    assert [person["id"] for person in initial["people"]] == ["marlowe"]
    # Known from the first line, so a screen can tell which lines to stage.
    assert initial["introductions"] == sorted(
        {person["line"] for person in written["brief_page"]["people"]}
    )
    assert "pin" not in initial and not initial["questions_visible"]
    await case_brief.set_pin(db, seated.session_id, first, "marlowe", at(20))
    assert (await case_brief.private(db, seated.session_id, first, at(20)))[
        "pin"
    ] == "marlowe"
    assert (await case_brief.private(db, seated.session_id, second, at(20)))[
        "pin"
    ] is None
    first_line = (await round_view(db, seated.session_id, at(20))).lines[0]
    next_line = at(20 + first_line["hints"]["duration_ms"] / 1000 + 0.1)
    await case_brief.set_pin(db, seated.session_id, first, "pinecone", next_line)
    assert (await case_brief.private(db, seated.session_id, first, next_line))[
        "pin"
    ] == "pinecone"
    assert "pin" not in await case_brief.public(db, seated.session_id, next_line)
    state = await current_phase(db, seated.session_id)
    assert state is not None and state.deadline_at is not None
    await tick(db, seated.session_id, aware(state.deadline_at), rec)
    page = await case_brief.private(
        db, seated.session_id, first, aware(state.deadline_at)
    )
    assert page["pin"] is None and page["questions_visible"]
    assert page["sleuths"] == arc.choice_config.budget
    assert await case_brief.read_pin(db, seated.session_id, first) == "pinecone"
    with pytest.raises(RoundError, match="invalid_response"):
        await case_brief.set_pin(
            db, seated.session_id, first, "marlowe", aware(state.deadline_at)
        )
    now = aware(state.deadline_at) + timedelta(seconds=1)
    await host_move_on(db, seated.session_id, now, rec)
    await choose(db, seated.session_id, first, "brief-ledger", "o_ledger", now, rec)
    assert (await case_brief.public(db, seated.session_id, now))["shared"] == []
    assert (await case_brief.private(db, seated.session_id, first, now))[
        "find_count"
    ] > 0
    await share_finding(db, seated.session_id, first, "o_ledger", now, rec)
    public = await case_brief.public(db, seated.session_id, now)
    assert (
        public["shared_count"] > 0
        and "pin" not in public
        and "find_count" not in public
    )
    assert (await case_brief.private(db, seated.session_id, second, now))[
        "shared"
    ] == public["shared"]


def test_the_public_briefing_beat_holds_only_the_generic_fallback():
    """Real briefing text belongs in the private case file (D-153): moving it
    into the arc changes these lines and fails here."""
    (beat,) = [b for b in agency_arc().beats if b.beat_id == "briefing_room"]
    (phase,) = beat.phases or []
    assert phase.source == "case_briefing"
    assert [line.text for line in phase.lines] == [
        "Briefing. A client has a problem, you have sleuths, and I have a "
        "reputation to protect.",
        "Find out who did it, why and how, and what proves it. File your best "
        "case at Last Call.",
    ]


@pytest.mark.asyncio
async def test_a_long_briefing_stretches_the_beat_so_nothing_is_cut_off(
    db: AsyncSession,
    registered: Callable[[ArcDefinition], None],
    tmp_path: Path,
):
    long = [
        f"Line {n}. " + "The gulls held their meeting on the jetty. " * 4
        for n in range(8)
    ]
    arc = briefing_arc(tmp_path, long)
    registered(arc)
    seated = await seat_session(db, arc, players=2)
    rec = Recorder()
    await tick(db, seated.session_id, at(0), rec)
    tutorial = await current_phase(db, seated.session_id)
    assert tutorial is not None and tutorial.deadline_at is not None
    entered = aware(tutorial.deadline_at)
    await tick(db, seated.session_id, entered, rec)
    state = await current_phase(db, seated.session_id)
    assert state is not None and state.beat_id == "briefing_room"
    needed = ceil(sum(reading_ms(text) for text in long) / 1000)
    assert needed > arc.beats[1].phases[0].seconds  # type: ignore[index]
    assert aware(state.deadline_at) == entered + timedelta(seconds=needed)
