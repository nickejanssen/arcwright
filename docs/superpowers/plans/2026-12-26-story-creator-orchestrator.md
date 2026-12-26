---
id: productroadmap.superpowers.plans.2026-12-26-story-creator-orchestrator
namespace: product-roadmap
title: Story Creator Orchestrator Handoff
owner: Nico Janssen
status: active
review_by: "2027-01-31"
sensitivity: internal
source: authored
tags: [orchestrator, engine, authoring, story-creator, no-code, nightcap, cases]
supersedes: []
---

# The next orchestrator: make stories easy to create in Arcwright

**Status:** Direction set by Nico on 26 December 2026 (D-231). The plan below is a proposal. Nothing in it is approved to build until Gate 1.
**Task:** [AW-466](../../roadmap/tasks/AW-466-story-creator.md)
**Checked against:** `main` at `2fe7f662`.

## Start here

| You are | Do this |
| --- | --- |
| Nico | Open a new Claude Code session in the `arcwright` folder and paste [the prompt](#the-prompt). It works, then stops at Gate 1 with something for you to click and one question |
| The new orchestrator | Read this page, then the short list under [Read first](#read-first). Read nothing else until a step needs it |

## The goal

Nico, 26 December 2026: "making it extremely intuitive, easy, fun, and immersive to create storys for games using arcwright. the first application of this will be for creating new cases for Nightcap using Arcwright's no code story and narrative creator and manager to build new cases for nightcap and iterating on them quickly and easily."

In practice: a writer who has never seen code opens a page, sees a case as a story, changes it, is told in plain words what broke, plays it, and goes round again in minutes.

## What is true today (checked 26 December)

**The no-code creator does not exist yet.** It was decided in November (D-117, D-122, D-129) and AW-306, the task for it, was never started.

| Piece | State | Where |
| --- | --- | --- |
| Written case format and fairness check | Built. The check gives a spoiler-safe summary, or a full author's report | `engine/case/authored/`, spec 0093 |
| The evening's structure (rounds, staging, timing) | Built, one file per version | `nightcap/agency-race-1a.arc.json`, `engine/arc/models.py` |
| Robots that play a whole evening | Built | `arcwright evening`, `docs/toolkit/whole-evening-report.md` |
| Start a real game from the PC | Built | `scripts/host_game.py` |
| A form in the browser that edits game content safely, with preview, review and undo | Built, for Battle of Wits questions only. **The closest thing to a pattern to reuse** | `scripts/toolkit_question_editor.py`, `scripts/question_editor.html` |
| Seeing the story, its clue routes or who knows what | Not built | AW-317, AW-237 |
| Editing a case without opening the file | Not built | AW-306 |
| Starting a new case or game from a template | Not built | AW-385 (toolkit M7) |

**What a writer faces now.** Case 1a is one 112 KB data file with 139 concepts, 76 places to search or question, 14 deceptions and 15 opening entries, plus a 34 KB file for the evening. Changing one line means editing data by hand, running a terminal command and restarting the game.

## The shape to test first

This is the outgoing orchestrator's view (*Inferred*, not approved). Test it; don't assume it.

1. **One loop beats many features.** Prove one thin path end to end before widening: open case 1a, change one line, see the check, play from that scene. Then add clues, then people, then a new case.
2. **The writer works in story words.** People, secrets, lies, clues, scenes, the truth. Never `concept`, `opportunity`, an ID or a file.
3. **The check is a helpful editor, live.** "Nobody can find out how she got the key" beats "A4 failed", with a link to the thing to fix.
4. **Arcwright owns the truth of the case.** The page is a view over the same case file the game loads, so there is no second copy to drift.
5. **People write; AI helps when asked.** It may suggest, question or find holes. It never writes the case or decides what happened (architecture principle 2).
6. **Making it should feel like play.** Try your own case as a player at any moment, with robots in the other seats.

## The order of work

| Step | What Nico gets | Done when |
| --- | --- | --- |
| **0. Learn** (one session, no product code) | One page: how a case is made today and where the time goes, what the best tools do, and what we should copy | Every claim is linked, and both routes in Gate 1 have been tried or read up on, as [step 0](#step-0-in-detail) says |
| **Gate 1** | A clickable mock-up of the loop, plus one question | He has clicked it and answered |
| **1. One line, end to end** | Open a case, change words, see the check, play it | Nico changes a line and sees it in the game, unaided |
| **2. See the story** | A map of scenes, clue routes to each truth, and who knows what when | He finds a weak clue route by looking, not by being told |
| **3. Change the story** | Add and edit people, clues, lies and scenes; undo; saved versions side by side | A whole small case is built without opening a file |
| **4. Case 2** | Start from a template. Nico writes it (D-153) | Case 2 passes the check and is played by robots, then by people |
| **5. Learn from play** | What players found, missed and enjoyed, shown on the case itself | He makes one change because of it |
| **6. A stranger writes** (D-129) | A writer who can't code makes a case from the guide alone | They finish, and say whether it was fun |

### Step 0 in detail

- **The invented case:** `engine/tests/fixtures/authored_case/`. Safe to show anywhere.
- **The real case:** `nightcap/cases/local/agency-race-1a.json`. It is private, so it is only in the main folder and never in a worktree. Count and time with it; don't quote it.
- **Timing:** walk through one word change and one new clue, step by step, and record each file, command and wait. Label it an AI's walk-through, not a writer's time. Ask Nico for his own only if Gate 1 depends on it.
- **The adopt route:** Twine runs in the browser with no account ([its reference](https://twinery.org/reference/en), checked 26 December), so try that one. articy needs an install and Arcweave an account, so read their own documentation unless Nico says yes to trying them.
- **The build route:** the mock-up is the trial.
- **Where things go:** the page is `docs/design/authoring/story-creator-research.md`, by pull request. The mock-up is a private artifact page made with the invented case, sent to Nico as a link.

**Targets to test, all *Guess*:** from change to playing it, under 5 minutes; first useful edit by a newcomer, under 10 minutes; no file or terminal at any point after the page opens. Time today's way in step 0, so there is a real number to beat.

## Gate 1: the question for Nico

**Adopt a writing tool, or build Arcwright's own?**

- In November he chose to adopt first, to save time (D-122). The shortlist was Twine, articy:draft X FREE and Arcweave. Their facts are in `docs/product/2026-11-15-competitor-and-prior-art.md`, section 4, and need checking again.
- **Building our own would change earlier decisions.** D-114 says adopt what exists and build only what makes Arcwright unique. D-117 has case 2 written in an adopted tool and compared with case 1. AW-306 says Arcwright should not build a writing tool, and AW-317 rules out a general editor. Tell him so, and record at Gate 1 exactly which of these his answer replaces.
- On 26 December he asked for "Arcwright's no code story and narrative creator and manager".
- **Starting view (*Inferred*):** build a small one of our own on the question editor's pattern, and borrow the best ideas. The November comparison found that none of those tools knows who knows what, or whether a mystery is fair, and that is the hard part here. If step 0 shows an adopted tool plus an importer closes the loop faster, recommend that instead.

Bring one recommendation, the panel's split and the mock-up. Don't bring a list of options.

Also tell him that `docs/prd/03-scope.md` says Arcwright is "not a no-code platform" and puts the visual editor and AI-assisted authoring in later phases. D-231 brings the creator forward for Nightcap cases. Ask whether that sentence should change; don't change it yourself.

## Who to use, and for what

Ask only when a step needs the answer, and check it at the source (D-199).

| Need | Use |
| --- | --- |
| What the arc and case formats allow | `arc-execution-sme`, spec 0093, `engine/case/authored/models.py` |
| Who knows what, and when | `knowledge-graph-sme`, `character-behavior-sme` |
| What makes a good Nightcap case | `nightcap-sme`, `docs/gdd/nightcap/`, `docs/design/authoring/writing-for-living-stories.md`, the [method logs](../../design/authoring/case-method-logs/README.md) |
| A clean line between page, API and engine | `developer-api-sme` |
| Scope, decisions, order | `product-roadmap-sme` |
| Robots, rehearsals, playtests | `playtest-ops-sme` |
| Safety rules a writer can't switch off | `safety-sme` |
| How other games and tools solved it | GameGene, then web search. Cite links (D-227) |
| Shaping and planning | The `brainstorming`, `writing-plans` and `design-critique` skills |
| Building and reviewing | `/implement` in a worktree, then the `reviewer` agent, then Codex on the exact commit |
| Recording decisions | `/scribe` |

**The panel for design questions** (D-228: two thirds agree, go; label it *Inferred*). Name them before judging. Suggested:
- **Writers:** Nico writing case 2; a mystery novelist who can't code; a tabletop game master who prepares in an evening.
- **Craft:** an editor who hunts plot holes; a level designer; an artist and screen designer.
- **Players:** the mystery fanatic; the easily bored friend.
- **Makers of tools people love using:** choose them in step 0, from evidence.

## Rules that carry over

**Ask Nico first:** any change to his art, music, recordings or writing; player-facing words; rules or prizes; spending; new dependencies; database, sign-in or AI prompt changes; new accounts; inviting people; deleting work. Changes across several engine modules need a design review.

**Never:**
- Put case solutions, suspect names or clue wording in git, issues, reports or screenshots that leave the PC. The creator will show all of these, so its test pictures and examples use an invented case.
- Put a game's name or vocabulary in `engine/`.
- Commit `.env` or agent-local `.claude/` files, use bare `git stash`, or stop programs you did not start.
- Save over a case without a way back. Case 1a's private file has no copy in git.

**Merging:** Nico's standing yes covers pull requests that are reviewed on the exact commit, have every comment resolved, are safe, and don't conflict or lose work. Never turn on auto-merge.

**Usage:** on 26 December the weekly limit was 33% used and resets on 30 December. Stop at 40% unless Nico raises it, and ask him for a new limit after the reset. Read it with the app's usage tool (`get_usage`) at the start and before each build. If step 0 won't fit, finish the page first and leave the mock-up until after the reset. One builder at a time to begin with, on Sonnet, with one job per chat. Start a fresh orchestrator chat at about 200,000 tokens.

## What the last run learned

- **Look at what the person sees, on every device.** The tutorial fault reached Nico because the test games watched only the TV, not the phones.
- **A feature nobody finds doesn't exist.** Pause worked, inside a menu. He said there was no way to pause, and he was right.
- **Use the real thing, not a stand-in page.** A fix proved on a stand-in was wrong in the game, and had to be done twice.
- **Look outside before the first build**, not after the second failure (D-227).
- **Do what he said, and only that.** If the words are clear, act. No extras, no long reports.
- **Test instructions by following them.** A restart line he was given would have been refused by the launcher.
- **Say what you did not check.** "Works" means seen in the real game.

## What stays open for Nightcap

The new orchestrator doesn't pick these up. They stay in the [world-class work list](2026-12-25-world-class-work-list.md) and wait for Nico. **One exception: a fault that stops him playing comes first, always.**

- His playtest notes so far are fixed and merged: the tutorial on phones (#794) and pause (#795). **Neither has been seen in a live game yet.** Check both the next time a real game is played.
- With him: the 100 draft lines, his Battle of Wits questions, Vesper's voice, the Line-up ending's art and sounds, and the rest of his playtest notes.
- Faults in the case data that the creator should make easy to fix: [#749](https://github.com/nickejanssen/arcwright/issues/749). It is a good first real edit for step 1, once he agrees the wording.
- Slow case checks that would hurt a fast loop: [#747](https://github.com/nickejanssen/arcwright/issues/747) and [#513](https://github.com/nickejanssen/arcwright/issues/513).

## Read first

1. `AGENTS.md`, above all "Use the Knowledge Base First", "Look Outside First" and "Who Does the Work".
2. `HANDOVER.md`: "North star, bar and expectations", then the last ten log lines.
3. This page.
4. `docs/roadmap/tasks/AW-306-connect-one-story-writing-tool-through-an-importer.md` and `docs/design/tooling/game-toolkit-story-and-creators.md`.
5. Decisions D-114, D-117, D-122, D-129, D-153, D-156 and D-231 in `docs/product/decisions-log.csv`.

## The prompt

```text
You are the orchestrator for the Arcwright engine. Your one goal: make it easy, fun and immersive for someone who can't code to create a story, starting with new Nightcap cases that can be changed and replayed in minutes.

Your plan, the facts already checked, the rules and the reading list are in docs/superpowers/plans/2026-12-26-story-creator-orchestrator.md. Read that page first, then only what it lists under "Read first". The task is AW-466.

Do step 0 (Learn) now. Change no product code. Time how a case is edited today, look at how the best story and level tools do it (cite links), and try both routes in Gate 1 the way "Step 0 in detail" says. Don't install or sign up for anything without my yes.

Then stop at Gate 1. Show me a mock-up I can click, one recommendation, how the panel split, and one question.

Plan and check the work yourself. Use the knowledge base and the SMEs before you write, and fix any gap you find in them. Give builds to Sonnet sessions, one job each, with an independent review before merge. If you need a child session started, ask me.

Talk to me in plain words, conclusion first, one question at a time, always with your recommendation. Say what you checked and what you didn't. Don't waste my time, money or usage: check the weekly limit first and stop at 40% unless I raise it. Never put case solutions, suspect names or clue wording anywhere that leaves this PC.

If I report something that stops me playing Nightcap, fix that first.
```
