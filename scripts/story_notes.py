"""The engine's fairness check, told in story words.

Each note says what is wrong, why it matters and where to fix it. The engine's
own problem lines are matched and rewritten here; they name things by ID, and a
writer never sees an ID. Every number and rule comes from the engine's check.
"""

from __future__ import annotations

import re
from collections.abc import Sequence
from typing import Any

from engine.case.authored.loader import parse_authored_case
from engine.case.authored.rules import AuthoredCaseRefused, _reach, check_case

STORY = {"kind": "story", "id": ""}


class _Names:
    """Looks up the words a writer knows a thing by."""

    def __init__(self, data: dict) -> None:
        def table(key: str, ident: str, *words: str) -> dict[str, str]:
            found = {}
            for item in data.get(key) or []:
                if isinstance(item, dict) and isinstance(item.get(ident), str):
                    said = next((item[w] for w in words if item.get(w)), "")
                    found[item[ident]] = str(said)
            return found

        self.people = table("cast", "cast_id", "display_name")
        self.places = table("subjects", "subject_id", "label", "name")
        self.clues = table("concepts", "concept_id", "label", "name")
        self.lies = {
            c.get("concept_id")
            for c in data.get("concepts") or []
            if isinstance(c, dict) and c.get("standing") == "misleading"
        }
        self.looks = {
            o.get("opportunity_id"): o
            for o in data.get("opportunities") or []
            if isinstance(o, dict)
        }
        self.truths = truth_names(data)

    def person(self, key: str) -> str:
        return self.people.get(key) or "someone who was taken out"

    def place(self, key: str) -> str:
        return self.places.get(key) or "a place that was taken out"

    def clue(self, key: str) -> str:
        return self.clues.get(key) or "a clue that was taken out"

    def look(self, key: str) -> str:
        found = self.looks.get(key) or {}
        return f"“{found.get('label') or 'a look'}” at {self.place(found.get('subject_id', ''))}"

    def truth(self, key: str) -> str:
        return self.truths.get(key) or "one of the answers"

    def go_look(self, key: str) -> dict:
        found = self.looks.get(key) or {}
        return go("place", found.get("subject_id", ""))


def go(kind: str, ident: str = "") -> dict:
    return {"kind": kind, "id": ident}


def truth_names(data: dict) -> dict[str, str]:
    """Give each thing to work out the question of the answer card it feeds.

    A case file does not link the two, so: the card whose needed clues are the
    same ways, else the card with the matching ending, else the same position.
    """
    slots = [s for s in data.get("solution") or [] if isinstance(s, dict)]
    truths = [t for t in data.get("essential_truths") or [] if isinstance(t, dict)]

    def ways(truth: dict, slot: dict) -> bool:
        routes = {frozenset(r.get("concepts", [])) for r in truth.get("routes") or []}
        needs = {frozenset(a.get("needs") or []) for a in slot.get("accepted") or []}
        return bool(routes) and routes == needs

    def ending(truth: dict, slot: dict) -> bool:
        return (
            str(slot.get("slot_id", "")).split("_", 1)[-1]
            == str(truth.get("truth_id", "")).split("_", 1)[-1]
        )

    # Surest matches first: the same ways, then the same ending, then in order.
    pair: dict[int, dict] = {}
    for fits in (ways, ending, lambda _truth, _slot: True):
        for index, truth in enumerate(truths):
            if index in pair:
                continue
            free = [s for s in slots if s not in pair.values()]
            if match := next((s for s in free if fits(truth, s)), None):
                pair[index] = match
    return {
        truth.get("truth_id"): str(
            pair.get(index, {}).get("label") or f"Thing to work out {index + 1}"
        )
        for index, truth in enumerate(truths)
    }


def _round(beat: str) -> str:
    return (
        f"Round {beat.rsplit('_', 1)[-1]}" if beat.startswith("round_") else "One part"
    )


def _note(title: str, why: str, target: dict, level: str = "fix") -> dict:
    return {"title": title, "why": why, "go": target, "level": level}


# Each entry: rule, pattern for the engine's problem line, builder.
_PLAIN: list[tuple[str, str, Any]] = []


def _plain(rule: str, pattern: str):
    def add(build):
        _PLAIN.append((rule, pattern, build))
        return build

    return add


@_plain("A1", r"duplicate .+ id '(.+)' \(")
def _twice(n: _Names, m: re.Match) -> dict:
    return _note(
        "Two things got mixed up as one",
        "The game can't tell them apart. Take one of them out and add it again.",
        STORY,
    )


