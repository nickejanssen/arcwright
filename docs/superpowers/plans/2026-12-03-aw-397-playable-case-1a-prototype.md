---
id: engineeringpractice.superpowers.plans.2026-12-03-aw-397-playable-case-1a-prototype
namespace: engineering-practice
title: "AW-397 Playable Case 1a Prototype Plan"
owner: Nico Janssen
status: draft
review_by: "2027-02-28"
sensitivity: internal
source: authored
tags: [aw-397, case-1a, prototype, playtest, nightcap]
supersedes: []
---

# AW-397 Playable Case 1a Prototype Plan

> Status: **Draft. Not approved.** Nothing is built until the founder approves this plan on issue [#600](https://github.com/nickejanssen/arcwright/issues/600) in his own words.
> Last updated: 2026-12-03
> Task: AW-397 (#600). Task file: `docs/roadmap/tasks/AW-397-build-a-playable-case-1a-prototype.md` (branch `claude/storyboard-feedback-records`, PR #599).
> Decisions it follows: D-125, D-126, D-152, D-153, D-163, D-167 to D-175.
> Source design: the case 1a storyboard, `docs/design/fun-redesign/mocks/case-1a-storyboard.html` (branch `claude/case-1a-storyboard`, PR #593).
>
> **For agentic workers:** build one milestone per pull request with superpowers-extended-cc:executing-plans or subagent-driven-development, and stop at each milestone's founder playtest gate.

## The short answer

- **Goal in plain words:** you start one command on your PC, the TV shows the game in a browser, two to four people join on their phones with a short code, and you play case 1a from the lobby to the survey, the way the storyboard shows it, with real rules and real timing.
- **How:** a small throwaway web game in a new folder, `prototypes/nightcap-case-1a/`. Python runs the game (rules, timers, scores, who knows what); the TV and phone pages are plain HTML and JavaScript built from the storyboard's own art and styles. No build step, so a change is a save and a browser refresh.
- **No new dependency.** It uses FastAPI and uvicorn, which are already in `requirements.txt` and already host Battle of Wits on your phones (verified: `requirements.txt`, `scripts/mini_game_room.py`).
- **The engine is not changed.** The prototype reads three small engine pieces without editing them: the case file reader, the theory check, and the winner rule. Nothing Nightcap-specific goes into `engine/`.
- **The solution stays out of git.** The case is read at run time from the git-ignored file `nightcap/cases/local/agency-race-1a.json`, which already exists on your PC (verified: present in the main checkout, 75,906 bytes, not opened; `.gitignore` line 67). The prototype refuses to load a case file that git would track.
- **Three milestones, each playable:** M1 rooms, the opening and round 1 with Battle of Wits; M2 all four mini-games across rounds 2, 3 and the final race; M3 Last Call to the survey. About four to five build sessions in total (inferred).
- **Four open questions** need your answer, each with a recommendation (section 9). The biggest: may a content session read the case's spoiler files to write the interrogation reactions into a git-ignored file?

## How to read the labels

- **Verified**: I read it in the file or command output named next to it.
- **Inferred**: my conclusion, not yet tested in play.
- **Storyboard default**: taken from the storyboard as it stands. Not a recorded decision. Each one is a setting you can change by saying so (section 5).

---

## 1. What you will be able to do when it is done

1. On your PC, open PowerShell in the arcwright folder and type one command. It prints the TV address, the phone address and a four-letter room code, and opens the TV page in your browser.
2. Put that browser page on the TV (HDMI cable or casting the tab, see section 9, question 1) and click **Sound on** once.
3. Two to four people open the phone address on their phones over your home Wi-Fi, type the code and their first name, and get a detective identity (Wren, Rook, Ashcombe or Finch).
4. The first phone to join is the host phone and gets **Start the case**.
5. You play the whole of case 1a: the opening, how to play with a practice look, three rounds and the final race, each round with its story beat, shared board on the TV, two looks and Done, interrogation by picked questions, a different mini-game, the prize look and the hand-back; then Last Call, the accused one at a time, The Truth, The Verdict, the postmortem lines and the survey on the phones.
6. A phone that locks or reloads goes back to its own seat. If the PC program stops, you can restart it and continue from the last screen.
7. Afterwards the survey answers and a game log (times, choices and scores, never case text) sit in a local folder that git ignores, so a session can summarise what happened.

What it is not: not the real game, not online, not on the engine, not polished art or writing (D-174). It exists to find out whether the game is fun, then it is thrown away and the real build follows what it proves (D-175).

---

## 2. Architecture and stack

### 2.1 Options considered

| Option | What it means | Verdict |
|---|---|---|
| A. Run case 1a on the engine (`scripts/host_game.py`) | The real stack: database, arc file, `dashboard/` screens | **No.** This is the build that failed the fun bar on 1 December (AW-390). Every change touches engine, API and React screens under review rules. D-175 chose a prototype outside the engine to avoid exactly this (verified: D-175). |
| B. Extend the mini-game room (`scripts/mini_game_room.py`) to run a whole case | Reuse its room, seats and Battle of Wits package | **No.** It hosts one mini-game package through the engine's mini-game runtime and an SQLite database, and builds the phone screen with Vite (verified: `scripts/mini_game_room.py` lines 115 to 260 and 582 to 605). Bending it into a case runner would change a shipped tool and still be slow to change. |
| C. Build in `dashboard/` with React and Vite | Reuse the product's screen code | **No.** It is the product client tied to the engine's API routes; a build step slows every change; the storyboard is not React (verified: `dashboard/package.json`, storyboard file). |
| **D. Small standalone prototype: Python server plus plain HTML and JavaScript pages from the storyboard** | New folder, no build step, in-memory game state | **Recommended.** Fastest to change, reuses the storyboard's look directly, no new dependency, engine untouched. |

### 2.2 The recommended stack (option D)

- **Server:** Python 3.11, FastAPI and uvicorn (already installed; verified `requirements.txt`). One process, one game at a time, all state in memory, saved to a local snapshot file after every change so it can resume.
- **Screens:** two pages, `tv.html` and `phone.html`, plain HTML, CSS and JavaScript. No React, no Vite, no npm. The storyboard's styles, SVG art (the Lido, the office, the board, the cast cameos, the agents, Vesper's portraits) and sound cues are copied out of the storyboard file into `static/` (verified: the storyboard draws all of these in its own script, for example `lido()`, `office()`, `board()`, `cameo()`, the Search and Find floor in lines 760 to 800).
- **Updates:** phones and the TV ask the server for the current screen about every 0.4 seconds, the same method the Battle of Wits room already uses on your phones (verified: `dashboard/src/standalone-room.ts` polls every 450 ms). Taps go to the server as small requests. If polling feels laggy in play, switch to a live connection (uvicorn already includes WebSocket support; inferred from `uvicorn[standard]`).
- **The server decides everything that matters:** timers, scores, who claimed what first, lives, who holds which finding, and the result. Phones only show and send taps. This keeps the fairness rules of the mini-game boundary (ADR 0018, via the arcwright-minigame skill) even in a throwaway.
- **No AI and no model call anywhere.** All lines are written in advance (D-170: authored lines first, no free typing).

### 2.3 What is reused, and what is new

| Reused as is (no edits) | From | Why |
|---|---|---|
| Case file reader `parse_authored_case` and fairness check `check_authored_case_file` | `engine/case/authored/loader.py` (verified) | Reads the converted case 1a file in the format the engine already uses; refuses a broken or unfair case before play |
| Theory check `check_theories` | `engine/case/authored/theory.py` (verified: a pure function, no database) | Decides who solved it, exactly as the real game will |
| Winner rule `decide_winners` | `engine/session/winner.py` (verified: pure, standard library only) | D-125 tie-break (mini-games won, then summed placings, then shared; never speed) and D-152 (the final race counts like any other run) |
| Wi-Fi address and port check `lan_ip`, `port_busy` | `scripts/host_net.py` (verified) | Already finds the PC's address for phones |
| Host link in the URL fragment, seat token kept on the phone, join code alphabet | patterns in `scripts/mini_game_room.py` and `dashboard/src/standalone-room.ts` (verified) | Proven on your phones |
| Invented test case "The Quiet Lantern Fixture" | `engine/tests/fixtures/authored_case/valid_case.json` (verified: invented, 8 opportunities) | Lets tests and a no-spoiler dry run use a real-format case |
| Art, styles, sounds, Vesper lines, the five Battle of Wits questions, the ten Search and Find items, the alibi lines, postmortem examples | the storyboard file (verified) | The look you said is closer to your vision |

| New | Size (inferred) |
|---|---|
| The flow: one ordered list of steps from lobby to survey, with timers and who sees what | About 400 lines of Python |
| Four mini-game rule modules | About 100 to 200 lines each |
| TV and phone pages, cut from the storyboard | About 1,500 lines of JavaScript, mostly copied art |
| About 10 more themed Battle of Wits questions, alibi facts for each detective, postmortem line templates | Writing, small |

**Why Battle of Wits is re-written, not imported.** The engine's Battle of Wits plugin works on the engine's run snapshots and runtime (verified: `engine/mini_games/plugins/_battle_of_wits.py`, `prepare_run` on snapshot models). Driving it outside the engine means faking those layers. Its D-163 rules fit in about 120 lines, so the prototype re-implements them and tests them against the same rules (inferred: cheaper and freer to change).

### 2.4 Where the code lives

```
prototypes/nightcap-case-1a/
  README.md                 how to start it, in five lines
  play.py                   the one command: checks, prints addresses, opens the TV page
  server.py                 web routes: /tv, /, /state, /join, /act
  game/flow.py              the ordered steps, timers, phase changes
  game/case.py              reads the local case through the engine reader; never logs case text
  game/rounds.py            looks, Done, shared board, findings, share or keep, interrogation
  game/minigames/battle_of_wits.py
  game/minigames/search_find.py
  game/minigames/alibi_hour.py
  game/minigames/lock_picking.py
  game/endgame.py           Last Call, theory capture, Truth, Verdict, postmortem pick, survey
  content/settings.json     every number in section 5, in one place
  content/vesper.json       host lines that are not about the case
  content/battle_of_wits.json, search_find.json, alibi_hour.json, postmortem.json
  static/tv.html, phone.html, style.css, art.js, sfx.js, tv.js, phone.js
  tests/                    pytest, section 7
  runs/                     git-ignored: snapshots, game logs, survey answers
```

Kept outside the product: nothing under `engine/`, `api/`, `sdk/`, `dashboard/` or `config/` changes, so the provider-leak check and the game-agnosticism rule are untouched (verified: AGENTS.md scope of those rules). The only edit outside the folder is one `.gitignore` line for `prototypes/nightcap-case-1a/runs/`.

**How it stays throwaway.** It lives in its own folder, imports from the engine but is imported by nothing, is not added to CI or the toolkit picker, and its README says it is deleted once the real build has taken what it proved. The real build re-implements anything worth keeping in the engine and `dashboard/` under their own specs.

---

## 3. What becomes live and what stays scripted

"Live" means real people's taps drive it and the server decides the result. "Scripted" means it plays as written, the same every time.

| Part (storyboard screen ids) | Live or scripted | How it works in the prototype |
|---|---|---|
| Rooms and joining (`lobby-join`) | Live | Four-letter code on the TV, phone types code and first name, gets a detective identity and colour. 2 to 4 seats; a 5th is refused. Seat token kept on the phone, so a reload rejoins. |
| Lobby (`lobby-ready`) | Live | Deckchairs fill as people join; host phone gets **Start the case**. |
| Opening (`open-agency` to `open-frame`) | Scripted | Six TV beats with Vesper's lines and art; phones show props ("look up", the postcard, the cast list). The cast names and the opening lines come from the case file's `cast` and `opening`. Each beat advances after its reading time; the host can tap **Next**. |
| How to play (`howto-practice`, `howto-ready`) | Live | One free practice look on a harmless place, the four-game strip, **I'm ready** on each phone, host **Skip** for groups who have played. |
| Round loop: story beat (`r1-beat`, `r2-beat`, `r3-beat`) | Scripted | Beat line and art per round. |
| Round loop: investigate with two looks and Done (`r1-board`, `r1-private`, `r2-board`) | Live | Phone lists places and people for this round, from the case's `subjects` and `opportunities` for that beat. A look costs the opportunity's cost (0 or 1). The finding text appears on that phone only; the TV feed shows the place and "found something" (D-169), never the text. **Share with the table** puts it on the TV board; **Keep** does not. The round ends when every phone has spent its looks or tapped **Done**; after the backstop time a one-minute sergeant clock appears and then ends it. |
| Interrogation by picked questions (`r1-interrogate`, `r2-interrogate`, `r3-interrogate`) | Live choice, scripted lines | Choosing a person shows a list of questions; each is a case opportunity on that person, so the answer is the case's own text and costs a look (inferred mapping, to be confirmed by a count-only check, section 6). **Show a finding** offers the findings that phone holds. A matching finding plays a catch reaction; a wrong one plays a short authored deflection per suspect. No typing (D-170). The catch and squirm lines need content the converted case may not hold (question 3). |
| Battle of Wits (`r1-trigger` to `r1-handback`) | Live | D-163: 15 s choice, 20 s sort, 2 lives, wrong or missing costs one, no life lost when everyone left would go out together, ends at one agent left or 15 questions, question ends early when all have locked, no speed scoring. Catch-up help: a player alone in last place gets two wrong answers struck. Questions from D-168 (themed trivia and humorous logic, not about the case): the storyboard's five plus about ten new drafts. Standings last to first, ties share a rank. |
| Search and Find, "Before the Broom" (`r2-trigger` to `r2-handback`) | Live | AW-337 direction as drawn in the storyboard: the same pool floor on TV and phones, first tap claims an item and stamps the name on both screens, a tap on empty floor freezes that phone for 1.5 s, half-time hints for everyone, "10 seconds left" call, ends when the broom arrives or all items are claimed. The closest claim is replayed with both names and the gap in tenths, from server arrival times. Items release no case facts. |
| Alibi Hour (`r3-trigger` to `r3-result`) | Live | Each phone is dealt TRUTH or LIE (at least one LIE per round), picks an alibi from its list, the TV shows each alibi in turn, the others vote, each vote turns over, the card flips. One point per agent fooled, one per lie caught. At 2 players, the two-alibi version (one true, one lie, the other picks the lie). True alibis are funny facts written for each detective, never case material. |
| Lock Picking final race (`final-trigger` to `final-reveal`) | Live | Four pins, tap when the marker is in the gold band, the band shrinks per pin, the cream stripe sets two, a miss drops one pin. The server sends each phone the same marker schedule; the phone reports how long after the pin appeared the tap came, and the server judges it, so phone speed and Wi-Fi delay do not matter (inferred design, section 8). Time cap then most pins wins; ties shared. Straight into Last Call. |
| Mini-game prize (`r1-handback`, `r2-reveal`, `r3-result`, `final-reveal`) | Live | Top-ranked agent or agents get one extra look (D-126), taken on screen at the hand-back while the TV shows where they went. In the final race, the others get a timed "read your notes" job meanwhile. |
| Last Call (`lc-open`, `lc-accuse`, `lc-theory`) | Live | 2 minutes 30 seconds, the sergeant walking as the clock. Phone: pick who did it (all nameable cast, equal buttons), then fill the case's `account` blanks by tapping only concepts this phone holds, true or misleading, unfiltered. **Lock my report**. At time-up a complete unlocked draft is locked as it stands (D-125). Nothing about right or wrong shows until all are locked. |
| The accused, one at a time (`lc-accused`) | Scripted reveal of live picks | Each agent's accused name with a dry line in the suspect's voice. No correctness. |
| The Truth (`truth`) | Scripted | The case's `closing` lines and the `account` filled with the accepted answers, in Vesper's three movements, on the TV only. |
| The Verdict (`verdict`) | Live result | `check_theories` decides who solved it; `decide_winners` picks the winner (D-125, D-152). One, several or nobody solved: the storyboard's three templates. Each phone shows its own report and result. |
| Postmortem (`post-reviews`, `post-close`) | Live choice of scripted lines | One line per agent, picked by rule from what that agent did (won or went out first in the quiz, claimed the most, fooled the most, won the race, never shared a finding, left a look unused). Lines are written in advance (spec 0094 decision 3). |
| Survey (`survey`) | Live | Per mini-game: a 1 to 5 rating and play again yes or no; the 1a question about wanting to beat the others; one optional "what would you change" pick list. Saved to `runs/`. The TV shows who is done. |

**Left out of the prototype:** trading findings between agents (`r3-trade`, question 4), Vesper's nudge ladder beyond one line, any AI-worded line, accessibility modes beyond large buttons, music beyond the storyboard's cues.

---

## 4. Where the case content comes from, and how the solution stays out of git

| Content | Where it lives | Tracked by git? |
|---|---|---|
| Cast, places and people, findings, opening, solution slots, account, closing | `nightcap/cases/local/agency-race-1a.json`, the converted case from AW-356 (verified: exists in the main checkout; arc file names it, `engine/tests/test_agency_race_1a.py` line 50) | **No.** `.gitignore` line 67 ignores the folder |
| Anything the converted case lacks: catch and squirm lines, wrong-finding deflections, each agent's private client thread, accused-reveal lines, which cameo art each cast member uses | an optional extras file, `nightcap/cases/local/agency-race-1a-prototype-extras.json` | **No** |
| Vesper's lines that are not about the case, the mini-game questions, items and alibis, postmortem templates, all timings | `prototypes/nightcap-case-1a/content/` | Yes. None of it is case material |
| Game logs and survey answers | `prototypes/nightcap-case-1a/runs/` | **No** (new `.gitignore` line). Logs hold ids, times and scores, never case text |

Guards:

1. `play.py` refuses any case file that `git check-ignore` does not report as ignored, except the engine's invented test fixture.
2. Case text is never printed to the console, written to logs, or put in error messages; the case reader already reports only the location and kind of an error, never the value (verified: `parse_authored_case` docstring).
3. A count-only shape check (`play.py --shape`) prints how many places, people and findings each beat has and whether the fairness check passes, with no text. The build session uses it instead of opening the file.
4. Before every commit: `git status` and `git diff --stat`, and no file under `nightcap/cases/` staged.
5. Pull requests, commits and issue comments name no solution (D-153: spoiler files stay out of places players could read).

A fact to know (verified, not opened): the case's original spoiler files are already tracked in the repository at `nightcap/cases/the-lido/SPOILERS-solution.md` and `SPOILERS-case-graph.json`. This plan adds no solution text to git and does not change those files.

---

## 5. Settings taken from the storyboard (change any by saying so)

All live in `content/settings.json`, so a change is one number and a refresh.

| Setting | Default | Source |
|---|---|---|
| Looks per round | 2 | Storyboard `r1-beat` |
| Round backstop | sergeant's one-minute clock appears after 4 minutes, round ends 1 minute later | Storyboard shows the clock; the 4 minutes is my guess (inferred) |
| What the TV shows of a private look | place plus "found something" | Storyboard `r1-board` (its open note) |
| Battle of Wits | 15 s, 20 s sort, 2 lives, up to 15 questions, catch-up help | D-163, AW-337 direction |
| Search and Find | 8 items at 2 players, 10 at 3 to 4; 30 s broom; 1.5 s freeze; hints at half time | Storyboard `r2-play` |
| Alibi Hour | card dealt, at least one LIE; two-alibi version at 2 players | Storyboard `r3-play`, `r3-two` (mini-game plan open question 1 recommendation) |
| Lock Picking | 4 pins, shrinking band, cream stripe sets 2, miss drops 1, 45 s cap | Storyboard `final-play`; the 45 s cap is my guess (inferred) |
| Final race prize | one extra look | D-126; storyboard `final-trigger` |
| Last Call | 2 minutes 30 seconds | Storyboard `lc-open` |
| Order of mini-games | Battle of Wits, Search and Find, Alibi Hour, Lock Picking | Storyboard and D-167 |

---

## 6. Milestones

Each milestone is one pull request, reviewed independently before merge, and ends with your try-out. You can stop or redirect after any of them.

### M1: Join and play round 1

**Builds:** `play.py`, the server, rooms, joining, lobby, the opening, how to play with the practice look, round 1 (beat, shared board, two looks and Done, private finding with share or keep, interrogation by picked questions with show-a-finding), Battle of Wits with the full D-163 rules and staging, standings, the prize look and the hand-back. Then a "to be continued" card. Also `--shape`, `--demo` (the invented test case) and `--start-at` to jump to a step for testing.

**You can try:** start it, put it on the TV, join with one to three others on real phones, play the opening and a full round 1 including a real quiz to the last agent. About 15 minutes (inferred).

**Before it starts:** the build session runs `--shape` and reports, without text, whether round 1's people have findings you can ask about and whether the converted case maps the way section 3 assumes.

### M2: All four mini-games

**Builds:** rounds 2 and 3 with their beats, "what changed" board and interrogations; Search and Find; Alibi Hour (including the 2-player version); the Lock Picking final race with its prize look; a mini-game only mode (`--only search-find`, and so on) so one game can be replayed in two minutes.

**You can try:** the case from Start to the end of the final race, or any one mini-game on its own, as often as you like.

### M3: The endgame and the whole case

**Builds:** Last Call, the accused reveal, The Truth, The Verdict, postmortem lines, the survey, the game log, and resume after a restart.

**You can try:** the full case with at least one other person. This is the acceptance playtest in the task: you say what works and what does not, recorded on #600 and #570.

### Size estimate (inferred)

| Milestone | Size | Build sessions |
|---|---|---|
| M1 | M | 1 to 2 |
| M2 | L | about 2 (three new games) |
| M3 | M | about 1 |
| Writing: ~10 quiz questions, alibi facts, postmortem lines | S | inside M1 to M3 |
| Optional extras file (question 3) | S | 1 short content session |

The builds would run as cheaper child sessions, one per milestone, with this plan and the task file as the handoff (inferred from the repo's working model).

---

## 7. Tests worth having, and checks

Tests prove rules and privacy. No test only checks that a screen exists.

**Rules (pytest, fake clock):**

- Battle of Wits: a wrong or missing answer costs one life; nobody loses a life when every remaining player would go out together; ends at one left or after 15; ends a question early when all have locked; catch-up help only for a player alone in last place; ties share a rank; no score depends on answer speed.
- Search and Find: first claim by arrival wins; a claimed item cannot be claimed again; taps during a freeze are ignored; counts add up to the item count; ends at the broom or when all are claimed; the closest-claim gap comes from server times.
- Alibi Hour: at least one LIE is dealt; scoring is fooled plus caught; the 2-player version scores the lie pick.
- Lock Picking: everyone gets the same schedule; a tap inside the band sets a pin and inside the stripe sets two; a miss drops one pin, never below zero; the cap gives most pins; a slow phone with the same reported timing gets the same result.
- Endgame: an unlocked complete draft locks at time-up; only concepts a player holds can fill a blank; the winner follows D-125 through `decide_winners` for one solver, two split by wins, two split by placings, a shared win, and no solver.

**The whole game (one end-to-end test):** two and four fake players play the invented test case from lobby to survey through the web routes, with a fake clock. It proves the flow always finishes and every phone has a screen at every step.

**Privacy:**

- A phone's state never contains another player's private finding text.
- The TV's state never contains private finding text, and no state contains an accepted answer before The Truth (which comes before The Verdict), and then only the TV does.
- `play.py` refuses a case path that git would track.
- Logs contain no case text (checked against the fixture's strings).

**Checks before each pull request:**

```
python -m pytest prototypes/nightcap-case-1a/tests -q
python -m ruff check prototypes/nightcap-case-1a
python -m ruff format --check prototypes/nightcap-case-1a
python -m pytest engine/tests -q          (unchanged engine, still green)
git status ; git diff --stat               (nothing under nightcap/cases/ staged)
```

Plus a smoke run by the build session: `play.py --demo` with the TV page and two browser windows as phones, played to the end of the milestone.

---

## 8. Risks

| Risk | What could happen | Plan |
|---|---|---|
| Wi-Fi | Guest networks and some mesh systems stop phones reaching the PC | Use the main home network; `play.py` prints a plain line if no phone has joined within a minute, with the fix |
| Windows firewall | First run asks whether Python may use the network | Your step: tick **Private networks**, click **Allow** (section 10) |
| Phones sleeping or reloading | A phone drops mid-round | Seat token on the phone; the screen rebuilds from the server state (verified pattern in the Battle of Wits room). Screen-awake locks need HTTPS, which a home address lacks (inferred), so the game asks phones to stay open |
| TV browser | Smart TV browsers are often slow or out of date | Recommend showing the PC's browser on the TV (question 1) |
| Sound | Browsers block sound until a click | One **Sound on** click on the TV page; phones unlock sound on Join |
| Timing fairness | Wi-Fi delay or slow phones decide a race | Quiz: no speed scoring and a short grace after the deadline. Lock Picking: judged on the phone's own reported timing against a shared schedule. Search and Find: arrival order decides claims, so a few hundredths can matter in a dead heat (inferred, accepted for a prototype; the replay shows the gap) |
| Fonts | The storyboard loads Google Fonts | Fallback fonts are set, so it still works without internet |
| Content gaps | The converted case may not hold catch reactions or client threads | M1 works without them; question 3 fills them |
| Spoilers for other players | The TV shows something too early | Privacy tests above; the founder already knows the case (D-153) |
| Case file in the wrong checkout | The local case is only in the main checkout (HANDOVER, 2026-11-26) | `play.py` looks in the main checkout and says plainly if the file is missing |

---

## 9. Open questions (nothing recorded decides these)

1. **How does your TV show a web page?** Options: (a) an HDMI cable from the PC, browser full screen; (b) casting a Chrome tab to the TV; (c) the TV's own browser. **Recommendation: (a)**, most reliable and no lag; (b) is fine if the PC is far from the TV. I need this to write your exact steps.
2. **The converted case has four investigation beats; the storyboard has three rounds plus the final race.** **Recommendation:** round 3 offers everything from the case's beats 3 and 4, and the prototype runs the engine's fairness check on that mapping at start; if it fails, add a short fourth investigation before the final race. Tradeoff: round 3 gets busier.
3. **May a content session read the case's spoiler files to write the git-ignored extras file** (catch and squirm reactions, wrong-finding lines, each agent's private client thread, accused-reveal lines)? **Recommendation: yes, after M1**, writing only to `nightcap/cases/local/`. Without it, interrogation answers still come from the case, but no witness visibly squirms, which is the part you said needs care (D-169, D-170).
4. **Trading findings between agents** (storyboard `r3-trade`, its open question). **Recommendation: leave it out** and keep **Share with the table**; add trading in a later pass if the rivalry feels flat.

---

## 10. Your steps

**Now:**

1. Open issue [#600](https://github.com/nickejanssen/arcwright/issues/600).
2. Answer the four questions in section 9 (for example "1a, 2 yes, 3 yes, 4 leave out").
3. Approve the plan in your own words, or say what to change. Nothing is built before that.

**At each milestone try-out (M1, M2, M3):**

1. On your PC, open the **arcwright** folder in File Explorer, click the address bar, type `powershell` and press Enter.
2. Type `git pull` and press Enter.
3. Type `python prototypes\nightcap-case-1a\play.py` and press Enter.
4. If Windows asks whether Python may use networks, tick **Private networks** and click **Allow access**.
5. A browser opens the TV page. Put it on the TV (by your answer to question 1), press **F11** for full screen, then click **Sound on**.
6. On each phone, join the same home Wi-Fi (not the guest network), open Safari or Chrome, and type the phone address shown on the TV (it looks like `http://192.168.1.23:8790`).
7. Type the four-letter code and your first name, then tap **Join**.
8. When everyone is in, tap **Start the case** on the first phone that joined.
9. Play. If a screen ever sticks, press **N** on the PC keyboard to move on.
10. To stop, click the PowerShell window and press **Ctrl+C**. To continue later, run step 3 again with `--continue` at the end.
11. Reply on #600 with what worked, what did not, and what felt boring or confusing. A session records it there and on #570.

---

## 11. What this plan does not do

- It changes no engine, API, SDK, dashboard or config code, and no schema, prompt or model call.
- It adds no dependency, deploys nothing (deploys are off, #554) and spends nothing.
- It does not approve the case 1a flow, the mini-game rules beyond D-163, or the storyboard's open questions. What the prototype shows in play feeds those choices.
