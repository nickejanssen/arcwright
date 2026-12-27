---
id: productroadmap.roadmap.tasks.aw-467-story-creator-first-version
namespace: product-roadmap
title: "AW-467: Story Creator, First Working Version"
owner: Nico Janssen
status: active
review_by: "2027-01-31"
sensitivity: internal
source: authored
x-scope-evidence: D-232
tags: [m7, authoring, story-creator]
supersedes: []
---

# AW-467: Story Creator, First Working Version

**Milestone / Epic:** M7 / M7-B
**Size:** M
**Product:** Arcwright
**GitHub issue:** [#799](https://github.com/nickejanssen/arcwright/issues/799)

The issue owns status; this file owns scope.

## Plain-English Summary
A working first version of the story creator. Nico opens a page, makes a new Nightcap case without code, sees at once what is unfair, and saves it. It should look and feel like the good story tools people already use.

## Why This Matters
Nico, 26 December 2026 (D-232): "I want to be able to easily create a new case with night cap and for it tpo be inutitive and easy."

## Technical Scope
- **Files owned:** `scripts/story_creator.py`, `scripts/story_creator.html`, `scripts/story_notes.py`, `scripts/story_template.py`, `tests/test_story_creator.py`, `docs/toolkit/story-creator.md`, and one new `story` command in `scripts/arcwright.py`.
- **Adapt, don't invent.** Copy the safety pattern of `scripts/toolkit_question_editor.py` and `scripts/question_editor.html`: local server, token, host check, saved revision, undo.
- **Looks like tools people know** (Twine, Arcweave, articy, Milanote): a list of people, places, clues, lies and the truth on the left; a board of cards by round in the middle, with lines from clues to the truth they prove; the chosen card's form on the right; New case, Undo, Save and Play along the top. The mock-up at https://claude.ai/artifact/4wNPMuA3m6bBL4AqgvmcAQ shows the loop to keep. Its look is a starting point to beat.
- **New case** asks one question at a time: the name and what happened; who is there; who did it and how; the lie everyone believes. It then builds a small case that already passes the check and can already be played, with the writer's answers in it and clear sample words to replace.
- **Change everything a small case needs:** add, edit, move and take out people, places, clues and lies; say what a clue proves, what opens a place and what proves a lie wrong. One form writes every linked part of the file. IDs are made for the writer and never shown.
- **The engine's own check** (`check_authored_case_file`) runs on the unsaved case shortly after a change. `scripts/story_notes.py` turns results into plain words: what is wrong, why it matters, and a button to the card. It adds one note the engine lacks: a visible clue nobody can find.
- **Saving** first copies the old file to a `versions` folder beside it, with date and time. No version is ever deleted. An unfair draft can be saved as a draft but not played. A file changed outside the page is not overwritten.
- **New cases** are kept in `nightcap/cases/local/`, which git ignores. The page also opens case 1a and the invented case, and lists every case it finds.
- **Play** calls `start(case_path: Path, round_number: int = 1) -> dict` in `scripts/story_play.py` (AW-468), which returns `tv_url` and `phone_url`. Until that lands, test with a stand-in and hide the button when the module is missing.

## Human Collaboration Contract
**Interaction profile:** Independent build, then Nico tries it. His yes on the look and wording comes before merge.

## Acceptance Criteria
- [ ] From an empty start, a new case is made in the page, saved, passes the engine's check, and robots finish an evening on it (`scripts/evening_driver.py`)
- [ ] A clue, a lie, a person and a place are each added, changed and taken out in the page, and undone
- [ ] For each check A1 to A10, a test shows a plain note with no ID or rule name
- [ ] The old file is in `versions`, byte for byte; a file changed outside the page is refused; a wrong token and a wrong host are refused
- [ ] Notes appear within 3 seconds of a change on the real case, timed without printing any of it
- [ ] Seen at 1440, 1280 and 375 px wide with nothing cut off, using the invented case
- [ ] The guide says where to start, what you need, which window each command runs in, what "it worked" looks like and the common failures, and has been followed once from the top

## Tests/Verification
- `python -m pytest tests/test_story_creator.py tests/test_toolkit_question_editor.py -q`
- `python -m ruff check scripts tests/test_story_creator.py`

## Dependencies
- The Play button needs AW-468. Nothing else does.

## Must Not Do
- Do not put case 1a's names, clue words or solution in git, logs, tests, pictures or the pull request.
- Do not add a dependency, account or cost, or change `engine/`, without Nico's yes.
- Do not let AI write the case. Do not edit case 1a's file while testing; use a new case.
