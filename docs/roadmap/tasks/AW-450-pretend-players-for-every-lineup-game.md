---
id: productroadmap.roadmap.tasks.aw-450-pretend-players-for-every-lineup-game
namespace: product-roadmap
title: "AW-450: Pretend Players For Every Lineup Mini-Game"
owner: Nico Janssen
status: draft
review_by: "2027-01-31"
sensitivity: internal
source: authored
x-scope-evidence: "D-159, D-164; founder direction 2026-12-24, pending his approval of the plan"
tags: [toolkit, simulation, m7]
supersedes: []
---

# AW-450: Pretend Players For Every Lineup Mini-Game

**Milestone / Epic:** M7 / M7-B
**Size:** M
**Product:** Shared
**Owner:** One AI build session
**GitHub issue:** [#743](https://github.com/nickejanssen/arcwright/issues/743)
**Target date:** 2026-12-31

## Plain-English Summary

`--simulate` works for Search and Find, Alibi Hour and Lock Race as well as Battle of Wits.

## Why This Matters

`scripts/mini_game_simulation.py` only plays packages with the Battle of Wits rules (`docs/toolkit/play-a-mini-game.md`). Three of the four case 1a games can only be checked by hand, so ties, three-player games and long runs go untested.

## Technical Scope

- Let each package supply its own pretend player instead of adding game names to the shared script.
- Cover the four games bound in `nightcap/agency-race-1a.arc.json`, with 2, 3 and 4 players.
- Include one run per game that ends in a tie for first, which pays nobody (D-213).

## Human Collaboration Contract

**Interaction profile:** Independent execution after the founder approves `docs/superpowers/plans/2026-12-24-next-orchestrator-three-lanes.md`.

**Approval evidence:** none yet. Quote his words on the issue before starting.

## Acceptance Criteria

- [ ] `minigame play <game> --simulate N` works for all four games at 2, 3 and 4 players.
- [ ] Each report gives total time against the 2.5 minute bar (M8), idle players (M6) and the spread of winners (M7).
- [ ] The Battle of Wits report does not change.
- [ ] `docs/toolkit/play-a-mini-game.md` is updated.

## Tests/Verification

- New Python tests in the same pull request.
- `python -m ruff check engine api scripts`

## Dependencies

- AW-379 (#551), already merged in #563 for Battle of Wits.

## Must Not Do

- No new dependency, schema change or model call.
- No case solution, suspect name or clue wording in git, issues or committed reports (D-153).
- No Nightcap rule in `engine/`. Game-specific player behaviour lives with the game or in `scripts/`.
