---
id: engineeringpractice.superpowers.plans.2026-12-04-aw-399-case-1a-playtest-fixes-real-build
namespace: engineering-practice
title: "AW-399 Case 1a Playtest Fixes in the Real Build: Plan"
owner: Nico Janssen
status: approved
review_by: "2027-03-04"
sensitivity: internal
source: authored
tags: [aw-399, case-1a, real-build, playtest, nightcap]
supersedes: []
---

# AW-399 Case 1a Playtest Fixes in the Real Build: Plan

> Status: **Approved.** The founder approved this plan on 4 December 2026 ("Approve, start M1"), with yes 1 to 8, recorded on [#609](https://github.com/nickejanssen/arcwright/issues/609). His answers to section 9: content session may use the local case file ("Yes"), local QR file ("(b) Local QR file"), local font files ("(b) Local font files"), partial credit per D-187 below.
> Last updated: 2026-12-04
> Task: AW-399 (#609), `docs/roadmap/tasks/AW-399-build-the-playtest-fixes-into-the-real-case-1a-game.md`.
> Inputs: the playtest record `docs/design/fun-redesign/playtest-2026-12-04.md` (ranked fix list), D-153, D-163, D-167 to D-186 (D-181 to D-186 merged to main in #611, 2e19d70f), `docs/design/fun-redesign/interrogation-patterns.md`, the prototype plan `docs/superpowers/plans/2026-12-03-aw-397-playable-case-1a-prototype.md` and code `prototypes/nightcap-case-1a/`, AW-394 (#584).
>
> **For agentic workers:** build one milestone per pull request (or a short chain of pull requests) with `/implement`, and stop at each milestone's founder playtest. No case solution, suspect name or clue wording goes into any tracked file, commit or pull request (D-153).

## The short answer

- **What you get:** the real Nightcap game (`python scripts/arcwright.py`, the same command as on 1 December) rebuilt milestone by milestone so it waits for players, can be read on the TV, teaches every step, and carries every fix from your 4 December playtest. Each milestone ends with a game you can play on the TV and phones over home Wi-Fi.
- **Good news from the code:** the real engine already does several things the prototype had to fake. Phases already move on when **everyone is ready**, when the **host moves on**, or at a time limit (verified: `engine/session/phases.py` lines 1 to 20 and 695 to 728). Players already join with **their own typed name** (verified: `api/routers/lobby.py` line 90; no code names anywhere in `engine/`, `api/` or `dashboard/src/`). The TV already shows a **QR code** (verified: `dashboard/src/screens/DisplayScreen.tsx` line 95). The theory check already marks **each report slot right or wrong** (verified: `engine/case/authored/theory.py`), which is most of what partial credit needs.
- **Six milestones, smallest first:** M1 one round paced and readable, M2 investigation on the site plan, M3 interrogation as a conversation, M4 the four-card report, M5 rounds 2 and 3 and the final race (Search and Find, Alibi Hour as vote-the-truth, a harder introduced lock race), M6 the look. About 11 to 14 build sessions in total (inferred).
- **Eight things need your explicit yes** before the milestone that uses them (section 4): four small engine changes (a "how to play" step before every timer, a host-only advance for the ending, two additions to the case format, partial credit in the result), one new safety check for typed text shown on the TV, and choices about the QR code and fonts. **No new package, no database change, no spending, no deploy.**
- **One question for you now** (section 9): may a content session read case 1a's local file to write the motive and method cards, the interrogation question order and the site-plan positions into that same git-ignored file? I recommend yes.

## How to read the labels

- **Verified**: I read it in the file named next to it.
- **Inferred**: my conclusion, not yet tested.
- **Default**: my proposal where no decision exists. Each is a setting you can change by saying so; none is recorded as a decision until you say it.

---

## 1. What "the real build" is today (verified)

| Part | Where it lives | What it does today |
|---|---|---|
| One-command host | `scripts/arcwright.py` and `scripts/host_game.py` (arc `nightcap-agency-race-1a`) | Checks the PC, starts Docker's database, the API and the screens, creates the game, opens the TV page |
| The story file | `nightcap/agency-race-1a.arc.json` (tracked, no solution) | Beats and phases with times: round 1 to round 4 (scene 30 s, choices 120 s, Battle of Wits up to 600 s, bridge 10 s), then finale (commit 150 s, reveal 15 s), resolution, verdict. Battle of Wits in every round, twice in round 2 |
| The case | `nightcap/cases/local/agency-race-1a.json` (git-ignored, `.gitignore` line 67), read by `engine/case/authored/loader.py` | Cast, subjects (places and people), concepts (findings), opportunities (what a look reveals), solution slots, account, closing |
| Phase runner | `engine/session/phases.py`, `api/tick_loop.py` (once a second) | Moves on by "everyone ready", host move-on, or time. Saved in the database, so a restart loses nothing |
| Investigation | `engine/session/choices.py`, `api/routers/rounds.py`, `dashboard/src/screens/round/InvestigatePhone.tsx` | A list of places and people; an opportunity costs 0 or 1 of the round's choices |
| Mini-games | `engine/mini_games/` (runtime and plugins), packages in `nightcap/mini_games/` | Battle of Wits (`_battle_of_wits.py`), a shared-board claim race (`_evidence_search_race.py`, 4 to 8 players today), a typed-statement truth-or-lie vote (`_social_truth_bluff.py`, used by Tell Me Something True), a locker stub with no rules (`_evidence_locker_breach.py`) |
| Report and result | `engine/session/commit_phase.py`, `engine/case/authored/theory.py`, `engine/session/winner.py`, `dashboard/src/screens/endgame/` | Report slots filled from held findings; each slot judged right or wrong; solved only if all are right; winner by D-125 and D-152 |
| Screens | `dashboard/` (React and Vite; TV `DisplayScreen.tsx`, phone `screens/round`, `screens/endgame`, `screens/survey`) | Live updates over a server event stream (`api/routers/events.py`) |
| Safety | `engine/safety/l1.py` to `l3.py` | Model generation only. **No check exists for player-typed text shown on the TV**: lobby names have no length cap, and `_social_truth_bluff.py` sends any non-empty statement to every screen (lines 44 to 49, 494 to 499) |
| Host lines | Arc phase `lines`, shown by `dashboard/src/screens/round/StoryTv.tsx` | **No Vesper in the 1a arc today**; the lines are plain ("Back to your desks.") |
| What the TV shows while sleuthing | `dashboard/src/screens/round/ThinkingTv.tsx` | Only the clock and who is ready (D-169's shared TV is not built) |
| Mini-game screens | `nightcap/mini_games/*/client/renderer.ts`, found by `dashboard/src/mini-games/registry-bindings.ts` | Only Battle of Wits and Tell Me Something True have a renderer; **no Search and Find, Alibi Hour or Lock Picking screens exist** |
| Font | `dashboard/src/index.css` line 26 | Georgia (a system font); the prototype's fonts came from Google Fonts over the internet |

This is the build that "didnt feel like a game at all" on 1 December. The engine underneath is sound; what failed was pace, teaching, screens and content. This plan keeps the engine and replaces the experience on top of it.

---

## 2. Each fix, and where it lives in the real architecture

Rule for every row: game words ("sleuth", "suspect", "motive", Vesper, The Redacted Group) live only in `nightcap/` content and `dashboard/` copy. Engine names stay generic (opportunity, subject, concept, slot, briefing). Nothing in `engine/` names Nightcap.

| # | Fix (decision) | Where it lives | New or changed | Milestone |
|---|---|---|---|---|
| 1 | **Wait for players, long backstops only** | Arc file times (`nightcap/agency-race-1a.arc.json`): every phase's `seconds` becomes a long backstop (default: 5 minutes for a round, 3 minutes for a scene), so "everyone ready" is what normally moves the game | Content only | M1 |
| 1 | **"Waiting for Nicolas" on TV and phones** | The room view already reads who is ready (`engine/session/phases.py` `ready_ids`, line 391); add the names of those not yet ready to the room response (`api/schemas`, `api/routers/room.py`) and show them in `dashboard/` | API response field (not a database change) | M1 |
| 1 | **The ending advances on a host tap** (accused, The Truth, Verdict, postmortem) | Today the engine already accepts ready on these phases, but their phone screens (`EyesUpEndgame`, `ResultPhone`) have no button at all (AW-394 finding 3 is a screen gap). New optional `advance: "host"` on a phase in the arc model (`engine/arc/models.py`), read by the phase runner (`engine/session/phases.py` `_due_reason`): such a phase ignores "everyone ready" and moves on by the host's tap, with a long backstop. Host tap already exists (`POST /round/move-on`, `api/routers/rounds.py` line 279); add a big **Next** on the host phone | **Engine change (yes 1)** | M1 |
| 1 | **Battle of Wits question ends when all have locked** (AW-394 finding 2) | `engine/mini_games/plugins/_battle_of_wits.py` | Bug fix inside one plugin | M1 |
| 1 | **Longer mini-game timers** | Package definitions in `nightcap/mini_games/*/definitions/` (Search and Find broom 30 s to 60 s, Alibi Hour typing 90 s, voting 30 s, Default) | Content | M5 |
| 2 | **Readability: contrast, solid panel behind all TV text, fixed TV layout zones, clear "locked in" state** | `dashboard/src/index.css` tokens and a shared TV layout frame (`dashboard/src/screens/round/TvParts.tsx` grows into a zones component: top band title, centre stage, Vesper's box bottom left, controls bottom right, never overlapping). Locked in shows a gold tick and "Locked in", never grey strike-through. A contrast check in the dashboard tests (WCAG AA 4.5 to 1 for every text and button colour pair in the token file) | Screens only | M1 |
| 3 | **A rules card on phones and a short demo on the TV before every timer** (D-185: no mini-game without an introduction) | New generic **briefing** step at the start of a `mini_game` phase and of the `commit` phase: the engine holds the timer until everyone taps **Got it** or the host moves on (long backstop). Arc model: optional `briefing_seconds` on those phases; runner: `engine/session/mini_game_phase.py` and `phases.py`. The rules text and demo live with each game: the package's `client/` folder in `nightcap/mini_games/<game>/` for mini-games, `dashboard/` copy for Last Call | **Engine change (yes 2)** | M1 (Battle of Wits, Last Call), M5 (the rest) |
| 3 | **The final race gets its own introduction and a transition** (D-185) | A `scene` and `bridge` with Vesper's lines around the final race's mini-game phase in the arc file, plus its briefing | Content | M5 |
| 4 | **Investigation on the site plan**: tap the plan to pick a sleuth, findings pinned as found, a small drawing of each found object, fewer places per round, briefs apart from places, cost shown | Case format: optional `plan: {x, y}` on a subject and optional `drawing` (an art key) on a concept (`engine/case/authored/models.py`); the plan art and object drawings are tracked art in `dashboard/` (generic objects: letter, key, glass, ledger and so on, never a clue's wording). Fewer places per round is case content (which beats an opportunity is in). Phone: `InvestigatePhone.tsx` rewritten as a plan with pins; TV: the shared plan with "found something" pins (D-169) and shared findings | **Case format change (yes 3)**; screens; local case content | M2 |
| 4 | **"Sleuth", not "look"** (D-182) | `dashboard/src/shell/copy.ts` and every screen; arc lines; Vesper lines. Engine keeps "choice" and "opportunity" | Copy only | M1 |
| 5 | **Interrogation as a conversation, three starter questions, order matters** (D-170, D-183) | Talking to a suspect costs one sleuth and opens the conversation. The three starter questions are that person's opportunities in this beat (cost 0 inside the conversation). **Order** is authored with tokens: an answer can give a hidden concept (for example "rattled" or "warmed up"), and a question's fuller answer `requires` one token while its guarded answer is hidden by another. Today an opportunity has `requires` (verified, `models.py` line 78); it needs one generic addition, `excludes` (concepts that hide it). **Show a finding** is the confrontation: case content lists, per subject, which concepts cause a catch (a reaction line that `gives` a concept unlocking a new question) and one cheap shrug for anything else. Engine: `engine/session/choices.py` honours `excludes` and resolves "present a concept to a subject" by lookup, never by a model. Screens: portrait, three questions, the reply right there, the squirm on the TV for a catch | **Case format change (yes 3)**; engine choices; screens; local case content | M3 |
| 6 | **Four-card report: suspect, motive, method, evidence, all checked, partial credit** (D-184) | Four solution slots in the local case, labelled by the case (the engine already takes any number of slots of kind `cast` or `concept`). New optional `options` on a slot: the fixed list of choices offered (true answer plus believable wrong ones), so motive and method are a clean pick instead of "tap any finding you hold". Partial credit: `check_theories` adds a count of right slots; the result and winner rule use it (section 6). Phone: `TheoryPhone.tsx` becomes four plain cards | **Case format change (yes 3)**; **result rule change (yes 4)**; screens | M4 |
| 7 | **Vesper in charge: the agency's boss** (D-173): orders, judgement, nudges, every line doubles as an instruction | Arc file lines, mini-game package copy, `dashboard/` copy. Not case material, so tracked. Written as "he" per D-173 (the open point on whether that is Vesper everywhere stays open; `docs/design/the-host.md` still says "she") | Content | M1 onward, each milestone writes the lines it shows |
| 8 | **Lobby is The Redacted Group's office** (D-181), QR code, own names (D-177) | Office scene on the TV lobby (`DisplayScreen.tsx`), shared by every case, as `dashboard/` art. Own names: already done (verified). QR: already shown, but made by an outside web service (see yes 6). Drop the bobbing ball | Screens | M1 (simple office), M6 (full office art) |
| 9 | **Alibi Hour as vote-the-truth about one player at a time** (D-178, D-179) | Reuse the existing typed-statement vote plugin `_social_truth_bluff.py` as the base, reshaped to D-179: per turn one player is the subject, all type, the subject's answer is the truth, everyone else's is a lie, all vote, you score by fooling. Prompt bank (easy real-life questions about a player, Vesper-framed, never sensitive, never the case) in the package's `definitions/`. All typed text passes the new player-text safety check before any screen shows it | Plugin rework; **safety change (yes 5)**; content | M5 |
| 10 | **Harder, introduced lock race** (D-185) | New plugin replacing the `_evidence_locker_breach.py` stub's rules, built from the prototype's timing method (shared marker schedule, phone reports its own tap offset, server judges, so Wi-Fi delay does not decide it) plus more challenge (section 7) | New plugin in an existing slot | M5 |
| 11 | **The look** (D-186, D-176 trial) | `dashboard/` art, motion and palette; mini-game client art; Search and Find items; the padlock. Legibility rules from M1 stay binding | Screens and art | M6 |
| 12 | **Bugs**: 6 vs ten count, "the The", title overlaps | The real build's own versions are checked at each milestone; the layout zones in M1 remove overlaps by design | Screens | M1, M5 |
| - | **Mini-game order** (D-167): round 1 Battle of Wits, round 2 Search and Find, round 3 Alibi Hour, final race Lock Picking | Arc file `mini_games` lists; the prize stays one extra sleuth for the top-ranked (D-126), and the final race's prize sleuth gets its own investigate step (AW-394 finding 1) | Content | M1 (round 1), M5 (the rest) |

---

## 2a. Coverage check: every ranked fix and every decision

The orchestrator's instruction, from the founder: "you have to make the improvements too". So every item below is **built** in this plan unless the last column says otherwise. Nothing is dropped quietly; anything I propose to leave out is listed under "Proposed to leave out, for your call".

**Ranked fix list (`docs/design/fun-redesign/playtest-2026-12-04.md`)**

| # | Item, with every part of it | Built in | Notes |
|---|---|---|---|
| 1 | Every step waits for each phone to act or tap Ready, long backstops only | M1 (round 1, ending), M5 (rest) | Section 2 row 1 |
| 1 | "Waiting for Nicolas" on phones and the TV | M1 | Room response lists who is not ready |
| 1 | Ending (accused, The Truth, Verdict) on a host tap | M1 | Yes 1 |
| 1 | Longer mini-game timers, Search and Find and Alibi Hour first | M5 | Section 6 defaults |
| 2 | Contrast on every button and label | M1 | Automated contrast test |
| 2 | Solid panel behind all TV text, no text over busy art | M1 | TV layout zones |
| 2 | Fixed TV layout zones, nothing over Vesper or the controls | M1 | Overlap test at two TV sizes |
| 2 | A clear "locked in" state | M1 | Gold tick, never grey strike-through |
| 3 | Rules card on phones and a short TV demo before every timer, every mini-game and Last Call | M1 (Battle of Wits, Last Call), M5 (others) | Yes 2 |
| 3 | State the two-player Alibi rule | M5 | Section 6, Alibi Hour |
| 3 | The final race gets its own introduction | M5 | Scene, bridge and briefing |
| 4 | Pick a sleuth by tapping the site plan | M2 | Yes 3 (`plan`) |
| 4 | Pin each finding on the plan as it is found | M2 | Phone and TV |
| 4 | Small drawing of each found object on phones | M2 | Yes 3 (`drawing`) |
| 4 | Fewer places per round | M2 (round 1), M5 (rounds 2 and 3) | Local case content |
| 4 | Briefs apart from places | M2 | Phone screen |
| 4 | Say what a sleuth costs (opening a place free, an option costs) | M1 | Cost on every option |
| 5 | Suspect portrait, questions to pick, reply shown right there | M3 | |
| 5 | Show a finding explained, with a reaction on the phone too | M3 | Squirm on TV and phone |
| 6 | Four plain cards: suspect, motive, method, evidence; engine check underneath | M4 | Yes 3 (`options`), yes 4 |
| 7 | Vesper rewritten as the boss: orders, judgement, nudges, every line an instruction | M1 onward | Each milestone writes the lines it shows |
| 8 | QR code to join | M1 | Exists; source is yes 6 |
| 8 | The player's own name | Already built | Verified, `api/routers/lobby.py` |
| 8 | Make the setting read, or simplify it | M1 (simple office), M6 (full art) | Replaced by D-181's office |
| 8 | Drop or give meaning to the bobbing ball | M1 | Dropped |
| 9 | Alibi Hour content | M5 | D-178, D-179 |
| 10 | Art: Search and Find items, the padlock, the general look | M6 | |
| 11 | Bugs: 6 vs ten count, "the The", title overlaps | M1 (overlaps, feed wording), M5 (counts) | Checked against the real build's own screens |

**Observer notes in the same record**

| Note | Built in |
|---|---|
| Board, feed, name tags and Vesper's box piled on the site plan; how-to card faded over the plan | M1 zones, M2 plan |
| Phone list re-rendering must never swallow a tap | M1 (a dashboard test: a tap during an update still registers) |
| Report blanks in engine wording ("Which finding establishes what changed?") | M4 (case-written card labels) |
| Ending beats of 7 to 16 seconds with no tap to continue | M1 (host-paced) |

**Decisions D-177 to D-186**

| Decision | Built in |
|---|---|
| D-177 own names | Already built; M1 checks every screen and Vesper line uses the typed name |
| D-178, D-179 Alibi Hour vote-the-truth, typed, safety-checked | M5, yes 5 |
| D-180 real build, playable at every step | Whole plan; every milestone ends playable |
| D-181 lobby is the agency office | M1 simple, M6 full |
| D-182 "sleuth" everywhere | M1 |
| D-183 three starter questions, order matters | M3 |
| D-184 four cards, all checked, partial credit | M4 |
| D-185 lock race introduced and harder; no mini-game without an introduction | M5 (lock race), M1 and M5 (introductions) |
| D-186 the look, legible colours | M1 (legibility), M6 (characters, scenery, layout, movement) |

**Proposed to leave out of AW-399, for your call** (none is in the ranked list or D-177 to D-186; each is listed so you can pull it in):
1. **Voice scripts and recordings**: after M5, so recorded lines are not cut (your offer in the playtest record).
2. **Your sound examples**: placed in M6 when they arrive; nothing waits on them.
3. **AI-worded suspect lines**: D-170 allows them only after a rehearsal shows the squirm lands. M3 stays fully authored.
4. **A Vesper hint for a stuck interrogation** (open question 2 in `interrogation-patterns.md`): not decided. I recommend adding it in M3 as one authored nudge after two wrong Show a finding attempts. Say yes and it moves into M3.
5. **Whether butler Vesper is Vesper everywhere** (D-173's open point): lines are written as "he" for case 1a; the wider question stays with you.
6. **AW-394 findings that this flow does not touch** (rivalry card, running scoreboard, the two extra survey questions): not in your playtest list. I recommend the running scoreboard and survey questions go into M5 because they are small. Say yes and they move in.
7. **Old game words already in `engine/`**: a separate cleanup (AW-395 covers part).

---

## 3. Milestones, each ending playable on a TV and phones

Every milestone: one or two pull requests, tests written with the change, all checks green, an independent review before merge (your rule), then your playtest. The arc file is cut to what is finished, so each milestone is a complete short evening rather than a long evening with broken parts.

### M1: One round, paced and readable (size L, 2 to 3 sessions)

**You play:** office lobby with QR code and your own names, the opening, how to play, round 1 (sleuthing from the existing list, now worded "sleuth" with the cost shown), Battle of Wits with a rules card first, then Last Call (today's report screen, with a rules card), the accused, The Truth and the Verdict, each moved on by the host's **Next**.

**Built:** fixes 1, 2, 3 (Battle of Wits and Last Call), 7 (lines shown in M1), 8 (simple office), 12; the arc file cut to round 1 plus the ending; yes 1, 2, 5 (the safety check is applied to typed names in M1, which are already shown on the TV).

**Done when:** a two-player run never moves on while a player is still acting, except at a backstop; every TV and phone screen passes the contrast test; nothing overlaps at 1920 by 1080 or 1280 by 720; the host's **Next** moves every ending step.

### M2: Investigation on the site plan (size M, 1 to 2 sessions)

**You play:** M1, with round 1's sleuthing done by tapping the site plan; your findings pin on your phone's plan with a small drawing; the TV plan shows where everyone went and pins shared findings; briefs read apart from places.

**Built:** fix 4; yes 3 (the `plan` and `drawing` fields); local case content for round 1 (positions, fewer places, drawings) by a content session if you say yes to section 9.

### M3: Interrogation as a conversation (size M, 1 to 2 sessions)

**You play:** M2, with each suspect in round 1 as a conversation: portrait, three starter questions, the reply right there, question order changing what they give away, and Show a finding with a squirm or a shrug on your phone and the TV.

**Built:** fix 5; yes 3 (`excludes` and the confrontation list); local case content for round 1's suspects. Lines stay authored (D-170).

### M4: The four-card report (size M, 1 session)

**You play:** M3, ending with Last Call as four cards (suspect, motive, method, evidence), and a Verdict that shows how many cards each detective got right.

**Built:** fix 6; yes 3 (`options`), yes 4 (partial credit); local case content for the motive and method cards.

### M5: Rounds 2 and 3 and the final race: the whole evening (size L, 3 to 4 sessions)

**You play:** the full case 1a: round 2 with Search and Find, round 3 with Alibi Hour as vote-the-truth, the final race with its own introduction and a harder lock, its prize sleuth, then the four-card report and the ending. Every mini-game has its rules card and demo.

**Built:** fixes 1 (longer timers), 3 (every mini-game), 9, 10, 12; mini-game order; yes 5 extended to Alibi Hour answers; yes 8. Three new phone and TV mini-game screens (renderers), since none exist for these games today. Search and Find reuses `_evidence_search_race.py`, opened to 2 to 4 players. Rounds 2 and 3 get site-plan positions and interrogations in the local case.

This is the biggest milestone. If it runs long, it splits at the natural seam: M5a rounds 2 and 3, M5b the final race.

### M6: The look (size L, 2 sessions, plus your review of mocks first)

**You play:** the same evening, with the office, characters, scenery and movement redone in the D-186 direction (adult cartoon, genre-bending, style-blending, natural movement), Search and Find items and the padlock redrawn, palettes kept where they read and changed where they do not.

**Built:** fix 11. Before code: a low-cost mock page of the office, Vesper, one detective and the site plan for your yes (your collaboration rule: cheap artefacts before full art). D-176 stays a trial.

### Order and size

| Milestone | Size (inferred) | Build sessions |
|---|---|---|
| M1 | L | 2 to 3 |
| M2 | M | 1 to 2 |
| M3 | M | 1 to 2 |
| M4 | M | 1 |
| M5 | L | 3 to 4 |
| M6 | L | 2, after your mock review |
| Content sessions (local case: positions, interrogation order, motive and method; Vesper lines; prompts) | S each | about 3, inside the milestones |

Scripts for your voice recordings come after M5, so recorded lines are not cut. Your sound examples can arrive at any time; M6 places them.

---

## 4. What needs your explicit yes (AGENTS.md hard rules)

Each is small and cheap to undo. Numbered "yes 1" to "yes 8" below. Nothing here adds a package, a database table or column, a model call, a deploy or any spending.

| Yes | What | Why it is a hard rule | Files | Needed by |
|---|---|---|---|---|
| 1 | **Host-paced phases**: optional `advance: "host"` on an arc phase | Arc schema change; cross-module (arc model and session runner) | `engine/arc/models.py`, `engine/session/phases.py`, tests | M1 |
| 2 | **Briefing before a timer**: optional `briefing_seconds` on `mini_game` and `commit` phases; the timer starts after everyone taps **Got it**, the host moves on, or the backstop | Arc schema change; cross-module (arc model, session runner, mini-game phase) | `engine/arc/models.py`, `engine/session/phases.py`, `engine/session/mini_game_phase.py`, tests | M1 |
| 3 | **Case format additions**, all optional so existing cases still load: `plan` on a subject, `drawing` on a concept, `excludes` on an opportunity, a per-subject confrontation list, `options` on a solution slot. The fairness check (`engine/case/authored/rules.py`) learns the new fields so an unfair case is still refused | Schema change to the authored case format; cross-module (case loader, choices, commit phase) | `engine/case/authored/models.py`, `rules.py`, `engine/session/choices.py`, `engine/session/commit_phase.py`, tests | M2 to M4, one field at a time |
| 4 | **Partial credit in the result**: the theory check reports how many slots are right; the winner rule uses it when nobody solves it (section 6) | Cross-module (case theory check, session winner and endgame); changes the D-125 result rule | `engine/case/authored/theory.py`, `engine/session/winner.py`, `engine/session/endgame.py`, tests | M4 |
| 5 | **A player-text safety check** at the engine layer for any typed text a screen will show (names now, Alibi Hour answers in M5): trim, a length cap (names 16 characters, answers 40), no links, a word list for slurs and sexual content, case-insensitive with common letter swaps; a blocked answer is replaced, never shown, and its writer is asked to try again. Deterministic, no model call | Safety change (AGENTS.md: safety at the engine layer) | new `engine/safety/player_text.py`, called from `api/routers/lobby.py` and the Alibi Hour plugin, tests | M1 (names), M5 (answers) |
| 6 | **The QR code**: today the TV asks an outside web service (`api.qrserver.com`) to draw it, which sends the join address and room code to that service and fails without internet. Options in section 9, question 2 | Privacy of session data; a local generator would be a new dependency | `dashboard/src/screens/DisplayScreen.tsx` | M1 |
| 7 | **Fonts on the TV and phones**: the prototype's fonts (which you liked) were fetched from Google Fonts. Options: (a) load them from Google as the prototype did, (b) copy the font files (open licence) into `dashboard/` so nothing is fetched, (c) stay on system fonts. **I recommend (b)**: works offline, sends nothing out | (b) adds asset files under a third-party licence; (a) sends requests out | `dashboard/` | M1 |
| 8 | **Two players in Search and Find**: the claim-race plugin allows 4 to 8 today (`_OBJECT_COUNT_BY_PLAYER_COUNT`); case 1a needs 2 to 4 | Changes a plugin's rules (cheap; listed so nothing changes in silence) | `engine/mini_games/plugins/_evidence_search_race.py`, its package definition | M5 |

**Not needed:** no database migration (readiness, choices, mini-game submissions and typed answers already save into existing tables as rows and JSON; a build session that finds otherwise stops and asks), no new Python or npm package, no change to model routing, no AI call (all lines authored, D-170).

---

## 5. Reused from the prototype, and rewritten

| From `prototypes/nightcap-case-1a/` | In the real build | How |
|---|---|---|
| Look and layout: `static/tokens.css`, `style.css`, `art.js`, `art-games.js`, `art-wits.js` (the Lido, office, board, cameos, Vesper portraits) | `dashboard/` components and tokens | **Ported**: the SVG drawing code moves into React components nearly as is; colours are re-checked for contrast first (the playtest's top complaint) |
| Sounds: `static/sfx.js` and the cue list | `dashboard/` | **Ported** as is |
| Content: Battle of Wits questions, Search and Find items, postmortem lines, survey (`content/*.json`) | `nightcap/mini_games/*/definitions/`, arc file, `nightcap/content/` | **Moved**; Vesper's lines rewritten as the boss (D-173) |
| Timings that worked (`content/settings.json`) | Arc file and package definitions | **Moved** as starting values, then lengthened where the playtest said so |
| Lock Picking timing method: shared marker schedule, phone reports its tap offset, server judges | New engine plugin | **Re-implemented** in the engine's plugin shape, with the harder rules (section 7) |
| Search and Find rules: first tap claims, empty tap freezes 1.5 s, half-time hints, closest-claim replay | `_evidence_search_race.py` | **Merged into** the existing plugin |
| Flow, rounds, endgame, snapshot (`game/flow.py`, `rounds.py`, `endgame.py`, `snapshot.py`) | Engine phase runner, choices, commit phase, database | **Not reused**: the engine already does this, saved in the database |
| Alibi Hour (`game/minigames/alibi_hour.py`, preset alibi lists) | `_social_truth_bluff.py` reshaped | **Dropped**: replaced by vote-the-truth (D-178, D-179) |
| Battle of Wits (`game/minigames/battle_of_wits.py`) | `_battle_of_wits.py` | **Not reused**: the engine's plugin already follows D-163; only the "ends when all locked" fix and the briefing are added |
| Tests (242) | Engine, API and dashboard tests | **Rewritten** against the real code; the prototype's test cases are a checklist of behaviours to keep |

The prototype stays in its folder untouched as a reference (D-180) and is deleted when M5 is accepted.

---

## 6. Default rules for the open "how" (change any by saying so)

**Interrogation order (D-183).** One sleuth opens a conversation with one suspect. You may ask all three starter questions, in any order. Each suspect is written with one temper, for example "clams up if pressed first" or "warms up to small talk": a pressing question asked too early gives a hidden "rattled" concept that switches the remaining answers to guarded ones; a friendly opener gives "warmed up", which unlocks fuller answers. One Show a finding per conversation: the right finding plays the squirm on the TV and unlocks a fourth question; anything else plays a shrug. All of it is authored per suspect and looked up by the engine; nothing is decided by a model.

**Four-card report and partial credit (D-184).** Each card is right or wrong. All four right solves the case. If one or more detectives solve it, the winner is decided as today (D-125: one solver wins; several, then mini-game wins, then placings, then shared; D-152 for the final race). If nobody solves it, the detective with the most cards right, at least two, is named **closest** and wins the evening while the case stays unsolved. **A tie for closest goes to one last sudden-death mini-game** staged by Vesper (D-187: "one last mini game to break the tie. sudden death style mwahahah"; "Only unsolved ties"). Ties among detectives who fully solved it keep D-125. Vesper's verdict says how many cards each got right, never which ones were wrong until The Truth. The sudden-death game is a short head-to-head; its choice and rules are settled in M4 (default: reuse the lock race's timing method as a one-pin duel, built in M4 so the tie-break works before M5).

**Alibi Hour (D-179).** One turn per player (2 to 4 turns). Vesper reads a prompt about the subject ("What is Nicolas's favourite food?"). Everyone types an answer in 90 seconds, 40 characters at most; the subject types the truth. The answers that pass the safety check appear on the TV, shuffled; everyone but the subject votes for the one they think is true. Scores: one point to a liar for each player who picks their lie; one point to each voter who finds the truth; one point to the subject for each voter who finds the truth. Each voter sees every answer except their own. **Two-player rule**, stated on the rules card: with only one liar, Vesper adds one written decoy answer (marked in the definitions, never shown as his), so the liar still chooses between two answers that are not theirs; a decoy picked scores for nobody. If the safety check refuses an answer and its writer does not retype in time, a written decoy takes its place. The name stays "Alibi Hour" for now (cheap to change). The prompt bank: about 40 short, easy, party-safe questions, written by a content session, never about the case and never sensitive (no health, money, relationships, politics or religion).

**Lock race (D-185).** Four pins as before, but: the marker's speed changes on each pin (same schedule on every phone), the gold band shrinks and drifts, a miss drops a pin, and two misses in a row jam the lock for 2 seconds. A Vesper introduction and a practice pin that does not count come first. 60-second cap, then most pins wins, ties shared. Tuned at your playtest.

**Backstops.** Scenes and briefings 3 minutes, investigation 5 minutes with Vesper's "one minute" nudge after 4, Last Call 4 minutes with a nudge at 1 minute left, host-paced ending steps 5 minutes. A backstop should almost never fire in a game where people are playing.

---

## 7. Tests worth having

- **Pace:** a phase never ends while a human player has not acted, except at its backstop; the host's move-on always ends a host-paced phase; a briefing holds the mini-game timer until everyone has tapped Got it (engine tests, `engine/tests/`).
- **Readability:** every colour pair used for text or a button in the token file passes 4.5 to 1; the TV zones do not overlap at 1280 by 720 and 1920 by 1080 (dashboard tests).
- **Privacy:** the TV never receives a private finding's text, an unshared object drawing's label or an interrogation answer meant for one phone (API tests on the event audience).
- **Interrogation order:** with an invented test case, asking questions in two different orders gives the authored different answers, and the same order always gives the same answers.
- **Report:** partial credit counts and the winner rule on solved, several solved, nobody solved, closest ties.
- **Safety:** blocked words, letter swaps, links and over-long text are refused for names and answers; nothing refused reaches any screen.
- **Lock race:** the server's judgement depends only on the phone's reported offset and the shared schedule.
- **No spoilers in git:** tests use the invented case `engine/tests/fixtures/authored_case/valid_case.json` only; a check refuses a tracked case file with a solution.
- **No game names in `engine/`:** the existing provider and game-agnostic checks stay green.

Checks before each pull request: `pytest engine/tests/`, `pytest api/tests`, `python -m ruff check engine api`, `python -m ruff format --check engine api`, mypy as in CI, `cd dashboard && npm run typecheck && npm run build`.

---

## 8. Risks

| Risk | Plan |
|---|---|
| The real build is heavier to start than the prototype (Docker, `.env`) | It worked on your PC on 1 December; the start steps are unchanged (`docs/roadmap/operations/session-1-host-cheat-sheet.md`) |
| A slower pace makes the evening long | Backstops are long but the game moves as soon as everyone is ready; the host's **Next** and move-on cut any wait. Time every milestone's playtest |
| Case format changes break the existing case | Every new field is optional; the existing local case and the invented test case still load (test) |
| Order-matters interrogation is hard to write well | M3 does round 1's suspects only, so you judge it before rounds 2 and 3 are written |
| Typed text on the TV | The safety check runs in the engine before any screen sees it; the length cap keeps the TV readable |
| A playtest needs a second human | Claude can stand in again for M1 to M4; Alibi Hour (M5) really needs two or more people, and friends playing case 1 waits on AW-398 (the repository is public and holds case 1 spoiler files) |
| Spoilers leak into the repository | Content sessions write only to `nightcap/cases/local/`; reviews check every diff for case wording |

---

## 9. Questions for you (one at a time, each with a recommendation)

1. **May a content session read case 1a's local file** (you have accepted spoilers on case 1, D-153) to write the site-plan positions, the interrogation tempers and question order, and the motive and method cards with their wrong options into that same git-ignored file? **I recommend yes.** Without it, I cannot write case content the plan needs from M2 onward, and you would author it yourself.
2. **The QR code** (needed by M1): (a) keep the outside service for now, as on 1 December, and replace it later; (b) draw it in the page with a small open-source QR file copied into `dashboard/` (a new dependency, MIT licence, no install, works offline, sends nothing out); (c) write our own QR drawing code (no dependency, about a day of work and harder to trust). **I recommend (b)**: it removes the privacy leak and the internet need for one small file.
3. **Fonts** (yes 7, needed by M1): (b) copy the open-licence font files in (recommended), (a) Google Fonts, or (c) system fonts.
4. **Partial credit when nobody solves it**: answered, D-187 (closest wins; a tie for closest goes to a sudden-death mini-game; solver ties keep D-125).
5. **Plan approval**: approved, "Approve, start M1" (4 December 2026).

Tone reference added the same evening: Dungeon Crawler Carl (D-188), for Vesper's game-show cruelty and snark.

Questions 2 to 5 are asked only after question 1 is answered, one at a time.

---

## 10. Your steps at each milestone's playtest

**Before the first one (once):**
1. Open Docker Desktop and wait until it says the engine is running.
2. In File Explorer, open your `arcwright` folder, click the address bar, type `pwsh`, press Enter, and run `git pull` so you have the newest build.

**Each playtest:**
1. In that PowerShell window, run `python scripts/arcwright.py`, then choose **Game**, **Nightcap**, **agency-race-1a**. The TV page opens in your browser.
2. Drag that browser window to the TV and press F11. Click **Sound on**.
3. Scan the TV's QR code with your phone and type your name; the second player (a friend, or Claude from the in-app browser if you ask for it) does the same. The first to join is the host.
4. Host phone: tap **Start**. Play. When a screen says "Waiting for …", that is the game waiting for that player, not a freeze.
5. If anything goes wrong, type `help` in the PowerShell window and pick the number of the problem.
6. Afterwards, tell the orchestrator in plain words, screen by screen if you can: what you could not read, where you felt rushed or lost, and what was fun. It goes on #609 and into the playtest record.

**What to look at, by milestone:**
- **M1:** does anything still move on before you are done? Can you read every screen from the sofa? Did the rules cards make Battle of Wits and Last Call clear? Does Vesper sound like the boss?
- **M2:** is picking a sleuth on the site plan clearer than the list? Do the pins and drawings help you remember what you found?
- **M3:** can you tell how to question a suspect? Did the order of your questions feel like it mattered?
- **M4:** are the four cards clear? Did the Verdict's partial credit feel fair?
- **M5:** play the full evening with at least two people. Is Alibi Hour clear and fun? Is the lock race hard enough, and did it feel introduced? How long did the evening take?
- **M6:** does it look natural, readable and like an adult cartoon you would show friends?

---

## 11. What this plan does not do

- It does not touch the prototype, deploy anything, turn the deploy workflows back on, or spend money.
- It does not record any decision: the defaults in sections 2, 6 and 9 become decisions only when you say so.
- It does not write voice scripts (after M5) or choose sounds (your examples first).
- It does not settle D-173's open point (Vesper's identity everywhere versus this agency's look) or AW-398 (public spoiler files).
- It does not remove the older game-specific words already in `engine/` (for example the default arc named "nightcap" in `engine/arc/registry.py`, `SuspectLock` in `engine/db/orm.py`, mystery words in `engine/safety/l1.py`); nothing new is added, and those go to their own task (AW-395 covers part).
- It does not resolve AW-394's other findings outside case 1a's flow; each is marked on #584 as fixed or replaced as the milestones land.
