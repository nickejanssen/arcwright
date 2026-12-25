---
id: productroadmap.roadmap.tasks.aw-451-screens-lose-their-place
namespace: product-roadmap
title: "AW-451: Screens Lose Or Freeze Their Place When The Engine Stumbles"
owner: Nico Janssen
status: draft
review_by: "2027-01-31"
sensitivity: internal
source: authored
x-scope-evidence: none
tags: [m7]
supersedes: []
---

# AW-451: Screens Lose Or Freeze Their Place When The Engine Stumbles

**Milestone / Epic:** M7 / M7-B
**Size:** S (inferred)
**Product:** Nightcap
**GitHub issue:** [#745](https://github.com/nickejanssen/arcwright/issues/745)

Copied from the issue on 24 December 2026. The issue owns status; this file owns scope.

## Plain-English Summary
When the engine stumbles for a moment, screens drop what they were showing. In the middle of a mini-game, some phones lose their controls and others stay stuck on a finished board.

## What happened (seen)
Found by the orchestrator playing two whole evenings (one unsolved, one solved) on `main` at 4dd4cd62 on 24 December 2026: the real launcher, one 1920x1080 TV and four phone-sized browsers. The PC was busy, so timings are upper limits. No case content here (D-153).
- Round 1 hunt, engine restarted: the TV showed "Play continues." and a phone showed "Eyes on the TV."
- Search and Find, engine restarted: 2 of 4 phones went to "Eyes on the TV." for about 65 s while the clock ran.
- After the engine was back and the round had ended, the TV and 2 phones (one was the host's) stayed on the finished board at 0:00, with no "I'm ready", for over a minute. Only the host's Move on freed them.

## Cause
- Blanking (read in code): `fetchRound` in `dashboard/src/api/round.ts` turns every failed read into "no round", and `dashboard/src/shell/feed.ts` publishes that as normal.
- Stuck board (inferred): the mini-game stage only re-reads when its event stream speaks. See #509, whose predicted effect has now been seen.

## Acceptance Criteria
- [ ] A failed room read keeps the last good round on every screen and marks the engine unreachable; only a 404 means "no round".
- [ ] The mini-game stage re-reads on a steady beat, so a silent stream cannot strand it (closes #509's criteria 1 and 2).
- [ ] Tests for both. Seen again in the real game with an engine restart during a mini-game.

## Human Collaboration Contract

**Interaction profile:** Independent execution.
