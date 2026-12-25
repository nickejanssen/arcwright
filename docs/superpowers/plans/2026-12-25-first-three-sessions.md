---
id: productroadmap.superpowers.plans.2026-12-25-first-three-sessions
namespace: product-roadmap
title: Briefs For The First Three Weak-Spot Sessions
owner: Nico Janssen
status: active
review_by: "2027-01-31"
sensitivity: internal
source: authored
tags: [orchestrator, nightcap, case-1a]
supersedes: []
---

# Briefs for the first three weak-spot sessions

Nico approved all seven sessions on 25 December 2026: "Approve all seven, start the first three sessions". The whole list is in the [world-class work list](2026-12-25-world-class-work-list.md), "Sessions approved on 25 December". The app can't start them while Nico is on Remote Control, so the briefs were written here first. All three started later that day, once he wrote from the desktop app.

**To start them:** one fresh session per brief, each in its own worktree cut from `main`. Send "Background" and then "Brief". All three can run together. No case content here (D-153).

## Session 1: Evidence picking that feels like detective work

- **Name:** `evidence-picking`. **Branch name:** `aw-462-evidence-picking`. **Model:** mid-tier builder.

### Background

Nightcap is a murder mystery party game played on a TV and phones, on the Arcwright engine (repo nickejanssen/arcwright). It plays start to finish but is not yet proven fun, and the ending is its weakest part. On 25 December 2026 Nico (the founder) approved seven sessions to fix the weak spots; this is session 1. Two others run at the same time: "Words" (drafts text, may later touch `dashboard/src/shell/copy.ts`) and "Design board" (mock-ups only, no game code). You are the only one changing the dashboard's screens. The orchestrator session that started you runs the live game, gets the independent review and merges. The full list of work is `docs/superpowers/plans/2026-12-25-world-class-work-list.md`.

### Brief

Build package N1 for Nightcap: picking evidence should feel like detective work. One pull request, not merged by you.

**Read first:** `AGENTS.md`, the top of `HANDOVER.md`, package N1 and "Quality checks" in `docs/superpowers/plans/2026-12-25-world-class-work-list.md`, issue #772 (item 6), issue #678, and `docs/design/fun-redesign/evening-design.md` ("No passengers", the Last Call row). Search the code, tests and `docs/product/decisions-log.csv` before you build. If something already exists, say so and don't rebuild it.

**Now:** at Last Call a player picks evidence from one alphabetical list of about 30 long lines on a phone, under a clock.
**Goal:** a player finds the find they want in under 10 seconds and feels clever choosing it.

**Build**
- Group finds by facts only: person, place, and whether you found it or it was shared. NEVER group or hint by Suspect, Motive, Method or Evidence: that is the deduction (the GDD's case board rule).
- Let players star finds during the evening. Starred ones come first. Stars survive a refresh. Prefer storing them on the phone; a database change needs Nico's yes, so stop and ask if you think you need one.
- Show the chosen find in full before it is locked.
- Use a find's short name first, everywhere. These places print the long label even when a short name exists: `read_holdings` in `engine/session/choices.py` (notebook), `engine/session/closing.py` (the winner's proof on the TV) and `engine/session/case_brief.py` (the shared board). The evidence picker already does it right; follow it.
- Files: `dashboard/src/screens/endgame/TheoryPhone.tsx`, `ReportCards.tsx`, the notebook screens in `dashboard/src/screens/notebook/`, and `engine/session/commit_phase.py` only if a needed fact isn't sent.

**Use:** the `nightcap-sme` agent for the rules, the GameGene connector for how other deduction games let players sort and recall evidence, the `design:design-critique` and `design:accessibility-review` skills on your own screenshots, and test-driven development. Send no case content to any outside service.

