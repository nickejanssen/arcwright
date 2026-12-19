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

The existing case checker validates solvability and fairness before play. AW-441 adds A9: opening information alone must not complete an essential truth or prove an accepted answer. Sharing information remains a player choice. Map visibility is covered by L4b (#633); the post-solve loose ends list is later L4c work (D-218).

## Why This Matters

The 15 December report card (#692) left the mystery fanatic persona (P4) untested: solvability was never checked. A mystery fan forgives a hard case but not an unfair one. Design: `docs/design/fun-redesign/evening-design.md`, "Every persona at the bar", section 1.

## Technical Scope

- Add game-agnostic A9 to the existing authored case check and keep its default report free of case wording and IDs.
- Confirm session start checks against the arc's configured starting budget.
- Keep dashboard, nightcap-web and the arc's round beats out of this change.

## Human Collaboration Contract

Independent execution against the founder-approved brief on #704 and D-218.

## Acceptance Criteria

- Synthetic cases exercise passing and failing A9 conditions for truths and accepted answers.
- The command reports every rule in plain words and counts without case wording by default.
- A session start uses its arc's starting budget.
- Existing fixtures and the practice case pass; case 1a is checked privately.

## Tests/Verification

- Unit tests with fixtures; `pytest` passes; ruff passes.

## Dependencies

- The founder's direction approval on #693.

## Must Not Do

- Put case solutions, suspect names or clue wording in git, test fixtures or output (D-153).
- Add Nightcap-specific names to engine code.