@_plain("A1", r"(.+?) refers to unknown (\w+) '(.+)'$")
def _missing(n: _Names, m: re.Match) -> dict:
    where, kind = m[1], m[2]
    what = {
        "concept": "a clue",
        "cast": "a person",
        "subject": "a place",
        "opportunity": "a way of looking",
        "beat": "a round",
    }[kind]
    key = (re.search(r"'(.+?)'", where) or [None, ""])[1]
    if where.startswith("opportunity"):
        said, target = n.look(key), n.go_look(key)
    elif where.startswith("cast"):
        said, target = n.person(key), go("person", key)
    elif where.startswith("subject"):
        said, target = f"The talk with {n.place(key)}", go("place", key)
    elif where.startswith("truth"):
        said, target = f"A way to answer “{n.truth(key)}”", go("truth", key)
    elif where.startswith("deception"):
        said, target = f"The lie “{n.clue(key)}”", go("clue", key)
    elif where.startswith("slot"):
        said, target = "An answer card", STORY
    else:
        said, target = "What everyone knows at the start", STORY
    return _note(
        f"{said} points to {what} that isn't there",
        "It was probably taken out. Pick another, or take the link away.",
        target,
    )


@_plain("A2", r"truth '(.+)' has fewer than two routes")
def _one_way(n: _Names, m: re.Match) -> dict:
    return _note(
        f"Fewer than two ways to work out “{n.truth(m[1])}”",
        "If the table misses the only one, they're stuck. Give them a second way.",
        go("truth", m[1]),
    )


@_plain("A2", r"truth '(.+)': every route needs opportunity '(.+)'")
def _bottleneck(n: _Names, m: re.Match) -> dict:
    return _note(
        f"Every way to work out “{n.truth(m[1])}” goes through {n.look(m[2])}",
        "If nobody looks there, the table is stuck. Make one way go somewhere else.",
        n.go_look(m[2]),
    )


@_plain("A3", r"participant count \d+: cannot be solved at all")
def _unsolvable(n: _Names, m: re.Match) -> dict:
    return _note(
        "Nobody can solve the case",
        "Some answer can't be reached by any order of looking. "
        "Check that each way to an answer uses clues players can find.",
        STORY,
    )


@_plain("A3", r"participant count \d+: needs (\d+) paid choices, budget is (\d+)")
def _too_long(n: _Names, m: re.Match) -> dict:
    return _note(
        f"Solving takes {m[1]} looks, but a player only gets {m[2]}",
        "Nobody can finish in time. Make a way shorter or open a place sooner.",
        STORY,
    )


@_plain("A4", r"misleading concept '(.+)' has (nothing exposing it|no true exposer)")
def _lie_stands(n: _Names, m: re.Match) -> dict:
    return _note(
        f"The lie “{n.clue(m[1])}” fools players for good",
        "No true clue proves it wrong. Choose one that does.",
        go("clue", m[1]),
    )


@_plain("A4", r"exposers of '(.+)' can never be obtained")
def _lie_hidden(n: _Names, m: re.Match) -> dict:
    return _note(
        f"Nobody can ever catch the lie “{n.clue(m[1])}”",
        "The clue that proves it wrong can't be found. Put it somewhere players look.",
        go("clue", m[1]),
    )


@_plain("A4", r"deception names '(.+)', which is not misleading")
def _not_a_lie(n: _Names, m: re.Match) -> dict:
    return _note(
        f"“{n.clue(m[1])}” is true but is also marked as proved wrong",
        "A true clue can't be a lie. Mark it as a lie, or take the proof away.",
        go("clue", m[1]),
    )


@_plain("A5", r"opportunity '(.+)' can never become available")
def _locked(n: _Names, m: re.Match) -> dict:
    return _note(
        f"Nobody can ever do {n.look(m[1])}",
        "It opens only after a clue that can't be found in time. "
        "Change what opens it, or move it to a later round.",
        n.go_look(m[1]),
    )


@_plain("A5", r"beat '(.+)' offers a fresh player (\d+)")
def _thin(n: _Names, m: re.Match) -> dict:
    return _note(
        f"{_round(m[1])} has almost nothing to do",
        "A player who has found nothing yet needs at least two places to look.",
        STORY,
    )


