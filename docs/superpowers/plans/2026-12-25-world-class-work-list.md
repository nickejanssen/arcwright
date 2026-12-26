---
id: productroadmap.superpowers.plans.2026-12-25-world-class-work-list
namespace: product-roadmap
title: World-Class Work List And Ready-To-Send Briefs
owner: Nico Janssen
status: active
review_by: "2027-01-31"
sensitivity: internal
source: authored
tags: [orchestrator, nightcap, mini-games, engine, playtest, case-1a]
supersedes: []
---

# Everything between Nightcap and world class, ready to hand out

**For:** the next orchestrator. Nico, 25 December 2026: "The next orchestrator will handle all of the remaining items to satisfy all personas, inspirations, and remain items for the game to be best in class and world class", and "The list should have enough detail that it can easily spawn off child sessions to complete the work."
**Checked against:** [#773](https://github.com/nickejanssen/arcwright/pull/773) and [#775](https://github.com/nickejanssen/arcwright/pull/775), and two evenings played in the real game on 24 December, one solved and one not.
**Issues own status, this page owns the order and the briefs.** [#700](https://github.com/nickejanssen/arcwright/issues/700) stays the master list. No case content here (D-153).

## The short version

The game plays start to finish and nothing seen in the last run stops an evening. It is not yet world class. Five things hold it back, in order:

1. **Nobody has proved it is fun.** The last human verdict was "bolted together" (15 December). Only people can change that.
2. **The end is the weakest part.** Players wait on still screens, pick evidence from a list of about 30, then read the big reveal as text.
3. **Vesper goes silent after the tutorial.** His voice carries the comedy, and most of it isn't recorded.
4. **Phones and TV are quiet during investigation,** the longest stretch of the night.
5. **Real devices are untested on this build:** Wi-Fi, a real TV, the sofa, three or more people.

## How to use this page

1. Settle the **founder decisions** below, one at a time, with the recommendation given.
2. Start the **first wave**: two builders at most, plus the orchestrator. Packages in the same wave touch different files.
3. To start a child session, paste the **shared rules** and then the whole package. Nothing else is needed.
4. Before a merge: exact commit green, one independent review, no open threads, up to date with main, and the change seen in the real game.

### Shared rules (paste at the top of every brief)

```text
You are building one package for Nightcap, a murder mystery party game played on a TV and phones, on the Arcwright engine. Repo: nickejanssen/arcwright. Work in your own worktree and branch from origin/main. Run `npm ci` in dashboard/; never link node_modules.
Read first: AGENTS.md, the top of HANDOVER.md, the issue named in your package. Search the code, tests and decisions log before you build; if the thing exists, say so and stop.
The bar: a player must notice it is better. Quality of Jackbox or higher. If your result would only be "okay", say so and stop.
Rules: Python decides, screens only draw. No Nightcap names in engine/. No AI deciding outcomes. TV text never under 40px at 1080p and never cut off (D-194): use the --tv-* sizes in dashboard/src/index.css, and add each new screen to dashboard/tests/browser/tv-fit.entry.tsx. Phones: 320px and up, touch targets 44px, colour never the only signal, reduced motion respected. No still of a character on screen for over a minute.
Ask Nico (through the orchestrator) before: any player-facing words, rules, prizes, changes to his art, music, recordings or writing, spending, a new dependency, a database change, or an AI prompt change.
Never put case solutions, suspect names or clue wording in git, issues, screenshots or reports.
Do not run the live game; only the orchestrator does. Write tests with the change. Run focused tests, push once, open a PR with the template filled in, then stop. Don't poll CI. Report: what a player will notice, what you proved and how, what you didn't check, the weakest part.
```

### Quality checks: a package is done only when all of these pass

The orchestrator runs these, not the builder.

1. **Personas.** Play the changed part as each persona the package names (see "Every persona today"), then as Competitive, Newcomer, Story lover and Puzzle lover. Write one line each: what they felt, what they'd complain about. All 27 are in `docs/roadmap/operations/nightcap-test-plan-and-report-card.md`, section 2.
2. **Any screen.** No text hidden, cut or overlapping on a normal TV, a squarer one, an ultrawide and half a PC window, and on phones from 320 px. Fix the rule, not the screen: sizes come from the `--tv-*` scale, never a one-off number.
3. **One look.** From across a room you know at once what is happening, who it is about and what to do next. One big thing per screen; everything else is quieter.
4. **Nobody waits.** No phone has nothing to do for over 20 s, and no TV screen stands still for over 30 s while people play.
5. **The inspirations.** Name the one it should feel like, and what that game does better than ours right now. If the answer is "a lot", it isn't done.
6. **Mini-games:** M1 to M11 in `docs/design/fun-redesign/mini-game-bar.md`, each with a screenshot.
7. **The real game.** Seen working from the launcher, TV and phones, with the sound on. Tests alone don't count.
8. **Independent review** of the exact commit, asked to break it, using data the engine really sends.

After every two waves, play a whole evening and fill in the report card again. The persona grades must go up; if one doesn't, say why before starting more work.

## Already fixed (24 and 25 December)

| Area | What was fixed | Where |
|---|---|---|
| Ending | Two players solving the case no longer crashes every screen | #762 |
| Ending | The solution is told once; it used to start again before the verdict | #773 |
| Screens | They keep their place when the engine stumbles | #766 |
| Screens | TV text sizes itself on any screen shape. 105 cut-off words on a squarer screen are now none | #773 |
| Screens | The briefing, the scenes between rounds, Last Call and the truth have pictures and Vesper's box | #773 |
| Screens | Last Call, The accused, the Verdict, the shared win and the awards read from across a room | #773 |
| Screens | A long shared interview is no longer cut off | #773 |
| Mini-games | New TV layout with live scores for all four; Vesper leaves after the instructions | #755 |
| Mini-games | "No mini-game in progress." no longer shows after a game; the prize is readable | #764, #773 |
| Mini-games | Taps no longer make every screen read again | #767 |
| Speed | Start to first screen went from 23 s to 8 s on this PC. The case check is six times faster | #768, #769, #770 |
| Sound, art | Nico's finished sound effects, music, pictures, lobby video and tutorial voice are in the game | #741, #760, #761 |
| Tools | Pretend players for four games; pretend whole evenings with a report | #751, #753 |
| Ending | A loss no longer holds one line for 48 s, and it fills the screen; so do the awards | #775 |
| Screens | Pictures with no words over them are no longer darkened; the sound button fits during mini-games | #775 |
| Case data | Six bookkeeping notes no longer show as finds or count as evidence (private file, on Nico's PC) | #749 |
| Knowledge base | One page each for where Arcwright and Nightcap stand | #771 |
| Mini-games | A mini-game no longer holds taps back for up to 16 s as it opens | #779 |
| Mini-games | In the Lock Race a phone redraws after its own tap. Before, it drew the first pin all race, so aimed taps missed | #781 |
| Mini-games | A player's first Lock Race tap is no longer stamped late by the phone starting its sound | #783 |

## Founder decisions (ask one at a time)

| # | Decision | Recommendation | Blocks |
|---|---|---|---|
| D1 | What replaces the ending lines that read like stage directions | The orchestrator drafts plain spoken lines; Nico edits | N4 |
| D2 | Two finds say almost the same thing and only one counts as evidence (#749) | Accept both | N7 |
| D8 | 37 of the 101 finds have no short name and a label that is cut mid-sentence ("..."), opens a quote and never closes it, or both. 20 more labels are broken the same way but already have a good short name, which the notebook and the winner's proof ignore (N1 fixes that). The full sentences are in the case file, but run up to 333 characters | The orchestrator drafts a short name for the 37, like the 32 that have one; Nico edits | N1, N7 |
| D3 | Build the approved "save before reply" fix (#712) | Yes. The plan is approved (D-223); it needs a go-ahead | E1 |
| D4 | The repository is public and holds case 1's solution (#602) | **Decided 25 December (D-224):** it stays public for testing | Nothing |
| D5 | Vesper's voice after the tutorial: when to record (#697, #698) | After W1, in one or two sittings, highest-value lines first | S2 |
| D6 | The art still missing: the truth, the escape, the final sweep, interview portraits | Nico makes these four sets first | S3 |
| D7 | D-194 says five tasks must be complete before friends play (#628, #632, #633, #634, #635) | Keep the rule; close each on evidence | Friends |

## Sessions approved on 25 December

Nico, 25 December 2026: "I want you to fix the weak spots and the 5 tasks you called out. List them out for me, I will approve, then you fire off chd sessions to do the work. Use great skills, connections, and personas." He approved all seven the same day: "Approve all seven, start the first three sessions". Briefs for the first three: [first three sessions](2026-12-25-first-three-sessions.md). These sessions replace the wave table below for this work. Three chats at most, and one at a time in the dashboard screens.

**The five tasks (D-194), checked on 25 December**

| Task | Built | Left |
|---|---|---|
| #628 Notebook full at the start | Yes (#637, #652, #655; one-page brief since L4a) | Played 25 December: three games in a row on the same phones, and the two notebooks opened at the start of the third were empty. Left: check the built one-page brief against #700, and record that decision |
| #632 A clear ending | Yes (#651, #736, #740, #773, #775) | Staging (session 7), and an evening where somebody gets all four cards right. Played 25 December: an unsolved ending gave nothing away |
| #633 Phone help, map, sharing | Yes (#650, #733; design approved 19 December) | A check on a small phone and the TV, and Nico reading a shared find from the sofa |
| #634 Mini-game openings, Battle of Wits questions | Openings yes (#653, #735) | Nico's own questions (D-193). The game still has the 14 older ones |
| #635 Writing pass | First pass in the game (#711, #722) | 12 lines that state old rules, the lines that read like stage directions (D1), a last pass, Nico's yes |

| # | Session | Fixes | Package | Skills and connections | Personas that judge it | Nico does |
|---|---|---|---|---|---|---|
| 1 | Evidence picking | Weak spot: the ending | N1 | `nightcap-sme`, design critique, accessibility review, GameGene | Newcomer, Puzzle lover, Easily confused | Nothing |
| 2 | Words | #635, D1, D8, #750 | W1 | `/review-lines`, humanizer, comedy rule sheet, then the hostile review (D-211) | Story lover, Party game fan, Easily confused | Edits and approves |
| 3 | Design board: a living TV and a staged ending. Mock-ups only, no game code | Weak spots: quiet screens, the ending | first steps of N2 and N4 | Design canvas, design critique, GameGene, Nico's art as the style | Easily bored, Party game fan, Story lover | Picks a direction for each |
| 4 | Living TV | Weak spot: quiet screens | N2 | design critique, accessibility review | Easily bored, Competitive, Host | Nothing |
| 5 | Battle of Wits | #634, #565 | M2 | `arcwright-minigame`, GameGene | Party game fan, Competitive, Game designers | Writes the questions |
| 6 | Vesper's voice | Weak spot: Vesper goes silent (#697, #698) | S2 | ElevenLabs Voice Changer, three samples first (D-195, D-196) | Story lover, Party game fan | Reads three lines, then the rest |
| 7 | The truth on your phone, then the ending as theatre | Weak spots: quiet phones, the ending; #632 | N3, N4 | design critique, `nightcap-sme` | Story lover, Competitive, Storytellers | Watches both endings |

**Order:** 1, 2 and 3 together. Then 4, 5 and 6 (4 needs 1 merged and Nico's pick from 3; 6 needs 2 approved). Then 7. The orchestrator runs the live checks for #628, #632 and #633, plays each change, and gives every pull request an independent review.

## The order of work

| Wave | Orchestrator | Builder 1 | Builder 2 |
|---|---|---|---|
| 1 | P1 Nico's solo run, then rank his notes | N7, then N1 Evidence picking | M1 Lock Race on real phones |
| 2 | P2 Issue clean-up | N2 A living TV | E2 Clock stops when the engine stops |
| 3 | W1 Writing pass with Nico | N3 The truth on your phone | M2 Battle of Wits |
| 4 | S2 Recording with Nico | N4 The ending as theatre | E1 Save before reply |
| 5 | P3 Full rehearsal on real devices | N5 The first five minutes | E4 Move on and a tap |
| 6 | P4 Friends | M3 Mini-game reactions, then N6 Small faults | E3 Cost and logs |

N1 to N6 share the dashboard, so only one of them runs at a time. Nico's notes from P1 outrank this order.

## Packages: Nightcap

### N1. Picking evidence should feel like detective work
- **State, 25 December:** built: groups by who or where a find came from, stars that lead the list and survive a refresh, the chosen find in full, short names in all three places. Seen in a live game: a starred find led the list. Left: the short names under D8, and a person timed picking a named find on a real phone.
- **Issues:** #772 item 6, #678. **Size:** M. **Model:** mid-tier builder.
- **Now:** Evidence is one alphabetical list of about 30 long lines on a phone, under a clock.
- **Also seen:** many entries end in "..." or repeat the start of the text below them (D8), so a player can't tell what a find proves.
- **Also fix:** the notebook (`read_holdings` in `engine/session/choices.py`), the winner's proof on the TV (`engine/session/closing.py`) and the shared board (`engine/session/case_brief.py`) print a find's long label even when it has a short name. Use the short name first, as the evidence picker does.
- **Goal:** a player finds the find they want in under 10 seconds and feels clever choosing it.
- **Start from:** `docs/design/fun-redesign/evening-design.md`, "No passengers", the Last Call row.
- **Files:** `dashboard/src/screens/endgame/TheoryPhone.tsx`, `ReportCards.tsx`; the notebook screens in `dashboard/src/screens/notebook/`; the read model in `engine/session/commit_phase.py` only if a needed fact isn't sent.
- **Build:** group finds by facts only: person, place, and whether you found it or it was shared. Let players star finds during the evening; starred ones come first. Show the chosen find in full. **Never** sort finds under Suspect, Motive, Method or Evidence: that is the deduction (GDD case board rule).
- **Tests:** grouping, stars surviving a refresh, 40 long finds at 320 px and the largest text size, a refused lock.
- **Done when:** a tester who has never seen it picks a named find in under 10 s, and nothing hints at what is right.

### N2. A TV worth looking up at
- **Live check, 25 December:** seen through a full evening with three pretend phones. The map is now lighter where nobody has been.
- **State, 25 December:** built as the Map: agents walk, searched rooms light up, one beat at a time beside the map, and in Last Call the lamps go out room by room with a stamp on each sealed report. A pretend search and Last Call hold no picture for over 30 s. Left: a live game, a real TV, Nico's yes on three new lines of words, and the footsteps and lamp sounds.
- **Issues:** #772 item 8, #750 (TV map pins). **Size:** M. **Model:** strongest builder; this is design work.
- **Now:** through each 5 minute investigation and the 4 minute Last Call, the TV barely moves.
- **Goal:** the TV gives the room something to talk about roughly every 20 seconds.
- **Files:** `dashboard/src/screens/round/ThinkingTv.tsx`, `SitePlan.tsx`; `dashboard/src/screens/endgame/LastCallTv.tsx`; `engine/session/room_view.py` for public facts.
- **Direction picked (D-225): the Map.** Build from [living-tv-and-line-up.md](../../design/fun-redesign/living-tv-and-line-up.md).
- **Build:** agents visibly move on the map as they visit; each public event gets a short beat (someone shared, someone made a suspect squirm, someone has one sleuth left); Last Call shows each report being sealed with a stamp and builds tension in the last 30 s. Use only facts the room may already know.
- **Tests:** no private fact reaches the TV payload; reduced motion; four long names; every beat readable for at least 3 s.
- **Done when:** no TV screen is unchanged for over 30 s while people play, measured in a pretend evening.

### N3. The truth lands on your own phone
- **Issues:** new; design sections 3 and 4. **Size:** M. **Model:** mid-tier builder.
- **Now:** phones do nothing during the solved ending. The first-read pin exists (`engine/session/case_brief.py`), but no code was found that brings it back later (search on 25 December; check again).
- **Goal:** a private "yes!" or "no!" beat by beat as Vesper tells the truth.
- **Timing (D-225):** about one second after the TV, never before. See [living-tv-and-line-up.md](../../design/fun-redesign/living-tv-and-line-up.md).
- **Build:** as each answer is revealed on the TV, that player's own card turns green or grey on their phone only. Add the "called it from the briefing" award.
- **Limits:** solved endings only. Gate on the engine's `solution_sealed`; an unsolved case must reveal nothing (D-192, D-219). The engine says which line reveals which answer.
- **Tests:** a test that an unsolved evening sends no correctness anywhere, including API replies.
- **Done when:** seen with two phones, one right and one wrong, in step with the TV.

### N4. The ending as theatre
- **Issues:** #748, #632. **Size:** L. **Needs:** D1; better with D6. **Model:** strongest builder.
- **Now:** readable since #773, but still lines on a panel. On a loss the picture behind the escape is a dimmed map, and nobody hears who came closest until the winner screen.
- **Goal:** the accusation, the truth, the verdict and the awards are the loudest five minutes of the night.
- **Start from:** `evening-design.md`, "The ending"; the comedy rule sheet; the tension curve.
- **Files:** `AccusedTv.tsx`, `VerdictTv.tsx`, `WinnerTv.tsx`, `PostmortemTv.tsx` in `dashboard/src/screens/endgame/`; `StoryTv.tsx`; `dashboard/src/tv/slots.ts`.
- **Direction picked (D-225): the Line-up.** Build from [living-tv-and-line-up.md](../../design/fun-redesign/living-tv-and-line-up.md). Players press nothing while accusations show.
- **Build:** accusations turn over one at a time beside the accused's portrait. The truth shows a picture for each part. The verdict builds from last place to first. Each award gets its own moment and sound.
- **Tests:** solved, unsolved, tie and shared-win endings; the host's Next button at every step; nothing repeats.
- **Done when:** Nico watches both endings on his TV and says yes.

### N5. The first five minutes
- **Issues:** #679, #747, #750, #772 item 10. **Size:** M. **Model:** mid-tier builder.
- **Goal:** first tap within 45 s of Start (design target) and no nearly empty screen.
- **Build:** measure every wait from the launcher to the first choice. Replace "Getting the game ready" with something to read or do, and remove the "Play continues" flash. Check a returning player can skip the practice case in one tap (D-200).
- **Files:** `dashboard/src/screens/WaitingScreen.tsx`, `briefing/`, `dashboard/src/shell/`.
- **Also:** after "Play again", the launcher window still controls the finished game, so `move-on` typed there fails ("session is completed"). The host's phone menu works. Fix in `scripts/host_game.py`, and check that `--continue` picks the new game.
- **Also:** starting again after a finished game is refused with "A game may still be running". A finished game should not block a new one.
- **State, 25 December:** both "Also" faults are fixed. A game played to its last page no longer blocks the next one, and the window controls the game Try again made, through a host sign-in only the old game's host can get (D-226). Seen on the real routes with a made-up case and Firebase's signing replaced, not in a live game. The rest of N5 is not started.
- **Done when:** a table of before and after times, and 45 s met with two and four players.

### N6. Small faults, one sweep
- **Issues:** #750, #772 items 7, 9 and 11. **Size:** M. **Model:** cheaper builder.
- **List:** sound off after Try again; player colours differ between a mini-game and the strip; Brief's Map tab does nothing until Keep; unclear message for Move on while paused; two players with the same first letter look alike; tiny pin initials, award name and lobby text; "I'm ready" below the fold; the 50 px blank band above the phone form; "1/19" rule counter; an older shared card on the TV can step back before its reading time is up (`useFit` in `ThinkingTv.tsx`); a caption that uses a name the voice doesn't; map pins on a 320 px phone with nine rooms.
- **Test gaps from the #775 review:** nothing checks the tie line in Vesper's box, or the sound button at its longest label.
- **Done when:** each has a test or picture, or a reason to leave it that Nico accepts. Words go to Nico first.

### N7. A case that can't embarrass us
- **State, 25 December:** the check is built (rule A10 and the name warnings, `engine/case/authored/rules.py`). Left: the names (D8) and the twin finds (D2), both in the private file.
- **Issue:** #749 (AW-455), #772 item 12. **Size:** S. **Needs:** D2. **Model:** cheaper builder.
- **Build:** a check beside the existing nine in `engine/case/authored/rules.py` that refuses a case where a marker with no `hidden: true` would be shown or offered, and warns about a find whose name ends in "..." or opens a quote and never closes it. Keep it free of Nightcap words: decide by how the concept is used, not by its label.
- **Then, on Nico's PC only:** apply the names he approves under D8. Change nothing in his writing without a yes.
- **Done when:** the old case file is refused and the corrected one passes.

## Packages: mini-games

### M1. Lock Race taps are always judged fairly
- **State, 25 December:** a tap is now stamped as it reaches the engine, so the engine's own waiting never moves it. Every tap is logged, and `py scripts/tap_times.py` sums up the last race. Four simulated phones: 120 of 120 taps in time, none moved. Left: the same with four real phones.
- **Live races, 25 December, three simulated phones:** aimed taps hit 28 of 72 before #781 and 11 of 15 after it, with two phones setting all four pins. The misses left were each phone's first tap (fixed in #783, not yet raced) and one more. All taps arrived in time.
- **Issue:** #754. **Size:** M. **Model:** strongest builder.
- **Now:** before #767, taps with four phones arrived up to 31 s late. After it, a load check with simulated phones was fast. Real phones are unmeasured.
- **Build:** log the time of each tap at the phone, the engine's door and the verdict. Run four real phones at one tap a second for a whole race (the orchestrator runs the game). Fix what the numbers show.
- **Files:** `engine/mini_games/plugins/_lock_race.py`, `engine/mini_games/runtime.py`, `dashboard/src/mini-games/client.ts`.
- **Done when:** 95 in 100 taps arrive within 600 ms (a guess at the bar; confirm it), and no tap on the gold is called a miss because the engine was busy.

### M2. Battle of Wits is fun
- **Issues:** #565, #634. **Size:** L. **Needs:** Nico's questions. **Model:** strongest builder.
- **Now:** Nico, 29 November: "FYI the game sucks so far". The layout and rules have changed since; nobody has said it is fun.
- **Build:** play it with pretend players and score it on `docs/design/fun-redesign/mini-game-bar.md`. Fix the pace (it can end at question 2 of 14), give eliminated players the van (Nico's 14 December decision), and make each answer reveal a moment. Questions come from Nico, through the question editor (#732).
- **Done when:** M1 to M11 all pass, and Nico plays it and wants another round.

### M3. Vesper reacts, and the room reacts back
- **Issue:** #699. **Size:** M. **Model:** mid-tier builder.
- **Goal:** all four games meet M3 (every action answers back), M5 (a staged finish), M6 (nobody idle) and M10 (Vesper reacts to specific events).
- **Build:** score all four live on TV and phones with a screenshot each, then fix the lowest two. Lines come from the approved script only.
- **Done when:** a score table with no fail, and different games won by different pretend player types.

### M4. Sudden death gets its own game
- **Issue:** #729. **Size:** M. **Later:** after friends play. Design with Nico first; it must not repeat a game from the same evening.

## Packages: engine

### E1. "Saved" means saved
- **Issue:** #712. **Needs:** D3. **Size:** M. **Model:** strongest builder.
- **Plan:** `docs/superpowers/plans/2026-12-24-aw-443-commit-before-response.md`. Follow it. Measure mini-game reply times before and after; stop if they get slower.

### E2. The clock stops when the engine does
- **Issues:** #750 (round clock), #747 (restart in a mini-game), #509. **Size:** M. **Model:** strongest builder.
- **Now:** restarting the engine mid mini-game cost 26 s of a 60 s race. The TV said so; phones just froze.
- **Build:** on recovery, give back the time lost, decided by the engine from its last saved moment. Phones say what is happening. This may touch more than one engine module, which needs Nico's yes first.
- **Done when:** a restart in each of the four games costs no player any time.

### E3. Know what a night costs, and read tonight's log
- **Issues:** #713, #777 (the AI safety check failed on both models on Nico's PC on 24 December; find the cause before friends play); design section 7. **Size:** S. **Model:** cheaper builder.
- **Build:** a fresh engine log per launch with a few old ones kept (`scripts/host_game.py`, `scripts/host_supervisor.py`). One line at the end of the evening: model calls, cache hits, estimated cost. `api/routers/costs.py` and `engine/routing/router.py` already hold the numbers.
- **State, 25 December:** built. Each launch writes a new `engine.log`, five old ones are kept, and Ctrl+C prints AI calls, cache hits and estimated cost since the window opened. A live launch on 25 December started its own log and kept the old one, and ending a game printed the cost line. Left: the failed safety check (#777).

### E4. Move on and a tap must not collide
- **Issue:** #772, comment of 25 December. **Size:** S. **Model:** strongest builder; it is about database locks.
- **Now:** the host pressed Move on in Lock Race just as a player tapped. Each request waited for the other, the database refused one, and that tap was lost with a server error. The game carried on.
- **Trail:** `submit_action` in `engine/mini_games/runtime.py` fails in `_increment_revision` ("deadlock detected"). Both requests change the same run but take their locks in a different order; `_load_run(to_change=True)` is the lock both should take first.
- **Also check:** the same collision when a mini-game ends by its own clock.
- **Tests:** two real Postgres connections, a tap against Move on and a tap against the clock, repeated. SQLite can't show this fault.
- **Done when:** 200 tries give no error.
- **State, 25 December:** built. Seen in a live Lock Race: Move on from the laptop while three phones tapped worked first time. The real cause: a tap changes the run twice, and on the second change Postgres checks the session row, which Move on and the tick already hold. Locking only the run first would not have cured it. Now everything that changes a run holds the session, then the run. On real Postgres, 179 of 180 tries failed before; after, 200 tries each of Move on, the clock and the host's resolve command gave no error, and every accepted tap was counted once. With 8 players tapping 3 times a second, Move on took 664 ms at worst. Repeat the collision check with `scripts/tap_collision_check.py`. Left: seen in a live game.

## Packages: sound, art and writing (with Nico)

| ID | Work | Issues | Nico does | The orchestrator does |
|---|---|---|---|---|
| W1 | Final writing pass: script, jokes, player text, the 12 lines that state old rules, the real first name in the tutorial | #635, #680, #695 | Reads aloud, edits, approves | Drafts from the comedy rule sheet, runs `/review-lines`, gets the hostile review (D-211) |
| S1 | Finish the sound: three missing effects, stand-ins, late or noisy takes | #758 | Listens to one evening on the TV; says yes or no to each | Trims only with a yes; wires; levels |
| S2 | Vesper's voice for the rest of the night | #697, #698 | Records with friends or family | Recording sheet with scene, direction and room to edit; wires each batch |
| S3 | Missing pictures: the truth, the escape, the final sweep, portraits, round openings | #748, #688, #689 | Makes or approves them | One brief per picture: the need, size, screen and style reference; stand-ins until then |

Do W1 before S2, so nothing is recorded twice.

## Packages: proof

### P1. Nico plays alone (about 40 minutes)
One phone and one PC window as two seats. `py scripts/arcwright.py start --game nightcap --case agency-race-1a`. After each act: what dragged, what would you cut, would you play again? Turn the notes into ranked issues the same day.

### P2. Issue clean-up
About 30 of #700's rows are still open though much of the work has merged. For each: see it in the real game, attach the proof, close it; or say what is left. Start with #677, #678, #683, #684, #689, #691 and #696.

### P3. Full rehearsal on real devices
Follow `docs/roadmap/operations/nightcap-test-plan-and-report-card.md` and write a report card. It must cover what no run has: real phones by QR code, a real TV with sound, reading from 3 m, three and four players, sudden death, a whole second game, Cancel mini-game, and the Save card. Both endings, a mini-game tie, an engine restart, sending the survey and starting a second game were seen on 24 December in browsers only.

### P4. Friends
Only after D7 and P3. Watch without helping. The questions are in the three-lane plan, "What comes next".

## Every persona today

Inferred by the orchestrator from the 24 December run. People's answers replace these.

| Persona | Today | What would win them | Package |
|---|---|---|---|
| Competitive (1a) | Good | Lock Race always fair; a verdict that builds | M1, N4 |
| Newcomer (1b) | Partly | Shorter opening; easier evidence picking | N5, N1 |
| Story lover (1c) | Weak | Vesper's voice, pictures, an ending that lands | S2, S3, N4, D1 |
| Puzzle lover (1d) | Good | Notebook that helps you think; no unfair twin find | N1, D2 |
| The host | Good | Faster start; nothing lost on a restart | N5, E2 |
| Easily bored, ADHD (P3, P6) | Weak | Something to do or watch every 20 s | N2, N3 |
| Easily confused (P7) | Partly | Every rule stated before it matters | W1, N5 |
| Party game fan (P5) | Partly | Louder, funnier mini-games | M2, M3 |
| Storytellers (P11 to P14) | Weak | A turn, a cost and a payoff in the last act | N4, N3 |
| Game designers (P8, P9) | Good | Battle of Wits proven fun | M2 |
| Engineers, QA (P15 to P17) | Good | Saves and restarts that lose nothing | E1, E2 |
| Artists, UI, UX (P24 to P27) | Partly | Finished pictures; motion | S3, N2 |
| Business (P21 to P23) | Weak | Proof of fun; a known cost | P3, P4, E3 |

**Inspirations, and what each still asks of us:** Jackbox, a joke or a surprise every minute (S2, M3). Mario Party, wanting the next mini-game (M2). Knives Out, a reveal you want to retell (N4). Hazelight, nobody a passenger (N2, N3).

## Later, on purpose

Versions 1b to 1e, case 2 (Nico writes it), Leverage, Case Board, Counterintel, difficulty settings, story tool (AW-306), friends' voices (AW-320), M4. Don't start these until friends have asked to play again.

## Lessons from this run

- **Fix the rule, not the screen.** One sizing rule replaced a list of per-screen fixes, and Nico had to ask for it.
- **Look at the picture as well as the test.** The check passed while a tilted stamp was cut off.
- **Test with the data the engine really sends.** The briefing pictures passed a test built on made-up data and would never have shown in a real game. The independent reviewer caught it.
- **Read what a script printed before trusting the tests after it.** Twice an edit failed and the tests then passed on the old code.
- **Format changed files before the first commit:** `npx prettier --write --end-of-line lf <files>`.
- **Split the dashboard tests** into the three browser files and the rest, side by side: about 100 s instead of 165 s.

## Prompt for the next orchestrator

> **26 December 2026:** the next orchestrator starts from the [story creator handoff](2026-12-26-story-creator-orchestrator.md) instead (D-231). The prompt below is for whoever picks Nightcap back up.

```text
You are the Arcwright orchestrator. Make Nightcap a world-class, beloved party game, and make the Arcwright engine better as you do it. You own the outcome, not just the tasks.
Work in C:\Users\nicke\OneDrive\Desktop\arcwright.

START
1. Check my usage. Pull main, then run `python scripts/team_ai_cli.py reindex --root team-ai` (8 s; without it the knowledge base misses new work). Read AGENTS.md, the top of HANDOVER.md, then docs/superpowers/plans/2026-12-25-world-class-work-list.md. It has every remaining job, ranked, with a brief ready to send for each.
2. Tell me in five lines or fewer what is true today and what you are starting. Ask me the first founder decision. Then start wave 1 without waiting.

RUN IT
- Follow the waves. Three working chats at most: you and two builders, plus one independent reviewer per important pull request. Only you run the live game.
- Start each builder with the shared rules and its whole package. Look at the screen yourself before you accept the work.
- My playtest notes outrank the list. Re-rank it the day I play.
- "Works" means you saw it in the real game. Say what you didn't check.
- When a package is finished, close its issues with proof, tick #700 and update the list in the same pull request.

YOU MAY MERGE a pull request that is well reviewed, has every comment resolved, is safe, conflicts with nothing and loses no work. Check the exact commit yourself first.
ASK ME FIRST: changes to my art, music, recordings or writing; player-facing words; rules or prizes; building #712; spending; new dependencies; database or AI prompt changes; inviting friends.
Never put case solutions, suspect names or clue wording in git, issues or reports.

USAGE: stop and tell me at 40% of the weekly limit. Run each check once. Don't poll CI. Push once.

TALK TO ME: conclusion first, plain words, one question at a time, always with your recommendation.
```
