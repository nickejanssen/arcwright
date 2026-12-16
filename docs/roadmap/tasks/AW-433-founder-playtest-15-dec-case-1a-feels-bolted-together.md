---
id: productroadmap.roadmap.tasks.aw-433-founder-playtest-15-dec-case-1a-feels-bolted-together
namespace: product-roadmap
title: "AW-433: Founder playtest 15 Dec: case 1a feels bolted together; redesign the evening as one piece"
owner: Nico Janssen
status: draft
review_by: "2027-01-31"
sensitivity: internal
source: authored
x-scope-evidence: "D-200, D-204, D-207"
tags: [nightcap, case-1a, evening-design, m7]
supersedes: []
---

# AW-433: Founder playtest 15 Dec: case 1a feels bolted together; redesign the evening as one piece

**Milestone / Epic:** M7 / M7-B
**Size:** L
**Product:** Nightcap
**Owner:** A Sonnet build session, assigned by layer in the evening build plan
**GitHub issue:** [#693](https://github.com/nickejanssen/arcwright/issues/693)
**Target date:** Not scheduled. Built in the layer order of `docs/design/fun-redesign/evening-design-build-plan.md`.

## Plain-English Summary

Founder playtest 15 Dec: case 1a feels bolted together; redesign the evening as one piece. The fix is designed, not patched: Three threads through the whole evening (Vesper hosts, the case file, sleuths as the visible score) and a timed tension curve. Every row here hangs off one of them.

## Why This Matters

The founder's 15 December playtest found case 1a "feels like improvements have been bolted on" (#693). This item is on the master list #700. The evening design fixes every item from one design rather than one screen at a time.

## Technical Scope

- Design section: "The idea in one page; The evening minute by minute" in `docs/design/fun-redesign/evening-design.md`.
- Build-plan layer: This PR, then all layers. The build plan lists the files, the order, and which layers must not run together.
- Engine code stays game-agnostic. Arc logic stays in Python. Case content stays in `local-case/` (D-153).

## Human Collaboration Contract

Independent execution once the founder's gate below is met. Founder gate: his direction approval quoted on #693. Never infer approval from silence.

## Acceptance Criteria

- The behaviour described in the design section is live, and the traceability row for #693 in `evening-design-traceability.md` is met.
- Shared components come from the design system (layer L1). No screen gets its own style.
- Art follows D-207: an asset is used only if it meets the bar for its job; otherwise it is made in the founder's art direction.

## Tests/Verification

- Unit tests for any engine change.
- A live run on TV and phone, with screenshots attached to the issue.

## Dependencies

- The founder's direction approval on #693.
- The layer order in the build plan.

## Must Not Do

- Patch one screen in isolation.
- Paste a character sheet or concept image into the game.
- Put case solutions, suspect names or clue wording in git (D-153).
