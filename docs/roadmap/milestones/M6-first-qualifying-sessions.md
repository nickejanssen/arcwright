---
id: productroadmap.roadmap.milestones.m6-first-qualifying-sessions
namespace: product-roadmap
title: "M6: First Qualifying Sessions"
owner: Nico Janssen
status: active
review_by: "2027-02-03"
sensitivity: internal
source: authored
tags: []
supersedes: []
---

# M6: First Qualifying Sessions

**Build-order coverage:** none (the actual H1 proof)

## Summary

This is the measurement milestone where the product proves itself with real outside groups.

> **Note, 24 December 2026:** the Couch Race wording on this page is history. Couch Race was superseded by the Master GDD (ADR-0023, D-108), and M7 runs before this milestone finishes (D-112). For the current state read [nightcap-status.md](../../product/nightcap-status.md). The exit gate below still needs the founder's approved rewording (AW-299).

The Nightcap dependency, as written for Couch Race, was: a six-beat,
20–40 minute session for 2–8 players. M6 does not begin from a generic
four-player or eight-beat assumption. Its Nightcap entry gate is the completed
integrated Couch Race rehearsal, including the Mini-game Platform and Nightcap
Readiness Program's device and real-player evidence.

## Epics

- [M6-A: Playtest Operations](../epics/M6-A-playtest-operations.md)
- [M6-B: Qualifying Session Execution](../epics/M6-B-qualifying-session-execution.md)
- [M6-C: H1 Proof Analysis](../epics/M6-C-h1-proof-analysis.md)
- [M6-D: After Session 1: Cleanup, Learning And Research](../epics/M6-D-after-session-1-cleanup-learning-and-research.md)

## Exit Gate

- 5+ completed sessions with outside groups
- Unprompted replay enthusiasm
- Personalization perception in 2+ sessions
- Initial proof runs across the supported 2-8 player range (floor of two per ADR-0013)

## Additional Tasks

- **AW-241: Review Post-Playtest Gameplay Pivots:**
  - **Spec:** TBD after playtest data is collected.
  - **Description:** After the first qualifying sessions are complete, conduct a formal review of the gameplay pivot ideas documented in [ADR-0010](../../decisions/0010-nightcap-gameplay-pivots-post-playtest.md). This review will use playtest feedback, session telemetry, and qualitative player interviews to assess the viability and desirability of the "Couch Game" and "Competitive Investigator" models.
  - **Exit Criteria:** A decision to either (a) formally adopt one of the pivots for a v1.1 or v2 of Nightcap, (b) schedule a follow-up prototype/playtest for one of the pivots, or (c) formally shelve the ideas and continue with the current gameplay model.

