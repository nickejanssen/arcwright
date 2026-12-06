---
id: productroadmap.roadmap.tasks.aw-407-vesper-narration-plays-on-without-i-m-ready-taps
namespace: product-roadmap
title: "AW-407: Vesper Narration Plays On Without I'm Ready Taps"
owner: Nico Janssen
status: draft
review_by: "2027-03-06"
sensitivity: internal
source: authored
x-scope-evidence: "D-191, AW-405"
tags: []
supersedes: []
---

# AW-407: Vesper Narration Plays On Without I'm Ready Taps

**Milestone / Epic:** M7 / M7-B
**Size:** S (inferred)
**Product:** Nightcap
**Owner:** Orchestrator
**Parent:** AW-405 ([#627](https://github.com/nickejanssen/arcwright/issues/627))
**GitHub issue:** [#630](https://github.com/nickejanssen/arcwright/issues/630)
**Depends on:** none

## Plain-English Summary

From the 6 December 2026 friend playtest (`docs/design/fun-redesign/playtest-2026-12-06.md`). Vesper's lines and story scenes waited for every player to tap "I'm ready". The founder: "They also found it annoying that you has to click im ready to get Vesper to continue sayign the next line. I think my feedback on the timers and waiting for everyone to be ready was mistook and misunderstood in that case."

## Technical Scope

Narration and scenes play on by themselves (D-191). Waiting for everyone (D-180, AW-399 M1) stays on player actions only: choices, mini-game turns, filing the report. Find every place M1 added a ready gate to narration and remove it; keep the gates on actions.

## Human Collaboration Contract

**Interaction profile:** Independent execution.

**Approval evidence:** The founder's 6 December 2026 playtest feedback and D-191. The plan, each script or mock-up, and the final result are separate approvals.

## Acceptance Criteria

- No Vesper line or story scene waits for a tap.
- Every player action that waited for everyone in M1 still does.
- A test covers both; one live run confirms it.
