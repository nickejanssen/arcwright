---
id: productroadmap.roadmap.tasks.aw-381-toolkit-m3-honest-ready-label-and-managing-mini-games
namespace: product-roadmap
title: "AW-381: Toolkit M3: Honest Ready Label And Managing Mini-Games"
owner: Nico Janssen
status: draft
review_by: "2027-02-28"
sensitivity: internal
source: authored
x-scope-evidence: none
tags: []
supersedes: []
---

# AW-381: Toolkit M3: Honest Ready Label And Managing Mini-Games

**Milestone / Epic:** M7 / M7-B
**Size:** M
**Product:** Shared (toolkit)
**Owner:** Codex build session, milestone M3 of spec 0097
**GitHub issue:** [#553](https://github.com/nickejanssen/arcwright/issues/553)
**Target date:** After AW-380 is merged

## Plain-English Summary

`check`, `record`, `promote`, `demote`, `add`, `remove`, `retire`, `copy`, `rename` and `delete`, so a mini-game's label tells the truth.

## Why This Matters

- Toolkit piece X3 in `docs/design/tooling/game-toolkit-design.md`; the rows it delivers are in `docs/design/tooling/game-toolkit-outline.md`.
- Built in the order set by `docs/specs/0097-toolkit-completion.md`, behind the `arcwright start` front door from AW-378.

## Technical Scope

See milestone M3 in `docs/specs/0097-toolkit-completion.md`, including its decision gates. Starts only after the founder approves spec 0097 and AW-380 is merged.

## Acceptance Criteria

- [ ] One real mini-game goes from draft to ready with a play record.
- [ ] Promotion is refused without real rules and passing checks.
- [ ] Content safety is checked before ready.
- [ ] Play records hold no player names, and the founder's data answer is recorded first.
- [ ] The design's quality bar is met, `docs/toolkit/` is updated, and the founder has tried it on a real game.

## Tests/Verification

- Python tests for each new verb, in the same pull request.
- The founder's try-out on his PC.
