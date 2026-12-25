---
id: productroadmap.roadmap.tasks.aw-465-one-shared-frame-for-every-phone-screen
namespace: product-roadmap
title: "AW-465: One Shared Frame For Every Phone Screen"
owner: Nico Janssen
status: draft
review_by: "2027-01-31"
sensitivity: internal
source: authored
x-scope-evidence: none
tags: [m7]
supersedes: []
---

# AW-465: One Shared Frame For Every Phone Screen

**Milestone / Epic:** M7 / M7-C
**Size:** M (inferred)
**Product:** Nightcap
**GitHub issue:** [#791](https://github.com/nickejanssen/arcwright/issues/791)

Copied from the issue on 25 December 2026. The issue owns status; this file owns scope.

## Plain-English Summary
Every phone screen passes its height down through its own layers, so fit has to be fixed one screen at a time. On 25 December the Search and Find picture was changed twice for this reason: the first change was checked on a stand-in page that lacked two layers of the real game, and the picture did not fill a real phone screen (#785, then #787).

Build one shared phone frame, with a small set of standard layouts, and move every phone screen onto it. Fit is then fixed once.

**What others do** (looked up 25 December 2026):
- Jackbox: an engineer says the phone controller has a deliberately small set of input types, so it stays simple enough for older phones ([Built In Chicago](https://www.builtinchicago.org/articles/jackbox-games-design-party-pack)). Adopt.
- Unity: lay out at one reference size and scale to the screen ([Canvas Scaler](https://docs.unity3d.com/2022.2/Documentation/Manual/script-CanvasScaler.html)). The TV already works on this idea.
- Not found: how Jackbox or Sunderfolk fit different phone sizes. Look again before the build.

## Technical Scope
- One phone frame owns the screen height, safe areas, header, timer, main area and the bottom action.
- A small set of layouts inside it. Starting list, a **guess** to test against the real screens: pick from a list, tap a picture, type an answer, press one big button, read.
- Each phone screen uses one layout. Screen-only height rules are removed as each one moves.
- No game rules change, and no player-facing words change.

## Acceptance Criteria
- [ ] Outside research on phone fit is finished and listed in the spec, with what was adopted and rejected.
- [ ] Every phone screen in the evening uses the shared frame.
- [ ] A browser test draws each real phone screen, inside the real game's layers, at 320x568, 375x812 and 412x915 and at the largest text size: nothing is cut off and the main action is visible.
- [ ] Seen in one live evening, played by the orchestrator with pretend players on the PC.

## Human Collaboration Contract
**Interaction profile:** Independent execution for the build, after Nico's playtest; his notes may change which screens stay. Facilitated live operation for the live evening: check that nobody is using the game, play it through, write up what was seen, and fix what fails before the task closes. An evening with real people needs Nico's go-ahead first.
