---
id: productroadmap.roadmap.tasks.aw-439-minigames-as-headline-events-people-look-forward-to
namespace: product-roadmap
title: "AW-439: Mini-games as headline events people look forward to"
owner: Nico Janssen
status: draft
review_by: "2027-01-31"
sensitivity: internal
source: authored
x-scope-evidence: "D-200, D-204, D-207"
tags: [nightcap, case-1a, evening-design, m7]
supersedes: []
---

# AW-439: Mini-games as headline events people look forward to

**Milestone / Epic:** M7 / M7-B
**Size:** L
**Product:** Nightcap
**Owner:** A Sonnet build session, assigned by layer in the evening build plan
**GitHub issue:** [#699](https://github.com/nickejanssen/arcwright/issues/699)
**Target date:** Not scheduled. Built in the layer order of `docs/design/fun-redesign/evening-design-build-plan.md`.

## Plain-English Summary

Mini-games as headline events people look forward to. The fix is designed, not patched: The same five beats for every game: billed on Tonight's card, teased 60 s before, opened like a show, hosted, a staged finish where the sleuth visibly flies to the winner. The Agency Ledger keeps sleuths on screen all night. The lineup builds to Battle of Wits (D-204).

## Why This Matters

The founder's 15 December playtest found case 1a "feels like improvements have been bolted on" (#693). This item is on the master list #700. The evening design fixes every item from one design rather than one screen at a time.

## Technical Scope

- Design section: "Mini-games as headline events" in `docs/design/fun-redesign/evening-design.md`.
- Build-plan layer: L3. The build plan lists the files, the order, and which layers must not run together.
- Engine code stays game-agnostic. Arc logic stays in Python. Case content stays in `local-case/` (D-153).

## Human Collaboration Contract

Independent execution once the founder's gate below is met. Founder gate: his yes on the mini-game order (#699, D-204), one-sleuth prizes (D-214), and the fourth round phase ordering (#699, 20 December 2026). Never infer approval from silence.

## Acceptance Criteria

- The behaviour described in the design section is live, and the traceability row for #699 in `evening-design-traceability.md` is met.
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
