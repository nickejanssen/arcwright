---
id: productroadmap.roadmap.tasks.aw-386-fix-ruff-format-baseline
namespace: product-roadmap
title: "AW-386: Fix the Ruff format baseline"
owner: Nico Janssen
status: active
review_by: "2027-02-28"
sensitivity: internal
source: authored
x-scope-evidence: none
tags: []
supersedes: []
---

# AW-386: Fix the Ruff format baseline

**Milestone / Epic:** M7 / M7-A
**Size:** S
**Product:** Shared
**Owner:** One build session after founder approval
**GitHub issue:** [#559](https://github.com/nickejanssen/arcwright/issues/559)
**Target date:** Before AW-378 review
**Delivery status:** Done in [PR #561](https://github.com/nickejanssen/arcwright/pull/561), merged at `69c0a07`.

## Plain-English Summary

The full-tree formatting check required for toolkit M0 fails on three files inherited from main at `478831a`. Ruff 0.15.14 reports `scripts/playtest_tool.py`, `scripts/tests/test_playtest_tool_existing_source.py`, and `scripts/tests/test_team_ai_cli.py`.

## Why This Matters

Spec 0097 requires the full check before handing off AW-378. The three files have no AW-378 changes.

## Technical Scope

Format the three named files with the CI-pinned Ruff version in a separate change.

## Human Collaboration Contract

**Interaction profile:** Independent execution after founder approval of a formatting-only plan.

## Acceptance Criteria

- [x] `python -m ruff format --check engine api scripts` passes with Ruff 0.15.14.
- [x] The change preserves behavior and adds no dependencies.

## Tests/Verification

Run the format check and the affected script tests.
