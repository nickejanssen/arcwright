---
id: productroadmap.roadmap.tasks.aw-388-tidy-toolkit-m0-leftovers
namespace: product-roadmap
title: "AW-388: Tidy Toolkit M0 Leftovers"
owner: Nico Janssen
status: draft
review_by: "2027-02-28"
sensitivity: internal
source: authored
x-scope-evidence: none
tags: []
supersedes: []
---

# AW-388: Tidy Toolkit M0 Leftovers

**Milestone / Epic:** M7 / M7-B
**Size:** S
**Product:** Shared (toolkit)
**Owner:** Codex, with any later toolkit milestone
**GitHub issue:** [#564](https://github.com/nickejanssen/arcwright/issues/564)
**Target date:** With a later toolkit milestone

## Plain-English Summary

Four small review notes from PR #562 that did not block it.

## Why This Matters

Small clean-ups that keep the toolkit consistent; none changes behaviour a player sees.

## Technical Scope

Only the four items below.

## Human Collaboration Contract

**Interaction profile:** Independent execution.

**Founder input:** none.

## Acceptance Criteria

- [ ] `host_game.main(argv)` is used for an in-process handoff, or the unused parameter is dropped.
- [ ] `.github/workflows/ci.yml` hashes the lockfiles, not package.json, in the npm cache key.
- [ ] AW-386's task record is marked done (#561 merged it).
- [ ] Shared toolkit commits use a `toolkit` scope, not `nightcap`.

## Tests/Verification

- CI passes.
