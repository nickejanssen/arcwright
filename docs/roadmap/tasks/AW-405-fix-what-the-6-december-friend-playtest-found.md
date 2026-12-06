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

The record's "Fix list" holds the full list:
1. Teach the game first (D-189).
2. Add the briefing room (D-190).
3. Let narration flow without "I'm ready" taps (D-191).
4. Organise the phone UI, with first-use help.
5. Explain the map: its changes and its symbols.
6. Teach sharing as a tactic.
7. Improve mini-game transitions.
8. Run every mini-game (AW-399 M5).
9. Use the founder's Battle of Wits questions (D-193).
10. Make the ending clear, and keep an unsolved case secret (D-192).
11. Rewrite copy that reads as AI writing.

The bug is tracked separately as AW-406.

Plan the order with the founder first. The likely order is:
- AW-406 and D-191, which are cheap and unblock everything;
- then onboarding and the ending;
- then the phone UI and map;
- then M5;
- then the writing pass.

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
- The founder plays it again and says it is clear.
