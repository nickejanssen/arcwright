---
id: productroadmap.roadmap.tasks.aw-376-battle-of-wits-plays-until-there-is-a-winner
namespace: product-roadmap
title: "AW-376: Battle Of Wits Plays Until There Is A Winner"
owner: Nico Janssen
status: active
review_by: "2027-02-28"
sensitivity: internal
source: authored
x-scope-evidence: D-163
tags: []
supersedes: []
---

# AW-376: Battle Of Wits Plays Until There Is A Winner

**Milestone / Epic:** M7 / M7-C
**Size:** M
**Product:** Nightcap (mini-game)
**Owner:** One build session
**GitHub issue:** [#536](https://github.com/nickejanssen/arcwright/issues/536)
**Target date:** 2026-11-30, for the 1 December test

## Plain-English Summary

The quiz plays until there is a winner, with a fixed time per question and knockouts. A stuck quiz is caught after twice the question's answer time instead of by a fixed part length.

## Why This Matters

- Founder, 28 November 2026: "if its because of an error, then it is 2x the time given to a question e.g. if every question is 15 sec then for 30 sec. If the quiz doesnt complete, then something is wrong."
- Founder, 28 November 2026: "The game should go on until there is a winner ... Questions have fixed lengths for people to answer. e.g. 10 or 15 seconds to answe the question if they answer too many wrong they are out of the race"
- Plan approved on issue #536 ("Approved").
- Behaviour contract: [ADR 0027](../../decisions/0027-timed-mini-games-end-by-their-own-rules-and-a-stall-backstop.md).

## Technical Scope

Two pull requests, as set out in the approved plan on issue #536.

1. Stall backstop in the engine (game-agnostic), a 600-second last-resort cap and a held result in the 1a story, and a screen message for a stuck game.
2. Two lives, knockouts, a 15-question limit, no repeated questions across quizzes, new screens and live-package checks.

## Acceptance Criteria

- [ ] A step unchanged for twice its answer time cancels the run and the screens say so.
- [ ] The 1a story cannot cut off a healthy quiz, and shows the result for 10 seconds.
- [ ] The quiz ends when one player is left, with the tie rules in the approved plan.
- [ ] A new quiz starts with questions not yet asked.
- [ ] Tests cover each rule.

## Tests/Verification

- `ruff`, `mypy`, `make test`, dashboard typecheck, test and build.
- A play of the Wi-Fi room. A play on real phones is the founder's.
