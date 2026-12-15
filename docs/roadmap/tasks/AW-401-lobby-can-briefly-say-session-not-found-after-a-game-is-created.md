---
id: productroadmap.roadmap.tasks.aw-401-lobby-can-briefly-say-session-not-found-after-a-game-is-created
namespace: product-roadmap
title: "AW-401: Lobby Can Briefly Say Session Not Found After A Game Is Created"
owner: Nico Janssen
status: draft
review_by: "2027-03-05"
sensitivity: internal
source: authored
x-scope-evidence: "D-119, AW-399"
tags: []
supersedes: []
---

# AW-401: Lobby Can Briefly Say Session Not Found After A Game Is Created

**Milestone / Epic:** M7 / M7-B
**Size:** S (inferred)
**Product:** Nightcap
**Owner:** Orchestrator
**GitHub issue:** [#617](https://github.com/nickejanssen/arcwright/issues/617)
**Target date:** Before the founder's AW-399 M4 playtest

## Plain-English Summary

Found while building AW-399 M1 ([#616](https://github.com/nickejanssen/arcwright/pull/616)): reading the lobby right after a game is created can briefly return "Session not found". A host starting a game could see an error for a moment.

## Why This Matters

First impressions: the lobby is the first screen every group sees.

## Technical Scope

Find the cause in the create and lobby-read path (`engine/session/`, `api/`), reproduce it in a test, and fix it.

## Human Collaboration Contract

**Interaction profile:** Independent execution.

**Approval evidence:** Covered by the founder's AW-399 approval on 4 December 2026 ("get M1 - M4 done") as quality follow-ups.

## Acceptance Criteria

- A test reproduces the race and passes after the fix.
- The lobby never shows "Session not found" for a game that was just created.

## Status audit (15 December 2026)

**Group: Real build work left.** Checked against `origin/main` 4d1e1bfb; criterion-by-criterion evidence is on [#617](https://github.com/nickejanssen/arcwright/issues/617).

Nothing merged for it.
