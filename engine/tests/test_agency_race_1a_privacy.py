"""The public 1a arc file holds nothing from the private case (D-153).

Runs only where the git-ignored case file exists. It reads every private string
at run time, and a failure reports a count, never the text itself.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
ARC = ROOT / "nightcap" / "agency-race-1a.arc.json"
CASE = ROOT / "nightcap" / "cases" / "local" / "agency-race-1a.json"


def test_the_public_arc_holds_no_cast_name_or_briefing_line():
    if not CASE.is_file():
        pytest.skip("the private case file is not on this machine")
    case = json.loads(CASE.read_text(encoding="utf-8"))
    private = [member["display_name"] for member in case["cast"]]
    private += case.get("briefing", [])
    brief = case.get("brief_page") or {}
    private += [
        brief[field] for field in ("summary", "where", "when") if brief.get(field)
    ]
    private += [
        person["description"]
        for person in brief.get("people", [])
        if person.get("description")
    ]
    assert private, "the case file gave nothing to look for"
    arc = json.loads(ARC.read_text(encoding="utf-8"))
    public = json.dumps(arc, ensure_ascii=False).casefold()
    found = sum(
        json.dumps(text, ensure_ascii=False)[1:-1].casefold() in public
        for text in private
    )
    assert found == 0, f"{found} private case strings are in the public arc"
