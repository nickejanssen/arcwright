"""Battle of Wits plays until there is a winner (#536, D-163).

Lives, knockouts, the question limit, the tie rules and fresh questions for
each new quiz. Everything is made up.
"""

import json
from datetime import timedelta
from shutil import copytree

import pytest

from engine.events.bus import SessionEventBus
from engine.mini_games.resolver import resolve_mini_game_package_snapshot
from engine.tests.rounds_support import phased_arc, seat_session
from engine.tests.test_battle_of_wits import PACKAGE, START, aware, db, runtime, view

# Shared fixtures, named here so they count as used.
__all__ = ["db"]

IDS = ["a", "b", "c", "d"]
RIGHT, WRONG = "right", "wrong"


def choice_question(number: int) -> dict:
    return {
        "kind": "choice",
        "prompt": f"Invented question {number}",
        "options": [{"id": x, "label": x.upper()} for x in IDS],
        "answer": ["a"],
    }


def sort_question() -> dict:
    return {**choice_question(0), "kind": "sort", "answer": IDS}


class Quiz:
    """One invented package and one seated session."""

    def __init__(self, db, seated, package) -> None:
        self.db, self.seated, self.package = db, seated, package
        self.run = None
        self.clock = START
        self.count = 0

    @property
    def people(self) -> list[str]:
        return [str(p) for p in self.seated.participants]

    async def start(self):
        snapshot = await resolve_mini_game_package_snapshot(
            self.db,
            session_id=self.seated.session_id,
            package_path=self.package,
            quality_tier="low",
        )
        self.clock += timedelta(hours=1)
        game = runtime(self.db, self.clock, SessionEventBus())
        self.run = await game.create_run(self.seated.session_id, snapshot)
        await game.start_run(self.run.run_id)
        return self.run

    def stage(self) -> dict:
        return view(self.run)["stage"]

    def lives(self) -> list[int]:
        return [self.stage()["lives"][str(c)] for c in self.seated.characters]

    async def answer(self, seat: int, payload: dict):
        self.count += 1
        index = self.stage()["index"]
        return await runtime(self.db, self.clock).submit_action(
            self.run.run_id,
            f"s{self.count}",
            self.seated.characters[seat],
            {"question_index": index, **payload},
        )

    async def next(self) -> None:
        self.clock = aware(self.run.deadline) + timedelta(milliseconds=1)
        await runtime(self.db, self.clock).check_timeout(self.run.run_id)

    async def ask(self, *marks: str | None) -> None:
        """Each seat answers right, wrong or not at all; then the reveal."""
        for seat, mark in enumerate(marks):
            if mark is not None:
                # "d" is never one of the two options catch-up help strikes out.
                option = "a" if mark == RIGHT else "d"
                await self.answer(seat, {"action": "choice", "option_id": option})
        if self.stage()["phase"] == "question":
            # Somebody has not answered, so only the clock closes it.
            await self.next()
        assert self.stage()["phase"] == "reveal"


@pytest.fixture()
def make_quiz(db, registered, tmp_path):
    async def make(players=2, *, lives=2, max_questions=15, questions=None) -> Quiz:
        arc = phased_arc()
        registered(arc)
        seated = await seat_session(db, arc, players=players, start=False)
        package = tmp_path / "battle-of-wits"
        copytree(PACKAGE, package)
        path = package / "definitions/0.1.0.json"
        definition = json.loads(path.read_text(encoding="utf-8"))
        definition["duration_seconds"] = 1000
        definition["rules"].update(lives=lives, max_questions=max_questions)
        path.write_text(json.dumps(definition), encoding="utf-8")
        bank = questions or [choice_question(n) for n in range(30)]
        (package / "server/questions-0.1.0.json").write_text(
            json.dumps({"questions": bank}), encoding="utf-8"
        )
        return Quiz(db, seated, package)

    return make


@pytest.mark.asyncio
async def test_the_quiz_ends_when_one_player_is_left(make_quiz, no_model_calls):
    quiz = await make_quiz(3)
    await quiz.start()
    await quiz.ask(RIGHT, WRONG, RIGHT)
    assert quiz.lives() == [2, 1, 2]
    await quiz.next()
    await quiz.ask(RIGHT, None, WRONG)  # no answer costs a life too
    assert quiz.lives() == [2, 0, 1]
    assert quiz.stage()["out"] == [str(quiz.seated.characters[1])]
    await quiz.next()
    await quiz.ask(RIGHT, None, WRONG)
    assert quiz.run.status == "active"
    await quiz.next()
    assert quiz.run.status == "completed"
    first, second, third = quiz.people
    assert quiz.run.outcome["standing"] == [[first], [third], [second]]


