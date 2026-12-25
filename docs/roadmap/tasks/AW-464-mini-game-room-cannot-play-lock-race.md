---
id: productroadmap.roadmap.tasks.aw-464-mini-game-room-cannot-play-lock-race
namespace: product-roadmap
title: "AW-464: The Mini-Game Room Cannot Play The Lock Race"
owner: Nico Janssen
status: draft
review_by: "2027-01-31"
sensitivity: internal
source: authored
x-scope-evidence: none
tags: [m7]
supersedes: []
---

# AW-464: The Mini-Game Room Cannot Play The Lock Race

**Milestone / Epic:** M7 / M7-C
**Size:** S (inferred)
**Product:** Shared
**GitHub issue:** [#782](https://github.com/nickejanssen/arcwright/issues/782)

Copied from the issue on 25 December 2026. The issue owns status; this file owns scope.

## Plain-English Summary
The mini-game room lets one mini-game be tried on phones without playing an evening. For the Lock Race it does not work: the phone shows a lock but no needle and no gold, and every tap is refused. So the game can't be tried or tuned on its own, and an orchestrator chat lost about 15 minutes on 25 December before finding that out.

The real evening is not affected by this.

**Measured** on 25 December 2026 (main at 121cc60d, `py scripts/arcwright.py minigame play lock-race --local`, four seats, simulated phones):
- the phone drew no needle and no gold bar (screenshot kept on the PC);
- a tap was answered 422 by `/api/answer`, and three phones sending 47 taps each set no pin;
- a phone that had joined an earlier room stayed on that room's final standing after a new room opened on the same address, with no way to join.

**Inferred, not proven:** the room's page loads only its own small stylesheet, so games whose look lives in `dashboard/src/index.css` are drawn without it. Alibi Hour, Search and Find and Battle of Wits were not tried.

## Technical Scope
- The room shows each playable mini-game as the evening does, on the phone and on the host screen.
- A Lock Race tap is accepted and moves the pins.
- A seat from a closed room is dropped, so the phone is asked to join again.

## Acceptance Criteria
- [ ] One whole Lock Race played in the room with two phones, with pins set on both.
- [ ] The other three games opened in the room once, with a screenshot of each phone screen checked.
- [ ] A phone from a closed room can join the next one without clearing its browser.
- [ ] A test covers a refused or accepted Lock Race tap through the room, and an old seat.

## Human Collaboration Contract
**Interaction profile:** Independent execution. Not needed before friends play.
