---
id: engineeringpractice.conventions.fun-bar
namespace: engineering-practice
title: Nightcap Fun Bar
owner: Nico Janssen
status: draft
review_by: "2027-01-15"
sensitivity: internal
source: authored
tags: []
supersedes: []
---

# Nightcap Fun Bar

> Current version: v0 (draft for the founder to edit; nothing here is approved)
> Last updated: 2026-12-01
> Status: Draft. Becomes the bar only when the founder approves it in his own words.
> Canonical path: docs/conventions/fun-bar.md
> Tasks: AW-390 (#570, make case 1a feel like a game), AW-389 (#565, make Battle of Wits fun)
> Companion: `docs/conventions/mini-game-authoring.md` says how a mini-game is built; this page says when it is good enough to play.

## 1. What this page is for

**Goal.** The 1 December playtest of case 1a "didnt feel like a game at all" (#570), and Battle of Wits had "no content, no immersion, and no excitement" (#565). Both were built to pass tests, not to be fun. This page is the standard every game moment and every mini-game must meet before anyone calls it done.

**How the founder uses it.** It is a checklist. After one play of case 1a or of a single mini-game, the founder and the testers walk through section 4 and mark each line pass or fail. A failed "must pass" line means the thing is not done, whatever the tests say. A failed "should pass" line goes on the fix list.

**What this draft is.** A starting point for a design session. Every line can be cut, merged or reworded. Section 5 lists where it clashes with the current game design document (the GDD) and recorded decisions; the founder decides each one. Section 6 lists open questions.

**How to read the labels.**

- **G1 to G10** are whole-game criteria (section 2.1). **M1 to M10** are mini-game criteria (section 2.2).
- **F1 to F14** are the fourteen candidate criteria in the benchmark study, `docs/design/fun-redesign/party-game-benchmarks.md` section 3 (on PR #578 until it merges). Each line below says which candidate it comes from.
- Evidence labels follow the benchmark study: **Verified** (in a source that was opened and read), **Search-only** (seen only in a search summary), **Inferred** (a conclusion drawn from those), and **Founder** (the founder's own words in #570 or #565).

## 2. The bar

Each criterion is one sentence, a check a person can make during or after one play, and a pass or fail rule.

### 2.1 Whole game (case 1a from arrival to reveal)

| # | Criterion | How to check it in one play | Pass or fail | Evidence |
|---|---|---|---|---|
| G1 | **The first minute pulls you in.** Within the first minute the story starts on screen (a place, a death, a host) and every player knows their first action. | Observer starts a stopwatch at the first screen and notes when each player first acts without help. | Pass if every player has acted and the story has begun by one minute. | Founder: "Where is the story unfolding?" (#570). F1, F14; benchmark 1.12 and 1.13 (Verified). |
| G2 | **The story moves every few minutes.** In any five-minute stretch something changes in the case, and players can say what. | Observer pauses once at a random point: "What do we know now that we did not know five minutes ago?" | Pass if each player names something new. | F8; benchmark 1.10, 1.11, 1.13 (Verified). Founder: "random actions are being thrown at us" (#570). |
| G3 | **A voice runs the tempo.** Between segments the host says what just happened and what comes next; no unexplained silence or blank wait over about three seconds. | Observer marks every gap where nothing tells players what is happening. | Pass if there are no unexplained gaps. | F3; benchmark pattern 2 (Verified for two games, Inferred for the rest). |
| G4 | **Every timer has a reason.** Players can say why a timer exists and what happens at zero. | After the play, point at three timers and ask each player "What was that timer for?" | Pass if every player answers all three. | F4; benchmark 1.4, 1.6 (Verified). Founder: "timer after time propelling us forward with no understanding of what to do" (#570). |
| G5 | **What you did mattered.** After each action, players can tell what it changed: a clue found, an opportunity won or lost, a lie caught. This is about consequence, not whether a theory is right (see conflict 1). | Ask "Did anything you did change what happened? What?" | Pass if each player names at least one change they caused. | F9; benchmark pattern 8 (Verified); GDD "Progressive Contextual Teaching" allows "what state or opportunity changed afterward". |
| G6 | **Nobody is idle.** No player waits more than about 60 seconds with nothing to do, decide or watch with a stake. | Observer logs idle stretches per player. | Pass if no stretch is over 60 seconds. | F10; benchmark pattern 6 (Verified). The 60 second figure is a guess to calibrate (Inferred). |
| G7 | **You know where you are in the evening.** Players can tell roughly how far through the case they are. | At the midpoint ask "How much is left?" | Pass if answers are roughly right (within a round). | F13; benchmark pattern 7 (Verified and Search-only). |
| G8 | **The ending lands.** The reveal is staged with build-up, the truth, and a reaction, and players say who did it and why without help. | Watch the reveal; afterwards ask each player to tell the story of the murder in two sentences. | Pass if each player can, and the room reacts (laugh, groan, argue) at the reveal. | `docs/design/the-host.md` section 6.3; F6; benchmark pattern 4 (Verified and Inferred). |
| G9 | **One look, one sound.** Art, host text, music and screens feel like one world, with nothing that reads as a generic template. | Show three screenshots to someone who has not played: same game? Plus the founder's own check. | Pass if both say yes. | F12; benchmark pattern 9. Founder: "The UI, art, style, and writing felt like AI slop" (#570). |
| G10 | **Moments you remember.** Each player names three specific moments afterwards without prompting, and laughs, groans or arguments were heard during play. | Section 4, step 3. | Pass if every player names three and the observer heard at least one reaction per round. | F11; benchmark 5.1 (Inferred from Jackbox directing notes). |

### 2.2 Mini-game (any one mini-game, for example Battle of Wits)

| # | Criterion | How to check it in one play | Pass or fail | Evidence |
|---|---|---|---|---|
| M1 | **Ten-second start.** A first-timer knows what to do within about ten seconds of the mini-game starting, without reading rules. | Observer times each first-timer from the first mini-game screen to their first sensible input, and notes any "What do I do?" | Pass if nobody asks and everyone acts within about ten seconds. | F1, F2, F14; benchmark pattern 1 (Verified). Founder: "the gameplay is confusing" (#565). |
| M2 | **Staged intro.** The mini-game opens with a short staged moment: the host names the story event that started it, what is at stake, and shows (not tells) how to play, with a practice beat if the rule needs more than two sentences. | Observer checks the intro has all three parts and lasts under about 20 seconds. | Pass if all three parts are present. | F14; GDD `04-minigame-competitive-pulse.md` "Trigger Model" and "Handoff"; D-070. |
| M3 | **Build-up.** Tension rises within the mini-game: a timer heartbeat, a host line partway through, stakes that grow, or a bigger final question. | Observer marks whether the last part of the mini-game feels bigger than the first. | Pass if there is at least one deliberate rise and a finish. | Benchmark 4.2 items 5 and 7 (Inferred from Quiplash and Fibbage, Verified sources). |
| M4 | **The reveal and score are the show.** Each answer, vote or result is revealed with build-up, the result, and a reaction, and the reveal takes longer than the input did. | Time input against reveal for the three biggest moments. | Pass if each reveal is longer than its input and has all three steps. | F6; benchmark pattern 4 (Verified and Inferred); D-070. |
| M5 | **A visible "I got you".** Every player can point to a moment on screen where they beat someone, or were beaten, and by whom. | Ask each player: "Who did you beat, or who beat you, and when?" | Pass if every player names one. | F7; benchmark pattern 5 (Verified). See conflict 2. |
| M6 | **Host lines at every stage.** The host speaks at the intro, at least once during play, at the reveal, and on the way back to the story. | Observer ticks the four stages. | Pass if all four have a line written for this mini-game (not generic filler). | F3; `docs/design/the-host.md` sections 3 and 5; D-070. See conflict 4. |
| M7 | **Placeholder art and sound at every stage.** Intro, play, reveal and return each have at least a placeholder image and a sound cue. | Checked before the play by walking through the stages; confirmed during it. | Pass if no stage is a bare question and timer. | Founder: "the visuals are non-existent (even placeholders) the overall cinema is non-existent (even placeholders)" (#565). D-070, D-090. |
| M8 | **A reason to care about winning.** Before it starts, players know what the winner gets in the story, and afterwards they see it happen. | Ask before play "What do you win?" and after "What changed because of who won?" | Pass if every player answers both. | F9; GDD `04-minigame-competitive-pulse.md` "Design Checks" ("If the score screen vanished, what changed in the murder game"). |
| M9 | **Every task is answerable from what the player sees.** Each question or task can be answered from the screen, the case so far, or common knowledge, and a stuck player gets a rescue (hint, pick-for-me) before the clock ends. | Checked before the play by reading every question; during play the observer logs anyone who ran out the clock with no answer. | Pass if every question passes the read-through and nobody sits blank. | F5; benchmark pattern 3 (Verified). Founder: "Questions are boring and not answerable" (#565). |
| M10 | **Short, with a clear finish, then back to the story.** The mini-game ends with a clear winner moment and hands back to the case in a way players can describe. | Ask "What happened when the game ended, and what did you do next?" | Pass if each player describes the hand-back. | Benchmark pattern 7 (Verified and Search-only); GDD "Handoff". |

## 3. Must pass and should pass

**Must pass (the core seven).** A case or mini-game that fails any of these is not done. This is the benchmark study's suggested core (F1, F3, F6, F7, F8, F9, F11), with the timer reason folded into the host-tempo line.

| # | Must pass | Covers |
|---|---|---|
| 1 | Ten-second start: everyone knows what to do without rules | G1, M1 |
| 2 | The story moves every few minutes and players can say what changed | G2 |
| 3 | A voice runs the tempo and every timer has a reason players can name | G3, G4, M6 |
| 4 | Reveals are staged and take longer than the input | G8, M4 |
| 5 | Every player has a visible "I got you" moment | M5 |
| 6 | What you did, and winning, visibly changed the case | G5, M8 |
| 7 | Every player names three moments unprompted | G10 |

**Entry checks (before any scored play).** M7 (placeholder art and sound at every stage) and the read-through half of M9 (every question answerable) are checked before the play starts. A play that fails them is not scored: fix them first. Inferred reason: the founder's complaints in #565 would be repeated word for word.

**Should pass.** G6, G7, G9, M2, M3, M10, and the during-play half of M9. Failures go on the fix list for the next build; they do not block "done" on their own. G9 (one look, one sound) may move to must pass once an art route is chosen (AW-390 scope item 3).

## 4. Test script

Roles: the founder plays. One observer who is not playing holds the log sheet. At least one player has never seen the case or mini-game.

**Before the play (5 minutes)**

1. Run the entry checks: walk every stage for placeholder art and sound (M7) and read every question (M9). Stop here if either fails.
2. Print or open the log sheet below. Start a stopwatch at the first screen.

**During the play (observer only; players are not interrupted except once)**

1. Tally every "What do I do?" or blank wait over ten seconds, by screen (M1, G1).
2. Mark every silent or unexplained gap over about three seconds (G3).
3. Log any player idle over 60 seconds (G6) and anyone who ran out a clock with no answer (M9).
4. Tick a mark for every laugh, groan or argument, by round (G10).
5. For the three biggest reveals, time the input and the reveal (M4).
6. Once, at a random point, pause and ask the room: "What do we know now that we did not know five minutes ago?" (G2). At the midpoint, ask "How much is left?" (G7).

**Straight after the play (10 to 15 minutes)**

1. Before anyone talks about the game, each player writes down or tells the observer, alone, **three moments they remember**. No examples, no prompts. Record them word for word (G10).
2. Then ask each player, one at a time:
   - "Who did you beat, or who beat you, and when?" (M5)
   - "What did winning get you, and what changed because of it?" (M8, G5)
   - Point at three timers: "What was that timer for?" (G4)
   - "Tell me the story of the murder in two sentences." (G8)
   - "Did it feel like a game? Was it fun?" (the founder's own question, last, so it does not colour the others)
3. Show three screenshots to someone who did not play: "Is this one game?" (G9)

**Scoring**

1. Mark each G and M line pass or fail, with one line of evidence (a tally, a quote).
2. Any failed must-pass line means "not done". List the failures with the moment they happened.
3. Post the score sheet as a comment on the task's GitHub issue the same day, with the three-moment answers quoted.

**Log sheet (copy per play)**

| Line | Pass or fail | Evidence (tally, time, quote) |
|---|---|---|
| G1 to G10 | | |
| M1 to M10 | | |
| Three moments, player 1 | | |
| Three moments, player 2 | | |
| Three moments, players 3 and 4 | | |

## 5. Conflicts with the current GDD and decisions (founder decides)

Each conflict names where it lives, the options, and a recommendation. None is decided here.

### Conflict 1: confirming you are right versus "No correctness confirmation before final commitment"

**Where.** `docs/gdd/nightcap/01-authoritative-gdd/02-investigation-deduction.md`, "Evidence & Fairness" ("No correctness confirmation before final commitment.") and "Progressive Contextual Teaching" (onboarding must not explain "whether their emerging theory is correct").

**The pull.** The benchmark study found that games where players never learn whether they are on track (Hunt A Killer) are criticised for it, while those with a confirm step or score (Return of the Obra Dinn, Sherlock Holmes Consulting Detective) are praised (benchmark section 6.1, conflict 1; Verified). G5 and M8 need some feedback.

**Options.**

- A. Keep the GDD rule as written. The fun bar asks only "what changed" (G5), never "you are right".
- B. Keep the rule for the murder theory, and say plainly that facts and mini-game answers can be confirmed: a quiz answer is right or wrong, an alibi checks out or does not. Players learn where they stand on pieces, not on the whole.
- C. Relax the rule: one mid-game "warmer or colder" signal on the theory.

**Recommendation: B.** It keeps the deduction in players' hands (the GDD's core law) while ending the "never knowing" problem. It also makes explicit what Battle of Wits already does. Founder decides.

### Conflict 2: a visible "I got you" versus opportunity-first rewards

**Where.** `docs/gdd/nightcap/01-authoritative-gdd/04-minigame-competitive-pulse.md`, "Reward Boundary" (minigames are "opportunity-first": priority, access, information, not points) and "Core Laws" (same challenge for all players, no hidden outcome manipulation, graduated ranking).

**The pull.** M5 asks every player to see a moment where they beat someone. Opportunity rewards (who gets priority) are quiet by default, and most mini-game ideas have players play the same task side by side and compare at the end (benchmark section 6.1, conflict 2; Verified reading of the idea bank).

**Options.**

- A. Keep opportunity rewards, but stage the taking: the host names who beat whom, and the winner visibly takes the prize (a clue card slides to their phone, a suspect is theirs to question first).
- B. Add a running points score next to the opportunity rewards.
- C. A, plus design at least one session 1 mini-game where points or wins come from other players' choices (bluffing, guessing each other), so the "got you" is person against person.

**Recommendation: C.** A alone keeps the GDD intact and fixes visibility; adding one head-to-head mechanic gives the strongest "got you" the benchmark found (benchmark pattern 5, Verified). B adds a second scoreboard that the GDD's graduated ranking already covers. Founder decides.

### Conflict 3: a mini-game after every round versus story-triggered windows

**Where.** D-113 in `docs/product/decisions-log.csv` (every beat is a round "ending in a story-wrapped mini-game"), amended by D-136 (more than one per round up to a flexible cap; no mechanic repeats in a playthrough). Against `docs/gdd/nightcap/01-authoritative-gdd/04-minigame-competitive-pulse.md`, "Trigger Model" (a "story-triggered hybrid"; mini-games should not feel "like a scheduled mode transition"), with frequency listed under "TESTING".

**The pull.** G2 and M2 ask that the story visibly cause each mini-game. A fixed "round ends, mini-game starts" rhythm is what the founder felt as "timer after time" and "disjointed" (#570; Inferred link). D-136's no-repeat rule also means session 1 needs as many distinct mechanics as it has mini-games.

**Options.**

- A. Keep D-113 and D-136 as they are, and add a fun-bar rule: every mini-game opens on a story event the host names (M2). If a round has no natural trigger, redesign the round's story, not the mini-game.
- B. Make mini-games story-triggered only: a round may have none, and frequency is set by playtest.
- C. Every round has a competitive moment, but it may be a short contest inside the investigation rather than a full mini-game.

**Recommendation: A.** It keeps the founder's own rule ("mini games should be after each beat") and fixes the felt problem at its cause, the missing story trigger. Revisit B only if the next play still feels scheduled with good triggers in place. Founder decides.

### Conflict 4: host lines at every stage versus the host's current limits

**Where.** `docs/design/the-host.md`, section 6 (three signature beats per session: the Opening, the Wink once per session, the Reveal) and section 7 ("Never fires as text-to-speech in v1"; host lives on the TV as text).

**The pull.** G3 and M6 ask for host presence at every segment and every mini-game stage, far more than three beats. With no voice, "a voice runs the tempo" has to work as text on the TV plus sound.

**Options.**

- A. Keep the three signature beats as the big moments, and add short "tempo lines" (what happened, what is next) at every segment and mini-game stage, as text with a sound cue.
- B. Keep the host to the three beats; use plain on-screen captions for tempo.
- C. Revisit text-to-speech for v1.

**Recommendation: A.** The signature beats stay special; tempo lines are small and come from the line libraries. C reopens a cost and quality decision (D-066) and is not needed to test the bar. Founder decides.

### Conflict 5 (smaller): knowing where you are versus not measuring time

**Where.** D-136 ("Dont get to hung up on trying to measure the amount of time to play the game"); `02-investigation-deduction.md` "TESTING" lists "runtime and pacing" as open.

**The pull.** G7 asks players to know how far through they are.

**Options.** A. G7 asks only for a visible progress cue (for example "round 2 of 4"), with no length target. B. Set a target length now. C. Drop G7.

**Recommendation: A.** It matches the founder's words and fixes the benchmark's complaint about games that hide their length. Founder decides.

## 6. Open questions for the founder

1. Are the core seven in section 3 the right must-pass list? Recommended: yes for now; cut or swap after the next scored play.
2. Must a must-pass line hold for every player, or most? Recommended: every player, because one lost player at a party loses the room.
3. Who scores: the founder alone, or with an observer? Recommended: a non-playing observer logs; the founder plays and gives the final verdict.
4. Does a must-pass failure block building, or only block "done"? Recommended: only "done" (a mini-game is not promoted to active until it passes).
5. Can a toolkit simulated run count as a play? Recommended: no; only a real play on a TV with phones, with at least one first-timer.
6. Should this bar be Nightcap only, or a general Arcwright rule? Recommended: Nightcap only for now; write a general version when a second game needs it.
7. Is the 60 second idle limit in G6 right? Recommended: keep it as a starting number and tune it after two plays.
8. Should G9 (one look, one sound) be must pass? Recommended: not until the art route for AW-390 is chosen.
9. Does the bar also decide what a good Battle of Wits question is (AW-355 is held for it)? Recommended: yes, M9 plus one more line from the design session: at least some questions are about the players or the case, not trivia.
