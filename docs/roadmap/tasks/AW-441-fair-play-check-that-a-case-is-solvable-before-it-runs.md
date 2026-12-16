---
id: productroadmap.roadmap.tasks.aw-441-fair-play-check-that-a-case-is-solvable-before-it-runs
namespace: product-roadmap
title: "AW-441: Fair-Play Check That A Case Is Solvable Before It Runs"
owner: Nico Janssen
status: draft
review_by: "2027-01-31"
sensitivity: internal
source: authored
x-scope-evidence: "D-200, D-204, D-207"
tags: [nightcap, case-1a, evening-design, m7]
supersedes: []
---

# AW-441: Fair-Play Check That A Case Is Solvable Before It Runs

**Milestone / Epic:** M7 / M7-B
**Size:** M
**Product:** Shared
**Owner:** A Sonnet build session
**GitHub issue:** [#704](https://github.com/nickejanssen/arcwright/issues/704)
**Target date:** Not scheduled. Runs alongside wave A of `docs/design/fun-redesign/evening-design-build-plan.md`.

## Plain-English Summary

A script that reads any case file in the arc format and checks it is fair before it can be played: every Last Call card has a proof set of findable clues; the proof set is affordable with the starting sleuths and no mini-game prizes; no clue contradicts the truth and every red herring is explained in the Truth scene; the shared board alone does not solve it; every clue sits at a place or person on the map at a stated price.

## Why This Matters

The 15 December report card (#692) left the mystery fanatic persona (P4) untested: solvability was never checked. A mystery fan forgives a hard case but not an unfair one. Design: `docs/design/fun-redesign/evening-design.md`, "Every persona at the bar", section 1.

## Technical Scope

- The checker is game-agnostic: it reads the arc and case schema, not Nightcap names.
- It is committed under `scripts/`; case files stay in `local-case/` (D-153). Its output names rules and clue IDs only, never clue wording.
- Exit code non-zero on any failed rule. The start command refuses a case that fails.

## Human Collaboration Contract

Independent execution. The founder approves the resulting numbers or failures; never infer approval from silence.

## Acceptance Criteria

- Each of the five rules has a passing and a failing fixture in tests, built from the practice case or synthetic data.
- Case 1a passes, or the failures are listed for the founder privately (never in git).

## Tests/Verification

- Unit tests with fixtures; `pytest` passes; ruff passes.

## Dependencies

- The founder's direction approval on #693.

## Must Not Do

- Put case solutions, suspect names or clue wording in git, test fixtures or output (D-153).
- Add Nightcap-specific names to engine code.
