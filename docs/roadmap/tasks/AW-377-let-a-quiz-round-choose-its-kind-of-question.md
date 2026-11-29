---
id: productroadmap.roadmap.tasks.aw-377-let-a-quiz-round-choose-its-kind-of-question
namespace: product-roadmap
title: "AW-377: Let A Quiz Round Choose Its Kind Of Question"
owner: Nico Janssen
status: draft
review_by: "2027-02-28"
sensitivity: internal
source: authored
x-scope-evidence: none
tags: []
supersedes: []
---

# AW-377: Let A Quiz Round Choose Its Kind Of Question

**Milestone / Epic:** M7 / M7-C
**Size:** S
**Product:** Nightcap (mini-game)
**Owner:** One build session
**GitHub issue:** [#537](https://github.com/nickejanssen/arcwright/issues/537)
**Target date:** After the 1 December test

## Plain-English Summary

Version 1a gives each round its own kind of question (easy trivia, case questions, logic, a mixed final). The quiz cannot do that yet.

## Why This Matters

- `docs/design/session-1-variants/1a-agency-race.md` describes a different kind per round.
- Battle of Wits takes questions from one file; no story part can pick a set (read on main `6f3d6bd`).

## Technical Scope

Let a story's mini-game binding name the kind of question it draws from. No engine code names a game. Needs a plan and the founder's approval.

## Acceptance Criteria

- [ ] Each quiz in a story can name the kind of question it draws from.
- [ ] A test covers it.

## Tests/Verification

- Python tests for the binding and the quiz rules.
