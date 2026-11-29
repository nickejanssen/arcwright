---
id: productroadmap.roadmap.tasks.aw-389-make-battle-of-wits-fun-to-play
namespace: product-roadmap
title: "AW-389: Make Battle Of Wits Fun To Play"
owner: Nico Janssen
status: draft
review_by: "2027-02-28"
sensitivity: internal
source: authored
x-scope-evidence: none
tags: []
supersedes: []
---

# AW-389: Make Battle Of Wits Fun To Play

**Milestone / Epic:** M7 / M7-C
**Size:** L
**Product:** Nightcap (mini-game)
**Owner:** One design session with the founder, then build sessions
**GitHub issue:** [#565](https://github.com/nickejanssen/arcwright/issues/565)
**Target date:** Before the 5 December beta

## Plain-English Summary

The founder played Battle of Wits through the toolkit on 29 November and found it not fun. It is a question and a timer with nothing around it. The fix is a redesign at the cause, not small patches: what the player sees, hears and does, and why it is exciting.

## Founder's words (29 November 2026)

> "FYI the game sucks so far from tetsing"

> "Questions are boring and not answerable, the UI sucks, the ux sucks, the gameplay is confusing, the visuals are non-existent (even placeholders) the overall cinema is non-existent (even placeholders), it is uninspired, its boring, and it just seems like a question is in front of me, a timer is there, and theres no content, no immersion, and no excitement."

## What is wrong, as listed

1. Questions are boring and some cannot be answered.
2. Screens look bad (UI) and are hard to use (UX).
3. How to play is confusing.
4. No visuals, not even placeholders.
5. No cinema (staged moments, sound, host), not even placeholders. D-070 says story moments are staged audiovisual sequences.
6. No content, immersion or excitement around the question and timer.

## Related work

- AW-355 (#464): the question bank and host lines. Point 1 overlaps; the new design decides what a good question is before more are written.
- AW-332 (#435): the round screens, including the mini-game screen.
- AW-337 (#395): mini-game mechanics for a playthrough.
- Toolkit M2 (AW-380, #552): lets the founder change questions and timing and replay in minutes. It does not fix the design.
- `docs/design/nightcap-art-direction.md`, `docs/design/the-host.md`, `docs/design/moodboards/`.

## Technical Scope

1. Design first, with the founder (creative collaboration): what one round feels like from join to result, shown as a cheap storyboard or clickable mock with placeholder art and sound before any build.
2. Then build: screens, staging, placeholder visuals and sound, a clear how-to-play moment, and questions that meet the new bar.
3. Rules stay in the engine; screens only render and submit (ADR 0018). No game names in shared engine code.

## Human Collaboration Contract

**Interaction profile:** Creative collaboration, then independent execution, then facilitated live operation (the founder's replay).

**Founder input:** what "fun" looks like for this game; approval of the storyboard or mock; replay notes.

**Current phase and next gate:** not started. Next gate: the founder agrees to start the design session.

**Review instructions:** each artifact comes with what it shows, what is fixed and what is open.

**Approval evidence:** none yet.

**Outstanding owner actions:** start the design session; review the storyboard; replay the rebuilt game.

## Acceptance Criteria

- [ ] Each of the six points above has a design answer the founder approved.
- [ ] Every question in the bank is answerable from what the player sees.
- [ ] A first-time player knows what to do without being told.
- [ ] Placeholder visuals and sound exist for every stage of a round.
- [ ] The founder replays it on a TV and phones and says it is fun, in his own words.

## Tests/Verification

- Tests for any rules change; screen tests for each stage.
- The founder's replay.
