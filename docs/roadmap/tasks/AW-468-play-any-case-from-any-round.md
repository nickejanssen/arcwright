---
id: productroadmap.roadmap.tasks.aw-468-play-any-case-from-any-round
namespace: product-roadmap
title: "AW-468: Play Any Case From Any Round"
owner: Nico Janssen
status: active
review_by: "2027-01-31"
sensitivity: internal
source: authored
x-scope-evidence: D-232
tags: [m7, authoring, story-creator]
supersedes: []
---

# AW-468: Play Any Case From Any Round

**Milestone / Epic:** M7 / M7-B
**Size:** M
**Product:** Arcwright
**GitHub issue:** [#800](https://github.com/nickejanssen/arcwright/issues/800)

The issue owns status; this file owns scope.

## Plain-English Summary
One call that takes any case file and opens it as a real Nightcap game at the round you choose. Robots play up to that round and fill the other seats, so one person can try their own case in seconds.

## Why This Matters
Getting back to the moment you changed is the slowest part of making a case today (`docs/design/authoring/story-creator-research.md`). Nico, 26 December 2026 (D-232), wants the creator to work with Arcwright and Nightcap.

## Technical Scope
- **Files owned:** `scripts/story_play.py`, `tests/test_story_play.py`, `docs/toolkit/story-play.md`. Small changes to `scripts/evening_driver.py` are allowed if its own tests still pass.
- **The agreed interface** (AW-467 builds against it, so do not change it without telling the orchestrator): `start(case_path: Path, round_number: int = 1) -> dict` returns `tv_url` and `phone_url`; `stop() -> None` ends it. The same from a terminal: `python scripts/story_play.py --case <path> --round 2`.
- **Prove the hard part first, with the invented case:** a real phone screen joins a room that robots have already played forward. `scripts/evening_driver.py` plays on a database in memory with a clock it moves; the screens talk to a running server. Look first at how `python scripts/arcwright.py minigame play` and `start --sample` open a local room, and adapt that.
- It uses the real engine, the real screens and the `nightcap-agency-race-1a` evening with the given case file in place of its own.
- It uses its own ports and its own database, and listens on this PC only. It never touches a game Nico is running on ports 8000 and 5173.
- Find out what a case needs for the TV and phone screens to look right, such as opening lines, the site plan and the answer cards. Write the list in the guide, so the creator's template can meet it.

## Human Collaboration Contract
**Interaction profile:** Independent build. A change across engine modules stops for a design review first.

## Acceptance Criteria
- [ ] With the invented case, one call opens a TV page and a phone page at round 1, and again at round 2, and a person can search a place and read the clue
- [ ] Robots hold the other seats and the game carries on to the ending
- [ ] Changed words in the file show in the next call, with no restart by hand
- [ ] A case that fails the check is refused with a clear reason
- [ ] Time from the call to a usable phone page is measured for rounds 1 and 3
- [ ] A game on ports 8000 and 5173 is not disturbed, and `stop()` leaves nothing running
- [ ] The TV was looked at 1920x1080 and the phone at 375 px, using the invented case

## Tests/Verification
- `python -m pytest tests/test_story_play.py -q`, and the existing evening driver tests
- `python -m ruff check scripts tests/test_story_play.py`

## Dependencies
- None

## Must Not Do
- Do not change sign-in, the database structure or AI prompts, or add a dependency, without Nico's yes.
- Do not put case 1a's names, clue words or solution in git, logs, tests, pictures or the pull request.
- Do not stop a program you did not start.
