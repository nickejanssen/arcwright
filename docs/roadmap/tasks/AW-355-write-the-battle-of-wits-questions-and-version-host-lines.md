---
id: productroadmap.roadmap.tasks.aw-355-write-the-battle-of-wits-questions-and-version-host-lines
namespace: product-roadmap
title: "AW-355: Write The Battle Of Wits Questions And The Host Lines For Versions 1a And 1b"
owner: Nico Janssen
status: active
review_by: "2027-02-20"
sensitivity: internal
source: authored
x-scope-evidence: D-146
tags: []
supersedes: []
---

# AW-355: Write The Battle Of Wits Questions And The Host Lines For Versions 1a And 1b

**Milestone / Epic:** M7 / M7-C  
**Size:** M  
**Product:** Nightcap (writing)  
**Owner:** The founder with a writing session  
**Target date:** 2026-11-30, for the 1 December end-to-end test

## Plain-English Summary

Battle of Wits is themed trivia and humorous logic in Vesper's voice, not about the case (D-168), and the Newcomers version (1b) uses easy questions and extra host explanation. Someone has to write the questions and the host's words. Questions written by a person need no approval; questions written by a model would need a prompt, which is a hard rule.

## Why This Matters

- Founder's words, 2 December 2026 (D-168, replacing the mix of trivia and case questions in D-146): "I want it to be fun trivia questions related to the theme (Trivia in the case's world (the era, the setting, crime lore), written in Vesper's voice, like Trivia Murder Party's mix of trivia and theme.) The questions should be intriguing, humorous, fascinating, and exciting. Logic and deduction based questions at a 5ht grade level can be included to, but must be themed and humorous as well."
- Version sheets: `docs/design/session-1-variants/1a-agency-race.md` and `1b-newcomers.md`.
- Questions are not about the case (D-168), so none can give away the solution.

## Technical Scope

- Question banks written by a person: easy trivia, mixed trivia, and logic and mental math (for 1a, 1b and, logic only, 1d), large enough that no question repeats in a playthrough.
- Themed questions for case 1 and case 2: trivia from the case's world (era, setting, crime lore) and logic and deduction at about a 5th-grade level, all humorous and in Vesper's voice (D-168). None is about the case itself.
- Agency host lines for 1a (a wrapper, AW-319) and plain-words explanation lines for 1b (one per phase kind).
- No prompt, model call or new dependency. A model-written bank would be a separate approval.

## Human Collaboration Contract

**Interaction profile:** Creative collaboration. The founder chooses the tone and approves samples before the full banks are written (`docs/conventions/human-collaboration.md`, low-cost intermediate artifacts).

**Required founder inputs:** the tone for the agency host lines; a sample of ten questions per bank to react to.

**Current phase and next gate:** filed; next gate is the sample.

**Outstanding owner actions:** the founder reacts to the samples.

## Acceptance Criteria

- [ ] Sample questions and sample host lines are shown to the founder and he has approved or changed them.
- [ ] Banks are written and load in the Battle of Wits package (AW-337).
- [ ] Case questions for both cases pass a "gives away nothing" check recorded on the issue.
- [ ] The 1a and 1b host lines exist as written text.

## Tests/Verification

- The banks load and validate in the package loader; the "gives away nothing" check is recorded on the issue.

## Dependencies

- AW-337 (Battle of Wits package), AW-305 (case 1), AW-319 (agency framing), and case 2 (AW-346 plan).
