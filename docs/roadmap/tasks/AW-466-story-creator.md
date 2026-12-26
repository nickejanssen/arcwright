---
id: productroadmap.roadmap.tasks.aw-466-story-creator
namespace: product-roadmap
title: "AW-466: The Story Creator: Make And Replay A Case Without Code"
owner: Nico Janssen
status: draft
review_by: "2027-01-31"
sensitivity: internal
source: authored
x-scope-evidence: D-231
tags: [m7, authoring, story-creator]
supersedes: []
---

# AW-466: The Story Creator: Make And Replay A Case Without Code

**Milestone / Epic:** M7 / M7-B
**Size:** L, split at Gate 1
**Product:** Arcwright
**GitHub issue:** [#796](https://github.com/nickejanssen/arcwright/issues/796)

Copied from the issue on 26 December 2026. The issue owns status; this file owns scope.

## Plain-English Summary
Build the no-code place where a writer creates a story for an Arcwright game, checks it and plays it, then changes it and goes again in minutes. The first use is new Nightcap cases.

## Why This Matters
Nico, 26 December 2026 (D-231). Today a case is a large data file edited by hand, with a terminal command to check it and a restart to see it. No visual creator exists; AW-306 was never started.

## Technical Scope
- Step 0 to step 6 of `docs/superpowers/plans/2026-12-26-story-creator-orchestrator.md`. Each build step gets its own task after Gate 1.
- AW-306 (importer), AW-317 (viewer) and AW-237 (read-only structure view) feed this task. Gate 1 decides which of them still stand.
- Game-neutral in `engine/`; the engine keeps who knows what and the fairness check.

## Human Collaboration Contract
**Interaction profile:** Decision interview and creative collaboration. Step 0 is independent and read-only. Nico clicks a mock-up and chooses the route at Gate 1. Nothing is built before that.

## Acceptance Criteria
- [ ] Step 0 page: how a case is edited today with a measured time, what the best tools do with links, and both routes tried or read up on, as the plan says.
- [ ] Gate 1 answered by Nico and recorded in his words.
- [ ] Nico changes a line in a case and sees it in the game without opening a file or a terminal after the page opens.
- [ ] A whole small case is made in the creator, passes the fairness check and is played by robots.
- [ ] A writer who can't code makes a case from the guide alone (D-129).

## Tests/Verification
- Each build step carries its own tests. Every step is seen working in the real page and the real game.

## Dependencies
- None for step 0.

## Must Not Do
- Do not put case solutions, suspect names or clue wording in git, issues or pictures that leave the PC.
- Do not let AI write the case or decide what happened in a session.
- Do not add a dependency, account or cost without Nico's yes.
