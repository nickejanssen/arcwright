---
id: productroadmap.roadmap.tasks.aw-431-model-calls-fail-during-a-game-and-the-engine
namespace: product-roadmap
title: "AW-431: Model calls fail during a game and the engine log says nothing about which or why"
owner: Nico Janssen
status: draft
review_by: "2027-01-31"
sensitivity: internal
source: authored
x-scope-evidence: "D-200, D-204, D-207"
tags: [nightcap, case-1a, evening-design, m7]
supersedes: []
---

# AW-431: Model calls fail during a game and the engine log says nothing about which or why

**Milestone / Epic:** M7 / M7-B
**Size:** S
**Product:** Nightcap
**Owner:** A Sonnet build session, assigned by layer in the evening build plan
**GitHub issue:** [#690](https://github.com/nickejanssen/arcwright/issues/690)
**Target date:** Not scheduled. Built in the layer order of `docs/design/fun-redesign/evening-design-build-plan.md`.

## Plain-English Summary

Model calls fail during a game and the engine log says nothing about which or why. The fix is designed, not patched: One log line per failed call: the task type, the error class, what was shown instead.

## Why This Matters

The founder's 15 December playtest found case 1a "feels like improvements have been bolted on" (#693). This item is on the master list #700. The evening design fixes every item from one design rather than one screen at a time.

## Technical Scope

- Scope extended on 16 December 2026 (design "Every persona at the bar", section 7): log every model call, not only failures, with tier, tokens, cached tokens, latency and estimated cost, plus one cost line per evening. Model names appear only inside `engine/routing/router.py`.
- Design section: "Reliability" in `docs/design/fun-redesign/evening-design.md`.
- Build-plan layer: L5. The build plan lists the files, the order, and which layers must not run together.
- Engine code stays game-agnostic. Arc logic stays in Python. Case content stays in `local-case/` (D-153).

## Human Collaboration Contract

Independent execution once the founder's gate below is met. Founder gate: none beyond the design direction (#693). Never infer approval from silence.

## Acceptance Criteria

- The behaviour described in the design section is live, and the traceability row for #690 in `evening-design-traceability.md` is met.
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
