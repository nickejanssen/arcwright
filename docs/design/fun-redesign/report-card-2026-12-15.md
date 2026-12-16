---
id: playtestops.design.report-card-2026-12-15
namespace: playtest-ops
title: Nightcap Case 1a Rehearsal Report Card, 15 December 2026
owner: Nico Janssen
status: draft
review_by: "2027-01-15"
sensitivity: internal
source: authored
x-scope-evidence: none
tags: [nightcap, case-1a, playtest, rehearsal, report-card]
supersedes: []
---

# Nightcap case 1a rehearsal report card, 15 December 2026

> Status: Complete. The blind comparison was filled in on 16 December from the founder's list (#693).
> Plan: [test plan and report card](../../roadmap/operations/nightcap-test-plan-and-report-card.md). Task: [#673].
> No case answers, suspect names, clue wording or private phone text (D-153). Screenshots were not committed; evidence is cited by screen and clock time.

**Run:** 15 December 2026 | main `8384341c` | AI rehearsal, blind | Sonnet 5.5 in Claude Code, built-in browser | 2 players (Player 1 was host), TV tab at 1920x1080, two phone tabs at 375x812 | about 22 minutes from Start to the survey, with part of round 3 and all of round 4's searching skipped by the host command `move-on`

## Verdict

**No-go for the friend playtest yet, but it is close.** A whole evening runs on main, from the lobby to the survey, with no crash and no stuck game. Pause, a mid-game reload and a lost host phone all recovered. Nothing found is S1. The worst problems are where friends will form their opinion: the first six minutes are mostly watching, and at Last Call the evidence is cut off and the Seal confirmation can't be read. Fix [#677], [#678], [#680] and at least the idle-phone part of [#679], run this card again, then invite friends.

## Objectives

| Objective | Grade | Evidence |
|---|---|---|
| O1 Fun | N/T | A rehearsal can't measure fun. Search and Find looked like the best candidate for a loud moment; the losing ending looked like the flattest stretch (inferred). |
| O2 Clear | Below | The practice case plays itself, four help pop-ups interrupt the first round, and two mini-games end without explaining their result (verified). |
| O3 A real mystery | N/T | The run filed quick answers to test the screens and did not try to solve the case. Fairness needs players who try. |
| O4 One world | Good | Painted tutorial and briefing art and a consistent Vesper (verified). Flat interview portraits, stock emoji and near-empty round intros break it ([#688], [#691], [#689]). |
| O5 Every improvement is there | Good | 16 of 20 rows seen working, 2 fail, 2 not testable (section C). |
| O6 Sound and ready | Below | No crash, no 5xx, no stuck game (verified). The Seal confirmation is unreadable, and the evening dead-ends on the survey ([#677], [#684]). Audio was not listened to. |
| O7 Easy and immersive | Below | 2 min 16 s of dead phones in the tutorial, stacked pop-ups, hidden options on the search screen, one error message on the TV (verified). |

## Main themes

1. Players wait too long to play. Start to first choice took 5 min 43 s, and phones said "Eyes on the TV." for most of it ([#679], [#689], [#633]).
2. The weakest screens are at the climax. Last Call has the unreadable confirmation and the cut-off evidence. A loss then plays out for almost three minutes and ends on a survey ([#677], [#678], [#632], [#684]).
3. Results don't explain themselves. Battle of Wits applies rules it never states, and Steady Hands reports "2286 off". Search and Find gets this right: it shows who won, their count and "+1 sleuth" ([#565], [#683]).
4. The plumbing is good. Joining, pause and resume, reload mid-quiz, rejoining as host and the typed commands all worked. Most of the remaining work is screens and pacing.

## Bad signs tally

All times are the TV clock time of the screenshot or log line.

| Sign | Seen? | Where |
|---|---|---|
| Boring: watching and waiting | Yes, verified | Tutorial 21:46:36 to 21:48:52, briefing and round intro 21:50:13 to 21:52:00 |
| Boring: time taken for nothing | Yes, verified | Round intros of 10 to 30 s with one line on screen; four host "Next" taps across the reveal and verdict |
| Boring: flat tension | Yes, inferred | The mini-games peak; the unsolved ending does not |
| Boring: a decided ending played out | Yes, verified | 22:05:55 to about 22:08:40: both players had named the same wrong person, then almost three minutes of screens |
| Boring: too long | No, inferred | About 22 minutes, but parts were skipped |
| Not fun: choices that don't matter | N/T | Needs players who are trying to solve |
| Not fun: chores | Yes, verified | Four pop-up dismissals and a confirm tap on every search |
| Not fun: an unexplained result | Yes, verified | Steady Hands result, 22:02:38; Battle of Wits standing, 21:57:05 |
| Not fun: unfair or random | Yes, verified | Battle of Wits rules never shown to players, 21:55:59 |
| Not fun: dead controls | No, verified for the controls used | Taps gave visible feedback |
| Not fun: one player runs away | N/T | One player won all three mini-games, but the taps were scripted |
| Overload: a wall at the start | Yes, verified | Two help pop-ups stacked on the round 1 map |
| Overload: complexity without depth | Yes, inferred | A second list of place names under the map |
| Overload: stuck with no way on | Yes, verified | Survey with no next step, 22:08 to 22:10; phones left in an abandoned lobby, 21:45 |
| Not immersive: a passive cinematic | Yes, verified | Tutorial and briefing |
| Not immersive: a skin over a form | No, inferred | Searching a map and questioning people feel like detective work |
| Not immersive: the fiction breaks | Yes, verified | "Could not reach the mini-game." on the TV, 21:54:42 |

## AI slop

Four sightings. No stock phrases such as "the game is afoot" were seen, and most of Vesper's writing is specific and in voice.

| Kind | Screen | Sighting | Issue |
|---|---|---|---|
| Words | Battle of Wits, before every question | "Eyes up, thumbs ready. Hesitation is so unattractive." every time | [#565] |
| Words | Tutorial | An example player is called by a real person's first name, an internal joke to anyone else (name not repeated here) | [#680] |
| Pictures | Interviews | Flat cartoon portraits beside painted case art | [#688] |
| Pictures and screens | Search and Find; round intros | Stock emoji as game art; a template-looking empty panel | [#691], [#689] |

## Persona panel

P1 to P7 are player types, so every grade for them is **inferred** in a rehearsal.

| Persona | Grade | Their question, answered | Checks |
|---|---|---|---|
| P1 Ideal player | N/T | I got to search and accuse. Whether I want a rematch needs a real player, and there is no rematch button. | F4, F9, X10 |
| P2 Skeptical player | Below (inferred) | More than a quiz app, but Battle of Wits helps the trailing player by a rule it never states. | F9, S3, Q8, E2 |
| P3 Easily bored player | Below (inferred) | I waited 2 min 16 s before I could touch anything, then waited again. | X4, X6, M6, M8 |
| P4 Mystery fanatic | N/T | Solvability was not tested. I could not read 8 of the 18 evidence options in full. | S1, S2, F8 |
| P5 Party game fanatic | Good (inferred) | Joining is Jackbox-quick and Search and Find is social. The start of the night is not quick. | G3, X2, M4, M5, F7 |
| P6 ADHD player | Below (inferred) | Coming back after 30 s away worked. The search screen has far more than one thing to do. | U1, U2, U3 |
| P7 Easily confused player | Below (inferred) | Terms are introduced, but by watching. Then four pop-ups explain them again. | F1, F5, U4, U5, X8 |
| P8 Game designer | Good (inferred) | Search, question, share, compete, accuse is a clear loop. Sharing as bluffing is taught. | F4, F6, F7, M7 |
| P9 Gameplay expert | Good (inferred) | Input answered at once where I could judge it. Timing fairness and balance were not measured. | M2, M3, M7, X9 |
| P10 Video game producer | Good (verified) | Almost everything built is in the game. Last Call's two screen bugs block a confident ship. | Section C, X1 |
| P11 Storyteller | Below (inferred) | Strong hook in the briefing. If you lose, there is no payoff. | S4, S5 |
| P12 Author | Good (verified) | Most lines are short and in voice. One repeats all quiz long and one is an internal joke. | S3, S6, M10 |
| P13 Dan Harmon lens | Below (inferred) | Players want something, but a loss returns them unchanged: 0 of 4 and a survey. | S5, S7 |
| P14 Hazelight lens | Good (inferred) | A new game each round and reactions by name. During scenes everyone is a passenger. | F7, S8, M6 |
| P15 Expert engineer | Good (verified) | No crash, no 5xx, no tick errors in this run. 231 polling 404s and four unexplained model-call errors. | E1, E3, E4, X11 |
| P16 Software architect | N/T | Pause, rejoin and refresh behaved as if the engine owns state. Records and code were not audited. | E2, E5, E6, M11 |
| P17 QA expert | Good (verified) | Reload, late join and host drop are solid. Same-name players and an innocent blocked name fail. | Q1 to Q9 |
| P18 Playtest expert | Good (verified) | One continuous run, timed, no code knowledge used to choose anything. Some taps (the second report, both surveys) were scripted. An AI tester can't count real "what do I do?" moments. | X8, run rules |
| P19 Research expert | Good (verified) | Every claim is labelled. Compared with 14 December below. One run, two players: small sample. | Evidence labels |
| P20 Product manager | Good (verified) | Every finding has an issue or a comment on the one that owns it. Not every AW-405 to AW-412 criterion was checked. | Section C, B1 |
| P21 Entrepreneur | Below (inferred) | Setup is one command and under two minutes. A stranger would not yet tell friends, because the first six minutes and the last three are the weak parts. | G1, X1, B2 |
| P22 Business executive | No-go for now (inferred) | Low technical risk, real first-impression risk. Four fixes, then re-run. | B3 |
| P23 Private equity | N/T on cost, Good on reuse (inferred) | The evening runs on engine rules with three swappable mini-games, a reusable shape. Cost per night can't be stated, because successful model calls aren't logged. | X12, B4, B5 |
| P24 Artist | Good (verified) | The painted pictures are finished and ours. Interview portraits and emoji are not. | A1, A2, A3 |
| P25 Art director | Good (inferred) | One palette and one Vesper throughout. Round intros and emoji fall out of the look. | A4, A5, M9 |
| P26 UI specialist | Below (verified) | Nothing clipped at 1280x720 or 320 px on the screens checked, but Last Call has overlapping and truncated text. | U2, U6, U7, M4 |
| P27 UX specialist | Below (verified) | Recovery is very good. The flow ends in a dead end and has too many taps that decide nothing. | U1, U4, U5, U8, F5 |

## Sections

| Section | Pass | Fail | N/T | Fails, and what was not tested |
|---|---|---|---|---|
| A Setup and guide, G1 to G5 | 4 | 0 | 1 | N/T: G5 (shared guide page not compared). Within G2, not tried: Cancel mini-game, Move on and End game from the phone menu (the typed versions worked), `restart engine`. Within G3, joining used the link; no QR code was scanned. |
| B Flow, F1 to F9 | 6 | 2 | 1 | Fail: F1 (a timer shows from the first tutorial screen, and common issues aren't covered), F8 (Seal confirmation and evidence list, [#677], [#678]). N/T: F5 (not checked term by term). |
| C Improvements, I1 to I20 | 16 | 2 | 2 | Fail: I15 ([#678]; the four card buttons also have no accessible names), I20 (polling 404s, [#658]). N/T: I3 and I9 (voice, music and stings were not listened to). |
| D 14 December fixes, R1 to R9 | 6 | 2 | 1 | Fail: R7 (Last Call), R9 (polling). N/T: R4 (no mini-game tie happened). R1 and R5 pass by inference. |
| E Mini-games, M1 to M11 x 3 | 21 | 5 | 7 | Grid below. |
| F Story, S1 to S8 | 2 | 2 | 4 | Fail: S3 (repeated line, internal joke), S4 (no payoff on a loss). N/T: S1, S2, S5, S7. |
| G Art, A1 to A5 | 3 | 2 | 0 | Fail: A2 ([#688]), A5 ([#689], [#691]). |
| H UI and UX, U1 to U8 | 4 | 4 | 0 | Fail: U1 and U2 (search screen, [#633]), U4 (survey, [#684]), U7 (evidence, [#678]). U6 was checked for clipping only, not from 3 m. |
| I Engineering, E1 to E6 | 1 | 2 | 3 | Fail: E1 (404s and console errors, [#658], [#682]), E4 (model-call errors, [#690]). N/T: E2 (engine records not audited), E5 (no code audit), E6 (asset calls not counted). |
| J QA, Q1 to Q9 | 5 | 2 | 2 | Fail: Q4 ([#681]), Q5 ([#619]). N/T: Q7 (a fresh room was created, but no second game was played through), Q8 (no mini-game tie). Q2 was tested by leaving the page for 30 s, not by locking a real phone. |
| K Business, B1 to B5 | 4 | 0 | 1 | B2, B3, B4, B5 answered below. N/T: B1 as a full criterion-by-criterion check. |
| L Easy and immersive, L1 to L10 | 1 | 7 | 2 | Pass: L7. Fail: L1, L2 (evidence must be remembered when the option is cut off), L3, L4, L5, L6, L8. N/T: L9, L10. |

### E. Mini-games against the bar

| Check | Battle of Wits | Search and Find | Steady Hands |
|---|---|---|---|
| M1 Read at a glance | Pass (verified) | Pass (verified) | Pass (verified) |
| M2 Input you can trust | Pass (inferred) | Pass (inferred) | N/T: scripted taps can't judge timing |
| M3 Every action answers back | Pass (verified) | Pass (verified) | Pass (verified) |
| M4 Fun to watch | Pass (inferred) | Pass (inferred) | Pass (inferred) |
| M5 A staged finish | **Fail:** prize not mentioned, [#565] | Pass (verified) | **Fail:** unreadable result, [#683] |
| M6 Nobody idle | Pass (verified) | Pass (verified) | Pass (verified) |
| M7 Fair, different winners | **Fail:** unstated rules, [#565] | N/T: one scripted game | N/T: one scripted game |
| M8 Short and tight | Pass: 2 min 43 s | N/T: ended early to test the host control | Pass: under 1 min |
| M9 One world | Pass (inferred) | **Fail:** stock emoji, [#691] | Pass (inferred) |
| M10 Vesper is in it | **Fail:** same line every question, [#565] | Pass (verified) | Pass (verified) |
| M11 Rules in the engine | N/T: no code audit | N/T | N/T |

### K. Business and readiness

- **B1.** Seen met: the Last Call explainer and the secret unsolved ending (AW-409), the titled map with a key (AW-410), the mini-game time and rules cards (AW-411). Seen not met: an uncluttered phone (AW-410, [#633]), the name check (AW-403, [#619]). The rest were not checked criterion by criterion.
- **B2. The moment someone would film.** Search and Find, when one player steals an item with their name stamped on it and Vesper calls the other one out (inferred).
- **B3. Risks to the friend playtest, ranked.** 1. Friends check out in the first six minutes ([#679]). 2. Someone misfiles or gives up at Last Call ([#677], [#678]). 3. The night ends in silence after a loss ([#632], [#684]). 4. A friend's name is refused or duplicated ([#619], [#681]).
- **B4. Replay.** The secret is kept, which gives a reason to come back. Nothing on screen offers the rematch ([#684]). Whether players want one is N/T.
- **B5. What this run proved about the engine.** It ran phases, timers, three mini-games, prizes and scoring end to end; held a pause; put reloaded and returning players back in their seats; and took host commands from the terminal with the host's phone gone. Knowledge-state limits were not probed.

## Measurements

| Measure | Value | Target | Met? |
|---|---|---|---|
| X1 Start command to TV showing the room | 1 min 45 s, PC already on | 5 min or less | Yes (verified) |
| X2 Every player joined | Under 1 min, both tabs on the host PC | 1 min or less | Yes (verified; real phones not timed) |
| X3 Start game to first real choice | 5 min 43 s | Baseline | Recorded |
| X4 Longest wait with nothing to do | 2 min 16 s | 15 s or less | **No** (verified) |
| X5 Longest silence in a mini-game | Not measured; audio not listened to | 3 s or less | N/T |
| X6 Mini-game, intro to result | Battle of Wits 2 min 43 s; Steady Hands under 1 min; Search and Find ended early | 2.5 min or less (quiz exempt) | Yes, where measured |
| X7 Instruction words on a mini-game screen | 6 or 7 on the play screens; about 50 to 70 on the rules cards | 8 or fewer | Play screens yes, rules cards no |
| X8 Times a host had to explain | No real first-timer present | 0 | N/T |
| X9 Tap to feedback | Felt instant on the taps used | Recorded | Yes (inferred) |
| X10 Retellable moments | Candidates only (Search and Find steals, the van) | 1 a round | N/T |
| X11 Console errors and failed requests | 80+ console errors on the TV tab and on one phone tab (some caused by the restart test); 231 mini-game 404s | 0 | **No** (verified) |
| X12 Model calls | Not countable: successful calls aren't logged. 4 error banners | Baseline | **Not recorded**, [#690] |
| X13 Session length | About 22 min, with parts skipped | About 60 min | Not comparable |
| X14 New ideas on one screen | Two help pop-ups at once on the round 1 map | 1 or fewer | **No** (verified) |
| X15 Taps that decide nothing | Per player: 4 pop-up dismissals, 3 "Got it", 3 "I'm ready" after results, plus 1 confirm per search. Host: 4 more "Next" taps at the end | Each is a finding | [#633], [#632] |
| X16 AI slop sightings | 4 | 0 | **No** |

## Blind comparison

This run did not search for or read the founder's notes, issues or comments from his 15 December game. Issue searches for duplicates were run after the findings were fixed and were limited to issues created before 15 December. He shared his list on 16 December ([#693]), after this card was written.

Of his 8 findings, this run found none in full, found 2 partly and missed 6. It was good at mechanics (layout, waits, errors, recovery), weak at taste (jokes, cohesion, voice and look, delivery), and it skipped audio.

| Founder's finding (his words, shortened) | Found by this run? | Issue | New check for the plan |
|---|---|---|---|
| 1. "Vespers voice was good, but we need to revise his look as they don't match." | Missed: checked that the picture was consistent, not that it fits the voice | [#693] | The character's look matches the voice, judged with both playing |
| 2. "bad nonsensical jokes [throughout] the entire game ... make it feel like AI slop." | Partly (mostly missed): flagged 1 repeated line and 1 internal joke, and called the rest specific and in voice | [#635] | Each joke is judged on a comedy rule; a joke that makes no sense fails |
| 3. The brief "shows up as a list of journal items which is confusing ... should actually be a short and concise summary of what we know" | Missed: passed the Brief bar as built | [#628] | The brief reads as a short, one-page summary of what the players know |
| 4. "The UX/UI is inconsistent ... that map changes several times and is not the map that was designed with Gemini." | Partly: found plain boxes, a duplicate place list and failing U checks, but not the changing map or the missing Gemini design | [#633] | The map is the approved design and stays the same all evening; screens are compared side by side for consistency |
| 5. "the voice only being used for the tutorial and stopping after was abrupt ... we should have the voice at least deliver the brief" | Missed: audio was not listened to | [#647], [#613] | Audio is required, not optional: record where the voice plays and where it stops, including the brief |
| 6. "line delivery and execution can be hit and miss leading to an AI slop vibe." | Missed: audio was not listened to | [#613] | Listen to every voiced line and grade its delivery |
| 7. "The minigames ... feel like broken up, rushed little interruptions" | Missed overall: passed 21 of 33 mini-game checks one by one | [#565], [#609] | Judge the mini-games as part of the evening: do they belong, and would players look forward to them to earn sleuths? |
| 8. "improvements have been bolted on ... you aren't applying them wholistically." | Missed: this report is itself a list of point fixes | [#693] | A whole-evening cohesion read, graded before the individual findings |

### Found only by this run

- [#677] Seal confirmation unreadable
- [#678] Evidence options cut off
- [#679] Nearly six minutes to the first choice, with phones idle
- [#681] Two players with the same name
- [#682] "Could not reach the mini-game." on the TV
- [#683] Steady Hands result is raw numbers
- [#684] Evening dead-ends on the survey
- [#685] Phones from an abandoned room get no message
- [#686] Host is never told they are the host
- [#687] Sound button ambiguous
- [#689] Near-empty round intro screens
- [#690] Model-call failures logged with no cause
- [#691] Stock emoji as game art
- The polling 404s on mini-game endpoints ([#658], item 9)

## Findings

No S1 findings.

| Severity | What | Where | Evidence (time) | Issue |
|---|---|---|---|---|
| S2 | Seal confirmation draws over the evidence list, unreadable | Last Call, phone | 22:05 | [#677] |
| S2 | 8 of 18 evidence options cut off; File button floats over the list | Last Call, phone | 22:05 | [#678] |
| S2 | 5 min 43 s to the first choice; phones idle; practice plays itself | Tutorial, briefing | 21:46 to 21:52 | [#679] |
| S2 | Tutorial line uses a real person's first name | Tutorial, TV | 21:49 | [#680] |
| S2 | Two players can join with the same name | Join, TV lobby | 21:44 | [#681] |
| S2 | Innocent name refused (already tracked) | Join, phone | 21:44 | [#619] |
| S2 | "Could not reach the mini-game." on the TV | Battle of Wits, TV | 21:54:42 | [#682] |
| S2 | Same host line every question; unstated rules; prize not announced | Battle of Wits | 21:54 to 21:57 | [#565] |
| S2 | Result shown as raw numbers with no scale | Steady Hands, TV | 22:02:38 | [#683] |
| S2 | Stacked pop-ups, confirm on every search, people and briefs hidden | Round 1 search, phone | 21:52 | [#633] |
| S2 | Flat losing ending; two report fields blank on the postmortem | Verdict, postmortem | 22:05:55 to 22:08:40 | [#632] |
| S2 | Evening dead-ends on the survey; no play again | Survey, TV and phones | 22:08 to 22:10 | [#684] |
| S3 | Phones from an abandoned room get no message | Lobby, phone | 21:45 | [#685] |
| S3 | Host is never told they are the host | Lobby, phone | 21:44 | [#686] |
| S3 | Sound button ambiguous; appears to reset on refresh (inferred) | TV | 22:08:50 | [#687] |
| S3 | Flat cartoon interview portraits | Round 1 interview, phone | 21:53 | [#688] |
| S3 | Near-empty round intro screens | Round intros, TV | 21:58:06, 22:03:19 | [#689] |
| S3 | Model-call failures logged with no task or cause | Engine log | whole run | [#690] |
| S3 | Stock emoji as game art | Search and Find | 21:59 | [#691] |
| S3 | 231 polling 404s on mini-game endpoints (already tracked, item 9) | TV and phones | whole run | [#658] |

## Founder decisions needed

1. **Invite friends now or after the fixes?** Recommendation: after [#677], [#678], [#680] and the idle-phone part of [#679], plus one more rehearsal.
2. **Should the practice case in the tutorial be playable?** Recommendation: yes, one search and one share with real taps. It attacks the longest wait and the pop-ups at once.
3. **What do players get when the culprit escapes?** Recommendation: keep the secret, and add one staged moment about the players themselves (best find, worst theory) with a Play again button.
4. **Should Battle of Wits keep its hidden help for the trailing player?** Recommendation: keep it and have Vesper say so out loud. Unstated, it reads as rigged.

## Compared with last run

Against the 14 December rehearsal (main `7f250a80`, [#658]). No measured 6 December baseline was in this run's reading list.

| 14 December problem | Today |
|---|---|
| 1. TV mini-game screens tiny | Better: they use most of the TV (inferred; not viewed from 3 m) |
| 2. Two Vesper lines at once | Better: one at a time (verified) |
| 3. Old cartoon Vesper portrait in the TV bar | Better: approved portrait (verified) |
| 4. Battle of Wits tie gave no prize | Not retested: no tie happened |
| 5. Sleuth notice never goes away | Better: not seen lingering (inferred) |
| 6. No feedback after Start game | Better: "Starting..." shows, for 18 s (verified) |
| 7. Last Call buttons and long list | Same: options now have names, the four card buttons don't, the list is 18 long |
| 8. Engine crashes every tick on an old session | Better: no tick errors during this game; old tracebacks still fill the log (verified) |
| 9. Polling 404s after mini-games | Same: 231 in this session (verified) |
| 10. TV map is plain boxes | Same (verified) |

## What this run could not tell us

- Whether it is fun, funny or worth a rematch. That needs friends.
- Anything about audio: Vesper's voice, music, stings and silences.
- Real phones on Wi-Fi: QR scanning, locking the phone, touch timing, signal loss.
- Whether TV text reads from a sofa 3 m away.
- Whether the case can be solved fairly, or how a solved ending, a win on points or sudden death plays.
- Three or more players, a mini-game tie, or a second full game in the same sitting.
- How long a natural evening takes, since parts were skipped.
- Cancel mini-game, `restart engine`, and whether the shared guide page matches the markdown.

[#565]: https://github.com/nickejanssen/arcwright/issues/565
[#619]: https://github.com/nickejanssen/arcwright/issues/619
[#632]: https://github.com/nickejanssen/arcwright/issues/632
[#633]: https://github.com/nickejanssen/arcwright/issues/633
[#658]: https://github.com/nickejanssen/arcwright/issues/658
[#673]: https://github.com/nickejanssen/arcwright/issues/673
[#677]: https://github.com/nickejanssen/arcwright/issues/677
[#678]: https://github.com/nickejanssen/arcwright/issues/678
[#679]: https://github.com/nickejanssen/arcwright/issues/679
[#680]: https://github.com/nickejanssen/arcwright/issues/680
[#681]: https://github.com/nickejanssen/arcwright/issues/681
[#682]: https://github.com/nickejanssen/arcwright/issues/682
[#683]: https://github.com/nickejanssen/arcwright/issues/683
[#684]: https://github.com/nickejanssen/arcwright/issues/684
[#685]: https://github.com/nickejanssen/arcwright/issues/685
[#686]: https://github.com/nickejanssen/arcwright/issues/686
[#687]: https://github.com/nickejanssen/arcwright/issues/687
[#688]: https://github.com/nickejanssen/arcwright/issues/688
[#689]: https://github.com/nickejanssen/arcwright/issues/689
[#690]: https://github.com/nickejanssen/arcwright/issues/690
[#691]: https://github.com/nickejanssen/arcwright/issues/691
[#609]: https://github.com/nickejanssen/arcwright/issues/609
[#613]: https://github.com/nickejanssen/arcwright/issues/613
[#628]: https://github.com/nickejanssen/arcwright/issues/628
[#635]: https://github.com/nickejanssen/arcwright/issues/635
[#647]: https://github.com/nickejanssen/arcwright/issues/647
[#693]: https://github.com/nickejanssen/arcwright/issues/693
