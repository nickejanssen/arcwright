---
id: productroadmap.roadmap.tasks.aw-382-toolkit-m4-safe-rooms-and-safe-publishing
namespace: product-roadmap
title: "AW-382: Toolkit M4: Safe Rooms And Safe Publishing"
owner: Nico Janssen
status: draft
review_by: "2027-02-28"
sensitivity: internal
source: authored
x-scope-evidence: none
tags: []
supersedes: []
---

# AW-382: Toolkit M4: Safe Rooms And Safe Publishing

**Milestone / Epic:** M7 / M7-B
**Size:** M
**Product:** Shared (toolkit)
**Owner:** Codex build session, milestone M4 of spec 0097
**GitHub issue:** [#554](https://github.com/nickejanssen/arcwright/issues/554)
**Target date:** After AW-381 is merged

## Plain-English Summary

Join code, host-only start, this-PC-only rooms, drafts kept out of the public build, and safe playtest build, publish, cancel, take-down and set-current.

## Why This Matters

- Toolkit piece X4 in `docs/design/tooling/game-toolkit-design.md`; the rows it delivers are in `docs/design/tooling/game-toolkit-outline.md`.
- Built in the order set by `docs/specs/0097-toolkit-completion.md`, behind the `arcwright start` front door from AW-378.

## Technical Scope

See milestone M4 in `docs/specs/0097-toolkit-completion.md`, including its decision gates. Starts only after the founder approves spec 0097 and AW-381 is merged.

## Acceptance Criteria

- [ ] A draft cannot become public without being seen.
- [ ] A publish shows its preview and opens a pull request; the toolkit never merges, deploys or spends.
- [ ] The join code works on two phones.
- [ ] A cost is shown before any paid step.
- [ ] The design's quality bar is met, `docs/toolkit/` is updated, and the founder has tried it on a real game.

## Tests/Verification

- Python tests for each new verb, in the same pull request.
- The founder's try-out on his PC.
