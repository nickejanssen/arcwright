---
id: productroadmap.roadmap.tasks.aw-434-vespers-look-must-match-the-voice
namespace: product-roadmap
title: "AW-434: Vesper's look must match the voice"
owner: Nico Janssen
status: draft
review_by: "2027-01-31"
sensitivity: internal
source: authored
x-scope-evidence: "D-200, D-204, D-207"
tags: [nightcap, case-1a, evening-design, m7]
supersedes: []
---

# AW-434: Vesper's look must match the voice

**Milestone / Epic:** M7 / M7-B
**Size:** S
**Product:** Nightcap
**Owner:** A Sonnet build session, assigned by layer in the evening build plan
**GitHub issue:** [#694](https://github.com/nickejanssen/arcwright/issues/694)
**Target date:** Not scheduled. Built in the layer order of `docs/design/fun-redesign/evening-design-build-plan.md`.

## Plain-English Summary

Vesper's look must match the voice. The fix is designed, not patched: The founder's Gemini sheet is the design (D-207). Recommended: update D-173 to match it, or one viper-nod edit of the same image. In-game portraits and poses are generated from the sheet as the character reference: samples, then one batch.

## Why This Matters

The founder's 15 December playtest found case 1a "feels like improvements have been bolted on" (#693). This item is on the master list #700. The evening design fixes every item from one design rather than one screen at a time.

## Technical Scope

- Design section: "Vesper: his look" in `docs/design/fun-redesign/evening-design.md`.
- Build-plan layer: F, then L1. The build plan lists the files, the order, and which layers must not run together.
- Engine code stays game-agnostic. Arc logic stays in Python. Case content stays in `local-case/` (D-153).

## Human Collaboration Contract

Independent execution once the founder's gate below is met. Founder gate: his yes on Vesper's look and the first art samples (#694, D-207). Never infer approval from silence.

## Acceptance Criteria

- The behaviour described in the design section is live, and the traceability row for #694 in `evening-design-traceability.md` is met.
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
