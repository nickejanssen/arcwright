---
id: productroadmap.roadmap.tasks.aw-442-simulate-the-sleuth-economy-and-tune-catch-up
namespace: product-roadmap
title: "AW-442: Simulate The Sleuth Economy And Tune Catch-Up"
owner: Nico Janssen
status: draft
review_by: "2027-01-31"
sensitivity: internal
source: authored
x-scope-evidence: "D-200, D-204, D-207"
tags: [nightcap, case-1a, evening-design, m7]
supersedes: []
---

# AW-442: Simulate The Sleuth Economy And Tune Catch-Up

**Milestone / Epic:** M7 / M7-B
**Size:** M
**Product:** Shared
**Owner:** A Sonnet build session
**GitHub issue:** [#705](https://github.com/nickejanssen/arcwright/issues/705)
**Target date:** Not scheduled. Runs alongside wave A of `docs/design/fun-redesign/evening-design-build-plan.md`.

## Plain-English Summary

A simulation that plays thousands of evenings with random mini-game winners and simple spending styles (spread, hoard, follow the board) and reports the sleuth spread at the final sweep, how often the mini-game leader wins the case, and how often a player with no mini-game wins solves it. It tunes the starting values: 6 sleuths, 1 per mini-game, 2 for the finale, and Tip-offs for whoever has won the fewest prize sleuths.

## Why This Matters

The report card's game designer and gameplay expert personas (P8, P9) found the economy unmodelled, and the finale prize can snowball. Design: `evening-design.md`, "Every persona at the bar", section 2.

## Technical Scope

- Economy values live in arc configuration, not engine code; the simulation reads them.
- Uses AW-441's proof sets to judge whether a simulated player solves the case.
- Deterministic with a seed.

## Human Collaboration Contract

Independent execution. The founder approves the resulting numbers or failures; never infer approval from silence.

## Acceptance Criteria

- The target is met: the mini-game leader wins the case less than half the time, and a zero-win player can solve every fair-play case.
- The tuned numbers go to the founder for a yes, then onto the rules card (L3b).

## Tests/Verification

- Unit tests with fixtures; `pytest` passes; ruff passes.

## Dependencies

- The founder's direction approval on #693.

## Results

- Simulation: `scripts/economy_simulation.py`, inputs in `nightcap/economy/case-1a-presets.json`.
- Findings and the recommended numbers: `docs/design/fun-redesign/sleuth-economy-simulation.md`. The numbers, and the change to the D-125 tie-break they depend on, wait for the founder's yes on #705.
- Plan: `docs/superpowers/plans/2026-12-16-aw-442-economy-simulation.md`.

## Must Not Do

- Put case solutions, suspect names or clue wording in git, test fixtures or output (D-153).
- Add Nightcap-specific names to engine code.
