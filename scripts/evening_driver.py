"""Play one whole case 1a evening with pretend players against the real engine.

There is no second engine here: every step calls the same ``engine.session``
functions the API calls, on an in-memory database, with a clock the robot moves.
``evening_simulation.py`` picks who sits where and writes the report; the
whole-evening test (``engine/tests/test_agency_race_1a.py``) shares the clock and
the invented case from here.

Everything a pretend player does is made up. Nothing here is a playtest, and no
model is called.
"""

from __future__ import annotations

import json
from collections import Counter
from collections.abc import Awaitable, Callable, Iterator
from contextlib import contextmanager
from dataclasses import asdict, dataclass, field, is_dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path
from random import Random
from typing import Any
from unittest.mock import patch
from uuid import UUID

from sqlalchemy import select

from engine.arc.models import ArcDefinition
from engine.arc.registry import load_arc_definition
from engine.case.authored import AuthoredCase, check_theories
from engine.db.orm import Decision
from engine.db.testing import make_sqlite_session_factory
from engine.events.bus import SessionEventBus
from engine.events.models import AudienceTarget
from engine.mini_games.plugins import default_registry
from engine.mini_games.plugins._lock_race import is_hit
from engine.mini_games.runtime import MiniGameRuntime, RunStateError
from engine.session import (
    case_brief,
    choices,
    closing,
    commit_phase,
    conversation,
    phases,
    timed_responses,
)
from engine.session.case_seating import cached_arc_case
from engine.session.phases import RoundError, current_phase, tick
from engine.session.room_view import room_view
from engine.tests.rounds_support import VALID_CASE, Recorder, at, seat_session

ROOT = Path(__file__).resolve().parents[1]
ARC_ID = "nightcap-agency-race-1a"
ROUNDS = [f"round_{number}" for number in range(1, 5)]
OPENING = ("how_to_play", "briefing_room")
TYPES = ("shares", "hides", "gamer", "idle")
TYPE_LABELS = {
    "shares": "shares everything",
    "hides": "hides everything",
    "gamer": "good at mini-games, weak detective",
    "idle": "does nothing",
}
DETECTIVES = ("shares", "hides")
MODES = ("solved", "unsolved", "natural")
# Every module that looks an arc up by ID, so the pretend evening runs the
# chosen case without editing the registry.
_ARC_LOADERS = tuple(
    f"engine.session.{name}.load_arc_definition"
    for name in (
        "service",
        "phases",
        "choices",
        "closing",
        "site_plan",
        "room_view",
        "case_brief",
        "timed_responses",
    )
)
# A private value shorter than this is compared whole, not searched for.
_SUBSTRING_MIN = 12


def utc(value: datetime) -> datetime:
    """SQLite drops the zone."""
    return value if value.tzinfo else value.replace(tzinfo=timezone.utc)


class _RecordingBus(SessionEventBus):
    """The mini-game runtime publishes to its own bus; record it with the rest
    so its events are checked too."""

    def __init__(self, record: Recorder) -> None:
        super().__init__()
        self._record = record

    async def publish(self, event: Any) -> Any:
        return await self._record(await super().publish(event))


class Clock:
    """The robot's time. ``run_out`` lets a phase reach its deadline."""

    def __init__(self, db: Any, session_id: UUID, publish: Recorder) -> None:
        self.db = db
        self.session_id = session_id
        self.publish = publish
        self.now = at(0)

    async def tick(self) -> list[str]:
        return await tick(self.db, self.session_id, self.now, self.publish)

    async def run_out(self, state: Any, *, check_early: bool = False) -> None:
        assert state.deadline_at is not None, (
            f"{state.beat_id} {state.phase} has no deadline to run out"
        )
        deadline = utc(state.deadline_at)
        if check_early:
            early = deadline - timedelta(seconds=1)
            assert await tick(self.db, self.session_id, early, self.publish) == []
        self.now = deadline
        await self.tick()


def invented_case(directory: Path) -> Path:
    """The committed invented case, spread over 1a's four rounds."""
    fixture = json.loads(VALID_CASE.read_text(encoding="utf-8"))
    mapped = dict(zip(("beat_one", "beat_two", "beat_three"), ROUNDS[:3], strict=True))
    for opportunity in fixture["opportunities"]:
        beats = [mapped[beat] for beat in opportunity["beats"]]
        if "round_3" in beats:
            beats.append("round_4")
        opportunity["beats"] = beats
    path = directory / "case.json"
    path.write_text(json.dumps(fixture), encoding="utf-8")
    return path


def evening_arc(case_path: Path) -> ArcDefinition:
    arc = load_arc_definition(ARC_ID)
    assert arc is not None, f"{ARC_ID} is not registered"
    return arc.model_copy(update={"case_file": str(case_path)})


@contextmanager
def registered_arc(arc: ArcDefinition) -> Iterator[None]:
    patches = [patch(target, lambda _id, _arc=arc: _arc) for target in _ARC_LOADERS]
    for item in patches:
        item.start()
    try:
        yield
    finally:
        for item in reversed(patches):
            item.stop()