@pytest.mark.asyncio
async def test_a_player_with_no_lives_answers_from_the_van(make_quiz, no_model_calls):
    quiz = await make_quiz(3, lives=1)
    await quiz.start()
    await quiz.ask(RIGHT, RIGHT, WRONG)
    out = str(quiz.seated.characters[2])
    assert quiz.stage()["van"] == {out: 0}
    await quiz.next()
    assert view(quiz.run, quiz.seated.characters[2])["player"][out] == {
        "locked": False,
        "out": True,
    }
    await quiz.ask(RIGHT, RIGHT, RIGHT)
    stage = quiz.stage()
    assert stage["van"] == {out: 4}
    assert stage["van_correct"] == [out]
    # The van wins nothing: not counted as right, and no points on the floor.
    assert out not in stage["correct"]
    assert stage["scores"][out] == 0


@pytest.mark.asyncio
async def test_the_van_changes_no_ranking(make_quiz, no_model_calls):
    quiz = await make_quiz(3, lives=1, max_questions=4)
    await quiz.start()
    await quiz.ask(RIGHT, WRONG, WRONG)
    await quiz.next()
    assert quiz.run.status == "completed"
    first, second, third = quiz.people
    assert quiz.run.outcome["standing"] == [[first], sorted([second, third])]


@pytest.mark.asyncio
async def test_a_van_score_does_not_break_a_tie_on_the_floor(make_quiz, no_model_calls):
    quiz = await make_quiz(4, lives=1, max_questions=3)
    await quiz.start()
    await quiz.ask(RIGHT, RIGHT, WRONG, WRONG)
    await quiz.next()
    # Seat 2 answers well from the van; seat 3 does not.
    await quiz.ask(RIGHT, RIGHT, RIGHT, WRONG)
    await quiz.next()
    await quiz.ask(RIGHT, RIGHT, RIGHT, WRONG)
    await quiz.next()
    first, second, third, fourth = quiz.people
    assert quiz.run.outcome["standing"] == [
        sorted([first, second]),
        sorted([third, fourth]),
    ]
    seats = [str(c) for c in quiz.seated.characters]
    assert quiz.run.outcome["van"] == {seats[2]: 8, seats[3]: 0}


@pytest.mark.asyncio
async def test_a_silent_van_stops_holding_questions_up(make_quiz, no_model_calls):
    quiz = await make_quiz(3, lives=1)
    await quiz.start()
    await quiz.ask(RIGHT, RIGHT, WRONG)
    await quiz.next()
    # The first van question waits for the van, up to its time.
    await quiz.answer(0, {"action": "choice", "option_id": "a"})
    await quiz.answer(1, {"action": "choice", "option_id": "a"})
    assert quiz.stage()["phase"] == "question"
    await quiz.next()
    await quiz.next()
    # Silent last time: the two still in close the next one themselves.
    await quiz.answer(0, {"action": "choice", "option_id": "a"})
    await quiz.answer(1, {"action": "choice", "option_id": "a"})
    assert quiz.stage()["phase"] == "reveal"


@pytest.mark.asyncio
async def test_nobody_loses_when_everyone_left_would_go_out(make_quiz, no_model_calls):
    quiz = await make_quiz(2, lives=1)
    await quiz.start()
    await quiz.ask(WRONG, None)
    assert quiz.lives() == [1, 1]
    assert quiz.stage()["out"] == []
    await quiz.next()
    assert quiz.run.status == "active"
    await quiz.ask(RIGHT, WRONG)
    await quiz.next()
    assert quiz.run.status == "completed"
    assert quiz.run.outcome["standing"] == [[p] for p in quiz.people]


@pytest.mark.asyncio
async def test_everyone_missing_with_lives_to_spare_costs_each_one(
    make_quiz, no_model_calls
):
    quiz = await make_quiz(2)
    await quiz.start()
    await quiz.ask(WRONG, WRONG)
    assert quiz.lives() == [1, 1]


@pytest.mark.asyncio
async def test_a_lone_player_plays_until_out_of_lives(make_quiz, no_model_calls):
    quiz = await make_quiz(1)
    await quiz.start()
    await quiz.ask(WRONG)
    await quiz.next()
    await quiz.ask(WRONG)
    await quiz.next()
    assert quiz.run.status == "completed"


@pytest.mark.asyncio
async def test_a_room_that_never_answers_still_finishes(make_quiz, no_model_calls):
    quiz = await make_quiz(2, max_questions=4)
    await quiz.start()
    while quiz.run.status == "active":
        await quiz.next()
    assert quiz.run.status == "timed_out"
    assert quiz.run.outcome["standing"] == [sorted(quiz.people)]


