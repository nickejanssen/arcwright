---
id: productroadmap.roadmap.tasks.aw-390-make-case-1a-feel-like-a-game
namespace: product-roadmap
title: "AW-390: Make Case 1a Feel Like A Game"
owner: Nico Janssen
status: draft
review_by: "2027-02-28"
sensitivity: internal
source: authored
x-scope-evidence: none
tags: []
supersedes: []
---

# AW-390: Make Case 1a Feel Like A Game

**Milestone / Epic:** M7 / M7-C
**Size:** L
**Product:** Nightcap
**Owner:** The next orchestrator, with the founder in design sessions
**GitHub issue:** [#570](https://github.com/nickejanssen/arcwright/issues/570)
**Target date:** Re-planned with the founder (the 5 and 15 December targets are at risk)

## Plain-English Summary

The founder and one other player played case 1a on 1 December. It did not feel like a game: no visible story, timer after timer, no understanding of what to do, a boring quiz, and screens, art and writing that read as generic AI output. This task redesigns the whole experience (story, pacing and mini-games) before more is built. AW-389 (Battle of Wits) is one part of it.

## Founder's words (1 December 2026)

> "the whole game, story pacing and mini-games."

> "I can tell you now that the game is better, but very far off from being fun"

> "My experience so far is that we are no where near even the bar of entertainment value of jackbox games such as murder mystery trivia. I playtested case 1a and my immediate feedback and the other player was:
> * Where is the story unfolding? It just seems like random actions are being thrown at us.
> * It felt like there was just timer after time propelling us forward with no understanding of what to do.
> * The Bettle of Wits mini gmae was boring and the timers and pacing should be like murder myster trivia party. Not like what wer played.
> * Overall it felt disjointed.
> * The UI, art, style, and writing felt like AI slop.
> * It didnt feel like a game at all."

On assets: "I worry we dont have the appropriate AI resources for art generation. I will also throw out that their are open source packs, art, characters, settings, animations, etc. that we could use."

## Findings, as a list

1. The story is not visible: players do not see it unfold.
2. Pacing is timer-driven, with no explanation of what to do next.
3. Battle of Wits is boring. The benchmark for pacing and energy is a commercial party murder-trivia game; use it as a bar to beat, never as something to copy (no names, characters, art, music or rounds taken from it).
4. The experience feels disjointed: rounds do not connect.
5. UI, art, style and writing feel generic, like unedited AI output.
6. It does not feel like a game.

## What exists today (verified 1 December, main `a0a644c`)

- Written direction: 12 mood boards, 15 line libraries, an art direction document, the host design.
- No image, sound or video files in the game or screen folders.
- No tool to stage a story moment as sound, image, text and timing (D-070).

## Technical Scope

1. **Fun gap session with the founder:** play case 1a again together, mark the moments that should excite, and say what each needs (story beat, host line, visual, sound, player action, timing).
2. **Experience design before build:** one flow for case 1a from arrival to reveal, showing where the story appears, how each round is explained, and what the pacing feels like. A cheap storyboard or clickable mock; the founder approves it.
3. **Asset plan, founder picks:** open-source and freely licensed packs (art, characters, settings, animation, sound) first, with source and licence recorded through the toolkit's asset records; AI generation only if the founder approves a budget and a provider; hiring later.
4. **Writing pass:** host and story lines written to the line libraries and approved by the founder, replacing generic text.
5. **Then build**, using the toolkit so the founder can change and replay in minutes. Mini-games follow AW-389.

## Human Collaboration Contract

**Interaction profile:** Creative collaboration, then independent execution, then facilitated live operation (replays).

**Founder input:** the fun-gap list, approval of the flow and storyboard, the asset choice, the writing, replay verdicts.

**Current phase and next gate:** not started. Next gate: the fun gap session.

**Review instructions:** every artifact says what it shows, what is fixed and what is open.

**Approval evidence:** none yet.

**Outstanding owner actions:** run the fun gap session; pick the asset route.

## Acceptance Criteria

- [ ] Each of the six findings has a design answer the founder approved.
- [ ] Every asset used has a recorded source and licence.
- [ ] Two players who have not seen it play case 1a and can say what the story was and what to do at each step.
- [ ] The founder plays it and says, in his own words, that it feels like a game and is fun.

## Tests/Verification

- Tests for rule changes; screen tests for each stage.
- Founder replays with at least one other player.

## Status audit (15 December 2026)

**Group: Waiting on the founder and live playtests.** Checked against `origin/main` 4d1e1bfb; criterion-by-criterion evidence is on [#570](https://github.com/nickejanssen/arcwright/issues/570).

Two criteria have no evidence: other players can say what the story was, and the founder says in his own words that it is fun. Children open: AW-399, AW-405 and its children, AW-414, AW-415, #658.
