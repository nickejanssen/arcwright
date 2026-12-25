---
id: productroadmap.product.nightcap-status
namespace: product-roadmap
title: "Nightcap: Where Things Stand"
owner: Nico Janssen
status: active
review_by: "2027-01-24"
sensitivity: internal
source: authored
tags: []
supersedes: []
---

> Current version: v3.0
> Last updated: 2026-12-24
> Status: Current
> Canonical path: docs/product/nightcap-status.md

# Nightcap: Where Things Stand

Start here for "where are we on Nightcap?". For the engine and the company phases, read [Arcwright: Where Things Stand](arcwright-status.md). This page summarises and links; it decides nothing. The game design lives in `docs/gdd/nightcap/`. Earlier plans on this page are in git history (v2.3, 28 November 2026).

## In one paragraph

Case 1, version 1a, plays start to finish for two to four players on a TV and phones. The founder has played it and it is not yet proven fun. The next steps are one full rehearsal, the founder's own play of the mini-games, fixes, then friends (D-204, D-205). The December target dates (D-149) have passed and no new dates are recorded.

## What is built and what is not

| Thing | State on 24 December 2026 | Owning record |
| --- | --- | --- |
| Case 1, version 1a | Built, start to survey, two to four players | `docs/design/fun-redesign/evening-design-build-plan.md` |
| Mini-games: Search and Find, Alibi Hour, Lock Race, Battle of Wits | Built. The founder's comparison play is still to come | D-204 |
| Versions 1b to 1e | Designed, not built | D-148; `docs/design/session-1-variants/README.md` |
| Case 2 | Not started. The founder writes it | D-153 |
| Voices after the tutorial | Not recorded. Saved for the end by the founder's choice | #697, #698 |
| Final writing pass | Unfinished | #635 |
| Story and ending screens on the TV | Working, still bare | #748 |
| Leverage and Case Board | In the GDD, not in this version | `docs/gdd/nightcap/` |
| Counterintel | Not before session 3 | `docs/gdd/nightcap/` |

## What has been played

| Date | Who | Result |
| --- | --- | --- |
| Before the rebuild | Three people, online paper test v2.2 | Fun 3, 3, 3 of 5. Detective feeling 2, 2, 3 |
| 1 December 2026 | Founder and one player | Not fun. Led to the whole-game redesign (AW-390) |
| 4 December 2026 | Founder, prototype | Right direction ([notes](../design/fun-redesign/playtest-2026-12-04.md)) |
| 6 December 2026 | Founder and one friend | Unclear in places ([notes](../design/fun-redesign/playtest-2026-12-06.md)) |
| 14 to 15 December 2026 | AI rehearsal | No-go but close ([report card](../design/fun-redesign/report-card-2026-12-15.md)) |
| 15 December 2026 | Founder | Felt "bolted together" (#693). Led to the whole-evening design |
| 24 December 2026 | Simulated players on the merged build | Evenings finish. Not evidence of fun. Sound, real phones and a real TV were not checked |

## What happens next

The approved order, from "After the layers" in the [build plan](../design/fun-redesign/evening-design-build-plan.md):

1. One AI rehearsal on main (D-205): sound listened to, real phones and the QR code, reading from 3 m, three or more players, a mini-game tie, two games in a row, Cancel mini-game and an engine restart.
2. The founder's comparison play of the mini-games (D-204).
3. Fixes for what both find.
4. The friend playtest.

The working list is #700. After friends come session 2 (a second case written in a story tool, D-117) and session 3 (friends play without the founder, which needs hosting, AW-269).

## How we will know it worked

The bar for the friend playtest, reused from the bar the founder approved on 2026-09-28 ([v3.0 analysis plan](../gdd/nightcap/02-validation/99-paper-test-02-v3.0-analysis-plan.md)):

| Question | Bar |
| --- | --- |
| Did they enjoy it? | Median fun at least 4 of 5 |
| Did they feel like detectives? | Median detective feeling at least 4 of 5 |
| Would they play again? (D-116) | At least half answer yes, and note whether anyone asks unprompted |
| Did it finish? | At least three in four reach the end, inside 60 minutes |
| Did they know what to do? | How often the founder had to explain a rule; where players stalled |

A scheduled session is not a passed session. If fun or detective feeling scores below 3, the next step is the core loop, not more features.

Three kinds of evidence, not interchangeable:

| Who plays | What it can show | What it cannot |
| --- | --- | --- |
| The founder | Pacing, taste, broken moments | Whether it is fun for others |
| Friends | The bar above | Horizon 1 use proof, or the GDD's Gate 1, which both exclude them |
| New players who are not close friends or family | Gate 1 and use proof | Nothing useful if obvious problems remain |

**Gate 1, the GDD's fun gate, is not passed.** Its rules were written for the paper test. Whether the rebuilt game must pass the same gate is not decided.

## Paused: the online paper test

Paper Test #2 is paused (D-111). v3.0 and v3.1 stay online exactly as they are, unlisted. No testers were invited and no outside results exist. Restarting it needs a new decision.

## The tooling freeze

AI helper and knowledge-base work was limited to break-fixes (D-110) until the rebuilt game's first TV session (D-111), with an exception for the toolkit (D-159). No decision row records the freeze ending. On 24 December 2026 the founder asked for the knowledge base to be fixed whenever a gap is found, which agrees with D-199.
