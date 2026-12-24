---
id: productroadmap.roadmap.tasks.aw-379-toolkit-m1-pretend-players-and-a-run-report
namespace: product-roadmap
title: "AW-379: Toolkit M1: Pretend Players And A Run Report"
owner: Nico Janssen
status: draft
review_by: "2027-02-28"
sensitivity: internal
source: authored
x-scope-evidence: none
tags: []
supersedes: []
---

# AW-379: Toolkit M1: Pretend Players And A Run Report

**Milestone / Epic:** M7 / M7-B
**Size:** M
**Product:** Shared (toolkit)
**Owner:** Codex build session, milestone M1 of spec 0097
**GitHub issue:** [#551](https://github.com/nickejanssen/arcwright/issues/551)
**Target date:** After AW-378 is merged

## Plain-English Summary

Running a mini-game with pretend players on the real rules gives a report you and an AI can read, and `--reload` restarts the room on save while keeping seats.

## Why This Matters

- Toolkit piece X1 in `docs/design/tooling/game-toolkit-design.md`; the rows it delivers are in `docs/design/tooling/game-toolkit-outline.md`.
- Built in the order set by `docs/specs/0097-toolkit-completion.md`, behind the `arcwright start` front door from AW-378.

## Technical Scope

See milestone M1 in `docs/specs/0097-toolkit-completion.md`, including its decision gates. Starts only after the founder approves spec 0097 and AW-378 is merged.

## Human Collaboration Contract

**Interaction profile:** Decision interview, then independent execution, then facilitated live operation (the founder's try-out).

**Founder input:** approval of spec 0097; answers to this milestone's outline check and decision gates; try-out notes from his PC.

**Current phase and next gate:** built for Battle of Wits and merged in #563; spec 0097 is approved (D-164). Next gate: the founder's try-out. The other three case 1a games are AW-450 (#743), and whole evenings are AW-449 (#742).

**Review instructions:** the pull request description holds the plan; the founder tries it with the steps Codex gives (folder, commands, what he should see).

**Approval evidence:** D-164 approves spec 0097. Plan approval does not cover the try-out; the milestone is done only after the founder has used it and the worst three points of friction are fixed.

**Outstanding owner actions:** run the try-out.

## Acceptance Criteria

- [ ] A 4-player Battle of Wits run comes from one command with a readable report.
- [ ] It drives the real rules with no new dependency.
- [ ] Pretend runs are marked and never count as playtests.
- [ ] `--reload` restarts the room on save and keeps seats.
- [ ] The design's quality bar is met, `docs/toolkit/` is updated, and the founder has tried it on a real game.

## Tests/Verification

- Python tests for each new verb, in the same pull request.
- The founder's try-out on his PC.
