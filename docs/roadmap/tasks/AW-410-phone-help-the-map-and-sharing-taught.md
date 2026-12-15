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

**The map needs a real redesign, not just labels.** The founder, later on 6 December: "the map was better, but still not intuitive and needs the design, art, and aesthetic upleveled for it to be usable." The M2 site plan (plain shapes on a plain ground) improved on the old list, but it must now read at a glance as a place, with art and a look that fit the case's setting and the D-176 art direction. Start with a low-cost mock-up of the redesigned map (two or three directions) for his approval before building. The M2 layout rules still hold: A7, shapes that never overlap, names never cut off, the same layout on phone and TV.

Organise the phone so fewer things compete at once. Add first-use help (tooltips or pop-ups) for each part: sleuths, the map, its symbols, Show everyone, the notebook. Make the map self-explaining: say what it is, explain or stop the layout and name changes between rounds, and add a legend for the symbols. Make shared clues on the TV and phones easy to read. Teach Show everyone as a tactic: it can help the table or throw people off.

## Human Collaboration Contract

**Interaction profile:** Independent execution for the build; show the founder a mock-up of the reorganised phone before building (cheap artifact first).

**Approval evidence:** The founder's 6 December 2026 playtest feedback and D-189. The plan, each script or mock-up, and the final result are separate approvals.

## Acceptance Criteria

- The founder approves a redesigned map (design, art and look) from the mock-up, and finds it intuitive when he plays it.
- Every player question about the map, symbols, shared clues and sharing has an answer on screen.
- The phone shows fewer controls at once than today, and the founder approves the mock-up.
- Shared clues read from the sofa.
- One live run at a narrow phone size and on the TV.

## Approval Record

- **13 December 2026, phone layout and help screens:** the founder approved the phone help screens as built in [PR #650](https://github.com/nickejanssen/arcwright/pull/650), including the one menu that folds together the place list, people and briefs. The approval is of the built screens, not of an earlier mock-up. Recorded in [this PR comment](https://github.com/nickejanssen/arcwright/pull/650#issuecomment-7675364250).
- **Still open:** the map artwork (design, art and look) needs its own approval on [#633](https://github.com/nickejanssen/arcwright/issues/633).

## Status audit (15 December 2026)

**Group: Real build work left.** Checked against `origin/main` 4d1e1bfb; criterion-by-criterion evidence is on [#633](https://github.com/nickejanssen/arcwright/issues/633).

Phone help built (#650). The map redesign is not built, the founder's mock-up approval is not recorded, and the narrow-phone and TV run is not recorded.
