---
id: productroadmap.roadmap.tasks.aw-394-resolve-the-case-1a-build-gaps-found-in-the-as-built-map
namespace: product-roadmap
title: "AW-394: Resolve The Case 1a Build Gaps Found In The As-Built Map"
owner: Nico Janssen
status: draft
review_by: "2027-02-28"
sensitivity: internal
source: authored
x-scope-evidence: none
tags: []
supersedes: []
---

# AW-394: Resolve The Case 1a Build Gaps Found In The As-Built Map

**Milestone / Epic:** M7 / M7-B
**Size:** M
**Product:** Nightcap
**Owner:** Orchestrator tracks; fixes go to the build sessions the redesign names
**GitHub issue:** [#584](https://github.com/nickejanssen/arcwright/issues/584)
**Target date:** Set when the founder approves the case 1a experience flow (AW-390)

## Plain-English Summary

The moment-by-moment map of case 1a as built (PR #579, `docs/design/fun-redesign/case-1a-as-built.md`) found defects, and places where the build does not match the 1a plan. Each one is either fixed or replaced by the case 1a redesign (AW-390). This task makes sure none is lost.

## Why This Matters

The founder's 1 December playtest found case 1a "didnt feel like a game at all" (AW-390, #570). Several findings below are part of why: timers that run on after everyone has answered, a reward that cannot be spent, and no rules shown before a quiz.

## Findings

Verified against the arc file and screens in the as-built map, which gives file and line for each.

1. The round 4 "final race" quiz grants one investigation, but no investigate phase follows, so the reward cannot be spent.
2. Question timers run their full 15 or 20 seconds even when every player has locked an answer.
3. Reveal, accused, verdict and postmortem have no ready control, so they always run to zero.
4. No rules screen before Battle of Wits. Lives, the lowest-scorer help and the reward are never shown.
5. The 1a plan (`docs/design/session-1-variants/1a-agency-race.md`) says 3 rounds, Search and Find in round 2 and 10 seconds a question. The build has 4 rounds, plays Battle of Wits twice and uses 15 or 20 seconds plus a 5-second reveal. There is no rivalry card, no running scoreboard, and the survey lacks the 1a page's two extra questions.
6. Every player's postmortem line is "Thanks for taking the case." (related to AW-327, #389).
7. All five quizzes ask the same 3 invented questions (AW-355, #464, held for the fun bar).

## Technical Scope

None until the founder approves the case 1a experience flow under AW-390. Then each finding goes to the build task the approved flow names, or is closed as replaced.

## Human Collaboration Contract

**Interaction profile:** Independent execution after a decision interview.

**Founder input:** The approved case 1a experience flow (AW-390) decides which findings are fixed and which are replaced.

**Current phase and next gate:** Recorded. Waits for the AW-390 flow approval.

**Review instructions:** Read the findings list on #584 against the as-built map.

**Approval evidence:** None yet.

**Outstanding owner actions:** None until the flow is approved.

## Acceptance Criteria

- Each finding is marked on #584 as fixed (with the pull request), replaced by the approved redesign (with the storyboard or spec section), or dropped with the founder's own words.
- No build starts before the founder approves the case 1a experience flow.
