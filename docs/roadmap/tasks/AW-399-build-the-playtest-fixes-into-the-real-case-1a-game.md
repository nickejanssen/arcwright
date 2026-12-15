---
id: productroadmap.roadmap.tasks.aw-399-build-the-playtest-fixes-into-the-real-case-1a-game
namespace: product-roadmap
title: "AW-399: Build The Playtest Fixes Into The Real Case 1a Game"
owner: Nico Janssen
status: draft
review_by: "2027-03-04"
sensitivity: internal
source: authored
x-scope-evidence: "D-174, D-175"
tags: []
supersedes: []
---

# AW-399: Build The Playtest Fixes Into The Real Case 1a Game

**Milestone / Epic:** M7 / M7-B
**Size:** L (inferred)
**Product:** Nightcap
**Owner:** A plan session (Opus), then a build session after the founder approves the plan
**GitHub issue:** [#609](https://github.com/nickejanssen/arcwright/issues/609)
**Target date:** Set when the plan is approved

## Plain-English Summary

The founder played the AW-397 prototype on 4 December 2026. The direction is right, but the game rushes players and much of its text cannot be read. This task carries those fixes into the real build (D-180), in the order of the ranked list in `docs/design/fun-redesign/playtest-2026-12-04.md`, so the next playtest tests the game rather than its rough edges.

## Why This Matters

His words: "Everything keeps moving so quickly", "some writing and colors are hard to read or illegible", the investigation list is "intimidating, and I'm confused", and interrogation "is cool, but didn't work". Gameplay comes before polish (D-174) and the prototype is the place to learn it cheaply (D-175).

## Technical Scope

Per D-180 the fixes go into the real build (engine and API in Python, screens in `dashboard/`), which must stay playable on a TV and phones at the end of every milestone; the prototype in `prototypes/nightcap-case-1a/` is a reference only. In order: wait-for-players pacing with host-paced ending and longer mini-game timers; readability and fixed TV layout zones; a rules card and demo before every timer; investigation on the site plan with findings pinned and object drawings; interrogation as a conversation (D-170); a suspect, motive, method and evidence report; Vesper written as the agency's boss (D-173); lobby QR code and player names; Alibi Hour content; then art. No new dependency, deploy or spend without the founder's yes (a QR code library would be a new dependency; drawing it in the page needs none). The case solution never enters the repository (D-153).

## Human Collaboration Contract

**Interaction profile:** Decision interview, then independent execution, then a facilitated playtest.

**Founder input:** No open choices (player names: own name, D-177; Alibi Hour: D-178 and D-179; real build, D-180), plan approval, then his next playtest. He also offered sound examples and voice recordings.

**Current phase and next gate:** Plan approved. M1 (one round, paced and readable) is built and in review; next gate is the independent review, then the founder's M1 playtest.

**Review instructions:** Read the playtest record, then the plan's order of work and what each step changes on screen.

**Approval evidence:** The founder approved the real-build plan (`docs/superpowers/plans/2026-12-04-aw-399-case-1a-playtest-fixes-real-build.md`) on 4 December 2026, recorded on issue #609.

**Outstanding owner actions:** M1 playtest after merge; send sound examples when ready.

## Acceptance Criteria

- Every item in the ranked list is done or explicitly deferred by the founder.
- The founder plays case 1a again and says, in his own words, whether pace and readability are fixed.

## Status audit (15 December 2026)

**Group: Real build work left, then a founder replay.** Checked against `origin/main` 4d1e1bfb; criterion-by-criterion evidence is on [#609](https://github.com/nickejanssen/arcwright/issues/609).

Merged: M1 to M4 (#616, #621, #622, #624), M5a (#653), mini-game screens and sounds (#665, #664, #663). Not on main: Alibi Hour, the separate final lock race (Steady Hands stands in for round 3), the M6 look, small bugs. Then the founder replays.