def _strings(value: Any) -> Iterator[str]:
    if is_dataclass(value) and not isinstance(value, type):
        value = asdict(value)
    if isinstance(value, dict):
        for key, item in value.items():
            yield from _strings(key)
            yield from _strings(item)
    elif isinstance(value, (list, tuple, set, frozenset)):
        for item in value:
            yield from _strings(item)
    elif isinstance(value, str):
        yield value


def _dicts(value: Any) -> Iterator[dict[str, Any]]:
    """Every mapping anywhere inside ``value``."""
    if is_dataclass(value) and not isinstance(value, type):
        value = asdict(value)
    if isinstance(value, dict):
        yield value
        value = list(value.values())
    if isinstance(value, (list, tuple)):
        for item in value:
            yield from _dicts(item)


def _keys_with_values(value: Any) -> Iterator[str]:
    if is_dataclass(value) and not isinstance(value, type):
        value = asdict(value)
    if isinstance(value, dict):
        for key, item in value.items():
            if item not in (None, "", {}, [], ()):
                yield str(key)
            yield from _keys_with_values(item)
    elif isinstance(value, (list, tuple)):
        for item in value:
            yield from _keys_with_values(item)


@dataclass
class Seat:
    number: int
    kind: str
    participant: UUID
    character: UUID
    held: set[str] = field(default_factory=set)
    texts: set[str] = field(default_factory=set)
    """Every private string this seat has been told."""
    opportunities: list[str] = field(default_factory=list)
    shared: list[str] = field(default_factory=list)
    choices: Counter = field(default_factory=Counter)
    led: int = 0
    led_findings: int = 0
    mini_wins: int = 0
    sleuths_won: int = 0
    sleuths_left: int = 0
    nothing_to_spend: list[str] = field(default_factory=list)
    filed: dict[str, str] = field(default_factory=dict)
    proof: str | None = None
    locked: bool = False


@dataclass
class Segment:
    """One stretch of the authored clock. ``offered`` holds the seat numbers
    that had something to do in it."""

    beat: str
    phase: str
    seconds: float
    fixed: bool
    offered: set[int] = field(default_factory=set)


def longest_wait(segments: list[Segment], number: int) -> tuple[float, str]:
    """The longest run of fixed-clock time in which a seat was offered nothing.
    Open-ended stretches it was not offered anything in add no time: how long
    they last depends on other people."""
    best, best_at, run, start = 0.0, "", 0.0, ""
    for segment in segments:
        if number in segment.offered:
            run = 0.0
            continue
        if not segment.fixed:
            continue
        if run == 0.0:
            start = f"{segment.beat} {segment.phase}"
        run += segment.seconds
        if run > best:
            end = f"{segment.beat} {segment.phase}"
            best, best_at = run, start if start == end else f"{start} to {end}"
    return best, best_at


