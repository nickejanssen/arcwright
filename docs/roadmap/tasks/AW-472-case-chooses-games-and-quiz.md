---
id: productroadmap.roadmap.tasks.aw-472-case-chooses-games-and-quiz
namespace: product-roadmap
title: "AW-472: A Case Chooses Its Mini-Games And Quiz Questions"
owner: Nico Janssen
status: active
review_by: "2027-01-31"
sensitivity: internal
source: authored
x-scope-evidence: D-233
tags: [m7, authoring, story-creator]
supersedes: []
---

# AW-472: A Case Chooses Its Mini-Games And Quiz Questions

**Milestone / Epic:** M7 / M7-B
**Size:** M
**Product:** Arcwright
**GitHub issue:** [#806](https://github.com/nickejanssen/arcwright/issues/806)

The issue owns status; this file owns scope.

## Plain-English Summary
Pick which mini-game goes with each round, and write quiz questions that suit the story's world.

## Why This Matters
The mini-games, their order and the quiz questions are fixed for every case. Decision D-168 says the quiz is trivia from the case's world.

## Technical Scope
- **Design review first.** This changes the case format and more than one engine module, which is on the hard-rule list in `AGENTS.md`.
- The case file may name its mini-games and hold its own questions. A case that names none plays as today.
- The creator offers only mini-games that are ready, and never the same one twice in an evening (D-167).

## Human Collaboration Contract
**Interaction profile:** Decision first. Nothing is built until Nico approves [the plan](../../superpowers/plans/2026-12-26-story-creator-drag-and-drop-plan.md). New words on player screens, art and quiz questions need his yes.

## Acceptance Criteria
- [ ] Nico approved the design before any engine change
- [ ] Two mini-games are swapped by dragging in the invented case, and the game plays them in the new order to its ending
- [ ] A case's own questions are asked, and no other case's are
- [ ] Case 1a plays the same games and questions as before
- [ ] No game name appears in `engine/`

## Dependencies
- AW-470

## Must Not Do
- Do not change Nico's map, pictures, recordings or questions without his yes.
- Do not put case solutions, suspect names or clue wording in git or in a pull request.
