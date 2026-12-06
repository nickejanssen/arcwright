---
id: productroadmap.roadmap.tasks.aw-395-remove-couch-race-hint-names-from-the-engine
namespace: product-roadmap
title: "AW-395: Remove Couch Race Hint Names From The Engine"
owner: Nico Janssen
status: draft
review_by: "2027-02-28"
sensitivity: internal
source: authored
x-scope-evidence: none
tags: []
supersedes: []
---

# AW-395: Remove Couch Race Hint Names From The Engine

**Milestone / Epic:** M7 / M7-A
**Size:** S
**Product:** Arcwright
**Owner:** One build session after plan approval
**GitHub issue:** [#585](https://github.com/nickejanssen/arcwright/issues/585)
**Target date:** After the staged story moments spec (AW-393) settles how hints are named

## Plain-English Summary

`engine/scoring/events.py` hardcodes presentation hints from the archived Couch Race game (`race_track_pulse`, `race_track_move`, `race_track_motion`, `truth_beat_score_reveal`, lines 43 to 94). The engine must not assume a specific game.

## Why This Matters

AGENTS.md principle 1 keeps the engine surface-agnostic, and nothing in `engine/` may assume a particular game. Only the module's own test (`engine/tests/test_scoring_events.py`) imports it, so it looks like leftover Couch Race code (inferred). The staged story moments spec draft (spec 0098, PR #583) found it and left it out of scope.

## Technical Scope

Either remove the module and its test if nothing needs them, or make the hint names generic and move any game wording to content. Confirm no other reader with a repository-wide search first.

## Human Collaboration Contract

**Interaction profile:** Independent execution after plan approval.

**Founder input:** Plan approval.

**Current phase and next gate:** Recorded. Plan after AW-393 is decided.

**Review instructions:** Check the plan's search for readers and the chosen option.

**Approval evidence:** None yet.

**Outstanding owner actions:** Approve the plan when it is posted.

## Acceptance Criteria

- No Couch Race hint names remain in `engine/`.
- All six checks pass.