class Evening:
    """One evening at one table."""

    def __init__(
        self,
        db: Any,
        arc: ArcDefinition,
        case: AuthoredCase,
        lineup: tuple[str, ...],
        mode: str,
        seed: int,
    ) -> None:
        self.db = db
        self.arc = arc
        self.case = case
        self.lineup = lineup
        self.mode = mode
        self.rng = Random(f"{seed}:{mode}:{','.join(lineup)}")
        self.seats: list[Seat] = []
        self.segments: list[Segment] = []
        self.phase_seconds: dict[tuple[str, str], list[float]] = {}
        self.leaks: Counter = Counter()
        self.rec = Recorder()
        self._events_seen = 0
        self._filing_over = False
        self._shared_places: dict[str, int] = {}
        self._public_concepts: set[str] = set()
        self._opening = frozenset(case.opening)
        self._concept_text = {c.concept_id: c.text for c in case.concepts}
        self._contents = {o.opportunity_id: o for o in case.opportunities}
        self._routes = self._routes_by_slot()
        self._needed = {c for routes in self._routes for r in routes for c in r}

    def _routes_by_slot(self) -> list[list[frozenset[str]]]:
        """For each answer card, the sets of concepts that prove an accepted
        answer, with whatever has to be held before they can be found."""
        slots = []
        for slot in self.case.solution:
            routes = []
            for answer in slot.accepted:
                need = set(answer.needs)
                if slot.kind == "concept" and slot.options is None:
                    need.add(answer.value)  # only a held concept can be picked
                while True:
                    more = {
                        concept
                        for o in self.case.opportunities
                        if need.intersection(o.gives)
                        for concept in o.requires
                    } - need
                    if not more:
                        break
                    need |= more
                routes.append(frozenset(need))
            slots.append(routes)
        return slots

    def _worth(self, gives: list[str], held: set[str]) -> float:
        """How much closer a look brings a seat to proving each card it cannot
        prove yet, by that card's nearest route."""
        total = 0.0
        for routes in self._routes:
            missing = [route - held for route in routes]
            if not missing or not all(missing):
                continue
            total += max(len(m.intersection(gives)) / len(m) ** 2 for m in missing)
        return total

    # --- privacy -------------------------------------------------------------

    def _secrets(self, viewer: Seat | None) -> list[tuple[int, str, str]]:
        """(owner seat, what it is, value) that ``viewer`` must not see. The
        public screen (``viewer`` None) must not see any private text at all,
        nor an unshared finding."""
        mine = viewer.texts if viewer else set()
        held = viewer.held if viewer else set()
        out: list[tuple[int, str, str]] = []
        for seat in self.seats:
            if seat is viewer:
                continue
            for text in seat.texts - mine:
                out.append((seat.number, "private text", text))
            for concept in seat.held - held - self._opening - self._public_concepts:
                out.append((seat.number, "unshared finding", concept))
        return out

    def _solution_sealed(self) -> bool:
        """The arc keeps the answer secret when no locked theory has the card it
        shows first. Worked out from what the robots filed."""
        if not self._filing_over:
            return False
        if not any(
            phase.unsolved_lines
            for beat in self.arc.beats
            for phase in beat.phases or ()
        ):
            return False
        first = next(s for s in self.case.solution if s.shown_first)
        return not any(
            seat.locked
            and seat.filed.get(first.slot_id) in {a.value for a in first.accepted}
            for seat in self.seats
        )

    def _without_reveals(self, value: Any) -> Any:
        """``value`` without the two things the ending tells the room on
        purpose: each player's filed first card, and a solver's filed proof.
        Both are dropped only where they match what that player filed."""
        if is_dataclass(value) and not isinstance(value, type):
            value = asdict(value)
        if isinstance(value, (list, tuple)):
            return [self._without_reveals(item) for item in value]
        if not isinstance(value, dict):
            return value
        out = {key: self._without_reveals(item) for key, item in value.items()}
        who = out.get("participant_id")
        seat = next((s for s in self.seats if str(s.participant) == who), None)
        if seat is None or not seat.locked or not self._filing_over:
            return out
        answer = out.get("answer")
        first = next(s for s in self.case.solution if s.shown_first)
        if isinstance(answer, dict) and answer.get("value") == seat.filed.get(
            first.slot_id
        ):
            del out["answer"]
        proof = out.get("proof")
        if (
            isinstance(proof, dict)
            and seat.number in self._solvers()
            and proof.get("concept_id") == seat.proof
            and proof.get("text") == self._concept_text.get(seat.proof)
        ):
            del out["proof"]
        return out

    def check(self, viewer: Seat | None, payload: Any, source: str) -> None:
        who = f"seat {viewer.number}" if viewer else "the shared screen"
        if self._solution_sealed():
            if {"correct_count", "right"}.intersection(_keys_with_values(payload)):
                self.leaks[f"{who} saw a sealed score in {source}"] += 1
        else:
            self._check_ownership(viewer, payload, source)
        payload = self._without_reveals(payload)
        seen = list(_strings(payload))
        exact = set(seen)
        whole = "\n".join(seen)
        for owner, what, value in self._secrets(viewer):
            if value in exact or (len(value) >= _SUBSTRING_MIN and value in whole):
                self.leaks[f"{who} saw seat {owner}'s {what} in {source}"] += 1
        if viewer is None:
            drafts = {"answers", "proof", "theory"}.intersection(
                _keys_with_values(payload)
            )
            for key in sorted(drafts):
                self.leaks[f"{who} saw a '{key}' field in {source}"] += 1

    def _check_ownership(self, viewer: Seat, payload: Any, source: str) -> None:
        """A theory or a result on a phone must be that player's own. Their
        public IDs alone would not give a wrong one away."""
        for item in _dicts(payload):
            if {"answers", "proof"} <= item.keys() and (
                item["answers"],
                item["proof"],
            ) not in (({}, None), (viewer.filed, viewer.proof)):
                self.leaks[
                    f"seat {viewer.number} saw a theory that is not theirs in {source}"
                ] += 1
            if {"participant_id", "sealed"} <= item.keys() and item[
                "participant_id"
            ] != str(viewer.participant):
                self.leaks[
                    f"seat {viewer.number} saw another player's result in {source}"
                ] += 1

    async def observe(self, *, phones: bool = True) -> None:
        """Read the views a screen (and, with ``phones``, each phone) can build,
        and every event sent since the last look."""
        for seat in self.seats:
            await self._remember(seat)
        db, session_id, now = self.db, self.clock.session_id, self.clock.now
        public = {
            "room_view": await room_view(db, session_id, now),
            "round_view": await phases.round_view(db, session_id, now),
            "case_brief.public": await _quietly(case_brief.public(db, session_id, now)),
            "public_mini_game_result": await phases.public_mini_game_result(
                db, session_id
            ),
            "closing_view": await _quietly(closing.closing_view(db, session_id)),
        }
        for source, payload in public.items():
            self.check(None, payload, source)
        for seat in self.seats if phones else ():
            private = {
                "holdings": await _quietly(
                    choices.read_holdings(db, session_id, seat.participant)
                ),
                "menu": await _quietly(
                    choices.read_menu(db, session_id, seat.participant, now)
                ),
                "theory form": await _quietly(
                    phases.read_theory_form(db, session_id, seat.participant, now)
                ),
                "case brief": await _quietly(
                    case_brief.private(db, session_id, seat.participant, now)
                ),
                "timed responses": await _quietly(
                    timed_responses.read(db, session_id, seat.participant, now)
                ),
                "own closing view": await _quietly(
                    closing.closing_view(db, session_id, seat.participant)
                ),
            }
            for source, payload in private.items():
                self.check(seat, payload, source)
            unfound = {c.concept_id for c in private["holdings"] or ()} - seat.held
            if unfound:
                self.leaks[
                    f"seat {seat.number} saw a finding it never found in holdings"
                ] += len(unfound)
        self.check_events()

    def check_events(self) -> None:
        by_player = {seat.participant: seat for seat in self.seats}
        for event in self.rec.events[self._events_seen :]:
            source = f"event {event.event_type}"
            if event.target_audience is AudienceTarget.specific_player:
                viewer = by_player.get(event.target_player_id)
                if viewer is None:
                    self.leaks[f"{source} went to someone who is not seated"] += 1
                    continue
                self.check(viewer, event.payload, source)
            else:
                self.check(None, event.payload, source)
        self._events_seen = len(self.rec.events)

    # --- playing -------------------------------------------------------------

    async def play(self) -> dict[str, Any]:
        seated = await seat_session(self.db, self.arc, players=len(self.lineup))
        self.seats = [
            Seat(number, kind, participant, character)
            for number, (kind, participant, character) in enumerate(
                zip(self.lineup, seated.participants, seated.characters), start=1
            )
        ]
        self.clock = Clock(self.db, seated.session_id, self.rec)
        await self.clock.tick()
        for _ in range(200):
            state = await current_phase(self.db, self.clock.session_id)
            assert state is not None, "the evening has no phase"
            if state.status == "ended":
                break
            assert state.status == "running", f"the evening is {state.status}"
            await self._step(state)
        else:
            raise AssertionError("the evening did not finish in 200 steps")
        assert self.rec.of_type("endgame_result"), "the evening ended with no result"
        await self.observe()
        return await self._result()

    def _everyone(self) -> set[int]:
        return {seat.number for seat in self.seats}

    def _segment(
        self, state: Any, seconds: float, *, fixed: bool, offered: set[int]
    ) -> None:
        label = "briefing" if state.briefing else state.phase
        if state.result_run_id:
            label = "result"
        self.segments.append(Segment(state.beat_id, label, seconds, fixed, offered))
        self.phase_seconds.setdefault((state.beat_id, label), []).append(seconds)

    def _definition(self, state: Any) -> Any:
        beat = next(b for b in self.arc.beats if b.beat_id == state.beat_id)
        return beat.phases[state.phase_index]

    async def _step(self, state: Any) -> None:
        left = (
            (utc(state.deadline_at) - self.clock.now).total_seconds()
            if state.deadline_at is not None
            else 0.0
        )
        view = await phases.round_view(self.db, self.clock.session_id, self.clock.now)
        # Reading every screen is slow, so do it where private things move: each
        # mini-game result, after each investigation and every beat after the
        # last round. Every event is checked.
        after_rounds = state.beat_id not in (*OPENING, *ROUNDS)
        if state.result_run_id or after_rounds:
            # A mini-game result changes nothing a phone holds.
            await self.observe(phones=after_rounds)
        elif len(self.rec.events) > self._events_seen:
            for seat in self.seats:
                await self._remember(seat)
            self.check_events()
        active = {seat.number for seat in self.seats if seat.kind != "idle"}
        if view.host_paced:
            self._segment(state, left, fixed=False, offered=set())
            for seat in self.seats:
                if seat.number not in active:
                    continue
                try:
                    await phases.mark_ready(
                        self.db,
                        self.clock.session_id,
                        seat.participant,
                        self.clock.now,
                        self.rec,
                    )
                except RoundError as error:
                    if error.code != "not_a_participant":  # not in this step
                        raise
            await phases.host_move_on(
                self.db,
                self.clock.session_id,
                self.clock.now,
                self.rec,
                phase_entry=state.entry,
            )
        elif state.phase == "choices":
            offered = await self._investigate(state)
            self._segment(state, left, fixed=False, offered=offered)
            await self.observe()
            await self.clock.run_out(state)
        elif state.phase == "mini_game" and state.result_run_id:
            # A result holds until everyone taps, so its length is not fixed.
            self._segment(state, left, fixed=False, offered=set())
            await self.clock.run_out(state)
        elif state.phase == "mini_game" and state.briefing:
            eligible = set(state.result_eligible) or {
                str(seat.participant) for seat in self.seats
            }
            offered = {s.number for s in self.seats if str(s.participant) in eligible}
            self._segment(state, left, fixed=False, offered=offered)
            await self.clock.run_out(state)
        elif state.phase == "mini_game":
            await self._mini_game(state)
        elif state.phase == "commit":
            self._segment(state, left, fixed=False, offered=self._everyone())
            await self._file_theories()
        else:
            definition = self._definition(state)
            if definition.timed_responses:
                self._tutorial_segments(state, definition, left)
            else:
                self._segment(
                    state, left, fixed=definition.advance == "timed", offered=set()
                )
            await self.clock.run_out(state)

    def _tutorial_segments(self, state: Any, definition: Any, left: float) -> None:
        """The tutorial gives every phone something to tap in authored windows;
        between them there is nothing to do."""
        resolved = timed_responses._resolve_windows(definition)
        windows = sorted(
            (response.start_ms, response.start_ms + response.duration_ms)
            for response in resolved.timed_responses
        )
        done = 0.0
        for start, end in windows:
            start_s, end_s = start / 1000, min(end / 1000, left)
            if start_s > done:
                self.segments.append(
                    Segment(state.beat_id, state.phase, start_s - done, True)
                )
                done = start_s
            if end_s > done:
                self.segments.append(
                    Segment(
                        state.beat_id,
                        state.phase,
                        end_s - done,
                        True,
                        self._everyone(),
                    )
                )
                done = end_s
        if left > done:
            self.segments.append(Segment(state.beat_id, state.phase, left - done, True))
        self.phase_seconds.setdefault((state.beat_id, state.phase), []).append(left)

    def _shared_leads(self, seat: Seat) -> set[str]:
        return {
            subject
            for subject, owner in self._shared_places.items()
            if owner != seat.number
        }

    async def _candidates(self, seat: Seat) -> tuple[list[tuple[str, str, int]], int]:
        """(opportunity, subject, cost) a seat could take now, and its budget."""
        db, session_id = self.db, self.clock.session_id
        menu = await choices.read_menu(db, session_id, seat.participant, self.clock.now)
        found = [
            (item.opportunity_id, item.subject_id, item.cost)
            for item in menu.items
            if not item.taken and item.cost <= menu.remaining_budget
        ]
        for item in menu.items:
            if item.talks and item.taken:
                talk = await conversation.read_conversation(
                    db, session_id, seat.participant, item.subject_id
                )
                found += [
                    (
                        q.opportunity_id,
                        item.subject_id,
                        self._contents[q.opportunity_id].cost,
                    )
                    for q in talk.questions
                    if self._contents[q.opportunity_id].cost <= menu.remaining_budget
                    and q.opportunity_id not in seat.opportunities
                ]
        return found, menu.remaining_budget

    def _sharp(self, seat: Seat) -> bool:
        return self.mode == "solved" and seat.kind in DETECTIVES

    async def _look(self, seat: Seat, choice_number: int) -> int | None:
        """One look. Returns what it cost, or None when there is nothing left."""
        candidates, _ = await self._candidates(seat)
        if not candidates:
            return None
        leads = self._shared_leads(seat) if seat.kind in DETECTIVES else set()

        def rank(candidate: tuple[str, str, int]) -> tuple[float, bool, float]:
            gives = self._contents[candidate[0]].gives
            worth = self._worth(gives, seat.held) if self._sharp(seat) else 0.0
            return (-worth, candidate[1] not in leads, self.rng.random())

        free = [c for c in candidates if not c[2]]  # always worth taking
        opportunity_id, subject_id, cost = min(free or candidates, key=rank)
        result = await choices.choose(
            self.db,
            self.clock.session_id,
            seat.participant,
            f"{seat.number}-{choice_number}",
            opportunity_id,
            self.clock.now,
            self.rec,
        )
        opportunity = self._contents[opportunity_id]
        new = set(opportunity.gives) - seat.held
        seat.opportunities.append(opportunity_id)
        seat.choices["looks"] += 1
        seat.held.update(opportunity.gives)
        seat.texts.add(result.content)
        seat.texts.update(
            self._concept_text[c] for c in opportunity.gives if c not in self._opening
        )
        if subject_id in leads:
            seat.led += 1
            seat.led_findings += bool(new & self._needed)
        if seat.kind == "shares":
            try:
                shown = await choices.share_finding(
                    self.db,
                    self.clock.session_id,
                    seat.participant,
                    opportunity_id,
                    self.clock.now,
                    self.rec,
                )
            except RoundError as error:
                if error.code != "nothing_to_show":
                    raise
            else:
                seat.shared.append(opportunity_id)
                seat.choices["shares"] += 1
                self._public_concepts.update(f.concept_id for f in shown)
                self._shared_places[subject_id] = seat.number
        await self._remember(seat)
        self.check_events()
        return cost

    async def _investigate(self, state: Any) -> set[int]:
        """Each seat spends a fair part of its sleuths, one look in turn, so a
        find shown early can be followed by someone else in the same round."""
        rounds_left = len(ROUNDS) - ROUNDS.index(state.beat_id)
        offered: set[int] = set()
        quota: dict[int, int] = {}
        for seat in self.seats:
            await self._remember(seat)
            candidates, budget = await self._candidates(seat)
            if not candidates:
                seat.nothing_to_spend.append(state.beat_id)
                continue
            offered.add(seat.number)
            if seat.kind != "idle":
                quota[seat.number] = -(-budget // rounds_left) or 1
        turn = 0
        while quota:
            turn += 1
            for seat in self.seats:
                if seat.number not in quota:
                    continue
                cost = await self._look(seat, turn * 100 + state.entry * 1000)
                if cost is not None:
                    quota[seat.number] -= cost
                if cost is None or quota[seat.number] <= 0:
                    del quota[seat.number]
        return offered

    async def _remember(self, seat: Seat) -> None:
        """What this seat is entitled to: the opening, and what the saved
        decisions say it looked at or caught out. Never what a view or a message
        gave it, which is what is being checked."""
        rows = await self.db.scalars(
            select(Decision).where(
                Decision.session_id == self.clock.session_id,
                Decision.decision_type.in_(
                    [choices.CHOICE_DECISION, choices.CONFRONT_DECISION]
                ),
            )
        )
        seat.held.update(self._opening)
        for row in rows:
            if row.context.get("participant_id") != str(seat.participant):
                continue
            if row.decision_type == choices.CHOICE_DECISION:
                opportunity = self._contents[row.context["opportunity_id"]]
                seat.texts.add(opportunity.content)
                gained = opportunity.gives
            else:
                seat.texts.add(str(row.outcome.get("line", "")))
                gained = row.outcome.get("gave", [])
            seat.held.update(gained)
            seat.texts.update(
                self._concept_text[c] for c in gained if c not in self._opening
            )
        seat.texts.discard("")

    # --- mini-games ----------------------------------------------------------

    async def _mini_game(self, state: Any) -> None:
        runtime = MiniGameRuntime(
            self.db,
            _RecordingBus(self.rec),
            default_registry(),
            clock=lambda: self.clock.now,
        )
        run = await runtime.get_active_run(self.clock.session_id)
        assert run is not None, "a mini-game phase has no run"
        started = self.clock.now
        eligible = set(state.result_eligible) or {
            str(seat.participant) for seat in self.seats
        }
        players = [s for s in self.seats if str(s.participant) in eligible]
        # A good mini-game player always does best; detectives are average and
        # vary from game to game; the idle one never touches the screen.
        skill = {
            s.number: 1.0 if s.kind == "gamer" else 0.2 + 0.6 * self.rng.random()
            for s in players
            if s.kind != "idle"
        }
        movers = sorted(
            (s for s in players if s.kind != "idle"), key=lambda s: -skill[s.number]
        )
        done: set[str] = set()
        for _ in range(100):
            if run.status in ("completed", "timed_out"):
                break
            board = runtime._mechanic_state(run)
            await self._act(runtime, run, board, movers, skill, started, done)
            if run.status not in ("completed", "timed_out"):
                self.clock.now = max(
                    self.clock.now, utc(run.deadline) + timedelta(milliseconds=1)
                )
                await self.clock.tick()
        assert run.status in ("completed", "timed_out"), "a mini-game never finished"
        standing = (run.outcome or {}).get("standing") or []
        if len(standing) > 1:
            for seat in self.seats:
                if str(seat.participant) in standing[0]:
                    seat.mini_wins += 1
        await self.clock.tick()
        seconds = (self.clock.now - started).total_seconds()
        self.segments.append(
            Segment(
                state.beat_id,
                "mini_game",
                seconds,
                True,
                {s.number for s in players},
            )
        )
        self.phase_seconds.setdefault((state.beat_id, "mini_game"), []).append(seconds)

    async def _act(
        self,
        runtime: MiniGameRuntime,
        run: Any,
        board: dict[str, Any],
        movers: list[Seat],
        skill: dict[int, float],
        started: datetime,
        done: set[str],
    ) -> None:
        """One go at whatever the running game is asking for. ``done`` stops a
        second answer to the same question."""

        async def send(seat: Seat, key: str, payload: dict[str, Any]) -> None:
            try:
                reply = await runtime.submit_action(
                    run.run_id,
                    f"{seat.number}-{key}",
                    seat.character,
                    payload,
                    participant_id=seat.participant,
                )
            except RunStateError:
                return  # somebody was quicker, or the game had moved on
            if reply.is_accepted:
                seat.choices["mini-game moves"] += 1

        snapshot = runtime._decode_snapshot(run)
        kind = snapshot.mechanic_type
        if kind == "evidence-search-race":
            if "search" in done:
                return
            done.add("search")
            taps = []
            for seat in movers:
                for index, item in enumerate(board["wanted"]):
                    late = (1 - skill[seat.number]) * 8 + self.rng.random()
                    taps.append((4 + index * (1 + late / 2) + late, seat, item))
            for offset, seat, item in sorted(taps, key=lambda t: (t[0], t[1].number)):
                if run.status in ("completed", "timed_out"):
                    return
                self.clock.now = started + timedelta(seconds=offset)
                x, y = board["spots"][item][0][:2]
                await send(seat, f"find-{item}", {"action": "tap", "x": x, "y": y})
        elif kind == "lock-race":
            if "lock" in done:
                return
            done.add("lock")
            ready_at = {s.number: 3000 for s in movers}
            for pin in range(int(board["total"]) * len(movers)):
                board = runtime._mechanic_state(run)
                hits = []
                for seat in movers:
                    who = str(seat.character)
                    if run.status != "active" or board["pins"][who] >= board["total"]:
                        continue
                    first = ready_at[seat.number] + int((1 - skill[seat.number]) * 6000)
                    hit = next(
                        (
                            ms
                            for ms in range(first, first + 20000, 5)
                            if is_hit(
                                snapshot.rules,
                                board["seed"],
                                board["pins"][who],
                                board["since"][who],
                                ms,
                            )
                        ),
                        None,
                    )
                    if hit is not None:
                        hits.append((hit, seat.number, seat))
                if not hits:
                    return
                hit, _, seat = min(hits)
                self.clock.now = max(
                    self.clock.now, started + timedelta(milliseconds=hit)
                )
                await send(seat, f"pin-{pin}", {"tap": True, "at_ms": hit})
                ready_at[seat.number] = hit + int(snapshot.rules["snap_ms"]) + 5
        elif kind == "alibi-vote":
            key = f"{board['turn']}-{board['phase']}"
            if key in done:
                return
            done.add(key)
            self.clock.now += timedelta(seconds=1)
            for seat in movers:
                if board["phase"] == "write":
                    await send(
                        seat,
                        key,
                        {
                            "turn": board["turn"],
                            "text": f"Invented answer {seat.number}",
                        },
                    )
                elif (
                    board["phase"] == "vote" and str(seat.character) != board["subject"]
                ):
                    deck = board.get("deck") or []
                    if not deck:
                        continue  # nothing to vote on: the subject wrote nothing
                    card = next((c for c in deck if c["truth"]), self.rng.choice(deck))
                    if self.rng.random() > skill[seat.number]:
                        card = self.rng.choice(deck)
                    await send(seat, key, {"turn": board["turn"], "card": card["id"]})
        elif kind == "battle-of-wits":
            stage = board["stage"]
            key = f"{stage['index']}-{stage['phase']}"
            if stage["phase"] != "question" or key in done:
                return
            done.add(key)
            question = snapshot.resolved_content["questions"][stage["index"]]
            self.clock.now += timedelta(seconds=4)
            for seat in movers:
                right = self.rng.random() < skill[seat.number]
                if stage["kind"] == "choice":
                    options = [o["id"] for o in question["options"]]
                    answer = question["answer"][0]
                    if not right:
                        answer = self.rng.choice([o for o in options if o != answer])
                    move = {"action": "choice", "option_id": answer}
                else:
                    order = list(question["answer"])
                    if not right:
                        self.rng.shuffle(order)
                    move = {"action": "sort", "order": order}
                await send(seat, key, {**move, "question_index": stage["index"]})
                self.clock.now += timedelta(milliseconds=200)
        elif kind == "precision-tap":
            if "tap" in done:
                return
            done.add("tap")
            quarter = int(snapshot.rules["period_ms"]) // 4
            taps = sorted(
                (
                    quarter + int((1 - skill[s.number]) * 300 * self.rng.random()),
                    s.number,
                    s,
                )
                for s in movers
            )
            for offset, _, seat in taps:
                self.clock.now = started + timedelta(milliseconds=offset)
                await send(seat, "tap", {"tap": True, "offset_ms": offset})
            await self.clock.tick()
        else:
            raise AssertionError(f"no pretend player for mini-game rules '{kind}'")

    # --- the ending ----------------------------------------------------------

    def _answers(self, seat: Seat, form: Any) -> tuple[dict[str, str], str | None]:
        """A detective files what they can prove; a slot they cannot prove is a
        guess. In an unsolved evening every answer filed is a wrong one."""
        answers: dict[str, str] = {}
        by_slot = {slot.slot_id: slot for slot in form.slots}
        for slot in self.case.solution:
            offered = [o.value for o in by_slot[slot.slot_id].options]
            accepted = {a.value for a in slot.accepted}
            proven = (
                []
                if seat.kind == "gamer"
                else [
                    a.value
                    for a in slot.accepted
                    if a.value in offered and set(a.needs) <= seat.held
                ]
            )
            if self.mode == "unsolved":
                pool = [v for v in offered if v not in accepted]
            elif proven:
                pool = proven
            else:
                pool = offered
            if pool:
                answers[slot.slot_id] = self.rng.choice(sorted(pool))
        proofs = [o.value for o in form.proof_options]
        return answers, self.rng.choice(sorted(proofs)) if proofs else None

    async def _file_theories(self) -> None:
        db, session_id = self.db, self.clock.session_id
        filers = [s for s in self.seats if s.kind != "idle"]
        for seat in filers:
            state = await current_phase(db, session_id)
            if state is None or state.phase != "commit":
                return
            await self._remember(seat)
            form = await phases.read_theory_form(
                db, session_id, seat.participant, self.clock.now
            )
            answers, proof = self._answers(seat, form)
            if len(answers) < len(self.case.solution):
                continue
            seat.filed = answers
            seat.proof = proof
            await phases.save_theory_draft(
                db,
                session_id,
                seat.participant,
                answers,
                proof,
                self.clock.now,
                self.rec,
            )
            await phases.lock_theory(
                db, session_id, seat.participant, self.clock.now, self.rec
            )
            seat.locked = True
            seat.choices["theory"] += 1
        await self.observe()
        state = await current_phase(db, session_id)
        self._filing_over = True
        if state is not None and state.phase == "commit":
            await self.clock.run_out(state)

    def _solvers(self) -> set[int]:
        checks = check_theories(
            self.case.solution,
            {str(s.number): s.filed if s.locked else None for s in self.seats},
        )
        return {int(number) for number, check in checks.items() if check.solved}

    async def _result(self) -> dict[str, Any]:
        by_id = {str(s.participant): s.number for s in self.seats}
        events = self.rec.of_type("endgame_winner") or self.rec.of_type(
            "endgame_result"
        )
        verdict = events[-1].payload
        checks = check_theories(
            self.case.solution,
            {str(s.number): s.filed if s.locked else None for s in self.seats},
        )
        solvers = self._solvers()
        players = []
        for seat in self.seats:
            wait, where = longest_wait(self.segments, seat.number)
            seat.sleuths_left = await choices.remaining_budget(
                self.db, self.clock.session_id, seat.participant
            )
            seat.sleuths_won = max(
                0,
                seat.sleuths_left
                + sum(self._contents[o].cost for o in seat.opportunities)
                - self.arc.choice_config.budget,
            )
            players.append(
                {
                    "seat": seat.number,
                    "type": seat.kind,
                    "longest_wait_seconds": round(wait),
                    "longest_wait_at": where,
                    "rounds_with_nothing_to_spend": seat.nothing_to_spend,
                    "looks": seat.choices["looks"],
                    "mini_game_moves": seat.choices["mini-game moves"],
                    "findings_held": len(seat.held - self._opening),
                    "looks_shared": len(seat.shared),
                    "leads_followed": seat.led,
                    "leads_that_paid": seat.led_findings,
                    "mini_game_wins": seat.mini_wins,
                    "sleuths_won": seat.sleuths_won,
                    "sleuths_left": seat.sleuths_left,
                    "filed": seat.locked,
                    "cards_right": checks[str(seat.number)].correct_count,
                    "solved": seat.number in solvers,
                    "won": seat.number
                    in {by_id[w["participant_id"]] for w in verdict["winners"]},
                }
            )
        return {
            "players": len(self.seats),
            "lineup": list(self.lineup),
            "mode": self.mode,
            "ending": "solved" if solvers else "unsolved",
            "decided_by": verdict["decided_by"],
            "winners": [p["seat"] for p in players if p["won"]],
            "seats": players,
            "phase_seconds": [
                [beat, phase, round(sum(values))]
                for (beat, phase), values in self.phase_seconds.items()
            ],
            "seconds_all_clocks": round(sum(s.seconds for s in self.segments)),
            "seconds_fixed_clocks": round(
                sum(s.seconds for s in self.segments if s.fixed)
            ),
            "leaks": dict(self.leaks),
        }


async def _quietly(call: Awaitable[Any]) -> Any:
    """A view that is not open in this phase has nothing to leak."""
    try:
        return await call
    except (RoundError, commit_phase.CommitRefusal):
        return None


async def play_evening(
    case_path: Path,
    lineup: tuple[str, ...],
    mode: str,
    seed: int,
    observer: Callable[[Evening], None] | None = None,
) -> dict[str, Any]:
    """One evening on a fresh in-memory database."""
    arc = evening_arc(case_path)
    case = await cached_arc_case(arc)
    assert case is not None
    engine, factory = await make_sqlite_session_factory()
    try:
        with registered_arc(arc):
            async with factory() as db:
                evening = Evening(db, arc, case, lineup, mode, seed)
                if observer:
                    observer(evening)
                return await evening.play()
    finally:
        await engine.dispose()