@_plain("A6", r"slot '(.+)' has (\d+) obtainable wrong answer")
def _easy(n: _Names, m: re.Match) -> dict:
    return _note(
        f"One answer is too easy to guess: only {m[2]} wrong choices",
        "Players need at least two wrong choices. "
        "Let more people be named, or add more clues.",
        STORY,
    )


@_plain("A6", r"accepted answer '(.+)' is a cast member a player may not name")
def _unnameable(n: _Names, m: re.Match) -> dict:
    return _note(
        f"{n.person(m[1])} did it, but players can't name them",
        "Tick “Players can accuse them” for this person.",
        go("person", m[1]),
    )


@_plain("A6", r"accepted answer '(.+)' (needs a concept|is a hidden)")
def _unprovable(n: _Names, m: re.Match) -> dict:
    said = n.people.get(m[1]) or n.clues.get(m[1]) or "An answer"
    return _note(
        f"The right answer “{said}” can't be proved",
        "A clue it needs can never be found. Put that clue somewhere players look.",
        go("person", m[1]) if m[1] in n.people else go("clue", m[1]),
    )


@_plain(
    "A6",
    r"(three to six options|repeats an option|exactly one accepted|offers a )",
)
def _choices(n: _Names, m: re.Match) -> dict:
    why = {
        "three to six options": "Offer three to six choices.",
        "repeats an option": "The same choice is listed twice.",
        "exactly one accepted": "Exactly one of the choices must be the right one.",
        "offers a ": "A wrong choice is something players can't pick, or is true.",
    }[m[1]]
    return _note("An answer card has the wrong choices", why, STORY)


@_plain("A7", r"subject '(.+?)' sits so near an edge")
def _edge(n: _Names, m: re.Match) -> dict:
    return _note(
        f"{n.place(m[1])} is off the edge of the map",
        "Its pin would be cut off on a phone. Move it toward the middle.",
        go("place", m[1]),
    )


@_plain("A7", r"subject '(.+?)' prints (\d+) characters")
def _long_pin(n: _Names, m: re.Match) -> dict:
    return _note(
        f"“{n.place(m[1])}” is too long for the map",
        "Give it a short map name of 16 letters or fewer.",
        go("place", m[1]),
    )


@_plain("A7", r"(subject|concept) '(.+?)' has a name over (\d+)")
def _long_name(n: _Names, m: re.Match) -> dict:
    place = m[1] == "subject"
    said = n.place(m[2]) if place else n.clue(m[2])
    return _note(
        f"The short name of “{said}” is too long",
        f"Screens show at most {m[3]} letters. Shorten it.",
        go("place" if place else "clue", m[2]),
    )


@_plain("A7", r"beat '(.+)' offers (\d+) places on the plan, more than (\d+)")
def _crowd(n: _Names, m: re.Match) -> dict:
    return _note(
        f"{_round(m[1])} has too many places on the map",
        f"The map fits {m[3]}; this round has {m[2]}. Move some to another round.",
        STORY,
    )


@_plain("A7", r"subjects '(.+?)' and '(.+?)' overlap")
def _overlap(n: _Names, m: re.Match) -> dict:
    return _note(
        f"{n.place(m[1])} and {n.place(m[2])} sit on top of each other on the map",
        "A thumb couldn't pick one. Move one of them.",
        go("place", m[2]),
    )


@_plain("A8", r"opportunity '(.+)' both needs and is hidden by")
def _never(n: _Names, m: re.Match) -> dict:
    return _note(
        f"Nobody can ever do {n.look(m[1])}",
        "The same clue both opens it and closes it.",
        n.go_look(m[1]),
    )


@_plain("A8", r"^subject '(.+?)': (.+)$")
def _talk(n: _Names, m: re.Match) -> dict:
    detail = m[2]
    if "gives no hidden" in detail or "does not need" in detail:
        why = "A question can be asked before the talk has been started."
    elif "can never be asked" in detail:
        why = "One of its questions can never be asked, whatever the player does."
    elif "more than one opener" in detail:
        why = "It can be started two ways in the same round. Keep one."
    elif "about a different" in detail:
        why = "It is started from somewhere else."
    else:
        why = "Showing a clue there leads nowhere, or uses one nobody can find."
    return _note(
        f"The talk with {n.place(m[1])} doesn't work yet", why, go("place", m[1])
    )


