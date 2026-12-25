---
id: productroadmap.roadmap.tasks.aw-453-first-start-waits-for-case-check
namespace: product-roadmap
title: "AW-453: First Start Of The Night Makes Players Wait For The Case Check"
owner: Nico Janssen
status: draft
review_by: "2027-01-31"
sensitivity: internal
source: authored
x-scope-evidence: none
tags: [m7]
supersedes: []
---

# AW-453: First Start Of The Night Makes Players Wait For The Case Check

**Milestone / Epic:** M7 / M7-B
**Size:** S (inferred)
**Product:** Nightcap
**GitHub issue:** [#747](https://github.com/nickejanssen/arcwright/issues/747)

Copied from the issue on 24 December 2026. The issue owns status; this file owns scope.

## Plain-English Summary
The first Start after the launcher opens (or after `restart engine`) makes everyone wait on "Starting..." while the engine checks the whole case.

Found by the orchestrator playing two whole evenings (one unsolved, one solved) on `main` at 4dd4cd62 on 24 December 2026: the real launcher, one 1920x1080 TV and four phone-sized browsers. The PC was busy, so timings are upper limits. No case content here (D-153).
- Seen: 86 s from tapping Start to the first screen, on a busy PC. Reads of the room took 3 to 5 s meanwhile.
- Measured alone: the check costs 28.5 s of CPU time cold; once checked it is remembered.

**Cause (read in code):** `cached_arc_case` in `engine/session/case_seating.py` is first called inside Start, while holding the session lock. Nothing prepares it earlier.

## Acceptance Criteria
- [ ] The check runs before players are waiting (for example when the engine starts or the room is created), without delaying the room opening.
- [ ] Start on a freshly launched engine shows the first screen within 5 s on a quiet PC (Guess; confirm by measuring).
- [ ] A refused case still blocks Start with its clear message.

## Human Collaboration Contract

**Interaction profile:** Independent execution.
