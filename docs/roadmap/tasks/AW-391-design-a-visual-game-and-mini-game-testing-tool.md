---
id: productroadmap.roadmap.tasks.aw-391-design-a-visual-game-and-mini-game-testing-tool
namespace: product-roadmap
title: "AW-391: Design A Visual Game And Mini-Game Testing Tool"
owner: Nico Janssen
status: draft
review_by: "2027-02-28"
sensitivity: internal
source: authored
x-scope-evidence: none
tags: []
supersedes: []
---

# AW-391: Design A Visual Game And Mini-Game Testing Tool

**Milestone / Epic:** M7 / M7-B
**Size:** M
**Product:** Shared
**Owner:** Founder and toolkit design session
**GitHub issue:** [#569](https://github.com/nickejanssen/arcwright/issues/569)
**Target date:** Set after the founder approves the prototype scope

## Plain-English Summary

Design one testing screen where the founder can choose a game or mini-game,
pick the test he wants, and start it without memorizing terminal commands.

## Why This Matters

The founder raised this during the [M3 outline check](https://github.com/nickejanssen/arcwright/issues/553#issuecomment-7332929924):

> The GUI for testing games and minigames could use improvement. It should be super intuitive, easy to run, and not require memorizing many commands.

The existing toolkit design defers creator dashboard pages pending their own
approval. This task gives the testing experience a separate design and try-out.

## Technical Scope

Prototype a launcher for choosing a package or case by name, choosing real or
pretend play where supported, starting or stopping a run, and finding the
browser addresses and next action. Reuse the toolkit commands and their
reported states. Use invented fixtures in the prototype.

## Human Collaboration Contract

**Interaction profile:** Creative collaboration, then facilitated try-out.

**Founder input:** Which test actions belong on the first screen and whether the prototype feels easy to use.

**Current phase and next gate:** Draft. Review and approve the prototype scope before implementation.

**Review instructions:** Walk through one full-game test and one mini-game test from selection to stop.

**Approval evidence:** The founder requested simpler testing on #553. Prototype and implementation approval are pending.

**Outstanding owner actions:** Review the proposed first screen and try the prototype.

## Acceptance Criteria

- [ ] The prototype shows how to start and stop one game and one mini-game without terminal commands.
- [ ] The founder can tell where to open the test, what should appear, and how to recover from a failed start.
- [ ] The founder's feedback and any approved build scope are recorded before implementation.

## Tests/Verification

Founder walkthrough with invented fixtures. Record which actions required help
and which steps he could complete unaided.

## Dependencies

- The launch and test entry points from AW-378 through AW-381.

## Must Not Do

- Build or deploy the GUI before the founder approves its scope.
- Open or copy private cases, or include player names in saved feedback.
