"""The small case a new story starts from.

The writer answers a few questions. Everything else is sample text, marked with
``[Sample]`` so the story creator can point at what is still to be written. The
result passes the engine's check and can be played as it stands.
"""

from __future__ import annotations

import re
import secrets
from typing import Any

SAMPLE = "[Sample] "


def _short(text: str, limit: int = 40) -> str:
    """A short name for a card, cut at a word, with no dangling quote marks."""
    words = re.sub(r'["“”]', "", text).strip().rstrip(".")
    if len(words) <= limit:
        return words
    return words[:limit].rsplit(" ", 1)[0].rstrip(",;:'")


def build_case(
    *,
    title: str,
    happened: str,
    people: list[str],
    culprit: int,
    how: str,
    lie: str,
) -> dict[str, Any]:
    title, happened, how, lie = (s.strip() for s in (title, happened, how, lie))
    people = [name.strip() for name in people if name.strip()]
    if not all((title, happened, how, lie)):
        raise ValueError("Please answer every question.")
    if not 3 <= len(people) <= 6:
        raise ValueError("Name between three and six people.")
    if len({name.casefold() for name in people}) != len(people):
        raise ValueError("Give each person a different name.")
    if not 0 <= culprit < len(people):
        raise ValueError("Choose who did it.")

    cast_ids = [f"p{n}" for n in range(1, len(people) + 1)]
    guilty, name = cast_ids[culprit], people[culprit]

    def clue(key, label, text, drawing, standing="true") -> dict:
        return {
            "concept_id": key,
            "label": label,
            "name": label,
            "text": text,
            "drawing": drawing,
            "standing": standing,
        }

    def wrong(key, label, text) -> dict:
        return clue(key, label, f"{SAMPLE}{text}", "speech", "misleading")

    clues = [
        clue("c_lie", _short(lie), lie, "speech", "misleading"),
        clue(
            "c_seen",
            "Seen nearby",
            f"{SAMPLE}Someone saw {name} close by, just before it happened.",
            "speech",
        ),
        clue(
            "c_left",
            "Something left behind",
            f"{SAMPLE}Something belonging to {name} turns up where it should not be.",
            "tag",
        ),
        clue(
            "c_book",
            "A name in the book",
            f"{SAMPLE}A written record shows {name} stayed behind alone.",
            "ledger",
        ),
        clue("c_how", "How it was done", how, "tool"),
        clue(
            "c_trace",
            "A telltale trace",
            f"{SAMPLE}Marks and traces that only make sense one way. Say what they are.",
            "shoe",
        ),
        clue(
            "c_wrong",
            "Proof it is untrue",
            f"{SAMPLE}Something that shows the story everyone tells cannot be right.",
            "photo",
        ),
        clue(
            "c_why",
            "The real reason",
            f"{SAMPLE}Say why {name} did it, and how a player finds out.",
            "letter",
        ),
        clue(
            "c_why_too",
            "A second sign of why",
            f"{SAMPLE}Something else that points to the same reason.",
            "receipt",
        ),
        wrong("w_how", "Another way it looks", "A second wrong explanation of how."),
        wrong("w_why_1", "A money worry", "A reason that sounds right and is not."),
        wrong(
            "w_why_2", "An old grudge", "Another reason that sounds right and is not."
        ),
    ]
    places = [
        ("s1", "place", "Front desk", 25, 25),
        ("s2", "place", "Back office", 75, 25),
        ("s3", "place", "Store room", 25, 75),
        ("s4", "place", "Side door", 75, 75),
    ]
    rounds = ["round_1", "round_2", "round_3", "round_4"]

    def look(key, place, label, content, first, gives, requires=()):
        return {
            "opportunity_id": key,
            "subject_id": place,
            "label": label,
            "content": f"{SAMPLE}{content}",
            "beats": rounds[first - 1 :],
            "requires": list(requires),
            "excludes": [],
            "cost": 1,
            "gives": [gives],
        }

    looks = [
        look("o1", "s1", "Ask who was about", "You ask around.", 1, "c_seen"),
        look("o2", "s2", "Search the desk", "You go through it.", 1, "c_left"),
        look("o3", "s3", "Look at the floor", "You kneel down.", 1, "c_trace"),
        look("o4", "s4", "Try the door", "You test it yourself.", 2, "c_how"),
        look("o5", "s1", "Read the sign-out book", "You turn the pages.", 3, "c_book"),
        look(
            "o6",
            "s2",
            "Open the locked drawer",
            "Now you know what to look for.",
            4,
            "c_wrong",
            ["c_left"],
        ),
        look("o7", "s3", "Open the post tray", "You leaf through it.", 2, "c_why"),
        look("o8", "s4", "Check the bin", "You tip it out.", 3, "c_why_too"),
    ]
    who_ways = [["c_seen"], ["c_left", "c_book"]]
    return {
        "case_id": f"story-{secrets.token_hex(4)}",
        "format_version": 1,
        "title": title,
        "supported_participant_counts": [2, 3, 4],
        "cast": [
            {"cast_id": key, "display_name": who, "knows": [], "nameable": True}
            for key, who in zip(cast_ids, people, strict=True)
        ],
        "subjects": [
            {
                "subject_id": key,
                "kind": kind,
                "label": label,
                "name": label,
                "plan": {"x": x, "y": y},
            }
            for key, kind, label, x, y in places
        ],
        "concepts": clues,
        "opening": ["c_lie"],
        "opportunities": looks,
        "essential_truths": [
            {"truth_id": "t_who", "routes": [{"concepts": w} for w in who_ways]},
            {
                "truth_id": "t_why",
                "routes": [{"concepts": ["c_why"]}, {"concepts": ["c_why_too"]}],
            },
            {
                "truth_id": "t_how",
                "routes": [{"concepts": ["c_how"]}, {"concepts": ["c_trace"]}],
            },
        ],
        "deceptions": [
            {"concept_id": "c_lie", "exposed_by": ["c_wrong"]},
            {"concept_id": "w_how", "exposed_by": ["c_trace"]},
            {"concept_id": "w_why_1", "exposed_by": ["c_why_too"]},
            {"concept_id": "w_why_2", "exposed_by": ["c_why_too"]},
        ],
        "solution": [
            {
                "slot_id": "slot_who",
                "label": "Suspect",
                "kind": "cast",
                "shown_first": True,
                "options": list(cast_ids),
                "accepted": [{"value": guilty, "needs": w} for w in who_ways],
            },
            {
                "slot_id": "slot_why",
                "label": "Motive",
                "kind": "concept",
                "shown_first": False,
                "options": ["w_why_1", "c_why", "w_why_2"],
                "accepted": [{"value": "c_why", "needs": []}],
            },
            {
                "slot_id": "slot_how",
                "label": "Method",
                "kind": "concept",
                "shown_first": False,
                "options": ["c_lie", "w_how", "c_how"],
                "accepted": [{"value": "c_how", "needs": []}],
            },
            {
                "slot_id": "slot_proof",
                "label": "Evidence",
                "kind": "concept",
                "shown_first": False,
                "accepted": [
                    {"value": "c_left", "needs": []},
                    {"value": "c_book", "needs": []},
                ],
            },
        ],
        "account": (
            "It was {slot_who}. Why: {slot_why}. How: {slot_how}. "
            "What gives it away: {slot_proof}."
        ),
        "closing": [f"It was {name} all along.", how],
        "briefing": [
            happened,
            f"In the building tonight: {', '.join(people)}.",
            f"Everyone is saying the same thing: {lie}",
        ],
        "brief_page": {
            "summary": happened,
            "where": f"{SAMPLE}Say where this happens.",
            "when": f"{SAMPLE}Say when.",
            "people": [
                {"cast_id": key, "description": f"{SAMPLE}What they do.", "line": 1}
                for key in cast_ids
            ],
        },
    }
