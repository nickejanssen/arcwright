---
id: productroadmap.roadmap.tasks.aw-404-routing-eval-test-hangs-locally-by-scanning-worktrees-and-onedrive
namespace: product-roadmap
title: "AW-404: Routing Eval Test Hangs Locally By Scanning Worktrees And OneDrive"
owner: Nico Janssen
status: draft
review_by: "2027-03-15"
sensitivity: internal
source: authored
x-scope-evidence: "D-119, AW-399"
tags: []
supersedes: []
---

# AW-404: Routing Eval Test Hangs Locally By Scanning Worktrees And OneDrive

**Milestone / Epic:** M7 / M7-A
**Size:** XS
**Product:** Shared
**Owner:** Orchestrator
**GitHub issue:** [#625](https://github.com/nickejanssen/arcwright/issues/625)
**Depends on:** none
**Target date:** 2026-12-05 (proposed)

## Plain-English Summary

Found during the AW-399 M4 checks (#624): `evals/runners/test_routing_evals.py::test_routing_eval_cases_pass` walks the whole repository with `REPO_ROOT.rglob("*")` and also scans `.claude/worktrees`, so it ran for more than 15 minutes in the founder's main checkout. It makes no model or network calls. CI is unaffected.

## Technical Scope

Skip `.claude/` and other agent-local folders, or limit the walk to the folders the provider-name rule covers (`engine/`, `api/`, `sdk/`, `dashboard/`, `config/`). Keep the existing leak protection. Coordinate with AW-413.

## Human Collaboration Contract

**Interaction profile:** Independent execution; decision interview for anything the scope marks as the founder's.

**Approval evidence:** None recorded beyond the issue body.

## Acceptance Criteria

- The scan skips `.claude/` and other agent-local folders, or covers only the rule's folders.
- The test finishes in seconds in the main checkout.
- Its leak protection is unchanged, with a test that still catches a provider name in a scanned folder.

## Status audit (15 December 2026)

Status audit 15 December 2026: real build work left. `iter_repo_files` is unchanged on main 4d1e1bfb. Evidence is on [#625](https://github.com/nickejanssen/arcwright/issues/625).