@_plain("A9", r"opening completes truth '(.+)'")
def _given(n: _Names, m: re.Match) -> dict:
    return _note(
        f"“{n.truth(m[1])}” is answered before anyone looks",
        "What everyone knows at the start already proves it. Hide one of those "
        "clues somewhere instead.",
        go("truth", m[1]),
    )


@_plain("A9", r"opening proves an answer in slot")
def _given_card(n: _Names, m: re.Match) -> dict:
    return _note(
        "An answer is given away at the start",
        "What everyone knows at the start already proves it. Hide one of those "
        "clues somewhere instead.",
        STORY,
    )


@_plain("A10", r"concept '(.+)' only opens or closes")
def _key_only(n: _Names, m: re.Match) -> dict:
    return _note(
        f"“{n.clue(m[1])}” only opens another place",
        "Players would see it as a find that means nothing. Use it in a way to an "
        "answer, or give it a short name so it counts as a real find.",
        go("clue", m[1]),
    )


def _translate(rule: str, problem: str, names: _Names) -> dict:
    for known, pattern, build in _PLAIN:
        if known == rule and (match := re.search(pattern, problem)):
            return build(names, match)
    return _note(
        "Something here can't be explained yet",
        "The game's check refused it. Undo your last change.",
        STORY,
    )


_PARTS = {
    "cast": ("A person", "person", "cast_id"),
    "subjects": ("A place", "place", "subject_id"),
    "concepts": ("A clue", "clue", "concept_id"),
    "opportunities": ("A place", "place", "subject_id"),
}
_FIELDS = {
    "display_name": "name",
    "label": "name",
    "text": "words",
    "content": "words",
    "beats": "rounds",
    "gives": "clue",
    "accepted": "right answer",
}


def _unreadable(data: dict, problem: str) -> dict:
    """A note for a case the engine cannot read: something is left blank."""
    path = problem.split(":")[0].split(".")
    part = _PARTS.get(path[0])
    field = next((_FIELDS[p] for p in reversed(path) if p in _FIELDS), "")
    target = STORY
    said = "The story"
    if part:
        said, kind, key = part
        try:
            target = go(kind, data[path[0]][int(path[1])][key])
        except (IndexError, KeyError, ValueError, TypeError):
            target = STORY
    detail = f"is missing its {field}" if field else "has something left blank"
    return _note(f"{said} {detail}", "Fill it in, or take it out.", target)


def _unfound(case, names: _Names, beats: Sequence[str]) -> list[dict]:
    """Clues a player should be able to find and can't. Answer choices on a card
    and things a character simply knows are not found at places, so are left
    out."""
    held, _ = _reach(case, beats)
    elsewhere = {v for slot in case.solution for v in slot.options or ()}
    elsewhere.update(v for person in case.cast for v in person.knows)
    return [
        _note(
            f"Nobody can find “{names.clue(c.concept_id)}”",
            "No place gives it in any round. Choose where players find it.",
            go("clue", c.concept_id),
            "tip",
        )
        for c in case.concepts
        if not c.hidden and c.concept_id not in held | elsewhere
    ]


def notes_for(data: dict, beats: Sequence[str], budget: int = 6) -> dict:
    """Check an unsaved case. ``fair`` means the game will accept and play it."""
    try:
        case = parse_authored_case(data)
    except AuthoredCaseRefused as refused:
        problems = refused.check.outcomes[0].problems
        notes = [_unreadable(data, p) for p in problems]
        return {"fair": False, "notes": _unique(notes)}
    check = check_case(case, beat_order=beats, budget=budget)
    names = _Names(data)
    notes = [
        _translate(outcome.rule, problem, names)
        for outcome in check.outcomes
        for problem in outcome.problems
    ]
    fair = check.passed
    if not any(o.rule == "A1" and o.status == "fail" for o in check.outcomes):
        said = " ".join(n["title"] for n in notes)
        notes += [
            n
            for n in _unfound(case, names, beats)
            if f"“{names.clue(n['go']['id'])}”" not in said
        ]
    for warning in check.warnings:
        key = re.search(r"concept '(.+?)'", warning)[1]
        notes.append(
            _note(
                f"The name “{names.clue(key)}” looks cut off",
                "Players see it as written. Finish the words or close the quote.",
                go("clue", key),
                "tip",
            )
        )
    return {"fair": fair, "notes": _unique(notes)}


def _unique(notes: list[dict]) -> list[dict]:
    seen: dict[tuple, dict] = {}
    for note in notes:
        seen.setdefault((note["title"], note["why"]), note)
    return list(seen.values())
