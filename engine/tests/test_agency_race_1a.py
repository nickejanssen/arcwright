"""The registered 1a schedule, exercised with synthetic case content."""

from __future__ import annotations

import json
from collections.abc import AsyncIterator, Callable
from datetime import timedelta
from pathlib import Path

import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import AsyncSession

from engine.arc.models import ArcDefinition
from engine.arc.registry import load_arc_definition
from engine.db.testing import make_sqlite_session_factory
from engine.events.bus import SessionEventBus
from engine.mini_games.plugins import default_registry
from engine.mini_games.runtime import MiniGameRuntime
from engine.session.choices import choose, remaining_budget
from engine.session.phases import (
    current_phase,
    host_move_on,
    lock_theory,
    mark_ready,
    save_theory_draft,
    tick,
)
from engine.tests.rounds_support import VALID_CASE, Recorder, at, seat_session, where
from engine.tests.test_battle_of_wits import aware, choice
from engine.tests.test_spine_headless import entered_once, phase_order

ARC_ID = "nightcap-agency-race-1a"
ROUNDS = [f"round_{number}" for number in range(1, 5)]
OPENING = ["opening", "how_to_play"]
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
    # Every round of investigating is kept so the case stays solvable and fair; only
    # the first has a mini-game until the others are built.
    rounds = [
        beat
        for beat in arc.beats
        if any(phase.kind.value == "choices" for phase in beat.phases or [])
    ]
    assert [beat.beat_id for beat in rounds] == ROUNDS
    assert [beat.mini_game_slots for beat in rounds] == [1, 0, 0, 0]
    (binding,) = rounds[0].mini_games or []
    assert binding.game_id == "battle-of-wits"
    assert not binding.release_content
    assert binding.reward is not None
    assert (binding.reward.kind, binding.reward.amount, binding.reward.to) == (
        "investigation",
        1,
        "top_ranked",
    )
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
            assert (phase.advance, phase.seconds) == (
                "timed",
                60 if beat == "resolution" else 30,
            )
        elif kind == "bridge":
            assert (phase.advance, phase.seconds) == ("timed", 10)
        elif kind == "recap":
            assert (phase.advance, phase.seconds) == ("timed", 30)
    quiz = phases["round_1", "mini_game"]
    assert (quiz.briefing_seconds, quiz.result_hold_seconds) == (BRIEFING, QUIZ_RESULT)
    commit = phases["finale", "commit"]
    assert (commit.seconds, commit.briefing_seconds) == (LAST_CALL, BRIEFING)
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
        line
        for beat in arc.beats
        for phase in beat.phases or []
        for line in phase.lines
    ]
    assert len({line.speaker for line in lines}) == 1
    assert all(line.speaker for line in lines)
    assert not any("look into" in line.text.lower() for line in lines)


def synthetic_case(tmp_path: Path) -> Path:
    fixture = json.loads(VALID_CASE.read_text(encoding="utf-8"))
    mapped = dict(zip(("beat_one", "beat_two", "beat_three"), ROUNDS[:3], strict=True))
    for opportunity in fixture["opportunities"]:
        beats = [mapped[beat] for beat in opportunity["beats"]]
        if "round_3" in beats:
            beats.append("round_4")
        opportunity["beats"] = beats
    path = tmp_path / "case.json"
    path.write_text(json.dumps(fixture), encoding="utf-8")
    return path


@pytest.mark.asyncio
@pytest.mark.parametrize("players", [2, 4])
async def test_1a_plays_the_whole_evening_and_uses_the_quiz_standing(
    db: AsyncSession,
    registered: Callable[[ArcDefinition], None],
    monkeypatch: pytest.MonkeyPatch,
    no_model_calls: None,
    tmp_path: Path,
    players: int,
):
    arc = agency_arc().model_copy(
        update={
            "case_file": str(synthetic_case(tmp_path)),
            # The fixed copy: this test submits one of its option IDs.
            "mini_game_root": "engine/tests/fixtures/mini_games",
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

    async def run_out(state) -> None:
        nonlocal now
        assert state.deadline_at is not None
        deadline = aware(state.deadline_at)
        early = deadline - timedelta(seconds=1)
        assert await tick(db, seated.session_id, early, rec) == []
        now = deadline
        await tick(db, seated.session_id, now, rec)

    for beat in OPENING:
        await run_out(await expect(beat, "scene"))
    played = []
    for round_id in ROUNDS:
        await run_out(await expect(round_id, "scene"))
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
        await run_out(state)
        if round_id == "round_1":
            await run_out(await expect(round_id, "mini_game", briefing=True))
            await expect(round_id, "mini_game")
            game = MiniGameRuntime(
                db, SessionEventBus(), default_registry(), clock=lambda: now
            )
            run = await game.get_active_run(seated.session_id)
            assert run is not None
            played.append(run)
            await game.submit_action(
                run.run_id, "winner", seated.characters[0], choice(0, "four")
            )
            for _ in range(12):
                if run.status in ("completed", "timed_out"):
                    break
                now = aware(run.deadline) + timedelta(milliseconds=1)
                await tick(db, seated.session_id, now, rec)
            assert run.status in ("completed", "timed_out")
            assert not run.clue_unlock_record["unlocked"]
            # The result stays on screen until the room is ready.
            held = await current_phase(db, seated.session_id)
            assert held is not None and held.result_run_id == str(run.run_id)
            await run_out(held)
        if round_id != "round_4":
            await run_out(await expect(round_id, "bridge"))

    assert len(played) == 1
    assert played[0].outcome["standing"][0] == [str(seated.participants[0])]
    await run_out(await expect("finale", "commit", briefing=True))
    await expect("finale", "commit")
    assert await where(db, seated.session_id) == ("finale", "commit", "running")
    order = entered_once(await phase_order(db, seated.session_id))
    assert order[-2:] == [("round_4", "choices"), ("finale", "commit")]
    for player in seated.participants:
        await save_theory_draft(
            db,
            seated.session_id,
            player,
            {"slot_who": "marlowe", "slot_how": "c_how_true"},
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
    verdict = rec.of_type("endgame_result")[0].payload
    assert verdict["decided_by"] == "mini_game_wins"
    assert verdict["winners"] == []
    winner = rec.of_type("endgame_winner")[0].payload
    assert [player["participant_id"] for player in winner["winners"]] == [
        str(seated.participants[0])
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
            first_pause = (lines[0].get("hints") or {}).get("pause_before_ms", 0)
            arriving = first_pause + sum(
                max((line.get("hints") or {}).get("pause_before_ms", 0), 2000)
                for line in lines[1:]
            )
            reading = max(8000, 45 * sum(len(line["text"]) for line in lines))
            assert arriving + reading <= phase["seconds"] * 1000, beat["beat_id"]
