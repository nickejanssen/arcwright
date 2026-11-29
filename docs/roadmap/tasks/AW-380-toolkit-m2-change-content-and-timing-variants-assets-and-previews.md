---
id: productroadmap.roadmap.tasks.aw-380-toolkit-m2-change-content-and-timing-variants-assets-and-previews
namespace: product-roadmap
title: "AW-380: Toolkit M2: Change Content And Timing, Variants, Assets And Previews"
owner: Nico Janssen
status: draft
review_by: "2027-02-28"
sensitivity: internal
source: authored
x-scope-evidence: none
tags: []
supersedes: []
---

# AW-380: Toolkit M2: Change Content And Timing, Variants, Assets And Previews

**Milestone / Epic:** M7 / M7-B
**Size:** L
**Product:** Shared (toolkit)
**Owner:** Codex build session, milestone M2 of spec 0097
**GitHub issue:** [#552](https://github.com/nickejanssen/arcwright/issues/552)
**Target date:** After AW-379 is merged

## Plain-English Summary

`minigame edit`, `variant`, `add-asset`, `new-version` and `preview`, so content and timing change without code and a variant reaches phones.

## Why This Matters

- Toolkit piece X2 in `docs/design/tooling/game-toolkit-design.md`; the rows it delivers are in `docs/design/tooling/game-toolkit-outline.md`.
- Built in the order set by `docs/specs/0097-toolkit-completion.md`, behind the `arcwright start` front door from AW-378.

## Technical Scope

See milestone M2 in `docs/specs/0097-toolkit-completion.md`, including its decision gates. Starts only after the founder approves spec 0097 and AW-379 is merged.

## Acceptance Criteria

- [ ] A variant of a December mini-game reaches two phones with no engine change.
- [ ] Edits show before and after and refuse values the rules cannot use.
- [ ] Assets record source and licence; unknown ownership cannot be published.
- [ ] The rules-location, versions and D-102 gates are answered by the founder and recorded on the issue.
- [ ] The design's quality bar is met, `docs/toolkit/` is updated, and the founder has tried it on a real game.

## Tests/Verification

- Python tests for each new verb, in the same pull request.
- The founder's try-out on his PC.
