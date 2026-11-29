---
id: engineeringpractice.specs.0096-toolkit-slice-1
namespace: engineering-practice
title: "Spec 0096: Toolkit Slice 1"
owner: Nico Janssen
status: active
review_by: "2027-02-27"
sensitivity: internal
source: authored
x-scope-evidence: D-160, D-161, D-163
tags: []
supersedes: []
---

# Spec 0096: Toolkit Slice 1

**Status**: Approved by the founder on 28 November 2026: "Approved" (D-161). Built and merged the same day; some checks are still open (see "Build record").

**Author**: Claude Code (planning session) | **Date**: 2026-11-28 | **Tasks**: AW-372 (#520), AW-374 (#527)

**Canonical path**: `docs/specs/0096-toolkit-slice-1.md`

---

# Plain-language goal

You say one sentence, such as "make the choice time 15 seconds and open the room", and two phones are playing the changed Battle of Wits within 5 minutes. Today that change breaks tests, there is no single command, and Claude Code cannot find the mini-game instructions.

---

# Build record

| Piece | Merged in |
|---|---|
| N4 Tests use their own settings | [#529](https://github.com/nickejanssen/arcwright/pull/529), [#534](https://github.com/nickejanssen/arcwright/pull/534) |
| N1 Play command | [#539](https://github.com/nickejanssen/arcwright/pull/539) |
| N3 AI skill pointers | [#542](https://github.com/nickejanssen/arcwright/pull/542) |
| N2 One-page guide | [#542](https://github.com/nickejanssen/arcwright/pull/542) |

**Not yet verified** (as recorded on #539 and #542):

- Criterion 7: no new reader has followed the guide.
- Criterion 8: not tested in Claude Code (its sign-in on the PC had expired) or in Codex.
- Criterion 9: not timed.
- No physical phone or TV has been used.

Where the merged code differs from the plan, the descriptions of #539 and #542 say so. For example, the screen build also refuses `cases` folders.

---

# References

- Proposal: [game toolkit](../design/tooling/game-toolkit-proposal.md) and [design](../design/tooling/game-toolkit-design.md)
- Build plan: [2026-11-28 toolkit slice 1](../superpowers/plans/2026-11-28-toolkit-slice-1.md)
- Decisions: D-159 (freeze exception), D-160 (slice approved), D-163 (mini-game timing)
- [ADR 0027](../decisions/0027-timed-mini-games-end-by-their-own-rules-and-a-stall-backstop.md): how timed mini-games end
- [ADR 0018](../decisions/0018-mini-game-orchestration-and-execution-adapters.md)
- Tasks: [AW-372](../roadmap/tasks/AW-372-play-any-mini-game-on-wi-fi-from-the-mini-game-tool.md), [AW-374](../roadmap/tasks/AW-374-make-slice-1-of-the-toolkit-usable-guide-ai-skill-and-tests.md)

---

# In Scope

| Piece | Behaviour |
|---|---|
| N4 Tests use their own settings | Tests of the rules read a copy of the package kept with the tests. A small set of tests reads the live package and checks only what must stay true |
| N1 Play command | `minigame_tool.py play <package>` opens the phone room. `--check` says whether it can be played and stops. `--port` chooses the port |
| N3 AI skill pointers | Claude Code and Codex both lead to `docs/skills/arcwright-minigame/SKILL.md`, and a test catches drift |
| N2 One-page guide | `docs/toolkit/play-a-mini-game.md`, with every command tested |

## What a package needs before the room can play it

Checked in this order. The first missing item is reported in one line.

1. The package loads.
2. Its content is authored. Generated and mixed content needs a paid model call.
3. Rules are registered for its `mechanic_type`.
4. Those rules have timed play and a phone view. Placeholder rules do not.
5. `client/renderer.ts` exists.
6. A trial round with the minimum number of players starts. This catches bad questions and time limits before anyone joins.

Today only Battle of Wits passes.

## Safety

- The browser receives the screen build, public settings and each player's own view. It never receives `server/` files or answers before a reveal.
- The screen build fails if a package screen imports from `server/` or `definitions/`.
- Detailed load errors print in the PC terminal only. Phones get a plain message without file content.
- The room still listens on the local network with no join code. Use it on trusted Wi-Fi. A join code is a later piece (X4).

---

# Out of Scope

- A second playable package, new game mechanics or changes to any rules.
- Choosing a few questions from a large question bank (see Known limits).
- Pretend players, `arcwright` commands, story tools, publishing, join codes.
- Any change under `engine/` other than tests and test data.
- New dependencies, schema changes, migrations, prompts or deploys.

---

# Change to an approved acceptance criterion

AW-372 criterion 5 says `status` or `onboard` suggests `play`. `status` takes an import session ID, and `onboard-browser` stops before a game is playable. **This spec has `validate` suggest `play` instead.** The founder approved this with the plan (D-161).

---

# Known limits

- The Battle of Wits rules accept only the question set name `invented-v1`. When this spec was written they also played every question in the file, within the package's own time limit, so a large bank that never repeats a question could not be made by writing content alone (verified 28 November; affects AW-355). D-163 changes how a quiz chooses and ends its questions.
- Timing follows D-163 and [ADR 0027](../decisions/0027-timed-mini-games-end-by-their-own-rules-and-a-stall-backstop.md): a healthy game ends by its own rules, a stuck one is caught after twice the current step's answer time, and the story's mini-game limit is only a last resort.

---

# Acceptance Criteria

Those of AW-372 (with the change above) and AW-374. In short:

1. `play nightcap/mini_games/battle-of-wits` opens the same room as today, and today's room tests pass.
2. Each missing item in the list above gives its own one-line message, with a test.
3. Server-only files never reach the browser, checked in the room and in the screen build.
4. `engine/` product code is unchanged.
5. The skill names `play` at its playtest step and `validate` suggests it.
6. Changing a question time or question within the documented limits leaves the tests passing. Timing limits are those of D-163 and ADR 0027.
7. A new reader runs the room within 15 minutes using only the guide.
8. Five test requests in each of Claude Code and Codex lead to the expected command.
9. One sentence to two phones playing the changed game takes under 5 minutes.

---

# Order and timing

Build order: **N4, N1, N3, N2.** N4 goes first because edits to the questions or times break tests today: in a trial on 28 November, one time change failed 10 of 1,749 tests and new questions failed 15.

**Approved timing (D-161):** build N4 now, before the Battle of Wits questions are due on 30 November (AW-355). Build N1, N3 and N2 after the 1 December test. If a 1 or 5 December target slips, N3 is dropped first, then N2.

**Changed on 28 November:** asked whether the remaining steps should start now instead, the founder answered "Yes" ([recorded on #527](https://github.com/nickejanssen/arcwright/issues/527#issuecomment-7247310803)). All four pieces are merged.

---

# Your steps

1. Read the plain-language goal and "Change to an approved acceptance criterion" above.
2. Done: you approved the plan on 28 November (D-161).
3. Still to do, on the PC: open the guide, follow "Set up once" and "Play it".
4. Join from two phones on the same Wi-Fi, play one round, and say what felt wrong.
5. In Codex, opened in this project, paste the five requests from the guide's "Check your AI" table, one at a time, and report the command it chose for each.