**Rules**
- Python decides, screens only draw. No Nightcap names in `engine/`. No AI deciding outcomes.
- Phones: 320 px and up, touch targets 44 px, colour never the only signal, reduced motion respected. TV text never under 40 px at 1080p and never cut off: use the `--tv-*` sizes in `dashboard/src/index.css` and add any new screen to `dashboard/tests/browser/tv-fit.entry.tsx`.
- Any new player-facing words need Nico's yes. Keep them few and plain, and list every one in the PR and in your report.
- Also ask, through the orchestrator, before: rules, prizes, changes to Nico's art or writing, spending, a new dependency, a database change, an AI prompt change.
- Never put case solutions, suspect names or clue wording in git, issues, screenshots or reports. Test with made-up data shaped the way the engine really sends it.
- Don't run the live game. Run `npm ci` in `dashboard/`; never link node_modules. Never use bare `git stash`. Commit only your own files; run prettier with LF. Leave `.claude/` alone.

**Tests:** grouping; stars surviving a refresh; 40 long finds at 320 px and at the largest text size; a refused lock; short names used first in the three places above. Run independent parts at the same time so nothing takes much over a minute, and run each check once.

**Before you finish,** look at your screens yourself and judge them as a Newcomer, a Puzzle lover and an Easily confused player: one line each on what they feel and what they'd complain about. Name the game this should feel like and what it still does better.

**Done when:** a tester who has never seen it could pick a named find in under 10 seconds, nothing hints at what is right, checks pass locally, and the PR is open with the template filled in (including "Choices and evidence"), a `HANDOVER.md` log line and the N1 state line in the work list. Then stop: don't merge and don't poll CI.

**Report:** the PR link and exact commit first, then what a player will notice, what you proved and how, what you didn't check, new words needing Nico's yes, and the weakest part. If the result would only be "okay", say so.

## Session 2: Words: writing pass and the 37 short names

- **Name:** `words`. **Branch name:** `aw-412-writing-pass`. **Model:** strongest builder.

### Background

Nightcap is a murder mystery party game played on a TV and phones, hosted by a character called Vesper (repo nickejanssen/arcwright, which is public). Friends called some of the writing "AI slop", and comedy carries the game. On 25 December 2026 Nico (the founder) approved seven sessions to fix the weak spots; this is session 2, and it finishes issue #635. Vesper's voice is recorded after this, so words must be final first and nothing gets recorded twice. A first writing pass is already in the game (#711, #722). "Evidence picking" is changing the dashboard's screens at the same time, so you draft and do not edit dashboard code. Nico accepts spoilers on case 1, but no case content may reach git.

### Brief

Draft the last writing pass for Nightcap case 1a, for Nico to edit and approve. You draft; nothing goes into the game, the case file or the voice script until Nico says yes.

**Read first:** `AGENTS.md`, the top of `HANDOVER.md`, W1, D1 and D8 in `docs/superpowers/plans/2026-12-25-world-class-work-list.md`, issue #635 with all its comments (the 24 December one has drafts for the 12 outdated lines), #680, #695 and #750, the comedy rule sheet and `evening-design.md` in `docs/design/fun-redesign/`, `docs/design/audio/vesper-voice-script.md`, and decisions D-171, D-188, D-203, D-210 and D-211 in `docs/product/decisions-log.csv`. Check what #722 already fixed: most of the 38 lines listed on #635 are done.

**Draft these four sets**
1. **Outdated lines.** The 12 lines that still state old rules (a mini-game win now pays one sleuth; ties go to sudden death). Check each rule in `engine/session/winner.py` and the arc, not from the comment.
2. **Ending lines that read like stage directions (D1).** Plain spoken lines Vesper could say, true to the case, giving nothing away in an unsolved ending.
3. **The 37 short names (D8).** The finds in case 1a whose printed name is cut mid-sentence or opens a quote and never closes it. The case check lists them (`engine/case/authored/rules.py`, `_shown_name_warnings`). Draft one short name each, in the style of the roughly 32 that already have one. Put each beside its full sentence. A name must be recognisable at a glance on a phone, distinct from the others, and must never hint whether the find matters.
4. **What is left in #635:** any other player-facing line in `dashboard/src/shell/copy.ts` or the voice script that fails the rule sheet, uses a real person's first name, or is untrue. This includes the unsolved-ending phone line that says a score is up when none is shown (#750). Leave good lines alone. Nico's own wording is changed only if it is untrue, and marked as his.

