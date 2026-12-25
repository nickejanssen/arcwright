---
id: productroadmap.roadmap.tasks.aw-452-alibi-hour-timer-zero
namespace: product-roadmap
title: "AW-452: Alibi Hour's Timer Always Shows Zero"
owner: Nico Janssen
status: draft
review_by: "2027-01-31"
sensitivity: internal
source: authored
x-scope-evidence: none
tags: [m7]
supersedes: []
---

# AW-452: Alibi Hour's Timer Always Shows Zero

**Milestone / Epic:** M7 / M7-B
**Size:** S (inferred)
**Product:** Nightcap
**GitHub issue:** [#746](https://github.com/nickejanssen/arcwright/issues/746)

Copied from the issue on 24 December 2026. The issue owns status; this file owns scope.

## Plain-English Summary
Alibi Hour's countdown shows 0 the whole game, on the TV and on phones, so players cannot tell how long they have to write or vote.

Found by the orchestrator playing two whole evenings (one unsolved, one solved) on `main` at 4dd4cd62 on 24 December 2026: the real launcher, one 1920x1080 TV and four phone-sized browsers. The PC was busy, so timings are upper limits. No case content here (D-153).

**Cause (read in code):** `nightcap/mini_games/alibi-hour/client/renderer.ts:67` mixes `Date.now()` with `clock.localMs`, which is `performance.now()`. The other games use the performance clock for both.

## Acceptance Criteria
- [ ] The countdown matches the server deadline on TV and phones.
- [ ] A test uses a performance-based clock and fails on today's code.

## Human Collaboration Contract

**Interaction profile:** Independent execution.
