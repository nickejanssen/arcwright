---
id: productroadmap.roadmap.tasks.aw-471-case-own-map-pictures-voices
namespace: product-roadmap
title: "AW-471: A Case Brings Its Own Map, Pictures And Voices"
owner: Nico Janssen
status: active
review_by: "2027-01-31"
sensitivity: internal
source: authored
x-scope-evidence: D-233
tags: [m7, authoring, story-creator]
supersedes: []
---

# AW-471: A Case Brings Its Own Map, Pictures And Voices

**Milestone / Epic:** M7 / M7-B
**Size:** M
**Product:** Nightcap
**GitHub issue:** [#805](https://github.com/nickejanssen/arcwright/issues/805)

The issue owns status; this file owns scope.

## Plain-English Summary
Give a story its own look without touching a folder. Pick or add a map, drag the pins, and drop in pictures and recordings.

## Why This Matters
These sit in one shared folder today, not with the case, so a second case cannot have its own.

## Technical Scope
- Each case gets its own private folder for its map, pictures and voices, kept out of git (D-153).
- A map page in the creator: start from a simple drawn map or your own picture, then drag the pins.
- The screens read the folder of the case being played. Case 1a's files move across unchanged.
- A picture or voice that is missing falls back to a plain screen, never to another case's file.

## Human Collaboration Contract
**Interaction profile:** Decision first. Nothing is built until Nico approves [the plan](../../superpowers/plans/2026-12-26-story-creator-drag-and-drop-plan.md). New words on player screens, art and quiz questions need his yes.

## Acceptance Criteria
- [ ] A map, a between-round picture and one recording are added to the invented case in the creator and appear on the TV and phone
- [ ] Case 1a looks and sounds the same as before
- [ ] The creator asks the writer to confirm they may use a picture or recording before it is added
- [ ] No case file, picture or recording can be committed to git

## Dependencies
- AW-469
- AW-470

## Must Not Do
- Do not change Nico's map, pictures, recordings or questions without his yes.
- Do not put case solutions, suspect names or clue wording in git or in a pull request.
