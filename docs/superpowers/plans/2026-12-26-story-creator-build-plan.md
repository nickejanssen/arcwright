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
> Status: Active. Gate 1 answered on 26 December 2026 (D-232): build a first working version now.
> Canonical path: docs/superpowers/plans/2026-12-26-story-creator-build-plan.md
> Task: [AW-466](../../roadmap/tasks/AW-466-story-creator.md). Evidence: [the research page](../../design/authoring/story-creator-research.md). Rules and roles: [the orchestrator page](2026-12-26-story-creator-orchestrator.md).

## Start here

| You are | Do this |
| --- | --- |
| Nico | Wait for the first version, then make a case in it |
| The orchestrator | Check both builds, join them, and put the page in front of Nico before any merge |
| A builder | Read your task: [AW-467](../../roadmap/tasks/AW-467-story-creator-first-version.md) (the page) or [AW-468](../../roadmap/tasks/AW-468-play-any-case-from-any-round.md) (playing a case) |

## What Nico decided, and what is still open

He asked for a first version he will love, that looks like comparable products, works with Arcwright and Nightcap, and makes a new case easy (D-232). He left build or adapt open. **The choice made: build, on our own question editor's pattern.** Nothing we looked at checks whether a mystery is fair.

**The first version takes the core of steps 1, 2, 5 and 6 below,** in two builds that share no files:

| Build | What it gives | Task |
| --- | --- | --- |
| The creator | New case, board, forms, live notes, save and undo | AW-467 |
| Play it | Any case opens as a real game at any round, with robots in the other seats | AW-468 |

They meet at one agreed call, `start(case_path, round_number)`, so both can go at once. Steps 3, 4, 7 and 8 come after he has tried it.

**Still open, to ask him after he has tried it:** whether case 2 is written in this creator (D-117), whether AW-306 and AW-317 close, and whether `docs/prd/03-scope.md` should still say "not a no-code platform".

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

**Order:** 1, 2, then 3 and 4 in either order, 5, 6, 7, 8. The first version runs two builders at once, on separate files (D-232); after that, one at a time.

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
| A free canvas where scenes are joined by hand | He wants it to look like comparable products (D-232), so the board has cards and lines. The lines show what proves what, and are drawn for the writer |
| AI that writes or suggests story | People write (principle 2). An AI "find me a hole" button would need his yes and a spending limit. The rules and robots come first, and cost nothing |
| Accounts, sharing, writing with others, a hosted website | One writer, on one PC, until a stranger needs it (step 8) |
| Writing from a phone | The page will fit a phone, but it runs on the PC. Opening it to the network needs a sign-in decision |
| Pictures, music and voices | His art and recordings. Changing words does not re-record a line, so step 1 warns when a line has a recorded voice |
| Other kinds of game | The engine stays neutral, but nothing extra is built for a second game yet |
| A new case file format | One file, one truth. No copies to drift |

## The hard part of playing a case

The robots play on a database held in memory, with a clock the program moves (`scripts/evening_driver.py`). The game's screens talk to a running server. AW-468 has to let a real phone screen join a room the robots prepared. **Try that first, on its own, with the invented case.** If it needs a change across engine modules, stop for a design review (a hard rule in `AGENTS.md`).

## Cost and care

- No spending, new accounts or new dependencies in any step.
- Check the weekly limit before each build. Stop at 40% unless Nico raises it.
- Each step ends with Nico using it. "Works" means seen in the real page and, from step 2, the real game.