@pytest.mark.asyncio
async def test_at_the_limit_lives_rank_before_points(make_quiz, no_model_calls):
    quiz = await make_quiz(3, lives=3, max_questions=3)
    await quiz.start()
    # Seats 0 and 1 end level on 2 lives and 8 points; seat 2 keeps all 3.
    for marks in ((RIGHT, WRONG, RIGHT), (RIGHT, RIGHT, RIGHT), (WRONG, RIGHT, RIGHT)):
        await quiz.ask(*marks)
        await quiz.next()
    assert quiz.run.status == "completed"
    first, second, third = quiz.people
    assert quiz.run.outcome["standing"] == [[third], sorted([first, second])]


@pytest.mark.asyncio
async def test_equal_lives_are_split_by_points(make_quiz, no_model_calls):
    questions = [sort_question()]
    quiz = await make_quiz(2, questions=questions)
    await quiz.start()
    await quiz.answer(0, {"action": "sort", "order": IDS})
    await quiz.answer(1, {"action": "sort", "order": ["a", "b", "d", "c"]})
    await quiz.next()
    assert quiz.lives() == [2, 2]  # two in place keeps the life
    await quiz.next()
    assert quiz.run.outcome["standing"] == [[p] for p in quiz.people]


@pytest.mark.asyncio
async def test_a_sort_with_fewer_than_two_in_place_costs_a_life(
    make_quiz, no_model_calls
):
    quiz = await make_quiz(2, questions=[sort_question()])
    await quiz.start()
    await quiz.answer(0, {"action": "sort", "order": IDS})
    await quiz.answer(1, {"action": "sort", "order": ["a", "c", "d", "b"]})
    await quiz.next()
    assert quiz.lives() == [2, 1]


@pytest.mark.asyncio
async def test_among_players_who_are_out_lasting_longer_ranks_higher(
    make_quiz, no_model_calls
):
    quiz = await make_quiz(3, lives=1)
    await quiz.start()
    await quiz.ask(RIGHT, RIGHT, WRONG)
    await quiz.next()
    await quiz.ask(RIGHT, WRONG, None)
    await quiz.next()
    assert quiz.run.outcome["standing"] == [[p] for p in quiz.people]


@pytest.mark.asyncio
async def test_finishing_early_ranks_on_closed_questions(make_quiz, db, no_model_calls):
    quiz = await make_quiz(2, lives=3)
    await quiz.start()
    await quiz.ask(RIGHT, WRONG)
    await quiz.next()
    # The host ends the quiz while question 2 is open and unanswered.
    await runtime(db, quiz.clock).resolve_run(quiz.run.run_id)
    assert list(quiz.run.outcome["lives"].values()).count(2) == 1
    assert quiz.run.outcome["standing"] == [[p] for p in quiz.people]


def asked(quiz: Quiz) -> list[str]:
    return [
        q["prompt"]
        for q in quiz.run.definition_snapshot["resolved_content"]["questions"]
    ]


async def play(quiz: Quiz, questions: int) -> list[str]:
    """Start a quiz, show ``questions`` questions, then cancel it."""
    await quiz.start()
    shown = [quiz.stage()["prompt"]]
    while len(shown) < questions:
        await quiz.next()
        await quiz.next()
        shown.append(quiz.stage()["prompt"])
    await runtime(quiz.db, quiz.clock).cancel_run(quiz.run.run_id)
    return shown


def prompts(*numbers: int) -> list[str]:
    return [f"Invented question {n}" for n in numbers]


@pytest.mark.asyncio
async def test_a_new_quiz_starts_with_questions_not_yet_asked(
    make_quiz, no_model_calls
):
    quiz = await make_quiz(
        2, lives=9, max_questions=3, questions=[choice_question(n) for n in range(7)]
    )
    assert await play(quiz, 2) == prompts(0, 1)
    # Drawn but never shown, question 2 is still fresh.
    assert await play(quiz, 3) == prompts(2, 3, 4)
    # Two fresh ones left, then the one asked longest ago.
    assert await play(quiz, 3) == prompts(5, 6, 0)
    assert asked(quiz) == prompts(5, 6, 0)
    assert await play(quiz, 3) == prompts(1, 2, 3)


@pytest.mark.asyncio
async def test_the_run_must_fit_its_duration_whatever_it_draws(
    make_quiz, no_model_calls
):
    quiz = await make_quiz(2, max_questions=2)
    path = quiz.package / "definitions/0.1.0.json"
    definition = json.loads(path.read_text(encoding="utf-8"))
    definition["duration_seconds"] = 33  # two questions need 2 x (12 + 5)
    path.write_text(json.dumps(definition), encoding="utf-8")
    with pytest.raises(ValueError, match="exceed its duration"):
        await quiz.start()


