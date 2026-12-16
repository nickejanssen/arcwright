---
id: productroadmap.roadmap.tasks.aw-419-last-call-evidence-options-are-cut-off-midsentence-under
namespace: product-roadmap
title: "AW-419: Last Call evidence options are cut off mid-sentence, under a floating File button"
owner: Nico Janssen
status: draft
review_by: "2027-01-31"
sensitivity: internal
source: authored
x-scope-evidence: "D-200, D-204, D-207"
tags: [nightcap, case-1a, evening-design, m7]
supersedes: []
---

# AW-419: Last Call evidence options are cut off mid-sentence, under a floating File button

**Milestone / Epic:** M7 / M7-B
**Size:** S
**Product:** Nightcap
**Owner:** A Sonnet build session, assigned by layer in the evening build plan
**GitHub issue:** [#678](https://github.com/nickejanssen/arcwright/issues/678)
**Target date:** Not scheduled. Built in the layer order of `docs/design/fun-redesign/evening-design-build-plan.md`.

## Plain-English Summary

Last Call evidence options are cut off mid-sentence, under a floating File button. The fix is designed, not patched: One card per screen. Evidence grouped by where it was found; tap to read the full text; no ellipsis. File is a fixed bottom bar.

## Why This Matters

The founder's 15 December playtest found case 1a "feels like improvements have been bolted on" (#693). This item is on the master list #700. The evening design fixes every item from one design rather than one screen at a time.

## Technical Scope

- Design section: "The ending: Last Call" in `docs/design/fun-redesign/evening-design.md`.
- Build-plan layer: L4. The build plan lists the files, the order, and which layers must not run together.
- Engine code stays game-agnostic. Arc logic stays in Python. Case content stays in `local-case/` (D-153).

## Human Collaboration Contract

Independent execution once the founder's gate below is met. Founder gate: none beyond the design direction (#693). Never infer approval from silence.

## Acceptance Criteria

- The behaviour described in the design section is live, and the traceability row for #678 in `evening-design-traceability.md` is met.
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
