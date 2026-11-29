---
id: productroadmap.roadmap.tasks.aw-374-make-slice-1-of-the-toolkit-usable-guide-ai-skill-and-tests
namespace: product-roadmap
title: "AW-374: Make Slice 1 Of The Toolkit Usable: Guide, AI Skill And Tests"
owner: Nico Janssen
status: draft
review_by: "2027-02-27"
sensitivity: internal
source: authored
x-scope-evidence: none
tags: []
supersedes: []
---

# AW-374: Make Slice 1 Of The Toolkit Usable: Guide, AI Skill And Tests

**Milestone / Epic:** M7 / M7-B  
**Size:** M (inferred, about 3 build days)  
**Product:** Shared (Arcwright mini-game tooling; Nightcap packages are the first users)  
**Owner:** Build sessions following the approved slice 1 build plan  
**GitHub issue:** [#527](https://github.com/nickejanssen/arcwright/issues/527)  
**Target date:** Plan approved 28 November 2026 (D-161). All three pieces are merged ([#529](https://github.com/nickejanssen/arcwright/pull/529), [#534](https://github.com/nickejanssen/arcwright/pull/534), [#542](https://github.com/nickejanssen/arcwright/pull/542)), the last two early with the founder's agreement ([#527](https://github.com/nickejanssen/arcwright/issues/527#issuecomment-7247310803)). The checks with a new reader, both AIs and phones have not been run

**Spec and plan (approved 28 November, D-161):** [spec 0096](../../specs/0096-toolkit-slice-1.md), [build plan](../../superpowers/plans/2026-11-28-toolkit-slice-1.md)  

## Plain-English Summary

The play command (AW-372) opens a phone room for a mini-game. This task makes it practical to change a mini-game and play it: one short guide, the mini-game instructions found by both Claude Code and Codex, and tests that do not break when a setting is changed.

## Why This Matters

- Founder, 27 November 2026: the current tools make play testing and iterating more difficult (D-159).
- The founder approved slice 1 on 28 November 2026 (D-160).
- Verified 27 November: changing the Battle of Wits choice time from 12 to 15 seconds failed 9 of the 17 tests in `engine/tests/test_battle_of_wits.py`.
- Verified 28 November, whole test suite: the same time change failed 10 of 1,749 tests and replacing every question failed 15, across three test files.
- Verified 27 November: Claude Code has no pointer to the mini-game skill.

## Technical Scope

1. **N2 guide.** One page in `docs/toolkit/`: change Battle of Wits, check it, open the room, play on phones, stop it. It names the steps that need an AI build session.
2. **N3 skill pointers.** A Claude Code pointer in `.claude/commands/` and the existing Codex pointer in `.agents/skills/` both lead to `docs/skills/arcwright-minigame/SKILL.md`. A test fails if a pointer drifts. The pointer and `openai.yaml` cite ADR 0018, not 0009. Coordinate with AW-312.
3. **N4 test independence.** Tests that check the rules use their own copy of the settings and questions, so changing the live package does not break them. Tests of the live package check only what must always be true.

## Human Collaboration Contract

**Interaction profile:** Independent execution after plan approval. The founder approves the plan in his own words, and tries the guide on his own phones.

## Acceptance Criteria

- [ ] A reader who has not used the tool runs the Battle of Wits room within 15 minutes using only the guide.
- [ ] Every command in the guide is covered by a test.
- [ ] Five test requests in Claude Code and five in Codex each lead to the expected command, recorded with the command each chose.
- [ ] A test fails when a pointer and the skill it points to disagree.
- [ ] Changing a question time or a question in `nightcap/mini_games/battle-of-wits`, within the documented limits, leaves the tests passing.
- [ ] The rules keep the same test coverage as before.
- [ ] Whole slice: one sentence to an AI ends with two phones playing the changed game within 5 minutes.

## Tests/Verification

- `pytest` for the changed tests, then all pull request checks.
- A trial edit of the real package followed by the same tests, restored afterwards.
- The founder or another new reader follows the guide. Say separately what is merged and what has been seen on phones.

## Dependencies

- AW-372 (the play command).

## Must Not Do

- No new dependency, schema change, migration, deploy or spending without approval.
- No new game mechanics.
- Nothing game-specific in `engine/`.
- Do not read or quote files in `nightcap/cases/`.
- If a 1 or 5 December target is at risk, drop N3 first, then N2.