@pytest.mark.asyncio
async def test_a_quiz_saved_mid_reveal_before_the_update_moves_on(
    make_quiz, no_model_calls
):
    quiz = await make_quiz(2)
    await quiz.start()
    await quiz.ask(RIGHT, RIGHT)
    record = dict(quiz.run.clue_unlock_record)
    state = dict(record["runtime_state"])
    state["stage"] = {k: v for k, v in state["stage"].items() if k != "last"}
    record["runtime_state"] = state
    quiz.run.clue_unlock_record = record
    await quiz.db.flush()
    await quiz.next()
    assert quiz.stage()["index"] == 1


@pytest.mark.asyncio
async def test_the_reveal_says_who_paid_and_who_was_spared(make_quiz, no_model_calls):
    quiz = await make_quiz(3, lives=1)
    await quiz.start()
    # Everyone on a last heart misses together: nobody pays.
    await quiz.ask(WRONG, WRONG, None)
    assert quiz.stage()["lost"] == []
    assert quiz.stage()["half"] == []
    await quiz.next()
    await quiz.ask(RIGHT, RIGHT, None)
    assert quiz.stage()["lost"] == [str(quiz.seated.characters[2])]


@pytest.mark.asyncio
async def test_the_van_does_not_keep_a_silent_quiz_going(make_quiz, no_model_calls):
    quiz = await make_quiz(3, lives=1)
    set_rules(quiz, idle_limit=1)
    await quiz.start()
    await quiz.ask(RIGHT, RIGHT, WRONG)
    await quiz.next()
    await quiz.ask(None, None, RIGHT)
    assert quiz.stage()["last"] is True


def set_rules(quiz: Quiz, **rules: int) -> None:
    path = quiz.package / "definitions/0.1.0.json"
    definition = json.loads(path.read_text(encoding="utf-8"))
    definition["rules"].update(rules)
    path.write_text(json.dumps(definition), encoding="utf-8")


@pytest.mark.asyncio
async def test_no_answer_is_taken_during_the_countdown(make_quiz, db, no_model_calls):
    quiz = await make_quiz(2)
    set_rules(quiz, countdown_seconds=3)
    await quiz.start()
    stage = view(quiz.run)["stage"]
    async with db.begin_nested() as savepoint:
        early = await quiz.answer(0, {"action": "choice", "option_id": "a"})
        assert not early.is_accepted
        assert early.rejection_reason == "answers are not open yet"
        await savepoint.rollback()
    assert stage["answer_seconds"] == 12


@pytest.mark.asyncio
async def test_a_room_that_stops_answering_ends_the_quiz_early(
    make_quiz, no_model_calls
):
    quiz = await make_quiz(2, lives=5)
    set_rules(quiz, idle_limit=2)
    await quiz.start()
    await quiz.ask(RIGHT, WRONG)
    await quiz.next()
    # One silent question, then an answer, starts the count again.
    for marks in ((None, None), (WRONG, None), (None, None)):
        await quiz.ask(*marks)
        assert quiz.stage()["last"] is False
        await quiz.next()
    await quiz.ask(None, None)
    assert quiz.stage()["last"] is True
    await quiz.next()
    assert quiz.run.status == "completed"
    assert quiz.stage()["index"] < quiz.stage()["total"] - 1


@pytest.mark.asyncio
async def test_a_pause_keeps_the_rest_of_the_countdown_and_the_reveal(
    make_quiz, db, no_model_calls
):
    quiz = await make_quiz(2)
    set_rules(quiz, countdown_seconds=3)
    await quiz.start()

    async def pause_for_a_while(into: int) -> None:
        opened = aware(quiz.run.deadline)
        quiz.clock += timedelta(seconds=into)
        await runtime(db, quiz.clock).pause_run(quiz.run.run_id)
        quiz.clock += timedelta(minutes=5)
        await runtime(db, quiz.clock).resume_run(quiz.run.run_id)
        assert aware(quiz.run.deadline) - opened == timedelta(minutes=5)

    # One second into the countdown: two are still to run.
    await pause_for_a_while(1)
    async with db.begin_nested() as savepoint:
        early = await quiz.answer(0, {"action": "choice", "option_id": "a"})
        assert early.rejection_reason == "answers are not open yet"
        await savepoint.rollback()
    await db.refresh(quiz.run)
    quiz.clock += timedelta(seconds=2)
    for seat in (0, 1):
        assert (
            await quiz.answer(seat, {"action": "choice", "option_id": "a"})
        ).is_accepted
    assert quiz.stage()["phase"] == "reveal"
    # The reveal keeps what it had left, too.
    await pause_for_a_while(2)
    assert quiz.stage()["phase"] == "reveal"
    await quiz.next()
    assert quiz.stage()["index"] == 1
