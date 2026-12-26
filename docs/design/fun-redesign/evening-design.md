---
id: nightcap.design.fun-redesign.evening-design
namespace: nightcap
title: "Nightcap Case 1a: The Whole Evening, Designed As One Piece"
owner: Nico Janssen
status: draft
review_by: "2027-01-31"
sensitivity: internal
source: authored
x-scope-evidence: "D-200, D-201, D-202, D-203, D-204, D-205, D-206, D-207, D-208"
tags: [nightcap, case-1a, evening, redesign, vesper, mini-games, onboarding, design-system]
supersedes: []
---

# Nightcap case 1a: the whole evening, designed as one piece

> Version: v0.1 draft, 16 December 2026
> Status: **Draft for the founder's review.** The direction needs his approval before anything is built. Approving the direction, each mock-up and each build plan are separate steps.
> Canonical path: `docs/design/fun-redesign/evening-design.md`
> Parent issue: [#693](https://github.com/nickejanssen/arcwright/issues/693). Master list: [#700](https://github.com/nickejanssen/arcwright/issues/700).
> Companions: [traceability table](evening-design-traceability.md) (every #700 item, row by row), [build plan](evening-design-build-plan.md) (layers, files, order), [comedy rule sheet](comedy-rule-sheet.md) (draft).
> No case solution, suspect name or clue wording appears here or in the mock-ups (D-153). The practice case "Who Pooped the Toilet?" is invented, and its script is already committed.

## Superseded since this was written

Checked against the decisions log on 24 December 2026. Where the text below differs, these win:

- **Direction approved** (D-208), Vesper's look settled (D-209) and the comedy rule sheet approved (D-210).
- **Battle of Wits pays 1 sleuth, not 2** (D-214). The other sleuth numbers are settled too, not starting values.
- **Two or more solvers play a sudden death** (D-212), which replaces the D-125 tie-break.
- **Play again is a retry of an unsolved case only**, in a fresh session with a new room code (D-220). A solved case ends with the awards and the survey.
- **An unsolved ending hides scores and card results** (D-219).

## Start here

| You are | Read |
|---|---|
| The founder, deciding the direction | "The idea in one page", then "The evening minute by minute", then the mock-ups. Then "What needs your yes". |
| A builder given one layer | Your layer in the [build plan](evening-design-build-plan.md), then the sections it names here. Do not build anything this file marks "needs the founder's yes" until his yes is quoted on the issue. |
| A reviewer or tester | The [traceability table](evening-design-traceability.md). Each row says how the design handles the item and what "fixed" looks like. |
| Someone who has played case 1a before | "What changes from today", at the end of each section. |

## The idea in one page

On 15 December you said the game "feels like improvements have been bolted on". You're right, and the cause is in how it was built: each fix arrived as its own screen, its own words and its own rule. The game has no single thing holding it together, so every fix pulled it a little further apart. The map has more than one design. Vesper talks in the tutorial and then goes quiet. The mini-games come and go without warning. The brief is a list because nothing said what a brief is.

This design puts three things through the whole evening, so that every item on #700 hangs off one of them:

1. **Vesper hosts the show, from the lobby to Play again.** He is never off. He introduces every round, every mini-game and every result, reads the brief aloud, explains Last Call and gives the verdict. One voice and one look, which match each other. Players always know who is talking and why.
2. **The case file.** The Redacted Group works out of manila folders, rubber stamps and black redaction bars. That one object is the brief, the notebook, the map plate, Last Call and the final stamp (SOLVED or CASE STILL OPEN). It gives TV and phone one look. It also uses the agency's name as the design: what you don't know yet is literally redacted.
3. **Sleuths are the score you can see.** Every mini-game is billed in advance with its prize. The TV keeps an Agency Ledger of who holds how many sleuths. Vesper says what a sleuth buys: one more door opened before Last Call. That makes the mini-games the way to win the case rather than breaks from it.

The evening runs as tension waves, like a TV episode. Each round climbs from a quiet hunt to a loud headline mini-game. Last Call is the one deliberate quiet before the biggest spike, the reveal. The mini-game lineup builds to Battle of Wits as the finale, as you asked on 16 December.

## What this design follows

| Source | What it fixes in place |
|---|---|
| D-167, D-168, D-193, D-197, D-198 | A different mini-game every round. Battle of Wits is themed trivia in Vesper's voice from your question bank, and out players go to the van. Steady Hands is the three-pin race. |
| D-171, D-173, D-181, D-188 | The tone references. D-173 describes Vesper as a fabulous old butler in a viper-inspired outfit with cat-eye make-up; your Gemini sheet shows a gumshoe, and this design recommends updating D-173 to the sheet. He is also the dysfunctional boss. The lobby is the agency office. |
| D-176, D-186 | The art direction trial: adult cartoon, painterly, high contrast, colour chosen for legibility. |
| D-182, D-184, D-187 | "Sleuth" as the word. Four Last Call cards with partial credit. The closest detective wins an unsolved case, and a tie goes to sudden death. |
| D-189 to D-192 | Teach first, then the briefing room. Narration flows on its own and only player actions wait. An unsolved case stays secret. |
| D-194 to D-196 | Narration is never cut off. Your Gemini and ElevenLabs, samples first, one batch, no calls during a session. Human voice acting is the target. |
| GDD `02-current-design-state.md` | WATCH, HUNT, THINK, PLAY, REACT, then Last Call, Truth, Verdict, Postmortem. Onboarding explains what you can do, never what a clue means. The Postmortem turns what players really did into comedy. |
| Your answers on 16 December (D-200 to D-205, D-207) | See below. |

### Your answers, 16 December 2026 (word for word)

| # | Question | Your answer | Recorded as |
|---|---|---|---|
| 1 | Should the practice case become playable? | "That is meant to be a tutorial for first time players. The story makes it easy to follow and remember. We can streamline it, but my script must not be lost. My script should read like a mini brief. Players should be able to skip it if they have seen it before. The story should be the silver line, but how the teaching is done should eb iprove to make it easy to learn, understand, and faster" | D-200 |
| 2 | What do players get when the culprit escapes? | "Short escape + awards (Recommended)" | D-201 |
| 3 | Battle of Wits help for the trailing player | "Keep it, Vesper says so (Recommended)" | D-202 |
| 4 | Your role in the comedy | "Approve sample + veto at mic (Recommended)" | D-203 |
| 5 | Steady Hands as round 3's stand-in | "Battle of wits is the last minigame. Port all games so we can do a comparison play, but lets organize them for a wrold class experience" | D-204 |
| 6 | Invite friends straight after the build? | "After one rehearsal (Recommended)" | D-205 |
| 7 | The mock-ups (first version) | "what did you do with all of the graphics I put together with gemini? Thos were good. Use them, adapt them, learn from them, and stop making more stuff that wastes my time and money when you are duplicating work without justification" | D-207 |
| 8 | The mock-ups (second version) | "The gemini graphics are for art direction and some use in the game when it meets our quality bar and fits a need. Otherwise, you must adapt and use the art direction, style, etc. to create or request graphics that DO meet the need and quality bar." | D-207 |
| 9 | Do you approve the evening design direction in PR #702? (after the persona gaps were closed) | "Approve direction" | D-208 |

The brief as a one-page summary is your 15 December direction (#693, row 3), recorded as D-206 because it replaces the 13 December "Brief (15)" bar.

## The evening minute by minute

Times assume 4 players who play the practice case. With the practice skipped, everything after it moves about 3 minutes earlier. The target is about 50 minutes from Start to Play again, inside the hour the playtest guide promises.

"Tension" is a 1 to 5 scale. 1 is relaxed and 5 is a spike everyone feels.

| Clock | Moment | TV | Phones | Vesper | Tension |
|---|---|---|---|---|---|
| before Start | **Lobby: the agency office** (D-181) | The office, lightly animated. A big QR code and room code. Each player who joins gets a desk nameplate. Tonight's card is pinned to the corkboard: the four mini-games and their prizes. | Join, type a name, see your nameplate. The host's phone says "You're the host" and holds Start. | Greets each arrival by role, not name (names are captions only). Two or three idle lines, never repeated. | 1 |
| 0:00 | **Cold open** | The agency door, a phone ringing, the folder stamped with the case number. 15 s. | "Look up." with the same picture. | OPEN-01 in the voice script. The light-to-serious shift that is his signature. | 3 |
| 0:15 | **Practice case** (skippable, D-200) | Your 18-shot script, intact, as the story. The phones do the teaching. | Each player taps along: a first hunch on each suspect as they appear, one real sleuth on the practice map, Keep or Show everyone, and a one-tap accusation. | Your script, voiced. | 2 to 3 |
| 3:15 | **Practice reveal** | Everyone's pick appears at once, then the answer. | Shows whether you got it. | Reacts to how the room actually did: two lines, one for right and one for wrong. | 4 |
| 3:30 | **Briefing room** (D-190) | Page one of the case file fills in as he reads: the case in one line, where, when, who was there, and the four questions you must answer at Last Call. Then Tonight's card: four events, four prizes. | The same page. As each person is read out, pin your first read (private; it returns at the reveal). Ends on "Your sleuths: 6". | Reads the brief. 60 to 75 s. | 3 |
| 4:45 | **Round 1 card** | Full-bleed scene art, "Round 1", one line of what is new, and "Next up: Search and Find, prize 1 sleuth". 8 s. | "Round 1. 6 sleuths. Next up: Search and Find." | One voiced line. | 3 |
| 5:00 | **Hunt 1** | The one map, with player pins as they sleuth. The Agency Ledger in the player strip. Shared finds appear on the case file's "On the table" strip. | The same map plate. Tap a place or person, pay the price, read the find, Keep or Show everyone. No pop-ups. | Reacts to events: the first find, a share, a hoard, someone going quiet. At most one line every 40 s. | 2 → 3 |
| 9:00 | **"Next up" tease** | A 60 s countdown banner: "Search and Find in 1:00". | The same banner. | "Spend them or win more." | 3 |
| 10:00 | **Mini-game 1: Search and Find** | Headline intro, a 3 s demo, 3-2-1, play, staged result. The prize sleuth flies to the winner's slot on the Ledger. | Play. | Hosts it, with specific reactions. | 5 |
| 12:30 | **Round 2 card → Hunt 2** | Page two of the case file: what the table has shared so far. Then the map. | The brief updates. Whoever has won the fewest prize sleuths gets a Tip-off. The hunt goes on. | Reads page two in 15 s: "Here's what the table knows. Not what you know." | 2 → 3 |
| 17:30 | **Mini-game 2: Alibi Hour** (ported, D-179, D-204) | Players vote on the truth about one another. The loudest laughs of the night, in the middle of the evening. | Type, then vote. | Host and needler. | 5 |
| 21:30 | **Round 3 card → Hunt 3** | "The police are on their way." Vesper hands out the round's Tip-offs to whoever has won the fewest prize sleuths. | The hunt, with a Tip-off for those behind. | Urgency rises. | 3 → 4 |
| 26:30 | **Mini-game 3: the lock race** (Steady Hands or the ported lock race, whichever wins your comparison play) | Fast and tense, 25 to 60 s of play. The result reads in one look: who opened most locks, and by how close. | Play. | Short, sharp. | 5 |
| 28:30 | **Mini-game 4, the finale: Battle of Wits** (D-204) | The quiz show, staged bigger: lights, the van for players out of lives (D-197), the lifeline announced (D-202). The prize is 1 sleuth for the final sweep (D-214). | Answer. | The full game-show host. | 5 |
| 33:30 | **Final sweep** (today's round 4) | "Last look. Spend everything." 3 minutes. The last Tip-offs. | Spend the last sleuths, prizes and Tip-offs included. | Counts down. | 4 |
| 36:30 | **Last Call explainer** | The four blank cards of the case file. What to do, how scoring works, one tip. 60 s. | Your notebook laid out for revision by objective facts only (person, place, source), plus groups you made, with anything you starred first, then "Start my report". | Voiced explainer (AW-409 lines). | 3 |
| 37:30 | **Last Call** | A quiet clock and who has filed. Nothing to read on the TV. | One card at a time: Suspect, Motive, Method, Evidence. Every option readable in full. File, then confirm on its own sheet. | Silent, then one nudge at 60 s left. | 3 (quiet) |
| 41:30 | **The accused reveal** | Accusations show one player at a time, on the [Line-up](living-tv-and-line-up.md) (D-225). Anyone whose pick matches their briefing pin is marked. | Your pick, highlighted. | One reaction to the spread ("Three ways to be wrong. Impressive."). | 5 |
| 42:00 | **Solved: The Truth** / **Unsolved: Got away** | Solved: the staged Truth, about 90 s. Unsolved: a 20 s escape scene, the file stamped CASE STILL OPEN, and Vesper's 15 s dressing-down naming the closest detective (D-192, D-201). | Solved: your cards light green or grey as each answer is told. Unsolved: no scores or per-card results (D-219). | Voiced. | 5 |
| 43:30 | **Verdict and winner** | Who won and why, in one line. Show cards right only when the solution is revealed. The winner's nameplate gets its title. | Your result. | Voiced verdict. | 4 |
| 44:30 | **Postmortem awards** | 2 or 3 awards from what players actually did: the biggest hoarder, the best mini-game streak, the most sleuths spent in one place, and, on a solved case only, called it from the briefing (D-192). | Your award, if you got one, then your case-file card to save. | The comedy beat. Truthful exaggeration. | 4 |
| 45:30 | **Play again** | "Same agents, new night?" One tap for the host: "Reopen case 1a" if nobody caught them, or "New case". Titles stay on the nameplates. | Three survey questions, then a thank-you screen. The survey never blocks Play again. | A closing line, different if the case is still open. | 2 |

### The tension curve

```
5 |            *         *          *  *          * *
4 |       *                       *        *    *     *  *
3 |  * *     * *   **  *     *  *              *          
2 | *   *        *    *   *                              *
1 |*
  +---------------------------------------------------------
   lobby  practice  brief  R1  SF  R2  AH  R3 lock BoW sweep LC reveal end
```

Each round is a small wave (hunt, tease, mini-game). The waves get taller towards the finale. Last Call is the one low point on purpose, so the reveal lands. GameGene's records on late games that become a formality point the same way: once the result is settled, end quickly. Race for the Galaxy ends at twelve cards because the leader rarely changed after that ([claim](https://gamegene.app/en/library/records/claims/c9578e45-fe48-4866-a275-efa4d623c3da)), and Into the Breach caps battles so nobody hunts the last enemy ([claim](https://gamegene.app/en/library/records/claims/f075e7a8-665d-49f9-961d-9ad8747f2885)). That is why the unsolved ending is about 35 seconds, not 3 minutes.

### What changes from today

| Today (rehearsal, 15 Dec) | This design |
|---|---|
| 5 min 43 s to the first real choice. Phones idle for 2 min 16 s. | First tap at about 40 s (a hunch on the first suspect). First sleuth at about 2 min. Players who have played before skip straight to the brief. |
| Round intros: a near-empty box for 10 to 30 s | An 8 s round card: art, one voiced line, what is new, and what is next. |
| Mini-games appear without warning | Billed in the lobby and the brief, teased 60 s before, prize stated each time. |
| A loss plays out for about 3 minutes, mostly host taps | The losing ending runs about 2 min 30 s from reveal to Play again, with no host taps. Narration flows (D-191). |
| The evening ends on a survey with no next step | Play again with the same room, one tap. |

## Vesper: one host, one voice, one look

### His job at every moment (#697)

He is the host of a show that happens to be a murder case. His comedy engine is a posh butler's understatement, contempt for his own staff, and real pride when they do well. The voice script already says this (`docs/design/audio/vesper-voice-script.md`); the problem is that the evening only uses him in the tutorial.

| Moment | What he does | Voiced? | New lines (estimate) |
|---|---|---|---|
| Lobby | Greets arrivals by role, hurries the host | Yes | 8 |
| Cold open | Opens the case | Yes | 2 |
| Practice case | Your script (18 shots, already voiced on 24 lines) | Yes, re-recorded | 2 new reaction lines |
| Briefing | Reads page one, presents Tonight's card | Yes | 8 screens (the AW-414 eight lines) plus 2 |
| Round cards | One line per round | Yes | 6 |
| Hunts | Reactions to events, at most one every 40 s | Yes, from a pool | 20 |
| Mini-game hosting | Intro, rules, reactions during play, result | Yes | 12 per game, about 48 |
| Battle of Wits | Per-question reactions, never the same line twice in a session | Yes | 20 |
| Last Call | Explainer and one nudge | Yes | 6 (AW-409's LCX lines) |
| Reveal, Truth or Got away, verdict, awards, Play again | The ending | Yes | 16 |

That is about 150 voiced lines, close to 3 times today's 45-line script. The [build plan](evening-design-build-plan.md) sizes the recording session (layer 2).

**Rules that keep him from becoming noise:**
- One Vesper line on screen at a time. The bottom bar shows his face and caption, and nothing else talks.
- He reacts to a specific thing that just happened, and never "for flavour". That is also the comedy rule (see the [rule sheet](comedy-rule-sheet.md)).
- Voiced lines never say a player's name. Names appear in the caption, so one recording works for any group (from the voice script's own rule).
- No line repeats in a session. Every reaction comes from a pool of at least 3.
- He never decides anything. The engine resolves, and Vesper reads out what it resolved (GDD, section 11).

### His look: your Gemini Vesper is the design (#694, D-207)

Your Gemini character sheet is the design of Vesper: the plum velvet coat, the gold paisley waistcoat, the fedora, the silver moustache, and four expressions. The same man appears in your briefing-room and office scenes, so your art already agrees with itself, and this design keeps him as he is.

Two things still need settling:

1. **D-173 describes a different man:** "a fabulous old butler man with viper inspiraed outfit and a cateye makeup". Your sheet shows a gumshoe in plum and gold. **Recommendation: keep your sheet and update D-173 to match it.** If you want the viper nod, the cheap route is one edit of this same image (a scale pattern on the waistcoat, a little cat-eye liner) rather than a redraw.
2. **The sheet is reference, not a game asset.** A character sheet on grey, with a cigarette and a revolver, never goes on a game screen. The game needs these assets, all made from your sheet as the character reference (see "Art: what each screen needs"):
   - a head-and-shoulders portrait for the Vesper bar, at 6 expressions (smug, weary, delighted, menacing, impressed, counting down), on a transparent background;
   - three host poses: reading the brief, opening a mini-game, and the reveal.

   The mini-game drafts' flat cartoon Vesper is in a different style, so these portraits replace him there too.

## The brief: one page of what we know (#628)

You said on 15 December: the brief "should actually be a short and concise summary of what we know like a one page document." Today it is a "Brief (15)" bar that opens into 15 journal entries. This design replaces that bar (D-206).

**The brief is page one of the case file.** Same layout every case, same layout on TV and phone:

```
┌─ THE REDACTED GROUP ──────────── CASE 1A ─┐
│ THE CASE   one sentence                    │
│ WHERE      one line      WHEN   one line   │
│ WHO WAS THERE   four portraits, one line   │
│                 each (who they are, not    │
│                 what they did)             │
│ ON THE TABLE  what players have shared,    │
│               newest first, 3 shown,       │
│               "+5 more" opens the board    │
│ YOUR FINDS    "4 in your notebook"         │
│ AT LAST CALL YOU MUST SAY                  │
│   WHO ████   WHY ████   HOW ████  PROOF ██ │
└────────────────────────────────────────────┘
```

- **The top half is written by hand, per case,** from the case's opening facts. It goes in the private case file, like the briefing lines, never in git (D-153). The 15 opening entries are still in each notebook as facts. The brief is the summary, not the list.
- **"On the table" is the shared board** (D-169), cut to the newest 3 with a count, so the page never scrolls on a TV.
- **The redaction bars are the four Last Call questions.** They stay black all evening. They are not filled in, because that would tell players what they think (GDD, section 3). They remind everyone what they are hunting for, and they are the same four cards they will fill in at Last Call. The briefing teaches the ending.
- **Vesper reads it aloud** in the briefing room (the 8 AW-414 lines become this page), and reads "page two" at the start of round 2 and "page three" at the start of round 3: 15 s each, covering only what the table has shared.
- **On the phone it is a tab** next to the map and the notebook, so you can glance at "what do we know" at any time.

## One look and feel: the case-file design system (#696, #633)

### The rule

One set of colours, three typefaces, eight components and fixed screen zones, used by every screen and every ported mini-game. Nothing gets its own style. The tokens already exist in `dashboard/src/styles/tokens.css`, and your Gemini drafts use the same palette, which shows the direction is right. They are just not applied everywhere. Where the drafts and this section differ, the drafts set the look (D-207).

**Colour.** Plum and ink for backgrounds, bone and paper for text and cards, manila for the case file, amber for actions and prizes, venom green for Vesper only, oxblood for danger and the stamp. Colour is never the only signal (mini-game bar M9).

**Where the drafts live.** Your Gemini drafts are in the art inbox on your computer, outside this repository: `arcwright-art-inbox` on the Desktop, with the four mini-game mock-ups in its `minigames` folder. The path, what is in it and how to use it are in [approved tools](../../conventions/approved-tools.md).

**Type.** Your first mini-game draft (MG-1) already chose the faces, and they work: Cinzel for titles and stamps, Cormorant Garamond italic for Vesper's lines, DM Sans for anything people read. That is three faces with three jobs. The four faces loaded today (`--font-disp`, `--font-voice`, `--font-type`, `--font-ui`) are replaced by these. Fonts are bundled with the game, with no network calls. On 25 December you added a fourth for one job, the names of things to find in Search and Find: "Use Zilla Slab and merge 785" (`--font-find`).

**Panels.** Also from your drafts: plum panels with a thin gold border, gold pill buttons, and a coloured border per player (gold, teal, coral and violet).

**Components.** Every screen is built from these:

| Component | Used for |
|---|---|
| Folder | The brief, the notebook, each Last Call card, each mini-game rules card |
| Stamp | Round numbers, SOLVED, CASE STILL OPEN, a mini-game winner |
| Redaction bar | Unknowns: the four Last Call questions, locked places |
| Sleuth token | The currency, anywhere a price or a prize appears |
| Map plate | The one map, on TV and phone |
| Vesper bar | His portrait and one caption, bottom of the TV |
| Agency Ledger | The players, their sleuths and their mini-game wins, the player strip under the stage, as in your drafts |
| Sheet | Any confirmation on the phone: its own surface from the bottom, never drawn over a list |

**TV zones** (fixed, every screen, 1920x1080 and 1280x720). These follow the layout your MG-1 to mg-4 drafts already use:

```
┌─ title strip: NIGHTCAP · round or game title · timer · prize ─┐
│                                                               │
│                 STAGE                                         │
│   (scene art, the map, a mini-game, the brief)                │
│                                                               │
├─ PLAYER STRIP: one card per player · sleuths · wins ──────────┤
├─ VESPER BAR: portrait · "VESPER // AGENCY DIRECTOR" · line ───┤
└───────────────────────────────────────────────────────────────┘
```

**While a mini-game is being played** (founder, 24 December 2026, [#658](https://github.com/nickejanssen/arcwright/issues/658)): players look at their phones first and glance up at the TV, and spectators watch it. So the TV changes to three bands, in every mini-game:

```
┌─ BAND: game name · small Vesper face and one line · timer ────┐
│                                                               │
│                 THE GAME (about 760 of 1080 px)               │
│                                                               │
├─ PLAYER STRIP: name · live score · state · sleuths ───────────┤
└───────────────────────────────────────────────────────────────┘
```

- Vesper's line clears after 6 seconds. His full bar is back for the introduction, the result and the award.
- The leader's card fills with their colour and gets a star. Wins are off until the result.
- A player has one colour everywhere: strip, TV game and every phone. Seats follow the strip's order.
- The game says the score, the timer and the state; the shell draws them. Code: `dashboard/src/tv/zones.ts` (`TV_ZONES_PLAY`) and `dashboard/src/screens/round/PlayStrip.tsx`.

**Phone:** one thing to do per screen. Three tabs at the bottom (Map, Brief, Notebook). The main action is always at the bottom, in reach of a thumb. Text is at least 16 px.

### The one map (#696, #633)

The map you designed with Gemini ("The Lido map" in your art inbox) is the only map. It is case art, so it lives in `local-case/` and never enters git, like B-02 to B-05.

- **One image, one set of hotspots, everywhere.** A single manifest gives each place a fixed position on the image, one name and one icon. The TV shows the whole plate. The phone shows the same plate and can be pinched to zoom. It is never laid out again for a smaller screen, so the shape never changes.
- **Places, people and objects with authored positions live on the map.** A person to question with a position can be a portrait pinned where they are. For case 1a's 21 paid searches without authored positions, people and object cards are visible directly beneath the map, and records are visible in Brief. The founder approved this treatment on 19 December 2026 ([#633](https://github.com/nickejanssen/arcwright/issues/633#issuecomment-7876522010)). That removes the hidden "People, briefs and place names" row and the second list of place names without inventing locations.
- **Each pin shows its price** (a sleuth token). One tap starts the sleuth: the pin shows "Sleuthing..." with a 3 s "Undo". The find stays hidden until the 3 s are up. Then the sleuth is paid, the find is revealed and lands in the notebook, and it can no longer be undone. Undo refunds only a sleuth that has revealed nothing, so it can never buy free information. That replaces the confirm tap on every search: the price is already visible, and a mis-tap costs nothing. The engine charges and reveals together, as `engine/session/choices.py` does today, but only once the window closes.
- **A key, once.** The map's title and a key of its icons sit in one corner of the plate, the same on TV and phone. One "?" opens the same key full size. No first-use pop-ups: the practice case taught the map.
- The practice case uses its own map ("Practice house map"), built from the same components, so learning one map teaches the other.

### Art: what each screen needs (#688, #691, #689, D-207)

Your Gemini art is the art direction. A piece goes in the game only where it meets the bar and does a real job on that screen. Where nothing passes, the asset is made in your style, using your images as style and character references. The connected ElevenLabs service runs Google's own Gemini image models (`gemini-3-pro-image` and `gemini-nano-banana-3`), so I can make the samples myself without handing anything to you. Every batch is priced first, starts with samples, and waits for your yes (D-196).

| Need | Screen and job | Your art today | Verdict | How it gets made |
|---|---|---|---|---|
| Vesper bar portrait, 6 expressions | TV, every screen; must read at 72 to 96 px | Character sheet heads | Fails as an asset: on grey, cropped from a sheet, with the cigarette | Generate from the sheet, transparent background, 2 samples then 6 |
| Vesper host poses (brief, mini-game opener, reveal) | TV stage, beside the content | Briefing-room scene (pointing at the board) | The briefing room **passes** as the briefing background. The other two are missing | Generate 2 poses from the sheet |
| Briefing room | TV background for the one-page brief | "The briefing room" | **Passes.** It even has the four coloured folders on the table | Use as is, with a dark panel for the text |
| Lobby | TV, with space for the QR code and nameplates | Office scene (Vesper at lunch) | Close. It is busy where the QR code must go | One edit: darken and simplify the left third |
| Cold open | TV, 15 s | Office scene, the phone ringing | **Passes** | Use as is, with a slow push-in |
| The one map | TV and phone plate | "The Lido map" | **Passes.** Clear, top-down, with its own icons | Use as is, plus a hotspot manifest (layer 1c) |
| Round cards | TV, full bleed behind the round card | Lido at dusk, torchlight, the dance | **Pass** (dusk checked; the other two to check at build) | Use as is |
| Interview portraits | Brief and map pins; must read at about 80 px | Character sheets (for example a dog in 6 poses) | Fail as assets, the same way as Vesper's sheet | Generate one portrait per person from each sheet, same framing |
| Search and Find objects | Phone, about 22 items, tappable | Drawn into the MG-1 draft | To check at the port | Generate missing ones, transparent, one style reference |
| Icons (place, person, object, sleuth token) | Map pins, prices, the Ledger | The icons drawn on your map | The map's icons pass on the map. No separate set exists | Generate 4 icons in the map's style, transparent |
| SOLVED and CASE STILL OPEN stamps | TV ending | None | Missing | Built in code in Cinzel, with one generated paper-grain texture |
| The 20 s escape scene | TV, unsolved ending | None | Missing | One key frame from the scene art, then a short ElevenLabs video. Video is expensive, so it needs your yes first |
| Practice case | Tutorial | 18 committed shots | **Pass** (already approved) | No change |

All case art stays in `local-case/` and never enters git (D-153). The mock-up canvas uses some of your images as stand-ins, labelled as such, to show the layout before the final assets exist.

## Mini-games as headline events (#699, #565, #609, #657)

### The lineup (D-204)

You said Battle of Wits goes last, all the Gemini drafts get ported so you can compare, and the order should be a world-class experience. The order below follows how a party warms up: physical and easy first, then social, then tense, then the big quiz.

| Slot | Game | Why here | Prize |
|---|---|---|---|
| After hunt 1 | **Search and Find** (Gemini MG-1 port) | The easiest to read, and loud: everyone shouts and points. It teaches in round 1 that a mini-game win means a sleuth. | 1 sleuth |
| After hunt 2 | **Alibi Hour** (Gemini MG-2 port, D-179) | About the players, not the case, so it lands mid-evening once people are warmed up. The night's biggest laughs. It needs the typed-text safety check you approved on #609. | 1 sleuth |
| After hunt 3 | **The Lock Race** (default, with Steady Hands available for comparison) | Short and tense: a breath before the finale. | 1 sleuth |
| Finale, before the final sweep | **Battle of Wits** | The longest and most game-show-like, and it ends with a clear leader (D-163). Your Trivia Murder Party reference puts its big race at the end too. | 1 sleuth, spent in the final sweep |

This needs one change to the arc: a mini-game slot on round 4, with the hunt after it. Round 4 already exists as the final hunt, so the beat graph does not change. D-214 confirms a one-sleuth prize for every mini-game, including the finale.

**Comparison play.** An authored alternate can be selected for a slot using `--compare SLOT=GAME` on the launcher. Today slot 3 can run `3=steady-hands` or `3=lock-race` (default). The fit check and `arcwright minigame check` run on every package. The winner becomes the default and the other is shelved (AW-415).

### What makes each one a headline (the same five beats for every game)

1. **Billed in advance.** Tonight's card in the lobby and the brief lists all four, with prizes. The title strip shows which one is next all evening.
2. **Teased.** 60 s before each one, a countdown and a Vesper line about the prize.
3. **Opened like a show.** Vesper changes into the show waistcoat, plays a title sting and reads the one rule. A 3 s animated demo, then 3-2-1 (mini-game bar M1). The rules card is cut to 8 words a screen. Today's are 50 to 70.
4. **Hosted.** Vesper reacts to specific events during play: who leads, a near miss, a comeback. M10 says no line repeats in a session.
5. **A staged finish that pays out.** A build-up, the result in one look, and the winner's moment. The sleuth token flies across the TV into the winner's slot on the Ledger, and Vesper says what it buys: one more door before Last Call. A tie says plainly that nobody gets it (#658, item 4).

**Tied to the case.** Each game is skinned to the case's setting (AW-411) and framed as an agency task in the fiction: searching the lost property, clearing an alibi, picking a lock, the agency's quiz night. Battle of Wits stays off the case (D-168).

### Battle of Wits fixes (#565)

- **The lifeline is announced** (D-202). The rules card says the player in last place gets a lifeline (two wrong answers struck out). Vesper says it out loud each time, as backhanded charity, and the phone labels it "Lifeline". Trivia Murder Party shows the same thing: players accept a lopsided rule when the host owns it in character ([GameGene](https://gamegene.app/en/game/trivia-murder-party)).
- **Every rule players experience is stated.** If a player marked Missed can still score on the sort, or nobody loses a heart when everyone misses, the rules card says so. Otherwise the engine changes to match the card. The design prefers stating the rule, and the builder checks each case against `engine/` and lists it in the PR.
- **One line per question, never the same twice.** "Eyes up, thumbs ready…" every question goes. The pool comes from the voice recording session.
- **The prize is said at the start and at the end:** "One sleuth for the final sweep."
- **Questions are yours** (D-193, #634). Until your bank arrives, the drafted set runs only with your one-time yes.

### Steady Hands result (#683)

If Steady Hands stays (your comparison decides), its result is shown as "how close". Each player gets a lock with three pins, and each pin is green (in the gold), amber (close) or grey (missed), then one line: "Ada opened 2 of 3. Ben opened 1." No raw numbers on screen. The engine's distance stays as the tie-break and is never shown as "2286 off".

## Onboarding that plays (#679, #680, D-200)

> **Changed by D-229 (26 December 2026).** The tutorial is on the TV only. The "Phone (new)" column below is no longer built: every phone shows one still line, "The tutorial is on the TV."

Your answer was clear on four things. Your script stays. It should read like a mini brief. Players who have seen it can skip it. And the teaching should be easier and faster. So the story stays on the TV, word for word, and the phones change from "Eyes on the TV" to taking part.

| Your shots | TV (your script, voiced) | Phone (new) |
|---|---|---|
| 1 to 3 | The assignment and the cleaning team | The practice case file opens: a mini brief, filling in as he talks ("The case: who used the upstairs toilet"). |
| 4 to 11 | Each suspect introduced | Each suspect's card drops into the mini brief. One tap per card: "Suspicious" or "Not them". That is your first hunch. First tap at about 40 s. |
| 12 | Why the agency is involved | The brief's four Last Call questions appear, redacted. |
| 13 | The map and what a sleuth costs | Your phone becomes the practice map. You have 2 practice sleuths. **Sleuth one place for real.** The find lands in your notebook. |
| 14 | Keep it or show everyone | **Choose Keep or Show everyone for real.** Shared finds appear on the TV. |
| 15 | "Who flushed five times?" | **Accuse in one tap.** |
| 16 | The answer | You see whether you got it. Vesper's line depends on how the room did. |
| 17 | Mini-games win sleuths | A 10 s practice flush-race. The winner sees +1 sleuth fly into their slot. |
| 18 | To the briefing room | "Briefing room" |

- **Action waits are capped at 20 s.** A player who doesn't tap gets a default and the story moves on (D-191: narration flows, actions wait, but practice is never held hostage).
- **Skip:** the lobby asks the host "First time for anyone?" Yes plays the practice. No plays a 20 s "Previously at The Redacted Group" card instead: four icons (sleuth, share, mini-games win sleuths, Last Call) and one Vesper line.
- **The round 1 pop-ups go.** All four are taught in the practice. The "?" key on the map stays for anyone who wants it.
- **The real-name line (#680).** Shot 14 says "like Nico". To anyone else in the room that is an inside joke. Proposed: the caption shows a real player from the room ("like Ada"), and the voiced line says "like some of you". That is the smallest change that keeps your script. **Needs your yes**, because it is your script.
- **Timing:** about 3 minutes, against 192 s today, and players act for over half of it. GameGene precedents: Fire Emblem turned its tutorial into a playable entrance exam, so it was a real game for experienced players too; It Takes Two avoided pop-up tutorials to keep play flowing; Slime Rancher kept its tutorial to about 90 s ([teach through play](https://gamegene.app/en/joseki/teach-through-play)).

## The ending: solved and unsolved (#632, #684, #677, #678, D-201)

**Last Call** (#677, #678):
- One card per screen: Suspect, then Motive, then Method, then Evidence. A progress row shows 1 to 4 and lets you go back.
- The evidence options are grouped by where you found them. Each shows a short title, and tapping it opens the full text before you choose. Nothing is cut off with an ellipsis.
- "File my report" is a fixed bar at the bottom of the screen and never floats over the list.
- The confirmation is a sheet with its own background: "Seal your report? You can't change it after." with Seal and Not yet.
- The TV is quiet: the clock and who has filed. This is the one low point of the evening, on purpose.

**The reveal.** Accusations show one player at a time, on the [Line-up](living-tv-and-line-up.md) (D-225; this used to be all at once). It is the GDD's social commitment moment. Then one Vesper reaction to the spread.

**Solved.** The Truth, staged and voiced, about 90 s. Then the verdict: the winner and why in one line ("Ada named the culprit and 4 of 4 cards"). The D-125 tie-breaks for solvers.

**Unsolved (D-192, D-201, D-219).** A 20 s escape scene: a door swinging, a getaway, the file stamped CASE STILL OPEN, then Vesper's 15 s dressing-down of the agency. The closest detective wins (D-187), and a tie for closest goes to sudden death. Name who came closest without saying by how much. If nobody reached two cards, say nobody came close enough, without numbers. Phones, TV, the case-file card and API replies omit all counts and per-card results. Awards and lines reveal no more than the accepted hint that a winner had at least two right.

**Postmortem awards, both endings.** 2 or 3 awards from things the engine actually recorded: most sleuths spent in one place, the biggest hoard, the most shares, the most mini-game wins, the boldest wrong accusation. Each comes with one Vesper line. That is the GDD's "truthful, exaggerated social comedy", and it gives a losing table something to laugh about and argue over.

**Play again (#684).** The host's phone gets "Play again: same agents". The room, names and seats carry over, and a fresh game starts with empty notebooks (#628's two-game check). If the case is still open, the line says so: "They're still out there." The survey is three questions on each phone during the awards, then a thank-you screen. It never blocks Play again. The TV never says "answer on your phone" after everyone has answered.

## Joining and names (#681, #619, #686, #685, #617, #687)

| Moment | Design |
|---|---|
| Opening the room | While the room is being created, the TV shows "Opening the office…". The lobby retries quietly and never shows "Session not found" for a game that was just created (#617). |
| Typing a name | If the name is taken, the phone says so and suggests one ("Sam is taken. Sam B?") (#681). Innocent names pass (Scunthorpe, Penistone); the bypass tests still refuse (#619). |
| The host | The first phone in sees a crown and "You're the host. Start when everyone's here." Nobody else sees Start (#686). |
| A room closes | Phones in an old room say "This room has closed" and show the new room's code, with a Join button (#685). |
| Sound | The TV button shows the state ("Sound: on", "Sound: off") and is remembered after a refresh. The lobby asks for sound once, because a browser needs one tap before audio plays (#687). |

## Sound and voice (#698, #613, #647, D-195, D-196)

**The route (your direction on 15 December, #698):** you read Vesper's lines and ElevenLabs Voice Changer turns your reading into the approved "Vesper (Nightcap) v1" voice. Your timing and your sense of the joke, with his sound. It also settles #613's open question: your recordings are the performance and the designed voice is the sound. No AI performance remains.

1. **Samples first.** Record 3 lines in the range: a dry one (a lobby line), a big one (a mini-game result) and the serious shift (the cold open). Convert each once, with no retries (D-196). Log the credits on #698. Your yes or your changes.
2. **One script, one session.** The roughly 150 lines above, in one script sorted by moment, with IDs and directions, in the existing script's format (`vesper-voice-script.md`). Case lines (the briefing, the Truth) stay in the private script. This is your veto at the mic (D-203): change or cut any line as you read it.
3. **One batch.** Convert all takes in one pass. Clean, cut and name them (cleanup only, by the script's existing rule), and put them in the asset slots. Captions are kept on screen for every line.
4. **Music and effects.** The mini-game sound effects you are still to pick (#658) and one music bed per moment type: lobby, hunt, mini-game, Last Call, ending. Every cue gets your reference or an agreed stand-in (#613).

A line that is voiced but never heard is wasted, so the build plan wires each line before it is recorded.

## The comedy rule sheet and the line-review skill (#695, #635)

The draft rule sheet is in [comedy-rule-sheet.md](comedy-rule-sheet.md): no joke by default, a joke must make sense to a stranger, wit comes from reacting to what just happened, one joke a line at most, no repeats, never about the death or the person. It marks real lines from today's script that break each rule.

**The line-review skill** (layer 2, after your yes on the rule sheet):
- **What:** a project skill, `docs/skills/line-reviewer.md`, with a Claude Code command wrapper at `.claude/commands/review-lines.md`. It runs in a separate reviewer session that did not write the lines.
- **Input:** any file with player-facing lines: the arc JSON, the voice script, mini-game packages, screen copy.
- **Output:** a table with one row per line: the line, pass or fail on each rule, a suggested rewrite for each fail, and a count. A line with any fail does not ship.
- **When:** on every PR that touches player-facing text, and before every recording batch. The PR says it ran and links the table.
- **Your part (D-203):** you approve the sheet and a 10-line sample once. After that the skill is the gate, and the mic is your veto.

## Reliability (#682, #658, #690)

These are not design questions, but each one breaks the fiction, so they are part of the evening:
- **No transport errors on the TV (#682).** A failed fetch retries quietly. Players only see a message if the game is really stuck, and then it is in Vesper's voice with what to do.
- **No polling for a mini-game that is not running (#658, item 9).** The screens ask only when the engine says one is active. There are 231 404s per game today.
- **Every failed model call is logged (#690)** with the task type, the error class and what was shown instead.

## Every persona at the bar (the 15 December report card)

On 16 December 2026 you asked whether every persona in the 15 December report card (#692, `report-card-2026-12-15.md`) is satisfied at the bar. Checked against the first draft of this design: about 14 of 27 were met on paper, 7 only partly and 6 not. This section closes each gap. Every grade stays inferred until the next rehearsal, and the measurement plan below says how that rehearsal checks it.

### 1. The case must be fair and solvable (P4 mystery fanatic)

A mystery fan forgives a hard case, never an unfair one. Before a case can be played, a fair-play check runs over its case file and must pass:

- **Every Last Call answer has a proof set:** the clues that prove the suspect, the motive, the method and the evidence, each one findable in play.
- **The proof set is affordable without mini-game prizes.** A player who wins nothing can still find every clue in it with the 6 sleuths they start with. Prizes buy speed and certainty, never the only route.
- **No clue contradicts the truth,** and every red herring has an innocent explanation the Truth scene states.
- **The shared board alone does not solve it.** If players shared every clue they found, the case would still need some private sleuthing to finish. Otherwise the race is lost to the first sharer.
- **Every clue is reachable:** each sits at a place or person on the one map, at a stated price.

The checker is a game-agnostic script that reads any case file in the arc format and prints pass or fail per rule. It is committed; the case file it checks stays in `local-case/` (D-153). A case that fails does not run (AW-441).

### 2. A sleuth economy with real catch-up (P8 game designer, P9 gameplay expert)

The glow on the Ledger changed nothing in play. The rules now are:

- **Start:** 6 sleuths each.
- **Prizes:** mini-games 1 to 3 pay the winner 1 sleuth. The Battle of Wits finale pays 2.
- **Tip-off (the catch-up):** at the round 2, round 3 and final-sweep cards, whoever has won the fewest prize sleuths so far gets one free Tip-off: one look at a place nobody has visited yet, without paying. Ties all get one. Vesper delivers it as backhanded charity, the same as the lifeline (D-202): "The agency doesn't do pity. It does Tip-offs."
- **The spread is bounded.** A player who wins every mini-game ends with at most 11 sleuths to spend. A player who wins none gets 6 plus up to 3 Tip-offs. The leader is ahead but never out of reach.
- **The finale prize cannot decide the case alone.** With fair-play rule 1, 2 more sleuths buy certainty, not the answer.

These numbers are the starting values. A simulation (AW-442) plays thousands of evenings with random mini-game winners and simple spending styles (spread, hoard, follow the board) and reports: the sleuth spread at the final sweep, how often the mini-game leader also wins the case, and how often a zero-win player solves it. Target: the mini-game leader wins the case less than half the time, and a zero-win player can solve it in every fair-play case. The numbers change until the simulation meets the target, and the rules card states whatever they end up being.

### 3. No passengers: a job on the phone in every scene longer than 20 s (P14 Hazelight lens, P3 easily bored)

The rule: **if the TV holds a scene for more than 20 s, every phone has something personal to do or see.** Short stings (the cold open, round cards, 3-2-1) are exempt. The scenes this changes:

| Scene | Length | The phone's job |
|---|---|---|
| Practice case | about 3 min | Already interactive (D-200): hunches, one sleuth, a share, an accusation |
| Briefing room | 60 to 75 s | **Pin your first read:** as each person on page one is read out, tap the one you'd bet on now. Private. It comes back at the reveal, and in the awards on a solved case only (section 4) |
| Last Call explainer | 60 s | **Your notebook, laid out for revision:** your finds grouped by objective facts only (the person, the place, the source: found yourself or shared at the table), plus any groups you made yourself, with anything you starred first. It never sorts finds under Suspect, Motive, Method or Evidence, because deciding what a clue proves is the deduction (GDD case board, Automatic Organization) |
| The Truth (solved) | about 90 s | **Your cards light up as it is told:** as Vesper reveals each answer, your own card for it turns green or grey on your phone only. The room watches the TV; each player gets a private "yes!" or "no!" beat by beat |
| The escape (unsolved) | about 35 s | **Closest detective:** name who came closest, without a score or per-card results (D-219). |
| Verdict and awards | about 2 min | Your result, then your award or your share card (section 6) |

### 4. Every tap decides something (P27 UX specialist)

- **Practice hunches count.** The practice reveal says how the room's hunches did ("Three of you suspected the right one from the first card"), so the tap had a point.
- **The briefing pin counts, without ever leaking a sealed answer (D-192).** The accused reveal marks anyone whose Last Call suspect matches their first read. That compares two of the player's own picks, so it says nothing about the truth. Anything about whether a first read was right waits for the outcome, gated on the same sealed-solution check the engine already uses (`solution_sealed` in `engine/session/endgame.py`):
  - **Solved (solution unsealed):** the "Called it from the briefing" award, and Vesper may say whose first read was right, or that nobody's was.
  - **Unsolved (solution sealed):** no correctness award or commentary at all. The ending may only remark that a player's picks were consistent with each other ("Same face from the briefing to Last Call. Stubborn, or sure?"). It never says or implies whether any pick was correct, so "Reopen case 1a" stays unspoiled.
- **Nothing else asks for a tap that changes nothing.** The builder lists every tap in the PR with what it changes.

### 5. The loss has a payoff, and "case still open" means something in v1 (P11 storyteller, P13 Dan Harmon lens)

A loss now runs about 35 s instead of 20 s, and it changes the group:

- **The escape scene** (20 s, D-201), then **Vesper's dressing-down** of the agency (15 s), which names the closest detective. They win the evening (D-187).
- **The closest detective gets a title** on their nameplate for the rest of the room's life: "Senior Agent" on a solve, "Nearly Had Them" on a loss. In Play again, it is on the lobby desk. That is the change Harmon's circle asks for: you return to the office, but not as the same person.
- **"Case still open" in v1 means the room can reopen it tonight.** Play again offers "Reopen case 1a" with the answer still secret, or "New case". It lasts as long as the room does. Remembering it on another night is Nightcap Continuity, which is v1.1 scope (D-051, ADR 0006), so v1 promises nothing beyond tonight.

### 6. Something worth showing friends (P21 entrepreneur)

At the end, each phone shows **your case-file card**: one portrait-format image with the case number, the stamp (SOLVED or CASE STILL OPEN), your title or award, a score only when the solution is revealed (D-219), and one Vesper line written for you. One tap saves it. It carries no answers, suspect names or clue wording, so it cannot spoil the case for the friends you show it to. It uses the case-file components (layer L1) and no new art beyond the stamps. This is the "tell your friends" moment the first draft lacked.

### 7. Cost per evening is known (P23 private equity)

Every model call is logged, not only failures (extends #690, AW-431): the task type, the quality tier, the routed model (named only inside `engine/routing/router.py`, as the architecture requires), tokens in and out, cached tokens, latency and an estimated cost. At the end of the evening the engine logs one line: calls, cache hit rate and the estimated cost of the night. The rehearsal report quotes it.

### 8. The next rehearsal measures the design (P18 playtest expert, P19 research expert)

The next blind rehearsal scores each target below with its evidence label, and the friend playtest adds the human-only ones.

| Measure | Target | Who measures |
|---|---|---|
| Start to first tap | 45 s or less | Rehearsal |
| Longest time any phone has nothing to do | 20 s or less, outside the exempt stings | Rehearsal |
| Start to Play again | 50 min, within 5 | Rehearsal |
| Last Call options readable in full | All of them, at 320 px and 1280x720 | Rehearsal |
| Every rule a player experiences stated on a card | All | Rehearsal |
| Fair-play check | Pass | Before the run |
| Sleuth spread at the final sweep | Within the simulation's bound | Rehearsal |
| Estimated cost of the evening | A number, quoted | Rehearsal |
| "What do I do?" moments | 2 or fewer per player per evening | Friend playtest |
| Rematch | The room taps Play again | Friend playtest |
| Would tell friends | Most say yes, unprompted | Friend playtest |

### The panel after these fixes

| Persona | Status on paper | What carries it |
|---|---|---|
| P1 Ideal player | Met on paper; proof needs real players | Play again, reopen, the share card |
| P2 Skeptical player | Met | Every rule stated, the lifeline owned by Vesper |
| P3 Easily bored | Met | First tap at 40 s, no phone idle over 20 s |
| P4 Mystery fanatic | Met once the fair-play check passes | Section 1 |
| P5 Party game fanatic | Met | Quick join and a quick start |
| P6 ADHD player | Met | One thing per phone screen, three tabs |
| P7 Easily confused | Met | Teaching by doing, no pop-ups, the "?" key |
| P8 Game designer | Met once the simulation meets its target | Section 2 |
| P9 Gameplay expert | Met once the simulation meets its target | Section 2 |
| P10 Producer | Met, with scope risk managed by the layers | Build plan |
| P11 Storyteller | Met | Section 5 |
| P12 Author | Met pending the comedy sample | Rule sheet, line review |
| P13 Dan Harmon lens | Met | Section 5 |
| P14 Hazelight lens | Met | Section 3 |
| P15 Expert engineer | Met | Reliability, logging |
| P16 Software architect | Met on paper | Engine owns state and rules; AI only voices resolved events |
| P17 QA expert | Met | Joining and names |
| P18 Playtest expert | Met | Section 8 |
| P19 Research expert | Met | Section 8 |
| P20 Product manager | Met | Traceability |
| P21 Entrepreneur | Met on paper; proof is friends telling friends | Section 6 |
| P22 Business executive | Go after one rehearsal (D-205) | Section 8 |
| P23 Private equity | Met | Section 7 |
| P24 Artist | Met pending the art samples | Art table (D-207) |
| P25 Art director | Met pending the art samples | One design system, his art direction |
| P26 UI specialist | Met | Last Call sheets, fixed zones |
| P27 UX specialist | Met | Section 4, no dead end |

"Met on paper" means the design answers the persona's question. Fun, rematch and word of mouth can only be proved with people.

## What needs your yes before it is built

Each is a separate approval. Your yes is quoted on the issue named.

1. **The direction of this whole design** (#693). Approved on 16 December 2026: "Approve direction" (D-208).
2. **Vesper's look** (#694): keep your Gemini sheet and update D-173 to match it (recommended), or one viper-nod edit of the same image.
3. **The one-sleuth finale prize** for Battle of Wits (#699), and the starting economy (6 sleuths, 1 per mini-game, Tip-offs), approved in D-214 following the simulation (AW-442).
4. **The mini-game order** (#699, D-204): Search and Find, Alibi Hour, the lock race, Battle of Wits.
5. **The one change to your script** (#680): "like Nico" becomes a room player's name in the caption, and "like some of you" in the voice.
6. **The comedy rule sheet** (#695), then a 10-line sample.
7. **3 Voice Changer samples** (#698), then one batch.
8. **The mock-ups** (storyboard, three key screens, Vesper): approve the direction or give changes.
9. **The persona fixes that are taste, not mechanics:** the Tip-off catch-up and Vesper's line for it, the closest detective's titles, "Reopen case 1a", and the case-file share card.
10. **The first art samples** (D-207): 2 Vesper bar portraits and 1 interview portrait, generated from your sheets, priced before I spend anything. Then one batch for the rest of the "Art: what each screen needs" table.

Already yours and unchanged: the Battle of Wits question bank (#634, D-193), the sound-effect picks (#658), the van copy and Vesper mini-game lines (#634, #665), and the Last Call explainer wording (#632).
