---
id: productroadmap.roadmap.tasks.aw-399-fix-the-case-1a-prototype-after-its-first-playtest
namespace: product-roadmap
title: "AW-399: Fix The Case 1a Prototype After Its First Playtest"
owner: Nico Janssen
status: draft
review_by: "2027-03-04"
sensitivity: internal
source: authored
x-scope-evidence: "D-174, D-175"
tags: []
supersedes: []
---

# AW-399: Fix The Case 1a Prototype After Its First Playtest

**Milestone / Epic:** M7 / M7-B
**Size:** L (inferred)
**Product:** Nightcap
**Owner:** A plan session (Opus), then a build session after the founder approves the plan
**GitHub issue:** [#609](https://github.com/nickejanssen/arcwright/issues/609)
**Target date:** Set when the plan is approved

## Plain-English Summary

The founder played the AW-397 prototype on 4 December 2026. The direction is right, but the game rushes players and much of its text cannot be read. This task fixes the prototype in the order of the ranked list in `docs/design/fun-redesign/playtest-2026-12-04.md`, so the next playtest tests the game rather than its rough edges.

## Why This Matters

His words: "Everything keeps moving so quickly", "some writing and colors are hard to read or illegible", the investigation list is "intimidating, and I'm confused", and interrogation "is cool, but didn't work". Gameplay comes before polish (D-174) and the prototype is the place to learn it cheaply (D-175).

## Technical Scope

Work stays in `prototypes/nightcap-case-1a/`. In order: wait-for-players pacing with host-paced ending and longer mini-game timers; readability and fixed TV layout zones; a rules card and demo before every timer; investigation on the site plan with findings pinned and object drawings; interrogation as a conversation (D-170); a suspect, motive, method and evidence report; Vesper written as the agency's boss (D-173); lobby QR code and player names; Alibi Hour content; then art. No new dependency, deploy or spend without the founder's yes (a QR code library would be a new dependency; drawing it in the page needs none). The case solution never enters the repository (D-153).

## Human Collaboration Contract

**Interaction profile:** Decision interview, then independent execution, then a facilitated playtest.

**Founder input:** One remaining choice (prototype versus real build; player names decided as own name, D-177; Alibi Hour player-written to a prompt, D-178), plan approval, then his next playtest. He also offered sound examples and voice recordings.

**Current phase and next gate:** Recorded. The orchestrator asks the three choices one at a time, then a plan session writes the plan and stops for approval.

**Review instructions:** Read the playtest record, then the plan's order of work and what each step changes on screen.

**Approval evidence:** None yet. The playtest record is not approval.

**Outstanding owner actions:** Answer the three choices; approve the plan; send sound examples when ready.

## Acceptance Criteria

- Every item in the ranked list is done or explicitly deferred by the founder.
- The founder plays case 1a again and says, in his own words, whether pace and readability are fixed.
