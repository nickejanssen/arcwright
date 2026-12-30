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

> Current version: v3.3
> Last updated: 2026-12-29
> Status: Current
> Canonical path: docs/product/nightcap-status.md

# Nightcap: Where Things Stand

Start here for "where are we on Nightcap?". For the engine and the company phases, read [Arcwright: Where Things Stand](arcwright-status.md). This page summarises and links; it decides nothing. The game design lives in `docs/gdd/nightcap/`. Earlier plans on this page are in git history (v2.3, 28 November 2026).

## In one paragraph

Case 1, version 1a, plays start to finish for two to four players on a TV and phones. The founder has played it and it is not yet proven fun. The next steps are one full rehearsal, the founder's own play of the mini-games, fixes, then friends (D-204, D-205). The December target dates (D-149) have passed and no new dates are recorded.

## What Nightcap promises, and who it is for

- **The product promise to players:** "A cinematic competitive murder mystery where everyone gets to be the detective" (`docs/gdd/nightcap/00-governance/00-decision-ledger.md`).
- **What comes first:** a striking story, then Mario Party-style variety in the mini-games. It is like Jackbox, but deeper (D-093).
- **The key feature is the whole evening:** watch, hunt, think, play and react, then prove your case. Questioning suspects is one part of investigating (D-169). AI interrogation is not the key feature or the value proposition: the founder said so on 29 December 2026, and case 1a starts with lines written by people (D-170).
- **The first customer, and what they pay:** the host of a game night pays per session. The working price is above the roughly $30 a mystery kit costs (D-057). It is not yet tested.
- **What comes after the first version:** a night that remembers the group (D-051, D-055).

## What is built and what is not

| Thing | State on 25 December 2026 | Owning record |
| --- | --- | --- |
| Case 1, version 1a | Built, start to survey, two to four players | `docs/design/fun-redesign/evening-design-build-plan.md` |
| Mini-games: Search and Find, Alibi Hour, Lock Race, Battle of Wits | Built. The founder's comparison play is still to come | D-204 |
| Versions 1b to 1e | Designed, not built | D-148; `docs/design/session-1-variants/README.md` |
| Case 2 | Not started. The founder writes it | D-153 |
| Voices after the tutorial | Not recorded. Saved for the end by the founder's choice | #697, #698 |
| Final writing pass | Unfinished | #635 |
| Story and ending screens on the TV | Readable on any TV, with the pictures that exist. The ending still needs staging, art and voice | #748 |
| The TV during searches and Last Call | The Map: agents walk, searched rooms light up, and in Last Call the lights go out room by room. Seen in a full live evening with pretend phones on 25 December, not yet on a real TV | D-225, #772 |
| Picking evidence at Last Call | Grouped by where each find came from, starred first, the chosen find read in full. Not yet timed with a person | #678, #772 |
| Leverage and Case Board | In the GDD, not built. On the "if it fits" list below | This page, session 1 scope |
| Counterintel | Not built. Not before session 3 | This page, session 1 scope |

## What session 1 contains

The approved scope, carried over from v2.3. Where a later decision changed a detail, the decision wins: the mini-game lineup is D-204 and the order of work is D-205.

**Must have**

- Join with a room code, two to four players.
- Opening: who you are and why you are here.
- Three beats. Each beat is one round (D-113): watch a scene, investigate, review your notes, play one or more mini-games up to a cap set per round (D-136), skinned to the story when that is natural and openly a game when not (D-143), see the story react. No mini-game mechanic repeats in a playthrough; an investigation can also lead one player into a solo mini-game (D-136).
- Session 1 is played as five playthrough versions, each for a kind of player (D-148): 1a Agency race (the core, needed for the 1 December test), 1b Newcomers, 1c Story and intrigue, 1d Deduction and puzzles, 1e Variety. The two planned groups both play 1b on case 1, then 1a on case 2 (D-150). Slipped work drops versions, never the dates (D-149). Sheets: `docs/design/session-1-variants/`.
- Six investigations per player across the game. Review is free.
- A simple notebook: a list of what you personally found.
- Last Call with a countdown and a private lock.
- Final theory: fill a short written account of what happened with pieces you found yourself, and pin one proof; the winner's proof is shown on the TV at the Verdict (D-138).
- The accused reveal, the Truth, the Verdict, and a short Postmortem.
- The host's lines are written by a person and shown as text.
- A debrief survey, and a record of what happened in play (D-115).

**If it fits, in this order**

1. A voice for the host.
2. Living suspect cards.
3. Leverage, earned only, capped at 2.
4. A feed of what rivals are doing.
5. Motion on the TV.
6. Case Board.
7. Difficulty settings.
8. Reading and changing the story graphically in the adopted story tool, plus a viewer for what that tool cannot show (AW-306, AW-317).
9. Friends' recorded voices for characters (AW-320). Only after everything above and every must-have is done; first to cut. Recorded lines, no voice cloning.

