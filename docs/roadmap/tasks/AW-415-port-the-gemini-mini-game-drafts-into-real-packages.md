---
id: productroadmap.roadmap.tasks.aw-415-port-the-gemini-mini-game-drafts-into-real-packages
namespace: product-roadmap
title: "AW-415: Port The Gemini Mini-Game Drafts Into Real Packages"
owner: Nico Janssen
status: draft
review_by: "2027-03-15"
sensitivity: internal
source: authored
x-scope-evidence: "D-119, AW-399"
tags: []
supersedes: []
---

# AW-415: Port The Gemini Mini-Game Drafts Into Real Packages

**Milestone / Epic:** M7 / M7-B
**Size:** L
**Product:** Nightcap
**Owner:** Orchestrator
**GitHub issue:** [#657](https://github.com/nickejanssen/arcwright/issues/657)
**Depends on:** AW-399
**Target date:** 2026-12-15 (proposed)

## Plain-English Summary

Turn the founder's Gemini first drafts of the mini-games (Search and Find, Alibi Hour, the lock race, Battle of Wits, and later Sudden Death) into real Arcwright mini-game packages. Drafts are local to the founder's PC. Known problems and inputs are in the GitHub issue.

## Technical Scope

Each draft becomes a package under `nightcap/mini_games/` that passes `arcwright minigame check` and the fit check. Rules run in the Python engine and the TypeScript only draws. Fonts are bundled, with no network calls in a session. The one approved Vesper is used. Results are never decided by network arrival. Decide first how each draft relates to what #663, #664 and #665 already built.

## Human Collaboration Contract

**Interaction profile:** Independent execution; decision interview for anything the scope marks as the founder's.

**Approval evidence:** None recorded beyond the issue body.

## Acceptance Criteria

- Each draft is a package that passes `arcwright minigame check` and the fit check, with its rules in the Python engine.
- Each has a winner test and a fairness test.
- The founder plays each one and signs it off.

## Status audit (15 December 2026)

Status audit 15 December 2026: real build work left; not started. This record was added by the audit, which also gave the issue its AW number. Evidence is on [#657](https://github.com/nickejanssen/arcwright/issues/657).
