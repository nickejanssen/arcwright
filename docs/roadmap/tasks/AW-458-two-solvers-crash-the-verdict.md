---
id: productroadmap.roadmap.tasks.aw-458-two-solvers-crash-the-verdict
namespace: product-roadmap
title: "AW-458: Two Solvers Crash The Verdict On Every Screen"
owner: Nico Janssen
status: draft
review_by: "2027-01-31"
sensitivity: internal
source: authored
x-scope-evidence: "D-212"
tags: [m7]
supersedes: []
---

# AW-458: Two Solvers Crash The Verdict On Every Screen

**Milestone / Epic:** M7 / M7-B
**Size:** S (inferred)
**Product:** Nightcap
**Owner:** One AI build session
**GitHub issue:** [#757](https://github.com/nickejanssen/arcwright/issues/757)

## Plain-English Summary
When two or more players solve case 1a, the game stops at the verdict. Every screen that reads the room gets a server error, on the TV and on the phones, and it does not recover.

Found on 24 December 2026 by a pretend evening on the real API (engine unchanged from `main` at 4dd4cd62), two solvers out of four players. No case content here (D-153).

**Verified:** `GET /v1/sessions/{id}/room` answers 500 on every read once the verdict is due: `ValidationError: ClosingResponse result.decided_by ... input_value='solver_tie'`.

**Cause (verified in code):** `engine/session/winner.py` returns `decided_by="solver_tie"` when the arc has `solver_tie_break: sudden_death` (D-212, case 1a). The allowed list in `api/schemas/__init__.py` (`ResultResponse.decided_by`) does not have that word. The engine tests check the verdict, but no API test sends a solver tie through the room route.

## Why This Matters
It is the best moment of the evening, and it hits the groups who play well. Sudden death, the winner and the awards are never reached.

## Acceptance Criteria
- [ ] The room route answers 200 at the verdict with two solvers.
- [ ] A test reads the room over the API with a solver tie, and another checks that the API accepts every reason the engine can give, so the two lists cannot drift apart.
- [ ] The TV and phones show the verdict, sudden death, the winner and the awards after a solver tie, seen in the real game.

## Founder steps
None.

## Human Collaboration Contract

**Interaction profile:** Independent execution.
