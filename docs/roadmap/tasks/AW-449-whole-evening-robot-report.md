---
id: productroadmap.roadmap.tasks.aw-449-whole-evening-robot-report
namespace: product-roadmap
title: "AW-449: Whole-Evening Robot Report"
owner: Nico Janssen
status: draft
review_by: "2027-01-31"
sensitivity: internal
source: authored
x-scope-evidence: "D-159, D-164; founder direction 2026-12-24, pending his approval of the plan"
tags: [toolkit, simulation, m7]
supersedes: []
---

# AW-449: Whole-Evening Robot Report

**Milestone / Epic:** M7 / M7-B
**Size:** M
**Product:** Shared
**Owner:** One AI build session
**GitHub issue:** [#742](https://github.com/nickejanssen/arcwright/issues/742)
**Target date:** 2026-12-31

## Plain-English Summary

One command plays whole evenings with pretend players and writes a report a person can read.

## Why This Matters

`test_1a_plays_the_whole_evening_and_uses_solver_sudden_death` in `engine/tests/test_agency_race_1a.py` already plays case 1a from the opening to the end for 2 and 4 players, with an invented case. It answers "does it finish?" and nothing about what a player experiences. AW-379 (#551) covers single mini-games, not evenings.

## Technical Scope

- Reuse the drivers in that test; do not write a second evening engine.
- Four kinds of pretend player: shares everything, hides everything, plays mini-games well but investigates badly, and does nothing.
- Run on the committed invented case by default, and on the private case with a flag.
- Report per player: longest wait with nothing to do, choices made, clues held and shared, sleuths, result and the reason for it. Report per evening: length by the authored clocks, phase times, ending type, and any private field seen by the wrong player.

## Human Collaboration Contract

**Interaction profile:** Independent execution after the founder approves `docs/superpowers/plans/2026-12-24-next-orchestrator-three-lanes.md`.

**Approval evidence:** none yet. Quote his words on the issue before starting.

## Acceptance Criteria

- [ ] One command plays solved and unsolved evenings with 2, 3 and 4 pretend players.
- [ ] The report names the longest idle stretch and says whether hoarding beat sharing.
- [ ] Reports are marked simulated and never count as playtests.
- [ ] A leak of a private field fails the run.
- [ ] `docs/toolkit/` explains the command, and a knowledge-base probe finds it.

## Tests/Verification

- New Python tests in the same pull request.
- `python -m ruff check engine api scripts`

## Dependencies

- None. AW-450 is separate and can run at the same time.

## Must Not Do

- No new dependency, schema change or model call.
- No case solution, suspect name or clue wording in git, issues or committed reports (D-153).
- No Nightcap rule in `engine/`. Game-specific player behaviour lives with the game or in `scripts/`.
