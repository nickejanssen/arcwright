---
id: productroadmap.roadmap.tasks.aw-385-toolkit-m7-new-games
namespace: product-roadmap
title: "AW-385: Toolkit M7: New Games"
owner: Nico Janssen
status: draft
review_by: "2027-02-28"
sensitivity: internal
source: authored
x-scope-evidence: none
tags: []
supersedes: []
---

# AW-385: Toolkit M7: New Games

**Milestone / Epic:** M7 / M7-B
**Size:** L
**Product:** Shared (toolkit)
**Owner:** Codex build session, milestone M7 of spec 0097
**GitHub issue:** [#557](https://github.com/nickejanssen/arcwright/issues/557)
**Target date:** After AW-384 is merged

## Plain-English Summary

`arcwright game brainstorm`, `new`, `edit`, `check`, `play --simulate`, `results` and `status --game`; a new game appears in `arcwright start` with no code change.

## Why This Matters

- Toolkit piece L6 in `docs/design/tooling/game-toolkit-design.md`; the rows it delivers are in `docs/design/tooling/game-toolkit-outline.md`.
- Built in the order set by `docs/specs/0097-toolkit-completion.md`, behind the `arcwright start` front door from AW-378.

## Technical Scope

See milestone M7 in `docs/specs/0097-toolkit-completion.md`, including its decision gates. Starts only after the founder approves spec 0097 and AW-384 is merged.

## Human Collaboration Contract

**Interaction profile:** Decision interview, then independent execution, then facilitated live operation (the founder's try-out).

**Founder input:** approval of spec 0097; answers to this milestone's outline check and decision gates; try-out notes from his PC.

**Current phase and next gate:** not started. Next gate: the founder approves spec 0097 in his own words on #523.

**Review instructions:** the pull request description holds the plan; the founder tries it with the steps Codex gives (folder, commands, what he should see).

**Approval evidence:** none yet. Plan approval does not cover the try-out; the milestone is done only after the founder has used it and the worst three points of friction are fixed.

**Outstanding owner actions:** approve spec 0097; answer the gates; run the try-out.

## Acceptance Criteria

- [ ] A second, invented game is created, checked and run with pretend players.
- [ ] No tool assumes Nightcap.
- [ ] It appears in the start picker with no code change.
- [ ] The design's quality bar is met, `docs/toolkit/` is updated, and the founder has tried it on a real game.

## Tests/Verification

- Python tests for each new verb, in the same pull request.
- The founder's try-out on his PC.
