---
id: productroadmap.roadmap.tasks.aw-470-drag-and-drop-board
namespace: product-roadmap
title: "AW-470: Drag And Drop In The Story Creator"
owner: Nico Janssen
status: active
review_by: "2027-01-31"
sensitivity: internal
source: authored
x-scope-evidence: D-233
tags: [m7, authoring, story-creator]
supersedes: []
---

# AW-470: Drag And Drop In The Story Creator

**Milestone / Epic:** M7 / M7-B
**Size:** M
**Product:** Arcwright
**GitHub issue:** [#804](https://github.com/nickejanssen/arcwright/issues/804)

The issue owns status; this file owns scope.

## Plain-English Summary
Move the story around with your hands. Drag a place to another round, a clue to another place, or a clue out of the story, and see at once whether the mystery still works.

## Why This Matters
Nico asked for a no-code, drag-and-drop format (D-233). Today every move is made through a form.

## Technical Scope
- `scripts/story_creator.html` and its tests only. The case file format does not change.
- Drag code of our own, as tried in the mock-up. No new package.
- The same moves by tapping the thing and then the place, and by keyboard. WCAG 2.2 rule 2.5.7 asks for a way that is not dragging.
- Start a new conversation with a person, which today can only be reworded.
- Undo covers every drop. The engine's fairness check runs after each one.

## Human Collaboration Contract
**Interaction profile:** Decision first. Nothing is built until Nico approves [the plan](../../superpowers/plans/2026-12-26-story-creator-drag-and-drop-plan.md). New words on player screens, art and quiz questions need his yes.

## Acceptance Criteria
- [ ] A place moves between rounds, a clue moves between places, and a clue goes out of the story and back, each by drag, by tap and by keyboard, and each can be undone
- [ ] A drop that breaks the story says what broke in plain words before anything is saved
- [ ] Case 1a opens, one place is dragged and undone, and the saved file is byte for byte the same
- [ ] Seen at 1440, 1280 and 375 px with nothing cut off, and a phone can still scroll the board

## Dependencies
- AW-467

## Must Not Do
- Do not change Nico's map, pictures, recordings or questions without his yes.
- Do not put case solutions, suspect names or clue wording in git or in a pull request.