**How:** write from the comedy rule sheet. Then run `/review-lines` and the `humanizer:humanizer` skill, then give the drafts to a fresh subagent as a hostile reviewer (D-211 names Codex, but its review quota is used up; say plainly that this was a stand-in). Judge as a Story lover, a Party game fan and an Easily confused player: read each line aloud in your head; would the room laugh, and does everyone know what to do? Cut any joke that needs explaining.

**Where it goes**
- Everything with case content (sets 2 and 3, and any case line in 4) goes ONLY in one private file on this PC: `C:/Users/nicke/OneDrive/Desktop/arcwright/nightcap/cases/local/words-for-nico-2026-12-25.md`. That folder is git-ignored; confirm with `git check-ignore` before you write. Put sets 1 and 4 in the same file, so Nico has one place to edit. Create only that file. Read the private case file `agency-race-1a.json` there, and never change it or its backups. If you are not allowed to write there, stop and say so.
- Make it easy to edit on a phone: numbered, one row per line, with where it appears, today's text, your draft, and an empty space for Nico's version. Put the lines that matter most first.
- Never put case solutions, suspect names, clue wording or find names in git, issues, reports, outside services or your final message.

**Rules:** don't edit dashboard code, the engine, the case file or the voice script. Don't run the live game. Spend nothing. Never use bare `git stash`. No pull request is needed unless you fix a non-private doc.

**Done when:** the private file holds all four sets, reviewed, each line true to today's rules and no longer than the space it plays in.

**Report:** how many lines in each set, how many the reviewers rejected and you rewrote, which three lines most need Nico's ear (by number only), what you didn't check, and the weakest part. No case content in the report.

## Session 3: Design board: a living TV and a staged ending

- **Name:** `design-board`. **Branch name:** `aw-462-design-board`. **Model:** strongest builder.

### Background

Nightcap is a murder mystery party game played on a TV and phones, hosted by a character called Vesper (repo nickejanssen/arcwright, public). It plays start to finish, but the TV barely moves during each 5 minute investigation and the 4 minute Last Call, and the ending is words on a panel. On 25 December 2026 Nico (the founder) approved seven sessions to fix the weak spots; this is session 3. It makes mock-ups only: Nico picks a direction for each, then later sessions build them (N2 the living TV, N3 and N4 the ending). "Evidence picking" is changing the dashboard's code at the same time, so you change no game code.

### Brief

Design two things for Nightcap as mock-ups Nico can judge on a phone or PC: (A) a TV worth looking up at while people investigate, and (B) the ending staged as theatre. No game code and no pull request for screens.

**Read first:** `AGENTS.md`, the top of `HANDOVER.md`, packages N2, N3 and N4, "Quality checks" and "Every persona today" in `docs/superpowers/plans/2026-12-25-world-class-work-list.md`, `docs/design/fun-redesign/evening-design.md` ("The ending", "No passengers"), the comedy rule sheet, issues #748, #632 and #772 (item 8), and decisions D-187, D-192, D-194, D-219, D-221 and D-222 in `docs/product/decisions-log.csv`. Then look at today's screens in code: `dashboard/src/screens/round/ThinkingTv.tsx`, `SitePlan.tsx`, `dashboard/src/screens/endgame/` (`LastCallTv`, `AccusedTv`, `VerdictTv`, `WinnerTv`, `PostmortemTv`), `StoryTv.tsx`, `dashboard/src/tv/slots.ts` and `dashboard/src/index.css`. Check which facts the TV may already show in `engine/session/room_view.py`.

