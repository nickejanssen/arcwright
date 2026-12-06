---
id: nightcap.design.fun-redesign.case-1a-as-built
namespace: nightcap
title: "Case 1a As Built: A Moment-By-Moment Map For The Fun Gap Session"
owner: Nico Janssen
status: draft
review_by: "2027-02-28"
sensitivity: internal
source: authored
x-scope-evidence: none
tags: [session-1, case-1a, as-built, fun-gap, aw-390]
supersedes: []
---

# Case 1a As Built: A Moment-By-Moment Map For The Fun Gap Session

> **Historical (1 Dec 2026).** This maps the case 1a flow before the rebuild. The AW-399 rebuild and docs/design/fun-redesign/playtest-2026-12-04.md supersede it. It is kept as evidence for AW-394 and AW-395.

Task AW-390 (issue #570). Written 1 December 2026 from the code on main `bcd04e2`. This page records what a case 1a game does today, so the founder can mark the moments that should excite. It recommends nothing.

## What this page is, and how to read it

- **What it shows:** every moment a player sees in a 1a game, in play order, with the screens, the timers and where any story text lives.
- **What is fixed:** the facts below come from reading the arc file, the screens and the Battle of Wits package. The labels say how sure each claim is.
- **What is open:** the founder's marks. Nothing here says which moments are good or bad.
- **How to review:** read Part 1 with the game in mind, put a mark beside each moment that should excite, and say what it needs (story beat, host line, visual, sound, player action, timing). Parts 2 to 4 are evidence for the marking.
- **What follows:** the fun gap session, then the flow and storyboard in AW-390.

**Labels.** *Verified* means I read the code or file that says it. *Inferred* means it follows from verified facts but nobody ran it. Nothing here was run: this is a read of the build, not a playtest. The founder's own play on 1 December is the only run evidence, and it is quoted from #570.

**Hard limit kept.** I did not open anything under `nightcap/cases/`. Where a moment's content lives only in the case file, the table says "case content, not read".

**How the game starts (verified).** `scripts/host_game.py` loads arc `nightcap-agency-race-1a` (`scripts/host_game.py:35`), which is `nightcap/agency-race-1a.arc.json`. It prints a TV address and a phone address (`scripts/host_game.py:431-432`). The first player to join is the host and uses the phone **Menu** to **Start game**, **Move on**, **Pause** (`docs/roadmap/operations/session-1-host-cheat-sheet.md`; `dashboard/src/shell/copy.ts:59-76`).

**Words used.**

| Word | Meaning |
| --- | --- |
| Phase | One timed stretch of the game (scene, choices, mini_game, bridge, commit, reveal, result, recap). Defined in the arc file |
| Ready | A player taps "I'm ready". When every player has, scene, choices and bridge end early (`engine/session/phases.py:722-725`) |
| Quiz | One run of the Battle of Wits mini-game. The arc has five of them |
| Hold | The 10 seconds after a quiz where the final standing shows (`result_hold_seconds`) |

## Part 1: The map, one row per moment

Every timer is cited to a file and line. "TV" is the shared screen; "Phone" is each player's phone. Story text means any written line meant to tell the story or voice a character.

Timers that all phases share: each phase gets a deadline of `seconds` from the arc file when entered (`engine/session/phases.py:496`). The engine checks once a second (`api/tick_loop.py:33`). When the deadline passes, the phase ends and the next one starts (`engine/session/phases.py:726-727`, then `_end`).

### Before play

| # | Moment | TV shows | Phone shows | Player must do | Timer and what happens when it ends | Story or character text | Sound, image, animation |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | Room open | "NIGHTCAP", "Join on your phone", a QR code, the room code, "N seated. The host can start the game." or "Needs 2 or more players to start.", a list of names (`dashboard/src/screens/DisplayScreen.tsx:90-120`; `dashboard/src/shell/copy.ts:10-25`) | Join form: name, room code, Join. After joining: "You are in, [name]. Waiting for the host to start. Look at the TV." and the names at the table (`dashboard/src/screens/WaitingScreen.tsx:146-152`) | Scan the QR or type the code, enter a name. Players see no character or role yet | None. Waits for the host | None | A QR image fetched from an outside website (`DisplayScreen.tsx:95`). No sound |
| 2 | Host starts | Same room screen until the engine moves | Host taps Menu, then Start game | One person (first joiner) taps Start. Needs 2 to 4 players (arc `min_players` 2, `max_players` 4: `nightcap/agency-race-1a.arc.json:4-5`) | None | None | None |

### Round 1 (arc lines 28 to 40)

| # | Moment | TV shows | Phone shows | Player must do | Timer and what happens when it ends | Story or character text | Sound, image, animation |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 3 | R1 scene | "Round 1" in large type, a 6rem clock, one line, then "Ready:" with each name and a mark (`dashboard/src/screens/round/StoryTv.tsx`; `TvParts.tsx`) | Header with name, "Round 1", clock. "Eyes on the TV." and an "I'm ready" button. A closed "Who you are" drop-down listing what the player holds from the start (`EyesUpPhone.tsx:108-113`) | Read one line. Optionally open "Who you are". Tap "I'm ready" | 30 s (`arc:33`). Ends early when everyone taps ready. At 0:00 the choices phase starts | One line: "Welcome to the agency. Your first brief is ready." (`arc:33`). "Who you are" text is case content, not read | Line appears by a staging timer, first line at once, later lines at least 2 s apart (`dashboard/src/screens/round/staging.ts:16`). No sound |
| 4 | R1 investigate | "Round 1", "Investigate on your phones.", the clock, the ready list. Nothing else (`ThinkingTv.tsx`) | A list "Look into:" of subjects (Person, Place, Object, Record) each with items marked new or seen and a cost. Tap one, then "Spend 1 of your N?", then "Spend it" or "Not now". The finding text shows with "Saved to your notebook." and "Back to the list". Header shows "N left" (`InvestigatePhone.tsx:287-337`). A Notebook tab holds findings | Pick items to spend investigations on, read them, tap "I'm ready" when done | 120 s (`arc:34`). Ends early when everyone is ready. At 0:00 the menu closes; a finding still on screen stays and shows again on the next screen with "Time's up. It's in your notebook." for up to 30 s (`InvestigatePhone.tsx:34`, `copy.ts:120`). Unspent investigations are kept: the budget is 6 for the whole game (`arc:24`; `engine/session/choices.py:102-105`) | Every subject, item label and finding is case content, not read | None |
| 5 | R1 quiz loads | "Round 1", "Getting the game ready..." (`copy.ts:126`) | Same message inside the phone frame | None | Phase cap 600 s (`arc:35`). A last resort: a quiz still going at the cap is cancelled (`engine/session/mini_game_phase.py:399`) | None | None |
| 6 | R1 quiz, question 1 (choice) | "Battle of Wits", a countdown, "Question 1 of 3", the question, the four answers as plain lines, "Still in: [names] (2 lives)" (`nightcap/mini_games/battle-of-wits/client/renderer.ts:264-282`) | "Battle of Wits", countdown, "Question 1 of 3", the question, "You have 2 lives", four answer buttons. After tapping: "Answer locked" (`renderer.ts:284-320`) | Tap one answer within 15 s. No instructions are shown first | 15 s (`definitions/0.1.0.json:12`). The timer always runs to zero: an answer from everyone does not end it early (`_battle_of_wits.py:233-239`, `285-326`, verified: no early-end path). A missing answer costs a life | The question is invented sample text: "The Moonray Cafe sets out two cups at each of two tables. How many cups is that?" (`server/questions-0.1.0.json`). Not about the case | Countdown text only. No sound |
| 7 | R1 quiz, reveal 1 | "Correct answer: ...", "Out this question", "Got it right: [names]", "Running ranking" with lives and points | "Correct answer: ...", "You have N lives", "Your score: N pts" | Wait | 5 s (`definitions/0.1.0.json:14`). Then the next question opens (`_battle_of_wits.py:328-347`) | None | None |
| 8 | R1 quiz, question 2 (sort) | Same layout with the four cards listed | "Question 2 of 3", four cards with Up and Down buttons and a drag handle, "Lock order". The lowest scorer among players still in gets the first card pre-placed, marked "(pre-placed)" (`renderer.ts:184-262`; `_battle_of_wits.py:406-420`) | Put four ferry times in order (the prompt text) and tap Lock order | 20 s (`definitions/0.1.0.json:13`). Always runs to zero. Then reveal | "Put these fictional ferry departures in order from earliest to latest." (invented sample, not about the case) | None |
| 9 | R1 quiz, reveal 2 | As 7 | As 7 | Wait | 5 s | None | None |
| 10 | R1 quiz, question 3 (choice) | As 6 | As 6. Lowest scorer gets two wrong answers struck through, not explained | Tap one answer | 15 s | "A robot faces north at a crossroads and turns right once. Which way does it face now?" (invented sample) | None |
| 11 | R1 quiz, reveal 3, then end | As 7 | As 7 | Wait | 5 s. The quiz ends after the 3rd question because the bank has only 3 (`server/questions-0.1.0.json`; README of the package states it) or earlier when one player is left (`_battle_of_wits.py:93-95`, `341-344`). The phase then enters the hold | None | None |
| 12 | R1 hold ("Final standing") | "Final standing": placings revealed lowest first, 450 ms apart, winner last, then "Back to the story shortly." (`renderer.ts:366-405`, `TIER_DELAY_MS` at line 36) | "Final standing", "Back to the story shortly.", a "Ready" button. A card "You earned one more investigation." with OK, for the top-ranked player or players only (`dashboard/src/screens/round/RewardCard.tsx`; arc `reward` at `arc:39`). If every player is tied at the top, nobody gets it (`engine/session/mini_game_reward.py` header) | Optionally tap Ready or OK | 10 s (`arc:35`). Ends early when everyone taps Ready (`engine/session/phases.py:704-708`). At 0:00 the bridge starts | None | A staged reveal of the standing, 450 ms per step. No sound |
| 13 | R1 bridge | "Round 1", clock, one line, ready list (same screen as 3) | "Eyes on the TV.", "I'm ready", "Who you are" | Tap Ready or wait | 10 s (`arc:36`). Early end on all ready. Then round 2 scene | "Back to your desks." (`arc:36`) | As 3 |

### Round 2 (arc lines 41 to 59): two quizzes

| # | Moment | TV shows | Phone shows | Player must do | Timer and what happens when it ends | Story or character text | Sound, image, animation |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 14 | R2 scene | As 3, title "Round 2" | As 3 | As 3 | 30 s (`arc:48`) | "You've got time to follow another lead." (`arc:48`) | As 3 |
| 15 | R2 investigate | As 4 | As 4; the menu now includes any investigation earned in round 1 | As 4 | 120 s (`arc:49`) | Case content, not read | None |
| 16 | R2 quiz A, 3 questions, reveals, hold | As 5 to 12. Same three invented questions as round 1, same order (inferred: `use_history` sorts by last asked and all three were asked; `_battle_of_wits.py:123-153`) | As 5 to 12 | As 6 to 12 | Questions 15 + 20 + 15 s, reveals 3 x 5 s, hold 10 s. Cap 600 s (`arc:50`). Binding id `round-2-control`, still Battle of Wits (`arc:56`) | The same three invented questions | None |
| 17 | R2 quiz B, 3 questions, reveals, hold | As 16 | As 16 | As 16 | Same timers. Cap 600 s (`arc:51`). Binding `round-2-race` (`arc:57`) | The same three invented questions a second time in the round | None |
| 18 | R2 bridge | As 13 | As 13 | As 13 | 10 s (`arc:52`) | "The next brief is ready." (`arc:52`) | As 3 |

### Round 3 (arc lines 60 to 75)

| # | Moment | TV shows | Phone shows | Player must do | Timer and what happens when it ends | Story or character text | Sound, image, animation |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 19 | R3 scene | As 3, "Round 3" | As 3 | As 3 | 30 s (`arc:67`) | "Look back at what you've found." (`arc:67`) | As 3 |
| 20 | R3 investigate | As 4 | As 4 | As 4 | 120 s (`arc:68`) | Case content, not read | None |
| 21 | R3 quiz, hold | As 16 | As 16 | As 16 | Cap 600 s (`arc:69`). Binding `round-3-race` | The same three invented questions | None |
| 22 | R3 bridge | As 13 | As 13 | As 13 | 10 s (`arc:70`) | "One round left." (`arc:70`) | As 3 |

### Round 4, "the final race" (arc lines 76 to 89)

| # | Moment | TV shows | Phone shows | Player must do | Timer and what happens when it ends | Story or character text | Sound, image, animation |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 23 | R4 scene | As 3, "Round 4" | As 3 | As 3 | 30 s (`arc:82`) | "This is your last opportunity to investigate before the final race." (`arc:82`) | As 3 |
| 24 | R4 investigate | As 4 | As 4 | As 4 | 120 s (`arc:83`) | Case content, not read | None |
| 25 | R4 "final race" quiz, hold | As 16. Title is "Round 4". Nothing marks it as the final race on screen (verified: no screen reads `binding_id`) | As 16 | As 16 | Cap 600 s (`arc:84`). Binding `final-race`, the same Battle of Wits, the same reward of one investigation (`arc:87`) | The same three invented questions a fifth time | None |

There is no bridge after round 4 (`arc:82-85`). The quiz hold ends and Last Call starts at once.

### Last Call to the end (arc lines 90 to 122)

| # | Moment | TV shows | Phone shows | Player must do | Timer and what happens when it ends | Story or character text | Sound, image, animation |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 26 | Last Call | "Last Call", the clock, "Build your theory on your phone. Then lock it.", each name with Locked or Not locked (`dashboard/src/screens/endgame/LastCallTv.tsx`) | "Your theory": a choose-one for each answer slot, a "Proof" choose-one, "Saved as you go.", "Lock my theory", then "Lock it? You can't change it after this." (`TheoryPhone.tsx:92-180`) | Pick answers and proof from lists, lock | 150 s (`arc:95`). Ends early when everyone has locked (`engine/session/phases.py:716-721`). At 0:00 each complete draft is locked as it stands; anyone without a complete draft is recorded as "no theory" (`engine/session/commit_phase.py:592-660`) | The slots and choices are case content, not read | None |
| 27 | The accused | "The accused", then one line per player "[name] accuses [answer]", one at a time, 2 s each (`AccusedTv.tsx:8`) | "Eyes on the TV." only | Watch | 15 s (`arc:95`). No ready button on this screen, so it runs to zero (verified: `EyesUpEndgame.tsx` has no ready control) | The answer labels are case content, not read | One line at a time, 2 s apart. No sound |
| 28 | The Truth | "The Truth", clock, the case's closing lines one at a time, ready list | "Eyes on the TV.", "I'm ready", "Who you are" | Read; tap Ready to skip ahead | 60 s (`arc:103`). Ends early on all ready. The lines come from the case (`arc:103`, `source: case_closing`; `engine/session/phases.py:574-586`) | Case content, not read | Staged one line at a time, 2 s floor between lines |
| 29 | Verdict | "The Verdict": each other player "[name] solved it." or "did not solve it.", then the winner last and larger with "Their proof: ...", plus the reason ("won more mini-games", "placed higher in the mini-games", or "A tie. They share the win."), or "Nobody solved it. The case wins." (`VerdictTv.tsx`) | "Eyes on the TV." | Watch | 20 s (`arc:112`). Runs to zero (no ready control) | Fixed sentences; proof label is case content, not read | Staged steps, 2 s apart |
| 30 | Postmortem | "Postmortem": one line per player, "[name]: [line]" (`PostmortemTv.tsx`) | "Postmortem", "Your theory" with each slot marked Right or Wrong (`ResultPhone.tsx:89-110`) | Read | 20 s (`arc:115`). Runs to zero. The arc has no per-player lines, so every player gets the fallback "Thanks for taking the case." (`arc:116-118`, verified) | The one fallback line | Staged one at a time |
| 31 | Thanks and survey | "Thanks for playing. Answer three quick questions on your phone." and who has answered (`ThanksTv.tsx`) | Three questions: "How fun was it?", "Did you feel like a detective?", "Play again?", an optional comment, Send (`dashboard/src/screens/survey/SurveyPhone.tsx`) | Answer | No timer. The host ends the game from the Menu | None | None |

## Part 2: Time per phase and for a whole game

All numbers come from the timers cited above. Labels: the arc and package timers are verified; the totals are my arithmetic (inferred); how long real players take is not known.

**Quiz length (inferred from verified timers).** The bank has 3 questions (verified: `nightcap/mini_games/battle-of-wits/server/questions-0.1.0.json`). Questions take 15 s (choice), 20 s (sort), 15 s (choice), each followed by 5 s of reveal: 20 + 25 + 20 = **65 s** for a full quiz. A quiz can end earlier when only one player is left with lives (`_battle_of_wits.py:93-95`). With 2 lives, the earliest end is after question 2: 20 + 25 = **45 s**. Add the 10 s hold: **75 s** typical, **55 s** earliest.

**Time per phase (all timers run out):**

| Phase | Seconds | Where it comes from |
| --- | --- | --- |
| Scene | 30 | `arc:33, 48, 67, 82` |
| Investigate | 120 | `arc:34, 49, 68, 83` |
| Quiz plus hold | 75 | Inferred, see above |
| Bridge | 10 | `arc:36, 52, 70` |
| Last Call | 150 | `arc:95` |
| The accused | 15 | `arc:95` |
| The Truth | 60 | `arc:103` |
| Verdict | 20 | `arc:112` |
| Postmortem | 20 | `arc:115` |

**Per round and whole game, timers running out (inferred):**

| Part | Seconds | Time |
| --- | --- | --- |
| Round 1: 30 + 120 + 75 + 10 | 235 | 3:55 |
| Round 2: 30 + 120 + 75 + 75 + 10 | 310 | 5:10 |
| Round 3: 30 + 120 + 75 + 10 | 235 | 3:55 |
| Round 4: 30 + 120 + 75 (no bridge) | 225 | 3:45 |
| Last Call and accused: 150 + 15 | 165 | 2:45 |
| The Truth | 60 | 1:00 |
| Verdict and postmortem: 20 + 20 | 40 | 0:40 |
| **Play total** | **1270** | **21:10** |

The lobby and the survey have no timer, so they are extra.

**By player count (inferred).** The timers do not depend on how many people play, so the ceiling is the same at both sizes.

| Players | Ceiling (every timer runs out) | What shortens it |
| --- | --- | --- |
| 2 | 21:10 | Two people tap Ready sooner, so scenes, investigations and bridges may end early. A quiz can end at 45 s instead of 65 s when one of two players loses both lives, which saves up to 20 s each, up to 100 s over five quizzes (about 19:30 at the shortest quizzes) |
| 4 | 21:10 | Four people must all tap Ready, so early ends are less likely. Quizzes are likelier to run all 3 questions because 4 players are less likely to leave one standing |

**Where the 21:10 goes (inferred):**

| Kind of time | Seconds | Share |
| --- | --- | --- |
| Investigate (TV shows a clock and one sentence) | 480 | 38% |
| Battle of Wits, five quizzes with holds | 375 | 30% |
| Scene and bridge lines (one sentence each) plus The Truth | 210 | 17% |
| Last Call and the accused | 165 | 13% |
| Verdict and postmortem | 40 | 3% |

The shortest possible game, everyone tapping Ready at once and locking at once, is about 6 minutes (five quizzes at 45 s each = 225 s, plus the 55 s of verdict, accused and postmortem that have no ready button, plus a few seconds each). Inferred. The founder's 2-player run is the only real timing.

## Part 3: The AW-390 findings, and where each shows up

Quoted findings are from `docs/roadmap/tasks/AW-390-*.md` and issue #570.

### Finding 1: "Where is the story unfolding?"

| Moment | Evidence | Label |
| --- | --- | --- |
| 3, 13, 14, 18, 19, 22, 23 | The only story text in the arc is seven one-sentence lines (`arc:33, 36, 48, 52, 67, 70, 82`). The scenes are 30 s each and the bridges 10 s each | Verified |
| 4, 15, 20, 24 | The TV shows only "Investigate on your phones." and a clock for 120 s, four times (480 s). The story the players read lives on their own phones as findings | Verified |
| 5 to 12, 16 to 17, 21, 25 | Five quizzes (375 s) show invented trivia unrelated to the case (`server/questions-0.1.0.json`). The TV and phone title is "Round N", not the agency or the case | Verified |
| All | The host persona Vesper does not appear on any screen. The arc says the narrator is a "host_persona" (`arc:10-16`) but the lines are the seven sentences above, with no speaker. Vesper is not named in the dashboard code (searched) | Verified |
| All | Lines carry voice, emotion and lighting hints, and the screens ignore them (`staging.ts` header comment). No audio or image exists in the dashboard (searched for image, audio and font files: none; page font is Georgia, `dashboard/src/index.css:26`) | Verified |
| 28 | The only long story is The Truth at the very end, 60 s, from the case file. Players have seen no staged story before it | Verified (length), case content not read |

### Finding 2: "Timer after timer, no understanding of what to do"

| Moment | Evidence | Label |
| --- | --- | --- |
| All | Count of phases that show a clock on the TV or phones: 4 scenes, 4 investigations, 3 bridges, 5 holds, plus Last Call, accused, Truth, verdict, postmortem. Inside the quizzes there are 15 question timers and 15 reveal timers on top | Verified count from the arc and the package |
| 6, 8, 10 | A question that every player has locked still runs to zero (no early end: `_battle_of_wits.py:233-239`, `285-326`) | Verified |
| 3, 13 | The only instruction in a scene is one sentence of story. Nothing says "tap I'm ready" except the button on the phone | Verified |
| 4 | The TV says "Investigate on your phones." The phone says "Look into:" and a list. Nothing explains that there are 6 investigations for the whole game or that they carry across rounds | Verified |
| 6 | No rules screen precedes Battle of Wits. Lives, the lowest-scorer help, "no speed bonus" and what winning gives are in the package README and not on any screen (`renderer.ts` shows only "You have N lives") | Verified |
| 12 | The reward ("You earned one more investigation") appears on a phone card, not the TV, and the next opportunity to use it is one phase later | Verified |
| 27, 29, 30 | No ready control, so these run to zero | Verified |

### Finding 3: "Battle of Wits was boring"; pacing like a party trivia game

| Moment | Evidence | Label |
| --- | --- | --- |
| 6 to 11 and 16, 17, 21, 25 | The bank holds 3 invented questions (cups, ferry times, a robot turn). All five quizzes ask the same three in the same order (README of the package: "every later quiz repeats them"; order inferred from `use_history`). The README says about 40 are needed | Verified (bank), inferred (order) |
| 6 | No speed bonus (package README). A correct answer is worth 4 points whether it is locked at 1 s or 14 s | Verified |
| 6, 8, 10 | Players answer in silence. The TV shows plain lines of text and the names still in | Verified |
| 6 to 11 | Each question has a 5 s reveal and a fixed timer even when all have answered, so about 20 to 25 s per question regardless of how fast players are | Verified |
| 7, 9, 11 | The reveal shows the correct answer and a running ranking as text lists | Verified |
| 12 | The final standing is revealed lowest first with a 450 ms step and no sound | Verified |

### Finding 4: "Disjointed"

| Moment | Evidence | Label |
| --- | --- | --- |
| 5 to 12 and the other quizzes | The only link between a quiz and the case is the reward of one investigation to the top-ranked player (`arc:39, 56-57, 73, 87`). The questions are not about the case | Verified |
| 25 | The "final race" is the same game with the same reward as round 1. Its reward cannot be spent: no investigate phase follows round 4 (`arc:76-89`, then `arc:90-98`) | Verified (arc), inferred (a late grant has no use) |
| 12, 13 | Hold, then bridge, then scene: three screens in a row between a quiz and the next investigation, each with its own clock | Verified |
| 13, 18, 22 | Bridge lines ("Back to your desks.", "The next brief is ready.", "One round left.") say nothing about what just happened in the quiz or the case | Verified |
| 26 | The Last Call slots come from the case. Nothing between rounds 1 and 4 tells players what the slots will be | Inferred (case not read) |
| 29 | The verdict names mini-game wins only as the tie-break (`VerdictTv.tsx`). Quiz scores are never shown as one running total across the game | Verified |

### Finding 5: "UI, art, style and writing felt like AI slop"

| Moment | Evidence | Label |
| --- | --- | --- |
| All | No image, sound, video or font files in `dashboard/` (searched). The QR code is the only picture, and it is fetched from an outside service (`DisplayScreen.tsx:95`) | Verified |
| All | The screen words are system copy ("Look into:", "Spend 1 of your 6?", "Spend it", "Not now", "Eyes on the TV.", "Saved to your notebook.": `copy.ts`) | Verified |
| 6 to 11 | Quiz screens are plain paragraphs and buttons built in code (`renderer.ts`) with no styling beyond size | Verified |
| 3, 13 and others | The seven story lines are short and generic. Whether they match the line libraries cannot be judged here. The line libraries and mood boards are not loaded by any running code (only two test files mention them) | Verified |
| 4, 15, 20, 24, 26, 28 | Findings, subjects, Last Call slots and The Truth are case content, not read | Not assessed |

### Finding 6: "It didn't feel like a game at all"

| Moment | Evidence | Label |
| --- | --- | --- |
| 4 | The main player action in 38% of the time is choosing from a list and reading text | Verified (action), inferred (share) |
| All | Players cannot affect each other outside the quiz ranking: the phone has no share, trade, challenge or sabotage control (screens read: `InvestigatePhone`, `EyesUpPhone`, `TheoryPhone`) | Verified for the screens read |
| 6 to 11 | A quiz of 3 questions is about a minute. A 2-player run is over in 2 or 3 questions when someone loses both lives | Inferred |
| 12 | No running scoreboard across rounds. Only the quiz's own standing | Verified |
| 26 | The decision with the highest stakes, the theory, is a set of list pickers | Verified |

## Part 4: Intended versus built

Where a design page promises something the build does not do. Each row names the source and the code.

### From the 1a page (`docs/design/session-1-variants/1a-agency-race.md`)

| Promised | Built | Label |
| --- | --- | --- |
| Five mini-games in **three** rounds | Five quizzes in **four** rounds (arc beats `round_1` to `round_4`) | Verified |
| Round 2 plays Search and Find as the control | Round 2 plays Battle of Wits twice (`arc:56-57`). Search and Find is not bound anywhere in the arc. A package `nightcap/mini_games/scene-sweep` exists with no client | Verified |
| Round 1 easy trivia, round 2 case questions, round 3 logic and mental math, final race mixed | One bank of 3 invented questions, the same in every quiz. No case questions | Verified |
| Ten seconds a question | 15 s for a choice, 20 s for a sort, plus 5 s reveal (`definitions/0.1.0.json:12-14`) | Verified |
| The host frames the group as agents of a competing agency; "On each phone the player is an agent with a rivalry card" | The agency appears in two lines ("Welcome to the agency...", "Back to your desks."). No rivalry card on any phone screen read; "Who you are" lists what the player holds, and its content is case content, not read | Verified (screens), content not read |
| The host speaks; "The Pelican Detective Agency has a new client and no budget..." (an invented example) | No host voice or named host on any screen | Verified |
| The score is shown loudly | No scoreboard across rounds. Standing appears inside each quiz and as the verdict tie-break reason | Verified |
| Final race, "bigger prize" (the 1a table) | Same reward as every quiz: one investigation (`arc:87`), and it has no later investigate phase to spend it in | Verified |
| The final race runs back to back with Last Call | True: no bridge after round 4, Last Call follows the hold | Verified |
| Survey adds "How much did you want to beat the others?" and "Did the same kind of game coming back each round get dull?" | The survey asks only fun, detective, play again, comment (`SurveyPhone.tsx:15-23`, `copy.ts:177-185`). The AW-354 wording was not found in the screen | Verified |
| "Ready if": Battle of Wits played on its own first; question bank and host lines written | The bank is 3 questions; host lines are 7 sentences. Whether the on-its-own play happened is not in the code | Verified (bank, lines) |

### From the host design (`docs/design/the-host.md`)

| Promised | Built | Label |
| --- | --- | --- |
| Vesper is "the single most important character"; text on the TV in the display face | Not on any screen (code search) | Verified |
| Every session has three shifts and a wink; an opening line that ends before the death; a three-part Reveal (grave, delighted, ordinary) | No Vesper lines in the arc. The reveal is whatever the case's closing lines are (case content, not read) | Verified (arc) |
| Race-master moods: countdown, evidence wave, nudge, superlative (D-087) | No such lines, and the TV shows a bare clock | Verified |
| "If the UI needs to explain a rule, the UI explains it" | No rule is explained before Battle of Wits | Verified |
| Lines carry mood and beat tags and hints | The arc lines carry none and the screens ignore hints (`staging.ts` header) | Verified |
| 15 line libraries and 12 mood boards exist | Written and unused by the game. Only two tests mention the libraries (`engine/tests/test_line_libraries_untouched.py`, `engine/tests/test_slot_registry.py`) | Verified |

### From the GDD (`docs/gdd/nightcap/`)

| Promised | Built | Label |
| --- | --- | --- |
| 04: before first use, a mini-game says what the player is doing, what success changes and what is contested | Battle of Wits has no pre-game explanation | Verified |
| 04: major mini-games reconnect to the murder; fun first | The only reconnection is one extra investigation to the top player | Verified |
| 04: skinned to the story "when natural" | Not skinned: the title is "Battle of Wits" and the questions are about cups, ferries and a robot | Verified |
| 02: progressive contextual teaching for spending and sharing | Spending is explained ("Spend 1 of your 6?"). Nothing says whether a finding is private or shareable | Verified (screen text) |
| 03: living suspect cards, claim transcript, notebook organised by entity | The notebook groups findings by subject and round (`Notebook.tsx:74-105`). I saw no suspect cards or transcript in the screens | Verified for the screen, case content not read |
| 06: story reacts to player actions (opportunities close, suspects become guarded) | No reaction event in the 1a flow: phases run on timers and a fixed arc (`engine/session/phases.py`) | Inferred (no reaction code found in the files I read) |
| 08: the Postmortem uses real callbacks and recognition | Every player gets the same fallback line (`arc:116-118`) | Verified |
| 08: The Truth is a cinematic reconstruction | Staged text lines with a 2 s floor, no image or sound | Verified (staging), content not read |
| AW-390 "what exists today": no tool to stage a story moment as sound, image, text and timing (D-070) | Confirmed: the only staging is `useStagedLines` (text) and the 450 ms standing reveal | Verified |

## Source files read

Arc: `nightcap/agency-race-1a.arc.json`. Host script: `scripts/host_game.py` and the host cheat sheet. Engine: `engine/session/phases.py`, `mini_game_phase.py`, `mini_game_reward.py`, `commit_phase.py`, `choices.py`, `closing.py`, `recap.py`; `engine/mini_games/plugins/_battle_of_wits.py`. Screens: `dashboard/src/screens/**`, `dashboard/src/shell/**`. Mini-game: `nightcap/mini_games/battle-of-wits/**`. Design: the 1a page, its README, `the-host.md`, `docs/gdd/nightcap/01-authoritative-gdd/`. Nothing under `nightcap/cases/` was opened.
