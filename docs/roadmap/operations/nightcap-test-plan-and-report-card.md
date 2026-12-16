---
id: productroadmap.roadmap.operations.nightcap-test-plan-and-report-card
namespace: product-roadmap
title: Nightcap Test Plan And Report Card (Persona Panel)
owner: Nico Janssen
status: draft
review_by: "2027-01-15"
sensitivity: internal
source: authored
x-scope-evidence: none
tags: [nightcap, case-1a, playtest, rehearsal, report-card]
supersedes: []
---

# Nightcap Test Plan And Report Card

> Last updated: 2026-12-16
> Status: Draft for the founder's approval. It was written at his request of 15 December 2026, with his 27 personas.
> Canonical path: docs/roadmap/operations/nightcap-test-plan-and-report-card.md
> Task: #673 (orchestrator rehearsal on main). Goes with: [playtest guide](nightcap-playtest-guide.md), [mini-game bar](../../design/fun-redesign/mini-game-bar.md)

**Scope of the retest:** the master list, [#700](https://github.com/nickejanssen/arcwright/issues/700). The next run happens when its items are done, and it checks every row on that list as well as every check below.

One plan for every rehearsal and friend playtest of case 1a. Part 1 says what we test and why. Part 2 is the report card, which is filled in after each run. Every check carries the IDs of the personas that asked for it, and section 3 shows that each persona shaped the plan.

No case solution, suspect name or clue wording goes into this file or into any filled-in report card (D-153).

## 1. North star, bar and objectives

- **North star:** "A cinematic competitive murder mystery where everyone gets to be the detective." (HANDOVER.md)
- **The bar:** "a billion dollar game value and a world class best selling game." At least Jackbox quality, fun first, something people replay and tell friends about. Never "okay". Never again "didnt feel like a game at all" (1 Dec).
- **Grading rule:** "Good" is not done. Only "Bar" passes.

| # | Objective | Personas behind it |
|---|---|---|
| O1 | **Fun:** every player wants another game and has a moment to tell a friend about. | P1, P5, P6, P13, P14, P21 |
| O2 | **Clear:** a first-timer always knows what to do, why, and how to win, without the host explaining. | P3, P7, P8, P26, P27 |
| O3 | **A real mystery:** being the detective feels earned and fair, and the evening has a story shape. | P4, P11, P12, P13 |
| O4 | **One world:** art, sound, words and screens feel like one made thing, never a template or "AI slop". | P12, P24, P25, P26 |
| O5 | **Every improvement is there:** each merged fix and feature shows up and works on real screens. | P10, P17, P20 |
| O6 | **Sound and ready:** no crash, no stuck screen, rules in the engine, and a clear go or no-go for the friend playtest. | P15, P16, P17, P22, P23 |
| O7 | **Easy and immersive:** intuitive with no cognitive overload, it pulls you into the world, and it never shows AI slop. The founder, 15 Dec: "AI slop is always the enemy", "easy", "no cognitive overload", "intuitive, immersive, world class and fun". | P6, P7, P12, P24, P25, P26, P27 |

## 2. The persona panel

The player personas (P1 to P7) mean player types, not real people. Two lenses are based on public work and are our reading of it, not those people's views:
- **P13** uses Dan Harmon's published Story Circle: a need, a journey, a cost, a return changed.
- **P14** uses Hazelight's public approach: built to be played together, a new idea every section, nobody a passenger, moments players retell.

| ID | Persona | Their question | Checks they added |
|---|---|---|---|
| P1 | Ideal player | "Did I get to be the detective, and do I want a rematch?" | F4, F9, X10, card O1 |
| P2 | Skeptical player | "Is this just a quiz app in a costume? Is anything rigged or fake?" | F9, S3, Q8, E2 |
| P3 | Easily bored player | "When was I waiting with nothing to do?" | X4, X5, X6, M6, M8 |
| P4 | Mystery fanatic | "Could I solve it from what I found, fairly?" | S1, S2, F8 |
| P5 | Party game fanatic | "Is it as quick, loud and social as Jackbox?" | G3, X2, M4, M5, F7 |
| P6 | ADHD player | "Is there one thing to do now, and can I get back in after looking away?" | U1, U2, U3, X7 |
| P7 | Easily confused player | "Is every word and button taught before I need it?" | F1, F5, U4, U5, X8 |
| P8 | Game designer | "Is the core loop clear, with real choices every round?" | F4, F6, F7, M7 |
| P9 | Gameplay expert | "Does input feel instant, and is it balanced across rounds?" | M2, M3, M7, X9 |
| P10 | Video game producer | "What blocks shipping, and is every piece we built in the game?" | Section C, findings list, X1 |
| P11 | Storyteller | "Does the night have a hook, rising stakes, a turn and a payoff?" | S4, S5 |
| P12 | Author | "Is every line specific, short and in voice, with no cliché?" | S3, S6, M10 |
| P13 | Dan Harmon lens | "Do the players want something, pay a price, and leave changed?" | S5, S7 |
| P14 | Hazelight lens | "Is something new every section, is nobody a passenger, and what will they retell?" | F7, S8, X10, M6 |
| P15 | Expert engineer | "Any errors, failed calls, leaks or slow screens?" | E1, E3, E4, X11 |
| P16 | World class software architect | "Did the engine decide everything, by rule, with no AI deciding state?" | E2, E5, E6, M11 |
| P17 | QA expert | "What breaks when people do normal, messy things?" | Q1 to Q9 |
| P18 | Playtest expert | "Are we observing without helping, and tagging moments with times?" | X8, the run rules in section 4 |
| P19 | Research expert | "Is each claim verified or inferred, and how does it compare with last time?" | Card "Compared with last run", evidence labels |
| P20 | Amazing product manager | "Is each acceptance criterion met, and is each gap an issue?" | Section C, B1, the findings rule |
| P21 | Entrepreneur | "Would a stranger pay, set it up alone, and tell friends?" | G1, X1, B2 |
| P22 | Business executive | "Go or no-go, with what risks?" | Card verdict, B3 |
| P23 | Private equity firm | "Does it repeat cheaply, invite replay, and build a reusable engine?" | X12, B4, B5 |
| P24 | Artist | "Is every picture finished, consistent and ours?" | A1, A2, A3 |
| P25 | Art director | "Does everything share one look: palette, Lido, Vesper?" | A4, A5, M9 |
| P26 | UI specialist | "Can every screen be read from 3 m, with nothing clipped and clear targets?" | U2, U6, U7, M4 |
| P27 | UX specialist | "Does each step flow into the next, with clear feedback and recovery?" | U1, U4, U5, U8, F5 |

## 3. Strategy

**One run, many lenses.** The panel does not add extra play. One full run on main is recorded with timed notes and screenshots at fixed moments: each screen change, each mini-game start and finish, Last Call and the verdict. Each persona is then graded from that same evidence. So the panel adds review time, not run time or screenshots.

**What each kind of run can tell us.**
- *AI rehearsal (orchestrator or a Sonnet session):* it measures clarity, friction, timing, correctness and completeness. It cannot measure fun or laughter. Player personas P1 to P7 are graded **inferred** in a rehearsal.
- *Audio is required in both kinds of run.* If the tester cannot hear the game, a person who can listens alongside. A run in which nobody listened is incomplete and cannot give a Go.
- *Taste* (section M) is graded **inferred** in a rehearsal and is not passed until the founder or real players agree. The 15 December rehearsal passed screens one by one and missed most of what the founder found ([#693](https://github.com/nickejanssen/arcwright/issues/693)).
- *Friend playtest:* the same card, filled in with real players' timed reactions and exact words. That is the only fun verdict.

**Grades.**
- **Bar:** world class, ships.
- **Good:** fine but not the bar. Not done.
- **Below:** clearly weak.
- **Broken:** does not work.
- **N/T:** not testable in this run, with the reason.

**Severity of findings.**
- **S1:** blocks the friend playtest.
- **S2:** below the bar, fix before the playtest unless the founder accepts it in writing.
- **S3:** polish, fix later.

**Evidence rule (P19).** Every grade cites a screenshot, a timestamp or a measurement, and says *verified* (seen or measured) or *inferred* (our judgement).

**Blind run, then compare.** The founder played on 15 December and found many problems, which he has not shared yet. The rehearsal must not read his notes first. Afterwards the report card lists:
- which of his problems it found and which it missed;
- what it found that he did not.

Every miss becomes a new check in this plan, so the next run cannot miss it.

### What bad looks like

These are the signs a tester looks for on every screen. Each one is a finding, at S2 unless it blocks play. The patterns come from GameGene's records of problems makers hit (*struggles*) and recurring design judgements (*joseki*), as linked. Applying them to Nightcap is our reading (inferred).

| Sign of bad | What it looks like in Nightcap | GameGene source |
|---|---|---|
| **Boring: watching and waiting** | A phone with nothing to do during narration, another player's turn or after a player is out. | struggle "Idle while the game plays" |
| **Boring: time taken for nothing** | Repeated waits, the same screen twice, a timer that runs on after everyone is done. | [Value the player's time](https://gamegene.app/en/joseki/value-the-players-time) |
| **Boring: flat tension** | The same pace all night, with no peak and no breather after a peak. | [Shape tension and release into waves](https://gamegene.app/en/joseki/shape-tension-and-release-into-waves) |
| **Boring: a decided ending played out** | Last Call or the verdict drags once the result is obvious. | struggle "Endgame is a formality" |
| **Boring: too long** | The session overruns, with no natural stopping point. | struggle "Session too long" |
| **Not fun: choices that don't matter** | A search, share or theory where every option feels the same, or the player lacks the information to choose. | [Interesting decisions](https://gamegene.app/en/joseki/interesting-decisions) |
| **Not fun: chores** | Taps that decide nothing: confirm, OK, next, dismiss. | [Automate the chores, keep the decisions](https://gamegene.app/en/joseki/automate-chores-keep-decisions) |
| **Not fun: an unexplained result** | A player cannot say why they won, lost or scored. | struggle "Cannot read cause and effect", [Put causes where players can see](https://gamegene.app/en/joseki/put-causes-where-players-can-see) |
| **Not fun: unfair or random** | A loss caused by lag, luck after the choice, or a rule never shown. | [No unfair loss](https://gamegene.app/en/joseki/no-unfair-loss), [Reduce output randomness](https://gamegene.app/en/joseki/reduce-output-randomness) |
| **Not fun: dead controls** | A tap with no sound, motion or change. | [Build in game feel](https://gamegene.app/en/joseki/build-in-game-feel) |
| **Not fun: one player runs away** | The leader is untouchable by round 2, and the others give up. | [The sting of losing](https://gamegene.app/en/joseki/the-sting-of-losing) |
| **Overload: a wall at the start** | Several new rules or words on one screen, or a reading wall before play. | struggle "Learning curve wall", [Teach through play](https://gamegene.app/en/joseki/teach-through-play) |
| **Overload: complexity without depth** | A rule, term or button that adds learning but no interesting choice. | [Depth with least complexity](https://gamegene.app/en/joseki/depth-with-least-complexity) |
| **Overload: stuck with no way on** | A player does not know where to go next, and nothing nudges them. | struggle "Players get stuck and quit", [Let players get stuck without stopping them](https://gamegene.app/en/joseki/let-players-get-stuck-without-stopping-them) |
| **Not immersive: a passive cinematic** | A long scene where every phone goes dead. | [Keep hands on during cinematic moments](https://gamegene.app/en/joseki/keep-hands-on-during-cinematic-moments) |
| **Not immersive: a skin over a form** | Mechanics that could be any app, with the detective theme only in the words. | [Theme through mechanics](https://gamegene.app/en/joseki/theme-through-mechanics) |
| **Not immersive: the fiction breaks** | System text, error codes, developer words ("session", "payload", "phase") or a debug screen in front of players. | Our rule (D-171, D-188) |

**AI slop: the enemy.** Each sighting is a finding:
- **Words:** stock phrases ("dive in", "the game is afoot", "mystery awaits", "buckle up"), three adjectives in a row, every line the same shape, explained jokes, lines anyone could have said, filler, emoji, praise for nothing ("Great job!").
- **Pictures:** mismatched styles, odd hands or faces, mangled lettering, a glossy stock look, the same picture reused for different things.
- **Screens and sound:** a generic template look, default fonts and icons, the same sting for every event, a voice that reads instead of acts.

## 3a. GameGene in this plan

GameGene was checked on 15 December 2026 for problems that match "boring", "confusing" and "not fun". The struggles and joseki above are the ones that apply to a party mystery on a TV and phones. The mini-game bar (M1 to M11) already uses GameGene claims. Before each run, the orchestrator searches GameGene again for any new problem the last run found, and adds what fits.

## 4. The test plan

**Run rules (P18).**
- Follow the playtest guide word for word.
- Never use knowledge the guide does not give.
- Log the time of every screen change, every wait and every moment of confusion.
- Note each time a host would have had to explain something.
- Run two phones at once, plus the TV at 1920x1080. Check 1280x720 and a narrow phone once.

### A. Setup and the guide

| ID | Check | Personas |
|---|---|---|
| G1 | Every step of the playtest guide works exactly as written. Note each wrong, missing or unclear step. | P21, P10, P7 |
| G2 | Every host control works: Pause, Resume, Move on, Finish and Cancel mini-game, End game, and the typed commands. | P17, P10 |
| G3 | Joining by QR code or typed address works. The first player becomes host, and Start game shows "Starting…". | P5, P27 |
| G4 | Each fix in "If something goes wrong" works: reload, rejoin through `/join`, F5, `restart screens`. | P17 |
| G5 | The shared guide page matches the markdown file. | P20 |

### B. Flow and teaching (the 6 December findings, D-189 to D-194)

| ID | Check | Personas |
|---|---|---|
| F1 | The tutorial says what the game is, how to play, common issues and how to win, before any timer. | P7, P8 |
| F2 | The briefing room: Vesper sets up the case and the objective before round 1. | P11, P7 |
| F3 | Narration plays on without "I'm ready" taps, and text is never cut off. | P3, P26 |
| F4 | Each round has a real choice (where to search, what to share), and the player can say why they chose it. | P8, P1 |
| F5 | Every term is taught before its first use: sleuth, Show everyone, Notebook, Brief, Last Call, the van. | P7, P27 |
| F6 | Sharing is taught as a tactic that can help the table or throw it off. | P8 |
| F7 | A different mini-game each round, with a clear "Mini-game time" card, then the rules card. | P14, P5, P8 |
| F8 | The ending: the Last Call explainer, Seal report, the verdict, a winner with the reason and every score. An unsolved case reveals nothing. | P4, P7 |
| F9 | After the verdict, every player can say who won and why, and the result feels earned, not random. | P1, P2 |

### C. Every improvement is in the game

Each row is seen working on real screens, or it is a finding. The orchestrator adds a row for every merged PR before each run.

| ID | Area | Improvement | PR | Personas |
|---|---|---|---|---|
| I1 | Tutorial | Teach the game first, then the briefing room | #646 | P7, P10 |
| I2 | Tutorial | Narration plays on without ready taps | #638 | P3 |
| I3 | Tutorial | Voice on the 24 tutorial lines, with the hold rule and whole pictures | #654 | P10, P25 |
| I4 | Art | The founder's tutorial and briefing pictures (T-01 to T-08, B-01) | #649 | P24, P25 |
| I5 | Art | The approved Vesper face, and one Vesper line at a time on the TV | #661 | P24, P25 |
| I6 | Art and UI | Search and Find looks and plays like a party game | #663 | P24, P26 |
| I7 | Art and UI | Steady Hands as a three-pin lock race on the TV and phones | #664 | P24, P9 |
| I8 | Art, UI, audio | The mini-game kit: count-in, standings, winner screen, the van, sounds | #665 | P5, P25 |
| I9 | Audio | Picture and sound slots, the flush, the boss and discovery stings, the tutorial music bed | #648 | P25, P10 |
| I10 | Audio | Sound on and Sound off on the TV and the mini-game screens | #665 | P26 |
| I11 | UI | Phone help pop-ups, a titled map with a reason line and a key, fewer sleuth controls, paper-style shared finds | #650 | P7, P26 |
| I12 | UI | One "Brief" bar in the notebook, newest find first, labelled opening entries | #655, #652 | P27 |
| I13 | UI | The mini-game time card, then the rules card | #653 | P7, P27 |
| I14 | UI | The sleuth notice closes by itself, and Start game shows it is working | #660 | P27 |
| I15 | UI | Last Call buttons have names, and the long evidence list is usable | #668 | P26, P17 |
| I16 | UX | Last Call explained, a clear winner, an unsolved case stays secret | #651 | P4, P7 |
| I17 | UX | One paced, readable round; the site plan; interrogation as a conversation; the four-card report | #616, #621, #622, #624 | P8, P11 |
| I18 | Rules | Rounds 2 and 3 mini-games | #653 | P14 |
| I19 | Rules | Battle of Wits: faster, a tie says nobody wins, the van (D-197) | #665 | P9, P2 |
| I20 | Reliability | Phones stay in their game, the tick loop does not crash, polling stops after a mini-game | #637, #659, #668 | P15 |

### D. The 14 December fixes (#658 items 1 to 9)

| ID | Check | Personas |
|---|---|---|
| R1 to R9 | The TV mini-game screens read from 3 m. One Vesper line at a time. The approved portrait. A tie says nobody wins. The sleuth notice closes. "Starting…" shows. The Last Call buttons are usable. No tick crash. Polling stops. One pass or fail each. | P10, P17, P26 |

### E. Each mini-game against the bar (M1 to M11)

Score Battle of Wits, Search and Find and Steady Hands, each pass or fail on M1 to M11 (`mini-game-bar.md`), with a screenshot per check.

| Check | Personas |
|---|---|
| M1 read at a glance | P6, P7 |
| M2 input you can trust | P9 |
| M3 every action answers back | P9, P5 |
| M4 fun to watch | P5, P26 |
| M5 a staged finish | P5, P11 |
| M6 nobody idle | P3, P14 |
| M7 fair, with different winners | P8, P9, P2 |
| M8 short and tight | P3 |
| M9 one world | P25 |
| M10 Vesper is in it | P12 |
| M11 rules in the engine | P16 |

### F. Story and writing

| ID | Check | Personas |
|---|---|---|
| S1 | The case can be solved from evidence a player can find, graded yes or no, with no details written down. | P4 |
| S2 | Clues and red herrings feel fair, not random. | P4 |
| S3 | No line reads as generic AI writing. List the worst five by screen, for AW-412. | P12, P2 |
| S4 | The night has a shape: a hook, rising stakes, a turn and a payoff. | P11 |
| S5 | Vesper changes across the night, from the briefing to the verdict. | P11, P13 |
| S6 | The tone hits D-171 and D-188 (Archer, Slow Horses, Knives Out, Psych, Sherlock, Jackbox, Dungeon Crawler Carl). The teasing aims at the agent, never the person. | P12 |
| S7 | Players want something, pay a price for it (a wrong share, a lost life) and end with a story. | P13 |
| S8 | A surprise or new idea in every section, not one repeated loop. | P14 |

### G. Art and look

| ID | Check | Personas |
|---|---|---|
| A1 | No placeholder, missing or broken picture on any screen. | P24 |
| A2 | The pictures match each other in style and finish. | P24 |
| A3 | Vesper looks the same everywhere. | P24, P25 |
| A4 | The Nightcap palette (plum, teal, amber, bone, oxblood) and the Lido look are on every screen. | P25 |
| A5 | Nothing looks like a generic template. | P25 |

### H. UI and UX

| ID | Check | Personas |
|---|---|---|
| U1 | Every phone screen has one clear thing to do now. | P6, P27 |
| U2 | Few words per screen, with the most important thing largest. | P6, P26 |
| U3 | A player who looks away for 10 s can tell where they are within 5 s. | P6 |
| U4 | No dead-end screen: every screen says what happens next. | P7, P27 |
| U5 | A wrong tap can be undone or is explained. | P7, P27 |
| U6 | TV text reads from 3 m, with nothing clipped at 1920x1080 or 1280x720. | P26 |
| U7 | Phone targets are big, and nothing is clipped on a narrow phone. | P26 |
| U8 | Every action gets feedback at once, on the phone and, where it matters, on the TV. | P27, P9 |

### I. Engineering and architecture

| ID | Check | Personas |
|---|---|---|
| E1 | No console errors on the TV or the phones, and no unexpected failed requests. | P15 |
| E2 | Every score and winner shown matches the engine's own record. | P16, P2 |
| E3 | Nothing hangs or slows over the whole run, on the TV tab or the server. | P15 |
| E4 | The server log has no errors or tracebacks. | P15 |
| E5 | No screen decides an outcome: the screens only draw what the engine sent. | P16 |
| E6 | No asset generation calls during the session (D-195). Model calls are counted. | P16, P23 |

### J. QA edge cases

| ID | Check | Personas |
|---|---|---|
| Q1 | Reload a phone in the middle of a mini-game. | P17 |
| Q2 | A phone sleeps for 30 s, then comes back. | P17 |
| Q3 | Someone tries to join after the start: refused clearly. | P17 |
| Q4 | Two players use the same name. | P17 |
| Q5 | An innocent name such as "Scunthorpe" (AW-403, reproduce only). | P17 |
| Q6 | The lobby straight after creating a game (AW-401, reproduce only). | P17 |
| Q7 | Two games back to back, with nothing carried over (AW-406). | P17, P2 |
| Q8 | A tie in a mini-game. | P17, P2 |
| Q9 | The host's phone drops, and the typed commands take over. | P17 |

### K. Business and readiness

| ID | Check | Personas |
|---|---|---|
| B1 | Each AW-405 to AW-412 acceptance criterion: met, not met, or waiting on the founder. | P20 |
| B2 | The one moment someone would film and post. | P21 |
| B3 | Risks to the friend playtest, ranked. | P22 |
| B4 | Replay: does an unsolved or a lost case make players want to play again (D-192)? | P23 |
| B5 | What this run proved about the engine, apart from the game: rules, knowledge state, pacing. | P23 |

### L. Easy, intuitive and immersive (O7)

| ID | Check | Personas |
|---|---|---|
| L1 | At most one new idea per screen, and it is used straight away (teach through play). | P7, P6, P27 |
| L2 | A player never has to remember something from an earlier screen to act on this one. | P6, P27 |
| L3 | Every term, rule and button leads to an interesting choice. Each one that doesn't is listed for cutting. | P8, P7 |
| L4 | Taps that decide nothing (OK, next, dismiss) are counted, and each one is a finding. | P27, P3 |
| L5 | During narration and scenes, the phone shows something worth looking at, never a dead screen. | P14, P3 |
| L6 | Nothing breaks the fiction: no system text, error codes, developer words or debug screens. | P12, P25, P27 |
| L7 | The detective theme is in what players do, not only in the words. | P8, P11 |
| L8 | Every screen is free of AI slop in words, pictures, screens and sound (the "What bad looks like" list). The worst examples are quoted by screen. | P12, P24, P25 |
| L9 | A stuck player gets a nudge on where to look, without the answer. | P7, P4 |
| L10 | The night has peaks and breathers, not one flat pace. | P11, P3 |

### M. Taste, voice and cohesion

These come from the founder's playtest of 15 December, which the blind rehearsal mostly missed ([#693](https://github.com/nickejanssen/arcwright/issues/693)). Do T1 first, before grading any single screen.

| ID | Check | Passes when | Owner | Personas |
|---|---|---|---|---|
| T1 | Whole-evening cohesion read | Watched from lobby to survey without stopping, it feels like one designed evening. Name every place where it feels bolted on. A list of passing screens does not pass this check. | [#693](https://github.com/nickejanssen/arcwright/issues/693) | P1, P11, P14 |
| T2 | Every joke, on the comedy rule | Each joke in the night is listed by screen and marked pass or fail against the comedy rule sheet. Until the sheet exists, the rule is: it makes sense on first hearing, without explanation, and it follows from what just happened or from who is speaking. One nonsense joke is a fail (X17). | [#695](https://github.com/nickejanssen/arcwright/issues/695), [#635](https://github.com/nickejanssen/arcwright/issues/635) | P12, P2 |
| T3 | Vesper's look matches the voice | With the voice playing and the picture on screen, the two are believably the same character. A consistent picture is not enough. | [#694](https://github.com/nickejanssen/arcwright/issues/694) | P24, P25 |
| T4 | The brief is a one-page summary | A player opens the brief and reads, on one short page, what we know so far. A list of journal items fails. | [#628](https://github.com/nickejanssen/arcwright/issues/628) | P7, P4, P27 |
| T5 | One map | The map is the approved design (the one made with Gemini), on the TV and the phones, and it never changes shape during the night. Compare a screenshot from every round. | [#696](https://github.com/nickejanssen/arcwright/issues/696), [#633](https://github.com/nickejanssen/arcwright/issues/633) | P25, P26, P7 |
| T6 | Vesper's voice across the night | The voice does not stop after the tutorial. It delivers at least the brief and returns at the main turns of the evening. Log where it plays and where it goes silent. | [#697](https://github.com/nickejanssen/arcwright/issues/697) | P11, P25 |
| T7 | Delivery of every voiced line | Every voiced line is listened to and marked pass or fail for timing, emphasis and acting. A line that sounds read, or sounds generated, fails. | [#698](https://github.com/nickejanssen/arcwright/issues/698) | P12, P25 |
| T8 | Mini-games are headline events | Each mini-game is announced, built up and paid off as something players look forward to for the sleuths. One that feels like a rushed interruption fails, even if it passes M1 to M11. | [#699](https://github.com/nickejanssen/arcwright/issues/699) | P5, P14, P8 |
| T9 | Audio was listened to | Voice, music and sound effects were heard from start to end, and silences and wrong or missing sounds are logged. | [#697](https://github.com/nickejanssen/arcwright/issues/697) | P25, P17 |

### Required coverage for the next run

The 15 December rehearsal could not test these. The next run covers each one, with a person or a second run where an AI rehearsal cannot. Anything still untested is named on the card and counts against a Go.

- [ ] Whether it is fun, funny and worth a rematch, with real players.
- [ ] All audio: Vesper's voice, music, stings and silences.
- [ ] Real phones on Wi-Fi: scanning the QR code, locking the phone, touch timing, signal loss.
- [ ] TV text read from a sofa 3 m away.
- [ ] Whether the case can be solved fairly by players who try.
- [ ] A solved ending, a win on points and sudden death.
- [ ] Three or more players.
- [ ] A tie in a mini-game.
- [ ] A second full game in the same sitting.
- [ ] A whole evening at its natural length, with nothing skipped by `move-on`.
- [ ] Cancel mini-game, and the typed command `restart engine`.
- [ ] The shared guide page matches the markdown file.

### Measurements

| ID | Measure | Target | Personas |
|---|---|---|---|
| X1 | PC on to the TV showing the room | ≤ 5 min | P21, P10 |
| X2 | Every player joined | ≤ 1 min | P5 |
| X3 | Start game to the first real choice | Recorded (baseline) | P3 |
| X4 | Longest wait per player with nothing to do | ≤ 15 s | P3 |
| X5 | Longest silence in a mini-game | ≤ 3 s | P3 |
| X6 | Each mini-game, intro to result | ≤ 2.5 min (Battle of Wits: feel, not a limit) | P3 |
| X7 | Instruction words on a mini-game screen | ≤ 8 | P6 |
| X8 | Times a host had to explain something | 0 | P7, P18 |
| X9 | Tap to feedback on the phone | Feels instant (recorded) | P9 |
| X10 | Retellable moments (a laugh, a gasp, a turn) | At least 1 a round | P1, P14 |
| X11 | Console errors and failed requests | 0 | P15 |
| X12 | Model calls in the session (count and estimated cost) | Recorded (baseline) | P23 |
| X13 | Whole session length | About 60 min (recorded) | P10 |
| X14 | New ideas on one screen | ≤ 1 | P7 |
| X15 | Taps that decide nothing, across the whole game | Recorded; each one is a finding | P27 |
| X16 | AI slop sightings | 0 | P12, P25 |
| X17 | Bad jokes (jokes that fail T2), listed by screen | 0 | P12, P2 |

## 5. The report card (fill in after each run)

Copy this part into `docs/design/fun-redesign/report-card-YYYY-MM-DD.md` after each run. Never include case answers.

```
Run: date | main commit | rehearsal or friend playtest | who ran it | players | length

VERDICT: Go / No-go for the friend playtest. One paragraph, conclusion first.

OBJECTIVES        Grade (Bar/Good/Below/Broken/N/T)   Evidence (verified or inferred)
O1 Fun
O2 Clear
O3 A real mystery
O4 One world
O5 Every improvement is there
O6 Sound and ready
O7 Easy and immersive

BAD SIGNS TALLY   Each row of "What bad looks like": seen or not, where, screenshot.
AI SLOP           Every sighting, quoted by screen.

PERSONA PANEL     Grade   Their question answered in one line   Checks cited
P1 to P27, one line each.

SECTIONS          Pass / fail count, with the fails listed
A Setup and guide | B Flow | C Improvements I1 to I20 | D Fixes R1 to R9
E Mini-games (an 11 x 3 grid) | F Story | G Art | H UI and UX
I Engineering | J QA | K Business | L Easy and immersive
M Taste, voice and cohesion (T1 to T9)

REQUIRED COVERAGE Each item: covered (how) or not covered (why).

MEASUREMENTS      X1 to X17: value, target, met or not

BLIND COMPARISON  The founder's own findings: found by this run / missed.
                  Found only by this run. Each miss becomes a new check here.

FINDINGS          Severity (S1/S2/S3) | what | where | screenshot | issue link
                  Every finding has an issue, opened the same day (D-119).

FOUNDER DECISIONS NEEDED   One per line, each with a recommendation.

COMPARED WITH LAST RUN     Better, same or worse, measure by measure (6 Dec, 14 Dec baselines).

WHAT THIS RUN COULD NOT TELL US   For example, fun in a rehearsal, or sofa distance.
```

## 6. Coverage check

- All 27 personas have at least one check and a line on the report card (section 2). GameGene adds the "What bad looks like" list and section L (O7).
- Every check names at least one persona (sections 4A to 4K).
- The personas that changed this plan most:
  - **P3, P6 and P7**: the timed waits, words-per-screen and "look away" checks;
  - **P10 and P20**: section C, so nothing we built is missed;
  - **P17**: the edge cases in section J;
  - **P24 to P27**: sections G and H;
  - **P13 and P14**: the story-shape and retellable-moment checks;
  - **P23**: counting model calls and testing replay pull.
