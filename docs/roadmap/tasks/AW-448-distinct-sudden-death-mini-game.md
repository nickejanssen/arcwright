---
id: productroadmap.roadmap.tasks.aw-448-distinct-sudden-death-mini-game
namespace: product-roadmap
title: "AW-448: Design a Distinct Sudden-Death Mini-game"
owner: Nico Janssen
status: draft
review_by: "2027-01-31"
sensitivity: internal
source: authored
x-scope-evidence: "D-167, D-212, #721 founder decision 2026-12-18"
tags: [nightcap, mini-games, sudden-death, m7]
supersedes: []
---

# AW-448: Design a Distinct Sudden-Death Mini-game

**Milestone / Epic:** M7 / M7-B
**Size:** M
**Product:** Nightcap
**Owner:** Founder and creative/build session
**GitHub issue:** [#729](https://github.com/nickejanssen/arcwright/issues/729)
**Target date:** Deferred, unscheduled; after #721.

## Plain-English Summary

Design a dedicated sudden-death game that is different from every regular mini-game played that evening. Pin precision is the temporary mechanic approved for #721.

## Why This Matters

The founder decided on 18 December 2026: "It should be a different game long term so that we dont repeat minigames in the same game. For now it can be pin precision as a placeholder" ([#721 decision](https://github.com/nickejanssen/arcwright/issues/721#issuecomment-7842481138)). This follows D-167's variety requirement and D-212's solver-only face-off.

## Technical Scope

Explore a brief, fair mechanic for two to four eligible players; prototype and approve it before implementing a reusable server-ruled mini-game package and authored contest binding. Keep the existing two-attempt resolution and no case-information exposure. Coordinate screen staging with the evening design.

## Human Collaboration Contract

Creative collaboration and facilitated live operation. Founder approves the proposed mechanic, low-cost prototype, implementation plan and live playtest at their respective gates.

## Acceptance Criteria

- [ ] The approved game is distinct from all normal games in the evening; an intentional second attempt only occurs for tied leaders.
- [ ] Only eligible tied contenders play; one winner or a shared result after two attempts, under D-187/D-212.
- [ ] Fair for 2 to 4 players, quick to learn, and demonstrated on TV and phones in play.
- [ ] Automated winner, fairness, eligibility, replay and no-repeat checks pass; founder confirms the live experience.

## Tests/Verification

Focused Python mini-game and endgame tests, surface fit checks, CI and independent review, then a founder-approved live playtest. Record merged, deployed and seen-in-play evidence separately.

## Dependencies

- #721 and the final regular mini-game lineup.

## Must Not Do

- Build prior to founder approval, repeat a regular mini-game within an evening, expose case content, or change the approved economy.