**A. Living TV.** Something for the room to talk about roughly every 20 seconds. Ideas already approved in the package: agents visibly move on the map; each public event gets a short beat (someone shared, someone made a suspect squirm, someone has one sleuth left); Last Call shows each report being sealed with a stamp and builds tension in the last 30 s. Use only facts the whole room may know; nothing private.
**B. Staged ending.** A storyboard, beat by beat, with seconds: accusations turn over one at a time beside the accused's portrait; the truth shows a picture for each part while each player's own phone privately says right or wrong; the verdict builds from last place to first; each award gets its own moment and sound. Cover four endings: solved, unsolved, a tie, a shared win. An unsolved ending must reveal nothing about the solution, any score or any card (D-192, D-219). Keep the unsolved one short; today it takes about 21 s.

For each of A and B make **two clearly different directions**, with your recommendation and the reason in one line. Show what moves, for how long, and what each phone shows at that moment. Mark what already exists, what is new, and which pictures or sounds are missing, so the build can be sized.

**Use:** the design canvas (call the claude-artifacts `guide` with intent "design" first), the GameGene connector for how other games stage reveals and keep spectators watching, the `nightcap-sme` agent for rules, and the `design:design-critique` skill on your own boards before you show them.

**Look:** Nico's own art is the direction. Use pictures already in the repo; don't alter them, don't draw replacements for characters, and label any stand-in as a stand-in. No still of a character on screen for more than a minute (D-222). TV text never under 40 px at 1080p; one big thing per screen, readable from across a room. Show reduced motion too.

**Limits:** use invented names, places and clues on every board. Never put case solutions, suspect names or clue wording in artifacts, git, issues or reports. Keep artifacts private. Spend nothing: no image, video or voice generation. Any player-facing words are placeholders; mark them so. No rule or prize changes. Don't run the live game. Leave `.claude/` alone.

**Judge your work** as an Easily bored player, a Party game fan, a Story lover and a Competitive player, one line each on what they feel and what they'd complain about. Inspirations to beat: Jackbox for a surprise every minute, Knives Out for a reveal you want to retell, Hazelight for nobody a passenger.

**Done when:** Nico can open one private page on a phone, understand both directions for A and for B in about three minutes, and pick with one word each. Nothing may be cut off at phone width; look at it yourself at phone and TV size first.

**Report:** the link first, then the two choices with your recommendation, what is new to build for each, the missing pictures and sounds, what you didn't check, and the weakest part.

# Two more that can run beside them

The first three started on 25 December. Nico then asked what else could run in parallel. These two touch no dashboard screens. The app refused to start them over Remote Control, so they wait here. Each starts when one of the first three has finished: three builder chats at most.

## Move on and a tap must not collide (E4)

- **Name:** `tap-collision`. **Branch name:** `aw-462-tap-collision`. **Model:** strongest builder.

### Background

Nightcap is a party game on the Arcwright Python engine (repo nickejanssen/arcwright, Postgres in the running container `arcwright-postgres` on port 5433). In a real evening on 24 December 2026 the host pressed Move on in a mini-game just as a player tapped; the database refused one request ("deadlock detected") and that tap was lost with a server error. Nico, the founder, wants to reach a friend playtest quickly and asked for more work in parallel. Other sessions run now: evidence picking (dashboard screens), words, a design board, and launcher fixes (`scripts/`). You own `engine/mini_games/`. The orchestrator that started you runs the live game, gets the review and merges.

### Brief

Build package E4 from `docs/superpowers/plans/2026-12-25-world-class-work-list.md`: Move on and a tap must not collide. One pull request, not merged by you.

Read first: `AGENTS.md`, the top of `HANDOVER.md`, the shared rules and E4 in the work list, issue #772 including its 25 December comment. Use the systematic debugging and test-driven development skills: reproduce first, then fix.

