---
id: productroadmap.roadmap.tasks.aw-460-connect-founder-media
namespace: product-roadmap
title: "AW-460: Connect The Founder's New Pictures, Videos And Voice Tests For A Live Try-Out"
owner: Nico Janssen
status: draft
review_by: "2027-01-31"
sensitivity: internal
source: authored
x-scope-evidence: none
tags: [m7]
supersedes: []
---

# AW-460: Connect The Founder's New Pictures, Videos And Voice Tests For A Live Try-Out

**Milestone / Epic:** M7 / M7-B
**Size:** S (inferred)
**Product:** Nightcap
**GitHub issue:** [#759](https://github.com/nickejanssen/arcwright/issues/759)

Copied from the issue on 24 December 2026. The issue owns status; this file owns scope.

## Plain-English Summary
Connect the pictures, videos and voice test takes the founder is finishing, so he can try them in a real local game and swap takes easily. Requested by him on 24 December 2026.

## Why This Matters
The lobby, mini-game openers, endings and Vesper's face are plain or flat today. He can only judge his art and voice on the real screens.

## Work
- [ ] A repeatable command that copies his chosen takes from the art and audio inboxes into the git-ignored local folder, and reports what was used, skipped or missing.
- [ ] Picture places: L-01, T-09, T-10, T-11, V-01, V-02, V-03, E-01, R-01, H-01.
- [ ] A small muted video layer with the still as its fallback: VID-01 to VID-04.
- [ ] Voice test lines at their real moments, with captions: LOB-06, OPEN-01, SNF-03.
- [ ] A short, spoiler-free listening and viewing guide for the founder.

The picture audit and his directions are on #613. Related: #697, #698, #688.

## Acceptance Criteria
- [ ] Every delivered file shows or plays at its own moment in a real local game, at 1920x1080 and 1280x720.
- [ ] A missing file never breaks a screen.
- [ ] No case art, case names or untested founder files are committed.
- [ ] His files are byte-for-byte unchanged.

## Founder steps
1. Save finished files in the two inboxes, using the names in the production guide.
2. Run the command from the pull request, play, and say keep, swap or redo for each piece.

## Human Collaboration Contract

**Interaction profile:** Creative collaboration: Nico supplies the media and judges it in the game.
