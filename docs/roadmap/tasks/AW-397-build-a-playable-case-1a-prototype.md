---
id: productroadmap.roadmap.tasks.aw-397-build-a-playable-case-1a-prototype
namespace: product-roadmap
title: "AW-397: Build A Playable Case 1a Prototype"
owner: Nico Janssen
status: draft
review_by: "2027-02-28"
sensitivity: internal
source: authored
x-scope-evidence: "D-175"
tags: []
supersedes: []
---

# AW-397: Build A Playable Case 1a Prototype

**Milestone / Epic:** M7 / M7-B
**Size:** L (inferred)
**Product:** Nightcap
**Owner:** A plan session (Opus), then a build session after the founder approves the plan
**GitHub issue:** [#600](https://github.com/nickejanssen/arcwright/issues/600)
**Target date:** Set when the plan is approved

## Plain-English Summary

Turn the case 1a storyboard (PR #593) into a real, throwaway game the founder can play on a TV and real phones over home Wi-Fi. It lives outside the engine so it is fast and cheap to change. What it proves shapes the real build.

## Why This Matters

On 3 December 2026 the founder said the storyboard is "a lot better and getting closer to my vision" but that "it would be helpful to actually be able to playtest this". Asked how, he chose "Playable prototype first" (D-175). Gameplay comes before polishing art, animation and writing (D-174).

## Technical Scope

The plan decides the stack and location. It must cover rooms and joining by code, TV and phone screens, the round loop (scene, investigation with two looks, interrogation by picked questions, mini-game, hand-back), the four mini-games (Battle of Wits, Search and Find, Alibi Hour, Lock Picking), Last Call, The Truth and Verdict, the postmortem and the survey. The Lido's content is loaded locally and its solution never enters the repository (D-153). No new dependency, deploy or spend without the founder's yes; deploys are off (#554). Decisions to respect: D-163 and D-167 to D-175.

## Human Collaboration Contract

**Interaction profile:** Independent execution after plan approval, then a facilitated playtest.

**Founder input:** Plan approval, then his playtest and verdict.

**Current phase and next gate:** Recorded. A plan session writes the plan and stops for his approval.

**Review instructions:** Read the plan's stack, file list, what is scripted versus live, and how the solution stays out of the repository.

**Approval evidence:** D-175 chooses this path. The plan is not yet approved.

**Outstanding owner actions:** Approve or change the plan.

## Acceptance Criteria

- The founder plays a full case 1a with at least one other person on a TV and phones.
- He reports what works and what does not, in his own words, recorded on #600 and #570.
