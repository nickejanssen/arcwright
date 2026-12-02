---
id: productroadmap.roadmap.tasks.aw-393-review-and-approve-the-staged-story-moments-spec
namespace: product-roadmap
title: "AW-393: Review And Approve The Staged Story Moments Spec"
owner: Nico Janssen
status: draft
review_by: "2027-02-28"
sensitivity: internal
source: authored
x-scope-evidence: none
tags: []
supersedes: []
---

# AW-393: Review And Approve The Staged Story Moments Spec

**Milestone / Epic:** M7 / M7-C
**Size:** S
**Product:** Shared
**Owner:** The founder (review, answers, approval), with the orchestrator recording the answers
**GitHub issue:** [#581](https://github.com/nickejanssen/arcwright/issues/581). Parent: AW-390 ([#570](https://github.com/nickejanssen/arcwright/issues/570))
**Target date:** Before the slice 1 plan; ideally alongside the AW-390 design session

## Plain-English Summary

Spec 0098 (`docs/specs/0098-staged-story-moments.md`, draft) describes how a story moment plays on the TV as a short show: a picture or animation, sound, the host's line landing on time, a pause, the lights dropping. It covers how a moment is written down, how the TV plays it, what the phones show, reconnect, how you change and replay a moment in minutes, and how every asset records its source and licence. This task is your review: answer its eight questions and approve it or say what to change.

## Why This Matters

On 1 December 2026 the case 1a playtest "didnt feel like a game at all" (AW-390, #570): no visible story, timer after timer. D-070 (July 2026) already says story moments are staged sequences of animation and audio, and D-090 makes the interrogation catch a presentation quality gate. Today there are no image or sound files and no way to stage a moment on the TV (verified, spec 0098, "What the code does today"). Every version of the case 1a redesign needs this.

## Technical Scope

Documents only. No code.

1. Founder reads spec 0098 (sections named in its "What you are reviewing").
2. Founder answers Q1 to Q8 and the D-139 decision 8 confirmation.
3. The orchestrator records the answers in `docs/product/decisions-log.csv` and in the spec, and sets the spec's status if approved.
4. If approved, the orchestrator files the slice 1 build task (one staged moment on case 1a) with its plan gate.

## Human Collaboration Contract

**Interaction profile:** Decision interview.

**Required founder inputs:** answers to Q1 to Q8; "approve 0098" or the changes wanted.

**Current phase and next gate:** spec drafted. Next gate: founder review.

**Intermediate artifacts and review instructions:** the spec's "Your steps" section has click-level steps. Each question has a recommendation; "agree" is a valid answer.

**Approval evidence:** none yet. Approval of this spec does not approve slice 1's plan, any new dependency, or any engine change; each needs its own yes.

**Outstanding owner actions:** read the spec and answer.

## Acceptance Criteria

- [ ] Every open question in spec 0098 has a recorded founder answer (decisions log entry with his words).
- [ ] The spec is marked approved, or a revised draft is opened with the changes he asked for.
- [ ] If approved, a slice 1 build task and issue exist with the plan gate and the hard rules named.

## Tests/Verification

- `python scripts/roadmap_status.py --task AW-393` shows the task.
- The decisions log has the new entries; `node team-ai/runtime/dist/cli.js validate-kb --instance team-ai` passes.

## Dependencies

- AW-390 (#570), the case 1a redesign. The design session may change which moment comes first (Q1); the format does not depend on it.

## Must Not Do

- Do not build anything under this task.
- Do not treat silence or review activity as approval.
- Do not put case story text or solutions in the issue, pull request or commit messages (D-153).
