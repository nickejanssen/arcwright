---
id: productroadmap.roadmap.tasks.aw-409-a-clear-ending-last-call-explained-a-clear-winner-an-unsolved-case-stays-secret
namespace: product-roadmap
title: "AW-409: A Clear Ending: Last Call Explained, A Clear Winner, An Unsolved Case Stays Secret"
owner: Nico Janssen
status: draft
review_by: "2027-03-06"
sensitivity: internal
source: authored
x-scope-evidence: "D-192, AW-405"
tags: []
supersedes: []
---

# AW-409: A Clear Ending: Last Call Explained, A Clear Winner, An Unsolved Case Stays Secret

**Milestone / Epic:** M7 / M7-B
**Size:** M (inferred)
**Product:** Nightcap
**Owner:** Orchestrator
**Parent:** AW-405 ([#627](https://github.com/nickejanssen/arcwright/issues/627))
**GitHub issue:** [#632](https://github.com/nickejanssen/arcwright/issues/632)
**Depends on:** AW-407

## Plain-English Summary

From the 6 December 2026 friend playtest (`docs/design/fun-redesign/playtest-2026-12-06.md`). The founder: "Instructions for building the case at the end would be very helpful and we could use vesper to explain that, instructions, how scoring works, and tips." "It was unclear who won at the end of the game and why." "If nobody capture the culprit, then nobody should find out who it was. We should say that the culprit/murder/whatever got away! This helps so people can play again to try and catch the person."

## Technical Scope

Before Last Call, Vesper explains building the case: what to do, how scoring works, and tips. The verdict shows who won and why in a way nobody can miss. If nobody catches the culprit, The Truth does not play and no screen or phone shows the solution; Vesper says the culprit got away (D-192). D-187 still names the closest detective as the evening's winner. Heavy proof for the ending logic and who wins: tests that fail if the solution leaks on an unsolved case, and an independent review. Light proof for the explainer screens.

## Human Collaboration Contract

**Interaction profile:** Creative collaboration for the explainer script (founder approves the text); independent execution for the ending logic.

**Approval evidence:** The founder's 6 December 2026 playtest feedback and D-192. The plan, each script or mock-up, and the final result are separate approvals.

## Acceptance Criteria

- Vesper's Last Call explainer covers what to do, scoring and tips, and the founder approves it.
- Every player can say who won and why.
- On an unsolved case, no TV or phone screen and no API response reveals the solution; a test proves it.
- A solved case still plays The Truth.

## Status audit (15 December 2026)

**Group: Waiting on the founder and a live run.** Checked against `origin/main` 4d1e1bfb; criterion-by-criterion evidence is on [#632](https://github.com/nickejanssen/arcwright/issues/632).

Built in #651 with tests that the solution stays sealed. The founder's yes to the explainer wording is not recorded, and nobody has checked that players can say who won and why.