**Stretch, in the writing lane.** The detective agency framing: the players are a dysfunctional private investigations agency whose members compete to solve each mystery first (AW-319). It is writing, not build work, so it takes no place in the order above. The founder made it a condition of approving spec 0092 that the thin version includes it as a stretch goal (D-123). Whether it replaces the approved invitation framing is still his choice inside AW-319.

**Not before session 3:** Counterintel, five or more players, cloud hosting.

## What has been played

| Date | Who | Result |
| --- | --- | --- |
| Before the rebuild | Three people, online paper test v2.2 | Fun 3, 3, 3 of 5. Detective feeling 2, 2, 3 |
| 1 December 2026 | Founder and one player | Not fun. Led to the whole-game redesign (AW-390) |
| 4 December 2026 | Founder, prototype | Right direction ([notes](../design/fun-redesign/playtest-2026-12-04.md)) |
| 6 December 2026 | Founder and one friend | Unclear in places ([notes](../design/fun-redesign/playtest-2026-12-06.md)) |
| 14 to 15 December 2026 | AI rehearsal | No-go but close ([report card](../design/fun-redesign/report-card-2026-12-15.md)) |
| 15 December 2026 | Founder | Felt "bolted together" (#693). Led to the whole-evening design |
| 24 December 2026 | AI, two evenings with a TV browser and four phone-sized browsers, plus simulated players | Evenings finish. Found cut-off mini-games, freezing screens and a crash when two players solve the case. The freezing (#745) and the crash (#757) are fixed; the open ones are in #700 section 7. Sound, real phones and a real TV were not checked. Not evidence of fun |
| 24 December 2026, late | AI, two evenings in browsers with two seats, one solved and one not | No screen crashed. TV text, briefing and endings fixed (#773, #775). One tap was lost when the host pressed Move on (#772). Not evidence of fun |

## What happens next

Every remaining job, ranked, with a brief for each: [world-class work list](../superpowers/plans/2026-12-25-world-class-work-list.md).

The approved order, from "After the layers" in the [build plan](../design/fun-redesign/evening-design-build-plan.md):

1. One AI rehearsal on main (D-205): sound listened to, real phones and the QR code, reading from 3 m, three or more players, a mini-game tie, two games in a row, Cancel mini-game and an engine restart.
2. The founder's comparison play of the mini-games (D-204).
3. Fixes for what both find.
4. The friend playtest.

**Before friends play,** D-194 also requires AW-406 to AW-412 to be complete. On 29 December 2026 five were still open on GitHub: AW-406 (#628), AW-409 (#632), AW-410 (#633), AW-411 (#634) and AW-412 (#635). Some of that work is merged and waits for a live check. Only the founder can change this.

The working list is #700. After friends come session 2 (a second case written in a story tool, D-117) and session 3 (friends play without the founder, which needs hosting, AW-269).

## How we will know it worked

The bar for the friend playtest, reused from the bar the founder approved on 2026-09-28 ([v3.0 analysis plan](../gdd/nightcap/02-validation/99-paper-test-02-v3.0-analysis-plan.md)):

| Question | Bar |
| --- | --- |
| Did they enjoy it? | Median fun at least 4 of 5 |
| Did they feel like detectives? | Median detective feeling at least 4 of 5 |
| Would they play again? (D-116) | At least half answer yes, and note whether anyone asks unprompted |
| Did it finish? | At least three in four reach the end. The 60-minute limit is the founder's, from the [case 1 method log](../design/authoring/case-method-logs/001-the-lido.md) |
| Did they know what to do? | How often the founder had to explain a rule; where players stalled |

A scheduled session is not a passed session. If fun or detective feeling scores below 3, the next step is the core loop, not more features.

Three kinds of evidence, not interchangeable:

| Who plays | What it can show | What it cannot |
| --- | --- | --- |
| The founder | Pacing, taste, broken moments | Whether it is fun for others |
| Friends | The bar above | Horizon 1 use proof, or the GDD's Gate 1, which both exclude them |
| New players who are not close friends or family | Gate 1 and use proof | Nothing useful if obvious problems remain |

**Gate 1, the GDD's fun gate, is not passed.** Its rules were written for the paper test. Whether the rebuilt game must pass the same gate is not decided.

## If work runs short

Drop versions, never the dates: cut 1e, then 1d, then 1c (D-149; `docs/design/session-1-variants/README.md`). The December dates have passed, so new dates need the founder. The earlier build-day cut order was for work that is now built, and is in git history.

## Paused: the online paper test

Paper Test #2 is paused (D-111). v3.0 and v3.1 stay online exactly as they are, unlisted. No testers were invited and no outside results exist. Restarting it needs a new decision.

## The tooling freeze

AI helper and knowledge-base work was limited to break-fixes (D-110) until the rebuilt game's first TV session (D-111), with exceptions for knowledge-base search (D-131), moving the harness into this repository (D-132) and the toolkit (D-159). No decision row records the freeze ending. On 24 December 2026 the founder asked for the knowledge base to be fixed whenever a gap is found, which agrees with D-199 (his words are on #351).
