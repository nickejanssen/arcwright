---
id: productroadmap.roadmap.tasks.aw-403-stop-the-name-check-refusing-innocent-names-like-scunthorpe
namespace: product-roadmap
title: "AW-403: Stop The Name Check Refusing Innocent Names Like Scunthorpe"
owner: Nico Janssen
status: draft
review_by: "2027-03-05"
sensitivity: internal
source: authored
x-scope-evidence: "D-119, AW-399"
tags: []
supersedes: []
---

# AW-403: Stop The Name Check Refusing Innocent Names Like Scunthorpe

**Milestone / Epic:** M7 / M7-B
**Size:** XS (inferred)
**Product:** Nightcap
**Owner:** Orchestrator
**GitHub issue:** [#619](https://github.com/nickejanssen/arcwright/issues/619)
**Target date:** Before the founder's AW-399 M4 playtest

## Plain-English Summary

Found while checking AW-399 M1: the player-name check (`engine/safety/player_text.py`) refuses innocent names containing a blocked word inside them (the "Scunthorpe" problem).

## Why This Matters

Players use their own names (D-177); a real name should never be refused.

## Technical Scope

Allow innocent names and places with blocked substrings while keeping M1's bypass protections (split words, mixed alphabets, look-alike characters).

## Human Collaboration Contract

**Interaction profile:** Independent execution.

**Approval evidence:** Covered by the founder's AW-399 approval on 4 December 2026 ("get M1 - M4 done") as quality follow-ups.

## Acceptance Criteria

- Innocent names with blocked substrings are allowed.
- M1's bypass tests still refuse.
- Tests cover both.

## Status audit (15 December 2026)

**Group: Real build work left.** Checked against `origin/main` 4d1e1bfb; criterion-by-criterion evidence is on [#619](https://github.com/nickejanssen/arcwright/issues/619).

Reproduced on main 4d1e1bfb: `check_display_name` refuses "Scunthorpe" and "Penistone".
