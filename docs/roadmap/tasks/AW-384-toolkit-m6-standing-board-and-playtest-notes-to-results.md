---
id: productroadmap.roadmap.tasks.aw-384-toolkit-m6-standing-board-and-playtest-notes-to-results
namespace: product-roadmap
title: "AW-384: Toolkit M6: Standing Board And Playtest Notes To Results"
owner: Nico Janssen
status: draft
review_by: "2027-02-28"
sensitivity: internal
source: authored
x-scope-evidence: none
tags: []
supersedes: []
---

# AW-384: Toolkit M6: Standing Board And Playtest Notes To Results

**Milestone / Epic:** M7 / M7-B
**Size:** L
**Product:** Shared (toolkit)
**Owner:** Codex build session, milestone M6 of spec 0097
**GitHub issue:** [#556](https://github.com/nickejanssen/arcwright/issues/556)
**Target date:** After AW-383 is merged

## Plain-English Summary

A board of every game, mini-game and playtest step, plus playtest plan, preflight, notes, tester notice, forget, debrief, results, compare and decide.

## Why This Matters

- Toolkit piece L2, L3, L4 in `docs/design/tooling/game-toolkit-design.md`; the rows it delivers are in `docs/design/tooling/game-toolkit-outline.md`.
- Built in the order set by `docs/specs/0097-toolkit-completion.md`, behind the `arcwright start` front door from AW-378.

## Technical Scope

See milestone M6 in `docs/specs/0097-toolkit-completion.md`, including its decision gates. Starts only after the founder approves spec 0097 and AW-383 is merged.

## Human Collaboration Contract

**Interaction profile:** Decision interview, then independent execution, then facilitated live operation (the founder's try-out).

**Founder input:** approval of spec 0097; answers to this milestone's outline check and decision gates; try-out notes from his PC.

**Current phase and next gate:** not started. Next gate: the founder approves spec 0097 in his own words on #523.

**Review instructions:** the pull request description holds the plan; the founder tries it with the steps Codex gives (folder, commands, what he should see).

**Approval evidence:** none yet. Plan approval does not cover the try-out; the milestone is done only after the founder has used it and the worst three points of friction are fixed.

**Outstanding owner actions:** approve spec 0097; answer the gates; run the try-out.

## Acceptance Criteria

- [ ] One real playtest runs from plan to written summary on the same day.
- [ ] The board's marks are correct for real items and it answers in under 3 seconds.
- [ ] Record-keeping and AI-summary gates are answered by the founder and recorded.
- [ ] Ratings are added when AW-354 lands; results work without them.
- [ ] The design's quality bar is met, `docs/toolkit/` is updated, and the founder has tried it on a real game.

## Tests/Verification

- Python tests for each new verb, in the same pull request.
- The founder's try-out on his PC.
