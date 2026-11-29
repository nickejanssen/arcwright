---
id: productroadmap.roadmap.tasks.aw-383-toolkit-m5-the-full-arcwright-command
namespace: product-roadmap
title: "AW-383: Toolkit M5: The Full arcwright Command"
owner: Nico Janssen
status: draft
review_by: "2027-02-28"
sensitivity: internal
source: authored
x-scope-evidence: none
tags: []
supersedes: []
---

# AW-383: Toolkit M5: The Full arcwright Command

**Milestone / Epic:** M7 / M7-B
**Size:** L
**Product:** Shared (toolkit)
**Owner:** Codex build session, milestone M5 of spec 0097
**GitHub issue:** [#555](https://github.com/nickejanssen/arcwright/issues/555)
**Target date:** After AW-382 is merged

## Plain-English Summary

`arcwright help`, `doctor`, `status`, `resume`, `undo`, `save` and the playtest page verbs, as an installed command that works from any worktree.

## Why This Matters

- Toolkit piece L1 in `docs/design/tooling/game-toolkit-design.md`; the rows it delivers are in `docs/design/tooling/game-toolkit-outline.md`.
- Built in the order set by `docs/specs/0097-toolkit-completion.md`, behind the `arcwright start` front door from AW-378.

## Technical Scope

See milestone M5 in `docs/specs/0097-toolkit-completion.md`, including its decision gates. Starts only after the founder approves spec 0097 and AW-382 is merged.

## Acceptance Criteria

- [ ] Every existing tool runs through it with the output contract.
- [ ] Help answers in under 1 second.
- [ ] The installed-command change to pyproject.toml has the founder's yes.
- [ ] The design's quality bar is met, `docs/toolkit/` is updated, and the founder has tried it on a real game.

## Tests/Verification

- Python tests for each new verb, in the same pull request.
- The founder's try-out on his PC.