Trail: `submit_action` in `engine/mini_games/runtime.py` fails in `_increment_revision`. Both requests change the same run but take their locks in a different order; `_load_run(to_change=True)` is probably the lock both should take first. Confirm that from a real reproduction before you change anything. Also check the same collision when a mini-game ends by its own clock.

Tests: two real Postgres connections, a tap against Move on and a tap against the clock, repeated. SQLite can't show this fault. Create your own temporary database, as `scripts/lock_race_load_check.py` does, and drop only that one; never touch the game's own database. Keep the check to about a minute.

Rules: Python decides, no game names in `engine/`, no schema or migration change, no new dependency, no change to rules or prizes. If the fix needs more than one engine module, stop and ask the orchestrator. Keep #778's behaviour: a tap is timed when it reaches the engine. Don't run the live game or use ports 8000 or 5173. Don't stop programs you didn't start. Never use bare `git stash`. No case content anywhere. The PC is shared with other work, so run at most three test processes at once.

Done when: the collision is reproduced before the fix, 200 tries give no error after it, no accepted tap is lost or counted twice, the mini-game tests, mypy and ruff pass, and the PR is open with the template filled in, a `HANDOVER.md` log line and an E4 state line in the work list. Then stop; don't poll CI.

Report: PR link and exact commit first, what a player will notice, what you proved and how, what you didn't check, the weakest part.

## Launcher: a second game and a readable log

- **Name:** `launcher`. **Branch name:** `aw-444-launcher-second-game`. **Model:** cheaper builder.

### Background

Nightcap is a party game hosted from one Windows PC with `py scripts/arcwright.py start --game nightcap --case agency-race-1a` (repo nickejanssen/arcwright). Nico, the founder, wants to reach a friend playtest quickly and asked for more work in parallel. A host playing two games in a row meets three launcher faults seen on 24 December 2026. Other sessions run now: evidence picking (dashboard screens), words, a design board, and a mini-game database fix (`engine/mini_games/`). You own `scripts/host_game.py` and `scripts/host_supervisor.py`. The orchestrator that started you is running the live game from the main folder, gets the review and merges.

### Brief

Fix the launcher for a second game, and make its log readable. One pull request, not merged by you.

Read first: `AGENTS.md`, the top of `HANDOVER.md`, the shared rules plus packages N5 (the two "Also" lines) and E3 in `docs/superpowers/plans/2026-12-25-world-class-work-list.md`, and issues #713, #750 and #772.

Build only this:
1. After "Play again" or "Try again", the launcher window must control the new game. Today `move-on` typed there fails with "session is completed". Check that `--continue` also picks the new game.
2. Starting again after a finished game must work. Today it is refused with "A game may still be running". A game that really is running must still be protected.
3. A fresh engine log for each launch, with a few old ones kept (#713). Today `.host-game/engine.log` is one file of about 47 MB holding every night. `scripts/tap_times.py` reads the newest race from it and must still work.
4. One line at the end of the evening: model calls, cache hits and estimated cost. `api/routers/costs.py` and `engine/routing/router.py` already hold the numbers. If this needs an engine change, leave it out and say so.

Rules: work and test in your own worktree with temporary folders only. Never start the real launcher, use ports 8000 or 5173, or read, move or delete anything in the main folder's `.host-game/`: the orchestrator is using it. Don't stop programs you didn't start. No new dependency. New words the host sees must be few and plain; list them in the PR for Nico's yes. Never use bare `git stash`. No case content or keys in anything you write. The PC is shared, so run at most two test processes at once.

Done when: each of the four has a test that fails before and passes after, `scripts/tests/` passes with only pytest installed (the `team-ai` check installs nothing else), ruff is clean, `docs/toolkit/` is updated if behaviour changed, and the PR is open with the template filled in, a `HANDOVER.md` log line and state lines in the work list. Then stop; don't poll CI.

Report: PR link and exact commit first, what the host will notice, what you proved and how, what you didn't check, the weakest part.
