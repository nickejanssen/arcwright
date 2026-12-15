---
id: productroadmap.roadmap.tasks.aw-406-notebook-already-full-at-the-start-of-round-1
namespace: product-roadmap
title: "AW-406: Notebook Already Full At The Start Of Round 1"
owner: Nico Janssen
status: draft
review_by: "2027-03-06"
sensitivity: internal
source: authored
x-scope-evidence: "D-119, AW-405"
tags: []
supersedes: []
---

# AW-406: Notebook Already Full At The Start Of Round 1

**Milestone / Epic:** M7 / M7-B
**Size:** S (inferred)
**Product:** Nightcap
**Owner:** Orchestrator
**GitHub issue:** [#628](https://github.com/nickejanssen/arcwright/issues/628)
**Target date:** First, before other AW-405 work

## Plain-English Summary

In the 6 December 2026 playtest, the founder's notebook was full at the start of round 1, apparently with finds from an earlier run on the same PC (`docs/design/fun-redesign/playtest-2026-12-06.md`).

## Why This Matters

If knowledge leaks between games or players, that is a privacy bug and breaks the mystery.

## Technical Scope

Find the cause before fixing. The candidates are:
- browser storage on the phone or the TV;
- a seat or player reused across sessions;
- `host_game.py --continue` resuming an old session;
- the server returning another session's knowledge.

Heavy proof applies (privacy).

## Human Collaboration Contract

**Interaction profile:** Independent execution.

**Approval evidence:** Part of the founder's 6 December 2026 playtest feedback.

## Acceptance Criteria

- The cause is named, with evidence.
- A new game starts with only the case's shared starting entries, in a closed "Brief" section (founder, 13 December 2026, on #628; replaces the earlier empty-notebook line). Nothing is listed twice on the phone, and the newest find is easy to spot.
- A test fails on the old behaviour and passes on the fix.

## Status audit (15 December 2026)

**Group: Waiting on a live run.** Checked against `origin/main` 4d1e1bfb; criterion-by-criterion evidence is on [#628](https://github.com/nickejanssen/arcwright/issues/628).

Cause named (#652), fix and tests merged (#637, #652, #655). The empty-notebook line was replaced by the founder's 13 Dec "Brief" decision. The two-game live check is still owed.
