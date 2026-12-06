---
id: productroadmap.roadmap.tasks.aw-410-phone-help-the-map-and-sharing-taught
namespace: product-roadmap
title: "AW-410: Phone Help, The Map And Sharing Taught"
owner: Nico Janssen
status: draft
review_by: "2027-03-06"
sensitivity: internal
source: authored
x-scope-evidence: "D-189, AW-405"
tags: []
supersedes: []
---

# AW-410: Phone Help, The Map And Sharing Taught

**Milestone / Epic:** M7 / M7-B
**Size:** M (inferred)
**Product:** Nightcap
**Owner:** Orchestrator
**Parent:** AW-405 ([#627](https://github.com/nickejanssen/arcwright/issues/627))
**GitHub issue:** [#633](https://github.com/nickejanssen/arcwright/issues/633)
**Depends on:** AW-408

## Plain-English Summary

From the 6 December 2026 friend playtest (`docs/design/fun-redesign/playtest-2026-12-06.md`). Players asked: "What is this map im looking at?", "Why does the map change layout? Is it a different area? Why are there different names? What do the names mean?", "Why are there symbols on some areas of the map? What do they symbols mean?", "Why is it so hard to read the shared clues?", "Why are there so many different things to click on my phone?", "What does it mean share with everybody?", "Why would I share a clue with everyone?" and "Oh! I can use sharing with everyone to throw people of the track! Thats so cool!". The founder: "The phone ui/ux should be better organized and maybe have some tooltips, popup instructions, etc. to explain the different components."

## Technical Scope

Organise the phone so fewer things compete at once. Add first-use help (tooltips or pop-ups) for each part: sleuths, the map, its symbols, Show everyone, the notebook. Make the map self-explaining: say what it is, explain or stop the layout and name changes between rounds, and add a legend for the symbols. Make shared clues on the TV and phones easy to read. Teach Show everyone as a tactic: it can help the table or throw people off.

## Human Collaboration Contract

**Interaction profile:** Independent execution for the build; show the founder a mock-up of the reorganised phone before building (cheap artifact first).

**Approval evidence:** The founder's 6 December 2026 playtest feedback and D-189. The plan, each script or mock-up, and the final result are separate approvals.

## Acceptance Criteria

- Every player question about the map, symbols, shared clues and sharing has an answer on screen.
- The phone shows fewer controls at once than today, and the founder approves the mock-up.
- Shared clues read from the sofa.
- One live run at a narrow phone size and on the TV.
