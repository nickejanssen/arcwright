---
id: productroadmap.roadmap.tasks.aw-405-fix-what-the-6-december-friend-playtest-found
namespace: product-roadmap
title: "AW-405: Fix What The 6 December Friend Playtest Found"
owner: Nico Janssen
status: draft
review_by: "2027-03-06"
sensitivity: internal
source: authored
x-scope-evidence: "D-189, D-190, D-191, D-192, D-193, AW-399"
tags: []
supersedes: []
---

# AW-405: Fix What The 6 December Friend Playtest Found

**Milestone / Epic:** M7 / M7-B
**Size:** L (inferred)
**Product:** Nightcap
**Owner:** Orchestrator
**GitHub issue:** [#627](https://github.com/nickejanssen/arcwright/issues/627)
**Target date:** Before the next founder playtest

## Plain-English Summary

The founder played case 1a on the real build with a friend on 6 December 2026. Nobody knew what was happening after the lobby, players asked basic questions all game, and the ending did not say who won or why. The full record, with his words verbatim, is `docs/design/fun-redesign/playtest-2026-12-06.md`. It is the source of truth for this task.

## Why This Matters

This was the first playtest with another person. The game cannot be judged for fun while players do not understand it. The north star and bar are at the top of `HANDOVER.md`.

## Technical Scope

This is the parent task. The work is split into one task per pull request:

| Task | What | Order |
| --- | --- | --- |
| AW-406 (#628) | Notebook full at round start: find the cause; possible privacy bug | 1 |
| AW-407 (#630) | Vesper's narration plays on without taps (D-191) | 2 |
| AW-408 (#631) | Teach the game first, then the briefing room (D-189, D-190) | 3 |
| AW-409 (#632) | Last Call explained, a clear winner, an unsolved case stays secret (D-192) | 3, alongside AW-408 |
| AW-410 (#633) | Phone help, the map and sharing taught | 4 |
| AW-411 (#634) | Mini-game transitions; the founder's Battle of Wits questions (D-193) | 4; the questions wait on his bank |
| AW-399 M5 (#609) | Rounds 2 and 3 run their own mini-games | 5 |
| AW-412 (#635) | Writing pass, plus the owed voice script and audio checklist updates | 6 |
| AW-399 M6 (#609) | The look | 7 |

The order is a recommendation; the founder may change it. The playtest record's table "Where each piece of feedback is handled" maps every bullet and player question to a task. Close this parent only when every row is done.

## Human Collaboration Contract

**Interaction profile:** Creative collaboration for the instructions script, the briefing room, Vesper's lines, the Last Call explainer and the writing pass. Show the founder samples before any full pass. Independent execution for AW-406, D-191 and the M5 wiring.

**Approval evidence:** The founder's 6 December 2026 feedback and decisions D-189 to D-193. Each phase's go-ahead is a separate approval.

## Acceptance Criteria

- A new player can answer every question in the record's list after the instructions, without asking.
- Vesper's narration never waits for a tap.
- Rounds 2 and 3 run their own mini-games.
- At the end, everyone can say who won and why.
- An unsolved case shows no solution.
- The founder approves writing samples before the full pass.
- Every row of the record's table is done.
- The founder plays it again and says it is clear.

## Status audit (15 December 2026)

**Group: Real build work left in its children, then a founder replay.** Checked against `origin/main` 4d1e1bfb; criterion-by-criterion evidence is on [#627](https://github.com/nickejanssen/arcwright/issues/627).

AW-407 and AW-408 are closed. AW-406 and AW-409 are built and wait on live checks and approvals. AW-410 (map), AW-411 (question bank) and AW-412 (writing pass) are not finished. AW-399 M5 is partly merged.
