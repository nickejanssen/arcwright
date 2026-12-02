---
id: nightcap.design.fun-redesign.minigame-plan
namespace: nightcap
title: "Mini-Game Library And The Case 1a Mini-Game Plan"
owner: Nico Janssen
status: draft
review_by: "2027-02-02"
sensitivity: internal
source: authored
x-scope-evidence: D-126, D-136, D-142, D-143, D-147, D-152, D-163, D-167, D-168
tags: [case-1a, mini-games, aw-390, aw-389, aw-337, fun-redesign]
supersedes: []
---

# Mini-Game Library And The Case 1a Mini-Game Plan

> Current version: v0.1
> Last updated: 2026-12-02
> Status: Draft. Research and recommendations for the founder and the orchestrator. Nothing here is approved, and nothing here authorizes a build.
> Canonical path: docs/design/fun-redesign/minigame-plan.md
> Tasks: AW-390 (#570, make case 1a feel like a game), AW-389 (#565, make Battle of Wits fun), AW-337 (#395, the mechanics set)
> Companion to: the case 1a storyboard (`docs/design/fun-redesign/mocks/case-1a-storyboard.html`, PR #593), the draft fun bar (`docs/conventions/fun-bar.md`, PR #582)

## The short answer

- The library has five Nightcap packages. Only **Battle of Wits** can be played today. The other four are drafts that the toolkit refuses to open: three need a paid model call (`content_mode: hybrid`), and two have no rules code at all (verified, section 1).
- None of the three games the storyboard adds after Battle of Wits exists in the form the storyboard shows. Search and Find, Alibi Hour and the Lock Picking race each need a new package or a new package version, and Search and Find needs a drawn scene (verified, sections 1 and 4).
- The four games the storyboard picks are the right four for case 1a: one per skill family, each skinned to a real story beat, and each with a different "I got you" (inferred from the decisions and the prior art, section 3).
- The storyboard's Battle of Wits and Search and Find screens contradict rules the founder already chose (D-163 and the AW-337 direction of 22 November). The storyboard should be corrected to match them, not the other way round (verified, section 5).
- Four questions are left that no record answers (section 6). Everything else in this plan follows a recorded decision.

## How to read the labels

- **Verified**: read in the file, command output or web page named next to it.
- **Inferred**: my conclusion from verified facts. Not tested in play.
- **Unverified**: seen only in a search summary or a secondary record, not in the original source.
- GameGene records are sourced summaries written by GameGene's own research and marked `ai_generated` there. I cite them as "GameGene record" and label them unverified unless I also opened the original source.

Founder quotes are kept under 15 words. This page names no case solution; the theme details come from the storyboard and D-153.

---

## 1. Library inventory

Commands run on `origin/main` at `97a3074`, read-only, on 2 December 2026:

- `python scripts/arcwright.py minigame check --all` (readiness per package)
- `python docs/skills/arcwright-minigame/scripts/minigame_tool.py play <package> --check` (can phones play it today)
- `python docs/skills/arcwright-minigame/scripts/minigame_tool.py validate nightcap/mini_games` printed `OK catalog: 0 package(s)`. Inferred: the production catalog loader skips draft packages, so this line is not an error.

`git status` was clean afterwards, so neither check wrote files (verified).

### 1.1 Packages in `nightcap/mini_games/`

| Package | Mechanic (definition `mechanic_type`) | Players declared | Mode | Manifest lifecycle | What exists | What is missing | Toolkit "can phones play it" | Fit to the fun bar (draft) |
|---|---|---|---|---|---|---|---|---|
| `battle-of-wits` 0.1.0 | `battle-of-wits`: timed four-choice and sorting questions, 2 lives, 15 s choice, 20 s sort, 5 s reveal, up to 15 questions | 1 to 8 | group, authored | draft | Rules plugin `engine/mini_games/plugins/_battle_of_wits.py` (478 lines); phone renderer `client/renderer.ts`; server-only question file with **3** invented questions; tests in `engine/tests/test_battle_of_wits*.py`, `tests/test_battle_of_wits_live_package.py`, `api/tests/test_battle_of_wits_privacy_api.py`; Wi-Fi room via `minigame_tool.py play` | The D-168 question bank (about 40 needed per its README); TV staging, how-to screen, sound and art (AW-389, AW-394 finding 4); question ends when all have locked (AW-394 finding 2) | **Yes**: "OK to play: Battle of Wits, 1 to 8 players" | Fails M7 and M9 entry checks today (no art or sound; 3 placeholder questions). Rules already carry catch-up help and lives, which serve M3 and M5 (verified README; inferred fit) |
| `scene-sweep` 0.1.0 | `evidence-search-race`: one real object among decoys, race to claim, identity withheld until a single reveal | 4 to 8 | individual, hybrid | draft | Rules plugin `_evidence_search_race.py` (298 lines); tests `engine/tests/test_evidence_search_race_runtime.py`, `test_scene_sweep_runtime_integration.py`, `api/tests/test_scene_sweep_api.py` | No client at all (0 bytes of screens); no scene art; 2 and 3 players not declared; rules are a decoy hunt, not the founder's "find the listed items" race | **No**: "content_mode is hybrid, which needs a paid model call" | Different mechanic from Search and Find as directed on 22 November (verified, AW-337 task). Low fit as it stands |
| `tell-me-something-true` 0.1.0 | `social-truth-bluff`: each player fills a blank in a true character fact, then presents it as truth or lie; others vote in a spotlight | 4 to 8 | group, hybrid | draft | Rules plugin `_social_truth_bluff.py` (715 lines); renderer with tests; an adaptation for the archived Couch Race; tests `engine/tests/test_social_truth_bluff_runtime.py` | 2 and 3 players; authored content mode; asset licence entry (check fails "Give all assets a specific source and licence"); the screen and engine disagree on step and spotlight (AW-351) | **No**: hybrid | Strongest built source of a person-against-person "I got you" (M5). Fit is good once it plays at 2 to 4 (inferred) |
| `evidence-locker-402` 0.1.0 | `evidence-locker-breach`: set pins in binding order before the timer; three difficulty modes (3 to 5 pins, 30 to 60 s) | 1 to 1 | individual, authored | draft | Definition with authored copy and fallback; a browser prototype `client/index.html` | Rules: the plugin `_evidence_locker_breach.py` raises `NotImplementedError`; no group or race mode; no phone view wired to the engine | **No**: "rules ... are a placeholder with no timed play or phone view" | Nearest starting point for Lock Picking. Solo only today |
| `crime-scene-smash` 0.1.0 | `match-3-clue-race`: individual match-3 boards, shared leaderboard, 90 s | 4 to 8 | individual, hybrid | draft | Definition; browser prototype `client/index.html` | Rules: `_match_3_clue_race.py` raises `NotImplementedError`; copy still needed (README lists five lines); 2 and 3 players | **No**: hybrid (and placeholder rules) | Not needed for 1a. Listed only as an alternate (verified, `1a-agency-race.md`) |

Not shipping and excluded by the loader: `_template/` and `_fixtures/` (collaborative, group, individual) in `nightcap/mini_games/`, and the test fixtures in `engine/tests/fixtures/mini_game_packages/` (`duel`, `quick-race`, `timer-race`, `timer-race-copy`) and `engine/tests/fixtures/mini_games/battle-of-wits/` (verified by directory listing and the README rule on `_` folders).

### 1.2 What the 1a story file binds today

`nightcap/agency-race-1a.arc.json` binds **only** `battle-of-wits@0.1.0`, five times across four beats, each with `mini_game_pick: "listed"` and the reward `{"kind": "investigation", "amount": 1, "to": "top_ranked"}` (verified). This is the build the founder played on 1 December. It breaks D-167 (a different game every round).

### 1.3 A records mismatch to fix

`docs/design/session-1-variants/minigame-slotting.md` calls Evidence Locker #402 and Crime Scene Smash "active", and the Evidence Locker README says "Playtest". Both manifests say `"lifecycle": "draft"` and the toolkit refuses both (verified). The manifest is the source of truth for lifecycle (`nightcap/mini_games/README.md`). The slotting page should be corrected (gap G14).

---

## 2. Planned games and where they come from

### 2.1 Decisions that shape every mini-game in case 1a

| Record | What it fixes for this plan (verified in `docs/product/decisions-log.csv` unless noted) |
|---|---|
| D-126 | A mini-game win gives the top-ranked one extra investigation; no case information from mini-games |
| D-136 | No mechanic repeats in a playthrough; a round may hold more than one, up to a cap; solo games can be found by investigating |
| D-142 | Mechanics span 1 to 8 players; 2 to 4 is the tuning target; each declares its own tested range |
| D-143 | Fun first: skinned to the story when natural, openly a game when not; same mechanic can be solo, pair or group |
| D-144, D-145 | Direction 1 (a different skill each time), final race as a variant; no fixed count of rounds or games |
| D-147 | Slots in the arc file; `fitting` picks the first package whose range holds the player count and whose mechanic has not run |
| D-151 | A solo run does not count against no-repeat (its 1a repeat exception is replaced by D-167) |
| D-152 | Search and Find is the provisional control game; the 1a final race runs back to back with Last Call; its standing counts only in the existing tie-break |
| D-163 | Battle of Wits plays until one is left or 15 questions; 2 lives; 15 s choice, 20 s sort; no speed tie-break; stuck-quiz backstop |
| D-167 | A different mini-game every round, always, in 1a too |
| D-168 | Battle of Wits is themed trivia plus humorous logic in Vesper's voice, not about the case |
| D-169 | The investigation is shared on the TV too |
| AW-337 direction, 22 Nov (task file, approved as direction only) | Battle of Wits: speed race with catch-up help (last place gets two wrong answers struck), four buttons plus sorting, **no speed bonus anywhere**, reveal after every question. Search and Find: **the TV shows the items to find; first finder claims each item**; wrong tap freezes that phone briefly; "10 seconds left!" call |
| GDD `04-minigame-competitive-pulse.md` | Same challenge for every player in V1, no hidden outcome manipulation; speed is not an endgame tie-breaker; minigames are opportunity-first |

### 2.2 Planned and candidate games

| Game | Source | Status | 1a role in records |
|---|---|---|---|
| Battle of Wits (F1) | Idea bank "Founder's ideas"; AW-337; D-163; D-168; AW-355 (questions); AW-389 (fun); AW-377 (pick a question kind) | Built, draft | One of several (1a sheet) |
| Search and Find (F2) | Idea bank; AW-337 direction; D-152 control game | Designed, not built. Nearest code: Scene Sweep | Control, once |
| Lock Picking (F3) | Idea bank; D-143; AW-345 (solo trigger); slotting row 3 | Designed, not built. Nearest code: Evidence Locker #402 | Alternate in 1a; solo side game in 1c to 1e |
| Tell Me Something True (bluffing) | Built package; slotting row 5; AW-351 | Built, draft, 4 to 8 | Not in 1a by the slotting table; main game in 1e |
| Crime Scene Smash | Built package; slotting row 4 | Draft, placeholder rules | Alternate in 1a |
| Room Service Roulette (card 13) | Idea bank; slotting row 14 | Idea | Alternate in 1a |
| Of Course I Work Here (card 4) | Idea bank; slotting row 11 | Idea; "best from 4 players" | Alternate in 1c and 1e |
| Emergency Seating Committee, Counterfeit Concierge, Séance, Switchboard, Clockmaker (cards 6, 12, 8, 9, 14) | Idea bank; slotting rows 6 to 10 | Ideas; paper trials first | 1b or 1d alternates |
| An Entirely Normal Walk, Sketch Artist (cards 1, 17) | Idea bank; slotting rows 12, 13 | Ideas | 1c or 1b alternates |
| Twelve other idea-bank cards (2, 3, 5, 7, 10, 11, 15, 16, 18 to 21) | Idea bank | Ideas, not slotted | None |

Open roadmap tasks that touch mini-games (verified, `python scripts/roadmap_status.py --milestone M7`, all open): AW-322, AW-337, AW-345, AW-348, AW-349, AW-351, AW-354, AW-355, AW-356, AW-365, AW-371, AW-377, AW-385, AW-389, AW-390, AW-394.

**Clash to note.** The storyboard's four games use Tell Me Something True and Lock Picking in 1a, while the slotting table gives 1a only Battle of Wits and Search and Find plus alternates. D-167 replaced the 1a plan's repeat, and the 1a sheet now says the slot list "comes with the case 1a experience flow". So the storyboard is allowed to choose; the slotting table should be updated once the founder approves the flow (inferred, gap G14).

---

## 3. Case 1a, round by round

The order follows the storyboard: round 1 Battle of Wits, round 2 Search and Find, round 3 Alibi Hour, then the Lock Picking final race into Last Call. I keep that order. It moves from the easiest start (four buttons) to the most social game, and ends on the most physical, which is the shape of a Mario Party finale (inferred).

Why these four together (inferred from the slotting skill labels):

| Round | Game | Skill family (slotting page) | Who beats whom |
|---|---|---|---|
| 1 | Battle of Wits | Deduction, Expertise | You against the question, then the standings |
| 2 | Search and Find | Observation | You against the others, item by item |
| 3 | Alibi Hour | Interrogation, Undercover | You against a friend's face |
| Final | Lock Picking race | Tradecraft | You against the others, pin by pin |

Four different skills means a different person is likely to shine each round, which is the "I got you" spread fun-bar line M5 asks for.

### 3.1 Round 1: Battle of Wits, "The Closing-Night Quiz"

**Why it fits the beat.** The sergeant is stuck at a level crossing; the swimming club's unplayed quiz cards are in a biscuit tin (storyboard `r1-trigger`). The story causes the game, which passes M2 and fun-bar conflict 3 option A (verified in the storyboard; inferred fit).

**Rules in three sentences.** Everyone answers the same themed question on their phone within 15 seconds (20 for a sort), and a wrong or missing answer costs one of two lives. The agent in last place gets two wrong answers struck out on their own phone for the next question. The quiz ends when one agent is left or after 15 questions; most lives, then most points, wins, with no speed bonus (D-163, AW-337 direction).

**The 10-second how-to.** TV: one practice question with four big buttons, then a heart icon breaking: "Wrong costs a life. Two lives. Last agent standing." Phone: the same four buttons. No reading beyond that line. WarioWare shows how far one word can go: each microgame opens with a one-word order such as "Dodge!" or "Catch!" (verified at search-summary level, [Mario Wiki](https://mario.fandom.com/wiki/WarioWare,_Inc.:_Mega_Microgame$!); unverified).

**Staged shape.**
- Intro: the phone rings, Vesper names the biscuit tin and the prize (one extra look), 10 to 15 s.
- Build-up: lives make every question a possible exit. When two agents are left on one life each, Vesper calls it: sudden death. That rise comes from the decided rules, not from a new scoring rule (inferred).
- Reveal: lock-in chips, then the answer, then who picked what, then Vesper's line. Reveal longer than the answer time (M4).
- "I got you": the moment a rival's heart breaks while yours holds, shown on the TV with both names. Catch-up help makes the last-place agent visible as the comeback threat.

**2 players.** A duel. D-163's rule that nobody loses a life when every remaining player would go out together prevents a double knockout, so a 2-player quiz always produces a winner or runs to 15 (verified, Battle of Wits README).
**4 players.** Knockouts thin the field; ghosts are not in the rules, so knocked-out players watch. That risks idle time over 60 s (fun-bar G6). The built rules have no "keep playing when out" role (verified README). Trivia Murder Party keeps the dead answering as ghosts (verified, [jackbox.wiki](https://jackbox.wiki/wiki/Trivia_Murder_Party)). Flagged as an inferred risk, not a change; it would be a rules change needing approval.

**Prize.** One extra look (D-126), taken on screen at `r1-handback`.

**Best prior art.**
- Trivia Murder Party: $1,000 per correct answer, wrong answers go to a "Killing Floor" mini-game, ghosts keep answering, about 15 minutes a game. No speed bonus is mentioned (verified, [jackbox.wiki](https://jackbox.wiki/wiki/Trivia_Murder_Party)).
- Jackbox's own blog calls the sequel's quiz and mini-game pair a yin and yang that lets weak trivia players still win (GameGene record, [claim](https://gamegene.app/en/library/records/claims/feb41281-caa3-49ba-8c8a-1baecc1aed02); unverified). Nightcap's answer to the same need is four different games per evening, so a weak quiz player has three more chances (inferred).
- Mario Party's long-time director says rules were kept plain so a parent need not lose on purpose to a child (GameGene record, [claim](https://gamegene.app/en/library/records/claims/95829afa-8a94-43ca-ac4a-6c8396e7da2c); unverified).
- What reviewers call boring: not knowing how long it lasts, and feeling unfairly treated (search-only, PR #578 section 1.2).

**Clashes with records.** The storyboard's version (speed points, 10 seconds, five fixed questions, double points at the end) clashes with D-163 and the AW-337 direction. See section 5, items 1 to 4.

### 3.2 Round 2: Search and Find, "Before the Broom"

**Why it fits the beat.** The lights come up and the attendant starts sweeping the pool floor (storyboard `r2-trigger`). Searching a scene before evidence is cleared is something a detective would really do, and the broom is a timer with a reason players can say out loud (fun-bar G4; inferred).

**Rules in three sentences.** Everyone sees the same drawn pool floor on the TV and on their phone, with a list of things to find. The first agent to tap an item claims it, and their name stamps onto it on the TV; a wrong tap freezes that phone for a moment. When the broom reaches the end, or every item is claimed, most claims wins (AW-337 direction).

**The 10-second how-to.** TV: the list slides in, one item glints, a hand taps it, the name stamp lands. Three words: "Look. Tap. Beat the broom." Phone: the scene with a pinch hint.

**Staged shape.**
- Intro: the broom sound, Vesper on the attendant's temper, the prize named.
- Build-up: the broom crosses the TV; at "10 seconds left!" the music doubles; Vesper calls the leader halfway (storyboard `r2-play`).
- Reveal: last to first; then a replay on the TV of the closest claim, with both names and the gap in tenths of a second.
- "I got you": the near miss. Two agents tapped the same camera; one stamp landed first. That only works in claim mode, which is why the claim rule matters (inferred).

**Item count (inferred, tune in play).** Claim mode needs more items than solo mode. About 10 items for 3 to 4 players and 8 for 2 keeps every agent able to claim something and leaves a scramble at the end. The storyboard's 6 items cannot give four agents 3 to 6 each.

**Rescue (M9).** Hidden Folks gives each target a short hint that points to its surroundings (verified, [Gold-Plated Games review](https://goldplatedgames.com/2018/01/19/review-hidden-folks/)). Recommended: after about half the time, Vesper reads a one-line hint for each unclaimed item on the TV, for everyone at once, so it stays the same challenge for all (GDD core law).

**2 players.** A head-to-head scramble; fewer items. **4 players.** Crowded; the TV stamps make the race readable.

**Prize.** One extra look (D-126). Items are fun only and release no case facts (AW-337 direction).

**Best prior art.**
- Hidden Folks: what reviewers liked is tapping things that react with silly sounds; what frustrated them was scenes so large you cannot take them in, and targets that need extra dragging (verified, review above). Lesson: one screen-sized scene that pans a little, not a sprawling map; no hidden-behind-a-flap targets in a race (inferred).
- The founder's own references for feel are four seek-and-find books he named on 22 November (verified, AW-337 task; the books were not read).
- Fall Guys designers required rounds to be fun to watch as well as play (GameGene record, [claim](https://gamegene.app/en/library/records/claims/e8d643c2-ee0d-43df-963d-31ef70e3b72c); unverified). Here that means the TV must show the scene and the stamps, not only a count.
- Among Us keeps tasks to seconds so players can watch each other (GameGene record, [claim](https://gamegene.app/en/library/records/claims/e491bff3-3312-4467-9282-109d0c38d1c6); unverified).

**Clashes with records.** The storyboard counts items per player (each agent finds all six) and shows no scene on the TV. Both contradict the AW-337 direction (section 5, items 5 to 7). The built Scene Sweep is a different mechanic (section 1).

### 3.3 Round 3: Alibi Hour (Tell Me Something True)

**Why it fits the beat.** The sergeant will ask everyone where they were at ten, so the agency rehearses its alibis (storyboard `r3-beat`, `r3-trigger`). It is about the agents, not the suspects, so it cannot leak the case (D-126; inferred).

**Rules in three sentences.** Each agent's phone secretly says TRUTH or LIE, and the agent picks an alibi for ten o'clock that goes up on the TV. The others vote on their phones: true or lie. You score one point for each agent you fool and one for each lie you catch; most points wins.

**The 10-second how-to.** TV: a card flips to LIE on a sample agent; the room votes; the card flips back. "Fool them. Catch them." Phone: your secret card.

**Staged shape.**
- Intro: Vesper announces the rehearsal; prize named.
- Build-up: one agent at a time in the spotlight; the TV shows only "has voted" chips until all are in.
- Reveal: each vote turns over on its own beat, then the card flips (storyboard `r3-reveal`).
- "I got you": the flip. A friend believed you, by name, on the TV. This is the strongest person-against-person moment of the evening and the reason the fun bar recommends one such game (fun-bar conflict 2, option C; PR #578 pattern 5).

**2 players (needs design).** The built package declares 4 to 8 (verified). With one voter per spotlight the game is a coin flip. Recommended (inferred): at 2 players each agent gives **two** alibis, one true and one lie, and the other picks the lie, like a two-statement Two Truths and a Lie. **3 players.** One alibi each, two voters. **4 players.** As shown in the storyboard.

**Where "true" comes from (needs design).** A true alibi must be checkable at the reveal, or the flip means nothing. Recommended (inferred): each agent's phone holds two or three short, funny, authored facts about their own evening, written as flavour only and never taken from the case's clue material. The storyboard notes that each agent's private client thread is real clue material, so the facts must be written separately (verified, storyboard `open-frame` note).

**Prize.** One extra look (D-126).

**Best prior art.**
- Fibbage: 250 points for every player you fool, 500 for finding the truth (verified at search-summary level, [Jackbox wiki](https://jackboxgames.fandom.com/wiki/Fibbage_(series)); unverified). The "lie for me" button rescues stuck players (verified, PR #578 section 1.3).
- Spyfall: tension comes from the net tightening on the spy; a reviewer recommends 4 to 8 players and says it needs players quick with questions (verified, [Meeple Like Us](https://www.meeplelikeus.co.uk/spyfall-2014/)). Lesson: keep inputs to picking, not inventing, so shy or slow players are not exposed (inferred).
- Among Us tasks double as alibis that others watch (GameGene's reading of a critic, [claim](https://gamegene.app/en/library/records/claims/8323330a-3c26-45dd-aa5a-a9c67dd10f01); unverified, weak).

**Clashes with records.** The package lets each player choose truth or lie and has a fill-in-the-blank about a character, with hybrid (model) content; the storyboard deals the card and picks from authored alibis. That is a new package version, not a re-skin (verified; section 6, question 1). Tell Me Something True is slotted for 1e, not 1a, in the slotting table; D-167 lets the 1a flow choose it (section 2.2).

### 3.4 Final race: Lock Picking, "The Locked Hut"

**Why it fits the beat.** Headlights on the road; the first-aid hut is locked and the key went home (storyboard `final-trigger`). Picking a lock is what a detective would do (GDD Story Fit Rule), and it runs straight into Last Call as D-152 requires.

**Rules in three sentences.** Every agent picks the same four-pin lock on their phone at once. Tap when the marker is inside the gold band to set a pin; a miss drops one pin back. The first agent to set all four wins the prize; if nobody opens it before the cap, most pins set wins, ties shared.

**The 10-second how-to.** TV: one pin rising as a hand taps in the gold, then a miss and a pin dropping. "Tap in the gold." Phone: the lock, live, with a practice pin that does not count.

**Staged shape.**
- Intro: the siren, Vesper's "your hairpins" line, the bigger prize named.
- Build-up: the sergeant walks along the poolside as the clock; each agent's pins rise on the TV; the band narrows with each pin.
- Reveal: the click. The TV calls the winner by name and shows how many pins everyone else had.
- "I got you": overtaking on the TV, where one agent's last pin lands while a rival drops one.

**Fairness (needs design).**
- A pure reflex game splits players. Potion Craft's designer called his timing mini-game the most controversial mechanic: too hard for some, too easy for others (GameGene record, [claim](https://gamegene.app/en/library/records/claims/f3985310-1e13-4b0a-b44d-2dc4df49088b); unverified). DREDGE made its fishing timing low stakes for the same reason (GameGene record, [claim](https://gamegene.app/en/library/records/claims/40284f6a-a0ad-4800-b70c-d5024598183c); unverified).
- Fall Guys aimed for about 80 percent skill and 20 percent chaos and made the jump always work, putting the chaos in the landing (GameGene record, [claim](https://gamegene.app/en/library/records/claims/c5e01fa0-17a8-452a-9356-61fbf90e0a81); unverified).
- Recommended (inferred): the server decides each pin's window, the same for everyone, so the phone's speed cannot matter; one miss drops one pin, never all; a short cap with a "most pins" result so nobody sits blank; and an equally hard accessible mode that does not rely on motion. The GDD's "same challenge for every player" law rules out a hidden handicap for the trailing agent (verified, GDD core laws).
- The storyboard's prototype slows the marker under reduced-motion settings (`speed` 0.0012 against 0.0026 in `final-play`), which would hand the race to anyone with that setting on (verified in the storyboard script). Section 5, item 13.

**2 players.** A duel; the TV shows both locks side by side. **4 players.** Four locks in a row on the TV, as the storyboard shows.

**Prize.** The storyboard proposes two looks just before Last Call and already asks the founder about it (storyboard open question 6). D-126 sets one investigation as the norm; the arc's `reward.amount` makes two a configuration change (verified, `agency-race-1a.arc.json`). The prize needs an investigate step before Last Call, which the 1a build lacks (AW-394 finding 1). Its standing counts only in the existing tie-break (D-152).

**Best prior art.**
- Skyrim and Fallout's lockpicking: find the sweet spot by turning the pick; on harder locks the turnable area around the sweet spot shrinks (verified at search-summary level, [Hardcore Gamer](https://hardcoregamer.com/best-video-game-lockpicking/), [IGN](https://www.ign.com/articles/2015/02/10/9-examples-of-awesome-lock-picking-in-video-games); unverified). The shrinking band in the storyboard follows the same idea.
- Mario Party timing games: plain rules everyone reads at a glance (GameGene record above). A Mario Party Superstars review complains that many 1-versus-3 games are skewed to one side (search-only, [IGN Nordic](https://nordic.ign.com/mario-party-superstars/50961/review/mario-party-superstars-review); unverified). Lesson: keep the final race free-for-all.

**Clashes with records.** The slotting table makes Lock Picking a solo anytime game in 1c to 1e and only an alternate in 1a; using it as 1a's group final is allowed by D-143 (same mechanic, solo or group) and D-167 (inferred). The built package is solo with no rules code (section 1).

### 3.5 Strongest alternatives, if a slot fails in play

| If this fails | Try instead | Why (inferred from the idea bank card) |
|---|---|---|
| Alibi Hour at 2 players | Room Service Roulette (card 13) | Already a 1a alternate; simultaneous secret picks give an "I read you" moment at any count; the card asks to test congestion at two and eight |
| Alibi Hour at 4 players | Of Course I Work Here (card 4) | Hidden-role bluff, best from four; harder to build, so it is a later wave in the slotting table |
| Lock Picking as a race | Crime Scene Smash, rebuilt for 2 to 4 | 1a alternate; still needs rules code and an authored mode |
| Search and Find art not ready | The Emergency Seating Committee (card 6) | Cheapest paper trial in the bank; a light screen; but it is Deduction, which round 1 already covers |

---

## 4. Gaps before 1a can play four different mini-games

Each line is ready to become a roadmap task and issue. Sizes are my guess (inferred). None is created here.

| # | Title | Size (inferred) | Depends on |
|---|---|---|---|
| G1 | Write The Lido Battle of Wits bank under D-168: about 40 questions, era, setting, crime lore and humorous logic, in Vesper's voice | M | Founder approval of a 10-question sample (AW-355); fun-bar M9 read-through |
| G2 | Battle of Wits rules polish: end a question when every remaining player has locked; show lives and catch-up help on the phone | S | AW-394 findings 2 and 4; plan approval |
| G3 | Battle of Wits TV staging: intro, how-to, per-question reveal, last-to-first standings, hand-back, with placeholder art and sound | M | AW-389; mock #587 direction choice |
| G4 | Search and Find package: claim race, items listed on the TV, first tap claims, wrong-tap freeze, 1 to 8 declared, authored content; new package or Scene Sweep 0.2.0 | L | AW-337 build plan approval |
| G5 | Search and Find scene art: one drawn pool floor, about 10 items with hints, licence recorded | L | Asset route choice (AW-390 scope item 3; PR #577) |
| G6 | Search and Find screens: TV scene with claim stamps and broom clock; phone pinch and pan; near-miss replay from server timestamps | M | G4, G5 |
| G7 | Alibi Hour as Tell Me Something True 0.2.0: 2 to 4 players, dealt or chosen cards (question 1), authored alibi lists, the two-alibi duel at 2 players, Fibbage-style scoring | L | AW-351 (screen and engine agree); founder answer to question 1 |
| G8 | Alibi Hour writing: per-agent true facts and alibi options, flavour only, checked against the case's clue material | S | G7; case author check |
| G9 | Lock Picking group race: real rules for the lock mechanic (today `NotImplementedError`), server-timed pin windows, one-pin drop, cap with most-pins result, motion-free accessible mode, 1 to 8 declared | L | AW-337 plan; D-143 |
| G10 | Lock Picking screens: TV row of locks with live pins; phone lock with practice pin | M | G9 |
| G11 | Final race into Last Call: an investigate step for the prize looks, reward amount from the arc, no pause into the countdown | S | AW-394 finding 1; storyboard open question 6 |
| G12 | Shared mini-game staging kit: one intro, how-to, reveal (last to first) and hand-back frame every package reuses, with sound cues and host-line slots | M | Fun-bar M2, M4, M6, M7; AW-389 |
| G13 | 1a arc file with four different packages and `fitting` so nothing repeats; rewards set per slot | S | G4, G7, G9 packages exist (AW-356) |
| G14 | Correct `minigame-slotting.md` (lifecycle labels; 1a row once the flow is approved) | XS | Founder approval of the 1a flow |
| G15 | Each package passes `arcwright.py minigame check` with authored content and licence entries, then a standalone play on phones before 1a (AW-348 path) | S each | G1 to G10 |

The per-mini-game survey rating already has a task (AW-354); the storyboard's survey screen shows it.

---

## 5. Storyboard improvements, screen by screen

Screen ids are the `id` values in `case-1a-storyboard.html` on PR #593 (verified in its script).

| # | Screen | Change | Why |
|---|---|---|---|
| 1 | `r1-howto` | Replace "Right and fast climbs. Five questions. The last counts double." with two hearts and "Wrong costs a life. Last agent standing." | D-163 (lives, no speed tie-break) and AW-337 ("No speed bonus anywhere") |
| 2 | `r1-q1` to `r1-q5` (built by `qScreen`) | Remove speed points (`qPts` adds up to 100 for speed); show lives lost instead; keep lock-in chips as theatre only | Same records; Trivia Murder Party pays a flat sum per correct answer (jackbox.wiki) |
| 3 | `r1-q1` to `r1-q5`, phone note | "Ten seconds" becomes 15 seconds (20 for a sort); the question ends early once everyone has locked | D-163; AW-394 finding 2 |
| 4 | `r1-q5` | Drop "double points"; stage the climax as sudden death when the last two are on one life | Double points is a new rule not in D-163 (question 2) |
| 5 | `r1-q2` or `r1-q3` | Show the catch-up help once: last place's phone with two answers struck out, and Vesper noting it | AW-337 direction; makes the rescue visible (M9) |
| 6 | `r1-trigger` | "Five questions" becomes "Two lives each. Last agent standing wins an extra look." | Consistency with item 1 |
| 7 | `r2-play` | Put the full drawn scene on the TV, the same as the phones, with the item list and name stamps on claimed items | AW-337 direction ("the TV shows the items to find"); the founder's described feel |
| 8 | `r2-play`, `r2-reveal` | Switch to claim mode: each item claimed once; standings then sum to at most the item count (today 3+4+5+6=18 of 6 items) | AW-337 "first finder claims it" |
| 9 | `r2-play` | Raise to about 10 items for 4 players; add a wrong-tap freeze on the phone, the "10 seconds left!" call and the half-time hints | AW-337 direction; Hidden Folks hints; M9 |
| 10 | `r2-reveal` | Replay the closest claim on the scene with both names and the gap in tenths | The "I got you" needs evidence on screen (M5) |
| 11 | `r3-trigger`, `r3-howto` | Replace "Best bluffer or best catcher wins" with one rule: a point per agent fooled, a point per lie caught | One winner rule players can repeat (M8) |
| 12 | `r3-play` | Show the 2-player version (two alibis each, pick the lie) or a note; say where the true alibi comes from | Package declares 4 to 8; D-142 tuning target is 2 to 4 |
| 13 | `final-play` | Remove the reduced-motion speed change; give an accessible mode of equal difficulty; add the cap and "most pins" fallback; show drops on the TV | GDD "same challenge" law; fun-bar G6 and M9 |
| 14 | `final-reveal` | Show what the other agents do during the winner's prize looks, with a timer and a reason | Fun-bar G4 and G6 (no idle over 60 s) |
| 15 | `r1-standings`, `r2-reveal`, `r3-result` | Show a shared rank when tied | AW-337 proposed default "ties share rank" |
| 16 | `howto-loop`, `howto-ready` | Name all four games in the strip ("a different game every round") so players know the shape of the evening | D-167; fun-bar G7 |
| 17 | `open-questions` item 12 | "The final race counts double in the tie-break" conflicts with D-152 (race standing counts in the existing tie-break, never alone) and D-125's tie-break order | Remove or mark as a change to a recorded decision |
| 18 | `survey` | Add "Play this one again? yes or no" beside each mini-game rating | AW-354 scope |
| 19 | All mini-game screens | A 2-player toggle, since 2 to 4 is the tuning target and the founder often tests with one other player | D-142; the 1 December test had two players (AW-390) |

The eight with the most effect on fun and fairness, in order: 8, 7, 1 and 2 together, 13, 11, 12, 4, 10.

---

## 6. Open questions for the founder

Only questions no record answers. Each has a recommendation.

1. **Alibi Hour: does Vesper deal the TRUTH or LIE card, or does each agent choose?** The built package lets the player choose; the storyboard deals it. Recommendation: **deal it**, with at least one LIE per round. Choosing lets a cautious table play all truths, which the package already tracks as a risk (`all-truth-round`); dealing guarantees a flip worth watching.
2. **Battle of Wits: keep D-163 as it is, or add a double-points last question as the storyboard shows?** Recommendation: **keep D-163**. Lives already give a climax (sudden death), and the founder chose "no speed bonus anywhere". A double question can be tried later as a variant.
3. **Alibi Hour: where does a true alibi come from?** Recommendation: **two or three funny authored facts per agent, written only for this game**, never drawn from the case's clue material, so the flip can be checked and nothing leaks.
4. **Alibi Hour at 2 players: the two-alibi duel, or swap in Room Service Roulette at 2?** Recommendation: **the two-alibi duel**, since it reuses the same package and keeps the evening to four builds.

Already asked in the storyboard and not repeated here: the final race prize size (its question 6), four games in 30 minutes (question 4), and mini-game order inside a round (question 7).

---

## 7. Research notes

- **GameGene** was available as a tool in this session and was used (search, struggles and claims). It had records for Trivia Murder Party, Mario Party, Fall Guys, Among Us, Potion Craft and DREDGE, and none for WarioWare. Its records are its own sourced summaries; I label them unverified.
- Prior research reused, not redone: party game benchmarks (PR #578, `claude/party-game-benchmarks`), vetted asset and tool options (PR #577, `claude/production-stack-assets`), interrogation patterns (PR #596, `claude/interrogation-patterns`), the Battle of Wits mock (PR #587, `claude/battle-of-wits-mock`) and the draft fun bar (PR #582, `claude/fun-bar-draft`).
- Not reached: timer lengths in Trivia Murder Party (the wiki gives none except 30 s for maths), and any first-party source on Mario Party Jamboree's practice screens. Both should be timed in a real play before numbers are locked.
- AW-390's rule stands: commercial games are a bar to beat, never something to copy. No names, characters, art, music or rounds are taken from them.

### Sources opened

- Trivia Murder Party rules: https://jackbox.wiki/wiki/Trivia_Murder_Party
- Hidden Folks review: https://goldplatedgames.com/2018/01/19/review-hidden-folks/
- Spyfall review: https://www.meeplelikeus.co.uk/spyfall-2014/
- Super Mario Party Jamboree review (no teaching details found): https://www.npr.org/2024/10/15/g-s1-28268/nintendo-switch-super-mario-party-jamboree
- GameGene records linked inline above (https://gamegene.app/en/)

### Seen only in search summaries

- Fibbage scoring: https://jackboxgames.fandom.com/wiki/Fibbage_(series)
- WarioWare instructions: https://mario.fandom.com/wiki/WarioWare,_Inc.:_Mega_Microgame$!
- Lockpicking design: https://hardcoregamer.com/best-video-game-lockpicking/ and https://www.ign.com/articles/2015/02/10/9-examples-of-awesome-lock-picking-in-video-games
- Mario Party Superstars 1-versus-3 balance: https://nordic.ign.com/mario-party-superstars/50961/review/mario-party-superstars-review
