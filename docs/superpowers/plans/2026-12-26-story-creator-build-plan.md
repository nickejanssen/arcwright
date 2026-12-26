---
id: productroadmap.superpowers.plans.2026-12-26-story-creator-build-plan
namespace: product-roadmap
title: Story Creator Build Plan
owner: Nico Janssen
status: draft
review_by: "2027-02-28"
sensitivity: internal
source: authored
x-scope-evidence: D-231
tags: [authoring, story-creator, no-code, plan, nightcap]
supersedes: []
---

# Story Creator Build Plan

> Last updated: 2026-12-26
> Status: Draft. **Nothing here may be built until Nico answers Gate 1.**
> Canonical path: docs/superpowers/plans/2026-12-26-story-creator-build-plan.md
> Task: [AW-466](../../roadmap/tasks/AW-466-story-creator.md). Evidence: [the research page](../../design/authoring/story-creator-research.md). Rules and roles: [the orchestrator page](2026-12-26-story-creator-orchestrator.md).

## Start here

| You are | Do this |
| --- | --- |
| Nico | Click the [mock-up](https://claude.ai/artifact/4wNPMuA3m6bBL4AqgvmcAQ), then answer the question below |
| The orchestrator | Record his answer with `/scribe`, open a task for step 1, then hand over [its brief](#the-brief-for-step-1) |
| A builder | Read only the brief for your step and the files it names |

## Gate 1: the one question

**Shall we build Arcwright's own small story creator, instead of adopting Twine, articy or Arcweave?** Recommended: yes.

A yes would replace these earlier decisions, and he should be told so:

- **D-122:** adopt first. His requirement that he can read and change a story graphically stays.
- **D-117:** write case 2 in an adopted tool and compare it with case 1. Case 2 would be written in ours.
- **D-114:** still the rule. This would use its exception, building our own version for a strong purpose.
- **AW-306** (importer) would close as not needed. **AW-317** would lose its "no general editor" rule and join step 3.

**Ask separately, later:** whether `docs/prd/03-scope.md` should still say Arcwright is "not a no-code platform".

**If he says adopt:** start with Twine and an importer (AW-306). Steps 2, 4 and 7 still apply, because no adopted tool gives us those.

## The steps

Sizes: **S** is one chat and one pull request. **M** is two or three. All sizes are *Guess*. Every step names Sonnet because each copies a pattern that already exists; the orchestrator does the design and the checking.

| Step | What Nico gets | Meets | Exceeds | How we will know | Size and model | Files it owns | Needs |
| --- | --- | --- | --- | --- | --- | --- | --- |
| **1. Change the words** | Opens case 1a as rounds, places and clues, changes any words, reads plain notes, saves, undoes | Easy, no code, intuitive | Easy: finds the clue nobody can find, which today's check passes | He changes a line, makes a new room and sees it in the game | S, Sonnet | `scripts/story_creator.py`, `scripts/story_creator.html`, `scripts/story_notes.py`, `tests/test_story_creator.py`, `docs/toolkit/story-creator.md` | Gate 1 |
| **2. Play from here** | A button on every round. Robots play up to it, and he takes a phone in the browser | Quick, immersive | Immersive: change words while playing and carry on from the same moment | Under 30 seconds from the button to his round on the real case (*Guess*) | M, Sonnet, after the orchestrator's design | `scripts/story_play.py` and its test; changes to `scripts/evening_driver.py` | 1 |
| **3. See the story** | Tap a truth and its clues light up; tap a person and see what they know | Intuitive | Intuitive: a weak way to the truth looks weak | He finds a weak spot planted in the invented case by looking | S, Sonnet | The creator page and `scripts/story_notes.py` | 1 |
| **4. Robots tell you** | After a change, robots play several evenings and say what was missed, what was too easy, and who had nothing to do | Fun, quick | Fun: your story answers back within a minute (*Guess*) | A planted dead end is named in plain words, on the card itself | S, Sonnet | `scripts/story_robots.py` and its test; reads `scripts/evening_simulation.py` | 1 |
| **5. Change the story** | Adds, moves and removes people, clues, lies and rounds; saved versions side by side | No code, easy | Easy: one form writes all four parts of the file | He builds a small case without opening a file | M, Sonnet | The creator's files | 1, 3 |
| **6. Case 2** | A guided start: the truth first, then the lie the room believes, then the clues. He writes it | Fun, immersive | Fun: a small playable case in the first sitting | Case 2 passes the check, robots finish it, then friends play it | S to build, Sonnet. The writing is his | A template file and the start page | 2, 5 |
| **7. Learn from play** | What real players found, missed and enjoyed, on each clue | Quick | Quick: the next edit is obvious | He changes one thing because of it | S, Sonnet | A reader for playtest records | 6, and a real playtest |
| **8. A stranger writes** | A writer who can't code makes a case from the guide alone | No code, intuitive | No code: D-129 is proved | They finish and say it was fun | No build. Nico invites them | The guide | 6 |

**Order:** 1, 2, then 3 and 4 in either order, 5, 6, 7, 8. One builder at a time.

**Stop rule:** after step 2, Nico makes one real change to case 1a. If it isn't quicker and more enjoyable than today, stop and rethink before step 3.

**First real use:** the two faults in [#749](https://github.com/nickejanssen/arcwright/issues/749), once he has agreed the wording.

## What changed from the first plan, and why

- **"One line, end to end" is now steps 1 and 2.** Together they were too big for one chat. Step 1 is useful alone.
- **"Play from here" moved up to second.** Getting back to the changed moment is the slowest part of today's loop.
- **Robots became a step.** On the invented case an evening takes about 6 seconds, which makes them a tool for the writer as well as a test.
- **Speeding up the check is not a step.** It already takes about 1.4 seconds on the real case.

## Left out on purpose

| Left out | Why |
| --- | --- |
| A canvas of boxes and arrows | The case is about which clue proves what. Rounds and truths show that better |
| AI that writes or suggests story | People write (principle 2). An AI "find me a hole" button would need his yes and a spending limit. The rules and robots come first, and cost nothing |
| Accounts, sharing, writing with others, a hosted website | One writer, on one PC, until a stranger needs it (step 8) |
| Writing from a phone | The page will fit a phone, but it runs on the PC. Opening it to the network needs a sign-in decision |
| Pictures, music and voices | His art and recordings. Changing words does not re-record a line, so step 1 warns when a line has a recorded voice |
| Other kinds of game | The engine stays neutral, but nothing extra is built for a second game yet |
| A new case file format | One file, one truth. No copies to drift |

## The brief for step 1

Paste this into a new Sonnet chat **after** Gate 1 is answered yes, with its task number filled in.

```text
Build step 1 of the Arcwright story creator: a local page where a writer who can't code opens a case, changes its words, sees at once what broke, saves and undoes. Task: AW-NNN (issue #NNN), under AW-466. One pull request.

Read first, and nothing else until you need it:
- AGENTS.md
- docs/superpowers/plans/2026-12-26-story-creator-build-plan.md
- docs/design/authoring/story-creator-research.md, "How a case is changed today"
- scripts/toolkit_question_editor.py, scripts/question_editor.html and tests/test_toolkit_question_editor.py. Copy this pattern: local server, token, host check, saved revision, review, undo
- engine/case/authored/models.py, rules.py and loader.py
- The mock-up, for layout and feel: https://claude.ai/artifact/4wNPMuA3m6bBL4AqgvmcAQ

What it does:
1. `python scripts/arcwright.py story` opens the page in the browser on case 1a. `--sample` opens a scratch copy of the invented case, made with invented_case() in scripts/evening_driver.py, which fits it to case 1a's rounds. `--case <path>` opens another file.
2. It shows rounds, the places and people in each, and the clues each one gives. It names lies as lies. Hidden bookkeeping facts never appear as clues.
3. Tapping a card opens its words: name, what players read, what they see on arrival, a person's replies. Only words change in this step. IDs, links and rounds are read-only.
4. The engine's own check (check_authored_case_file) runs shortly after typing stops, on the unsaved text. scripts/story_notes.py turns each result into plain words that say what is wrong, why it matters and which card to open. No rule name or ID ever reaches the page.
5. One extra note the engine does not give: a visible clue that no place, reply or opening gives. Do this in scripts/story_notes.py. Do not change engine rules.
6. Save writes the same case file. First it copies the old file to a `versions` folder beside it, with the date and time in the name. Never delete a version. If the copy fails, do not save. If the file changed outside the page, refuse and say so.
7. A save that would make the case unfair is refused, and the notes say why. Undo restores the last save.
8. Changing a line that has a recorded voice (briefing_voice_ms) warns that the recording will no longer match.
9. After saving, the page says how to see it: type `new` in the launcher window. The Play button is step 2; do not add a dead one.

Never:
- Put case names, clue words or solutions in git, logs, errors, test output, screenshots or the pull request. Tests and pictures use the invented case only.
- Commit anything under nightcap/cases/local/, or open the real case in a test.
- Start or stop Nico's game, database or launcher.
- Add a dependency, change engine/, or write logic for the arc in the page.
- Send the case anywhere. The server listens on 127.0.0.1 only.

Done when:
- [ ] The page opens the sample, a word is changed and saved, and the file differs only in that word
- [ ] The old file is in `versions`, byte for byte, and Undo brings it back
- [ ] For each check A1 to A10, a test shows the broken sample gives a plain note with no ID or rule name
- [ ] A clue nobody can find gets a note
- [ ] A file changed outside the page is not overwritten
- [ ] A wrong token and a wrong host are refused
- [ ] Notes appear within 3 seconds of typing stopping, on the real case, timed without printing any of it (the check alone took about 1.4 s)
- [ ] Seen in a browser at 1280 and 375 px wide, with nothing cut off, using the sample
- [ ] docs/toolkit/story-creator.md: where to start, what you need, which window each command runs in, what "it worked" looks like, and common failures. Followed once from the top
- [ ] Ruff, the new tests and tests/test_toolkit_question_editor.py pass

Every label and note on the page is new wording for Nico. Show him the page before merge. Then an independent review on the exact commit. Do not merge it yourself.
```

### The design question in step 2, so it isn't found late

The robots play on a database held in memory, with a clock the program moves (`scripts/evening_driver.py`). The game's screens talk to a running server. Step 2 has to let a real phone screen join a room the robots prepared. **Try that first, on its own, with the invented case.** If it needs a change across engine modules, stop for a design review (a hard rule in `AGENTS.md`).

## Cost and care

- No spending, new accounts or new dependencies in any step.
- One builder chat at a time. Check the weekly limit before each one.
- Each step ends with Nico using it. "Works" means seen in the real page and, from step 2, the real game.
