---
id: productroadmap.roadmap.tasks.aw-413-reduce-github-actions-wait-time-and-verify-pr-review-coverage
namespace: product-roadmap
title: "AW-413: Reduce GitHub Actions Wait Time And Verify PR Review Coverage"
owner: Nico Janssen
status: draft
review_by: "2027-03-15"
sensitivity: internal
source: authored
x-scope-evidence: "D-119, AW-399"
tags: []
supersedes: []
---

# AW-413: Reduce GitHub Actions Wait Time And Verify PR Review Coverage

**Milestone / Epic:** M7 / M7-A
**Size:** M
**Product:** Shared
**Owner:** Orchestrator
**GitHub issue:** [#644](https://github.com/nickejanssen/arcwright/issues/644)
**Depends on:** AW-404
**Target date:** 2026-12-19 (proposed)

## Plain-English Summary

Give docs-only pull requests faster feedback while keeping the checks that catch real regressions, and verify that the existing review integrations cover ready pull requests before paying for another reviewer. The full scope, measurements and constraints are in the GitHub issue, which is the source for the numbers.

## Technical Scope

Classify changed files before expensive steps while keeping the three required check names; measure Python install, type check, tests, dashboard tests and the `team-ai` build separately; add run cancellation and caches; move the frontend toolchain off Node 20; make eval outcomes visible; test one native AI reviewer on two PR entry paths. Founder decisions are needed for review settings, new AI tooling under the freeze, and required-check policy.

## Human Collaboration Contract

**Interaction profile:** Independent execution; decision interview for anything the scope marks as the founder's.

**Approval evidence:** None recorded beyond the issue body.

## Acceptance Criteria

- A docs-only PR shows a material reduction in required-check time and all three checks report; product and shared-tooling PRs still run their checks (hosted timing and one failing example per skipped lane).
- Superseded PR runs are cancelled; Node and cache choices match the tested toolchains.
- An eval assertion failure is visible and distinguishable from a setup failure; repeated runs do not repeat PR comments.
- The selected AI reviewer leaves an observable result on each of the two PR entry paths, with the reviewed commit recorded.
- Findings about extra coverage are linked to an owning task or captured with verification criteria.

## Status audit (15 December 2026)

Status audit 15 December 2026: real build work left; none of the five criteria is met. `ci.yml` already cancels superseded runs, but it, `team-ai.yml` and `deploy-web.yml` have no other change since #589. Evidence is on [#644](https://github.com/nickejanssen/arcwright/issues/644).
