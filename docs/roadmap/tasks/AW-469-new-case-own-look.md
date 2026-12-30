---
id: productroadmap.roadmap.tasks.aw-469-new-case-own-look
namespace: product-roadmap
title: "AW-469: A New Case Should Not Borrow From Case 1a"
owner: Nico Janssen
status: active
review_by: "2027-01-31"
sensitivity: internal
source: authored
x-scope-evidence: D-232
tags: [m7, authoring, story-creator]
supersedes: []
---

# AW-469: A New Case Should Not Borrow From Case 1a

**Milestone / Epic:** M7 / M7-B
**Size:** M
**Product:** Nightcap
**GitHub issue:** [#803](https://github.com/nickejanssen/arcwright/issues/803)

The issue owns status; this file owns scope.

## Plain-English Summary
A case made in the story creator plays from start to finish, but three parts of the evening still belong to case 1a. Fix them so a new case feels like its own story.

## Why This Matters
Found on 26 December 2026 by playing a new case made in the story creator through the real TV and phone pages, with AW-467 and AW-468 joined in a test copy.

1. **No map.** A new case has no painted map, so the TV shows its places as a small list in very small letters, and the phone still says "Tap a pin" and "Pinch to zoom" when there are no pins.
2. **Borrowed quiz questions.** Battle of Wits asked about the Lido, which is case 1a's setting, during a case set in a lighthouse.
3. **Borrowed pictures.** Found in the code on 26 December, not yet seen on a screen: the pictures between rounds come from one shared private folder, whichever case is playing (`dashboard/src/screens/round/StoryTv.tsx`). On a PC that holds case 1a's pictures, a new case would show them.

## Technical Scope
- The TV and phone: a readable list of places, and help words that match it, when a case has no map (`dashboard/src/screens/round/SitePlan.tsx` and the screens that use it).
- The quiz: leave out questions tied to another case's setting (`nightcap/mini_games/battle-of-wits/server/questions-0.1.0.json`), unless the case is the one they belong to.
- The pictures: show the private ones only for the case they belong to.
- A map for a new case is AW-471.

## Human Collaboration Contract
**Interaction profile:** Decision first. New words on player screens, and any change to the quiz questions, need Nico's yes.

## Acceptance Criteria
- [ ] With a case that has no map, every place name can be read on a TV at 1920x1080 from across a room, and no text mentions pins or zooming
- [ ] A case other than 1a gets no question about case 1a's setting, and 1a still gets all of its own
- [ ] With case 1a's private pictures on the PC, a new case shows none of them, seen on the TV in every round
- [ ] Case 1a's screens look the same as before

## Dependencies
- AW-467 and AW-468

## Must Not Do
- Do not change Nico's painted map or his questions without his yes.
