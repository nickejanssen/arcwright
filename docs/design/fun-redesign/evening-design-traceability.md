---
id: nightcap.design.fun-redesign.evening-design-traceability
namespace: nightcap
title: "Case 1a Evening Design: Every #700 Item, Row By Row"
owner: Nico Janssen
status: draft
review_by: "2027-01-31"
sensitivity: internal
source: authored
x-scope-evidence: "D-200, D-204"
tags: [nightcap, case-1a, traceability, redesign]
supersedes: []
---

# Case 1a evening design: every #700 item, row by row

> Version: v0.1 draft, 16 December 2026. Companion to [evening-design.md](evening-design.md) and the [build plan](evening-design-build-plan.md).
> Every line of the master list [#700](https://github.com/nickejanssen/arcwright/issues/700) as it stood on 16 December 2026, in its order and with its section numbers. "Section" is the part of `evening-design.md` that handles it. "Layer" is the build-plan layer that builds it (L1 look and feel, L2 Vesper voice and writing, L3 mini-games, L4 flow and onboarding, L5 reliability and joining; "F" is the founder's own step, "O" the orchestrator's).
> Checked row by row against #700 on 16 December 2026: 46 checklist lines plus 5 after-playtest items, 51 rows, none missing.

## 1. The founder's 15 December playtest (#693)

| # | #700 line | Section | How the design handles it | Layer |
|---|---|---|---|---|
| 1.1 | #694 Vesper's look matches the voice | Vesper: his look | The founder's Gemini sheet is the design (D-207). Recommended: update D-173 to match it, or one viper-nod edit of the same image. In-game portraits and poses are generated from the sheet as the character reference: samples, then one batch. | F, then L1 |
| 1.2 | #695 Comedy rule sheet and line-review skill; then the full writing pass, #635 (AW-412) | Comedy rule sheet and line-review skill | Draft sheet written (`comedy-rule-sheet.md`, C1 to C12, today's lines judged). Skill designed: a separate reviewer session, a per-line table, blocks any fail. D-203: he approves the sheet and a 10-line sample, and vetoes at the mic. The writing pass then runs on the one script. | F, then L2 |
| 1.3 | #628 The brief as a one-page summary of what we know, not a list (replaces the 13 Dec "Brief (15)" bar; the decision needs recording) | The brief: one page | Page one of the case file: the case, where, when, who was there, the newest 3 shared finds, your find count, and the four Last Call questions as redaction bars. Read aloud by Vesper, updated each round. Recorded as D-206. | L4 (layout from L1) |
| 1.4 | #696 One look and feel for every screen; the Gemini map as the one map (with #633, AW-410) | One look and feel; The one map | The case-file design system: one palette, the three typefaces of his drafts, eight components, fixed TV zones, a phone with three tabs. The Gemini Lido map is the only map: one image and one hotspot manifest on TV and phone, never laid out again. | L1 |
| 1.5 | #697 Vesper voices the whole evening | Vesper: his job at every moment | He is in every moment from the lobby to Play again: about 150 voiced lines, by moment, with pools so nothing repeats. | L2 |
| 1.6 | #698 The founder reads the lines, and Voice Changer makes them Vesper | Sound and voice | 3 samples (dry, big, serious), converted once each with credits logged; his yes; one script, one recording session, one batch. | F, then L2 |
| 1.7 | #699 Mini-games as headline events | Mini-games as headline events | The same five beats for every game: billed on Tonight's card, teased 60 s before, opened like a show, hosted, a staged finish where the sleuth visibly flies to the winner. The Agency Ledger keeps sleuths on screen all night. The lineup builds to Battle of Wits (D-204). | L3 |
| 1.8 | #693 The evening redesigned as one piece | The idea in one page; The evening minute by minute | Three threads through the whole evening (Vesper hosts, the case file, sleuths as the visible score) and a timed tension curve. Every row here hangs off one of them. | This PR, then all layers |

## 2. Blind rehearsal, 15 December (PR #692)

| # | #700 line | Section | How the design handles it | Layer |
|---|---|---|---|---|
| 2.1 | #677 S2 Seal confirmation unreadable | The ending: Last Call | Every confirmation is a Sheet component with its own background, never drawn over a list. | L1 (Sheet), L4 (Last Call) |
| 2.2 | #678 S2 Last Call evidence cut off; File button floats | The ending: Last Call | One card per screen. Evidence grouped by where it was found; tap to read the full text; no ellipsis. File is a fixed bottom bar. | L4 |
| 2.3 | #679 S2 5 min 43 s to the first choice; idle phones; the practice case plays itself | Onboarding that plays | His script stays on the TV. The phones take part: hunches, one real sleuth, Keep or Show, a one-tap accusation, a 10 s practice mini-game. First tap at about 40 s. Skippable (D-200). | L4 |
| 2.4 | #680 S2 Tutorial uses a real person's first name | Onboarding; Comedy rule C2 | "like Nico" becomes a room player's name in the caption and "like some of you" in the voice. Needs his yes (it is his script). | F, then L4 |
| 2.5 | #681 S2 Duplicate player names allowed | Joining and names | A taken name is refused with a suggestion ("Sam B?"). | L5 |
| 2.6 | #619 S2 Innocent names refused (AW-403) | Joining and names | Innocent names pass. The split-word, mixed-alphabet and look-alike tests still refuse. | L5 |
| 2.7 | #682 S2 "Could not reach the mini-game." on the TV | Reliability | Quiet retry. Players see a message only if the game is really stuck, and then in Vesper's voice. | L5 |
| 2.8 | #565 S2 Battle of Wits: the same line every question, unstated rules, prize not announced | Battle of Wits fixes | The lifeline is announced (D-202). Every rule players meet is on the card or changed to match it. A line pool with no repeats. The prize is said at the start and the end. | L3, L2 (lines) |
| 2.9 | #683 S2 Steady Hands result is raw numbers | Steady Hands result | Locks with green, amber and grey pins, and one line ("opened 2 of 3"). No raw numbers. Or the ported lock race replaces it, by his comparison. | L3 |
| 2.10 | #633 S2 Stacked pop-ups, a confirm on every search, people and briefs hidden (AW-410) | The one map; Onboarding | No first-use pop-ups (taught in the practice). People pinned on the map. The brief is its own tab. One tap to sleuth with a 3 s undo instead of a confirm; the find stays hidden until the undo window closes, so undo never buys free information. | L1 (map), L4 (phone flow) |
| 2.11 | #632 S2 Flat losing ending; blank fields on the postmortem (AW-409) | The ending | A 20 s escape, cards-right counts, Postmortem awards, Play again (D-201). The postmortem shows the count, not a half-empty list. | L4 |
| 2.12 | #684 S2 Dead end on the survey; no Play again | The ending: Play again | Play again, same agents, one tap for the host. The survey sits on phones during the awards, then a thank-you, and never blocks. | L4 |
| 2.13 | #685 S3 Phones from an abandoned room get no message | Joining and names | "This room has closed", the new code and a Join button. | L5 |
| 2.14 | #686 S3 The host is never told they are the host | Joining and names | A crown and "You're the host" on the host's phone only. | L5 |
| 2.15 | #687 S3 Ambiguous Sound button that resets on refresh | Joining and names | The label states the state ("Sound: on"), and the setting survives a refresh. | L5 |
| 2.16 | #688 S3 Flat cartoon interview portraits | Art: what each screen needs | His inbox portraits are character sheets, so they are reference only. One painted portrait per person is generated from each sheet in his style (D-207), samples first, and goes in `local-case/` slots. | L1 (slots), F (samples) |
| 2.17 | #689 S3 Near-empty round intro screens | The evening minute by minute: round cards | An 8 s round card: full-bleed scene art, one voiced line, what is new, and what is next with its prize. | L4 (L1 component, L2 line) |
| 2.18 | #690 S3 Model-call failures logged with no task or cause | Reliability | One log line per failed call: the task type, the error class, what was shown instead. | L5 |
| 2.19 | #691 S3 Stock emoji as game art | Art: what each screen needs | Objects in the Lido style, made from his map and MG-1 as style references (D-207), through the Search and Find port. No emoji as game art anywhere. | L3 |
| 2.20 | #658 S3 231 polling 404s after mini-games (item 9) | Reliability | The screens poll only while the engine says a mini-game is active. | L5 |

## 3. Still open from the 15 December checklist

| # | #700 line | Section | How the design handles it | Layer |
|---|---|---|---|---|
| 3.1 | #617 Lobby briefly says "session not found" (AW-401) | Joining and names | "Opening the office…" and a quiet retry. Never "Session not found" for a game just created. | L5 |
| 3.2 | #628 Two games in a row with nothing carried over (live check, AW-406) | The ending: Play again | Play again keeps room, names and seats, and starts with empty notebooks. The rehearsal after the build plays two games in a row. | L4, then O (rehearsal) |
| 3.3 | #632 Founder's yes to the Last Call explainer wording (AW-409) | The ending; Vesper | The LCX lines join the one script. His yes comes when he approves the script and again at the mic (D-203). | F |
| 3.4 | #634 Battle of Wits question bank, or his yes to the drafted set once (AW-411, D-193) | Battle of Wits fixes | Unchanged and his. The finale uses his bank, or the drafted set with his one-time yes. | F |
| 3.5 | #658 Founder picks the sound-effect takes (ElevenLabs flow "Nightcap mini-game SFX samples"), then one batch | Sound and voice, step 4 | Unchanged and his. Then one batch. | F, then L2 |
| 3.6 | #634 Founder approves the van copy and the Vesper mini-game lines (drafts in #665) | Battle of Wits fixes; Vesper | They join the one script and go through the line-review skill first, so he sees them already checked. | F, after L2 review |
| 3.7 | #647, #613 The 8 briefing voice lines, after he confirms the voice route (AW-414, AW-400) | Sound and voice; The brief | The route is set by #698: he reads, Voice Changer converts. The 8 lines become the voiced page one of the brief. | F, then L2 |
| 3.8 | #609 Is Steady Hands acceptable as round 3's stand-in for the lock race (D-185)? Founder question | Mini-games: the lineup | Answered (D-204): Battle of Wits goes last; port all the drafts for a comparison play; organise for a world-class experience. Steady Hands and the ported lock race compete for the lock-race slot. | Answered; L3 |

## 4. Founder decisions raised by the report card

| # | #700 line | Section | How the design handles it | Layer |
|---|---|---|---|---|
| 4.1 | Invite friends after the fixes plus one more rehearsal (recommended) | What needs your yes | Answered: "After one rehearsal (Recommended)" (D-205). | Answered; O |
| 4.2 | Make the tutorial's practice case playable (#679) | Onboarding that plays | Answered with changes (D-200): his script kept, reads like a mini brief, skippable, teaching easier and faster. The design teaches through the phones and leaves the script on the TV. The mock-up shows it for his approval. | Answered; L4 |
| 4.3 | What players get when the culprit escapes (#632, #684) | The ending | Answered: "Short escape + awards (Recommended)" (D-201). | Answered; L4 |
| 4.4 | Battle of Wits help for the trailing player: keep it and say so (#565) | Battle of Wits fixes | Answered: "Keep it, Vesper says so (Recommended)" (D-202). | Answered; L3 |

## 5. The test itself (#673)

| # | #700 line | Section | How the design handles it | Layer |
|---|---|---|---|---|
| 5.1 | PR #674: the test plan gains the blind-comparison checks (jokes on the comedy rule, look matches voice, brief as a summary, one map, voice across the night, delivery, mini-game cohesion, whole-evening cohesion). Audio becomes required. | All | Each check now has a written target in this design: the comedy rule sheet for jokes, Vesper's look (his sheet, D-207), the one-page brief, the one-map manifest, the voiced-moments table, the headline beats and the tension curve for cohesion. PR #674 should point its checks at these sections once both merge. | O |
| 5.2 | PR #692: the report card merges | — | Not this design's to do. It is a separate docs PR for the orchestrator to merge. | O |
| 5.3 | The next rehearsal covers what this one could not: audio, real phones and the QR code, reading from 3 m, solvability, 3+ players, a mini-game tie, a second game, Cancel mini-game, `restart engine`, and the shared guide page matching the markdown | The ending: Play again; Build plan: after the layers | The build plan's rehearsal step lists each of these as required, plus the comparison play of current and ported mini-games (D-204, D-205). | O |

## 6. Housekeeping

| # | #700 line | Section | How the design handles it | Layer |
|---|---|---|---|---|
| 6.1 | #303 is in M7 on GitHub but missing from `docs/roadmap/index.json` | — | Added in this PR as AW-417 with a task record. | This PR |
| 6.2 | Roadmap task records for #677 to #699 (D-119), added in the design PR | — | Added in this PR as AW-418 to AW-439, one per issue (#692 is the report card itself), plus index entries. | This PR |
| 6.3 | HANDOVER entry after each merge | — | The orchestrator adds it when this PR and each layer PR merges. | O |

## 7. Persona gaps from the 15 December report card (added 16 December, not #700 lines)

The founder asked whether every persona in the report card (#692) is satisfied at the bar. These rows close the gaps found. They are not counted in the #700 row check below.

| # | Persona gap | Section | How the design handles it | Layer |
|---|---|---|---|---|
| 7.1 | P4: solvability not checked | Every persona, 1 | A game-agnostic fair-play check over the case file: a proof set per Last Call card, affordable with the 6 starting sleuths, no contradictions, the shared board alone not enough, every clue reachable. A failing case does not run. | AW-441 |
| 7.2 | P8, P9: economy unmodelled, finale prize snowballs | Every persona, 2 | Tip-offs for whoever has won the fewest prize sleuths, at the round 2, round 3 and sweep cards. A bounded spread. A simulation tunes the numbers until the mini-game leader wins the case less than half the time. | AW-442, then L3b |
| 7.3 | P14, P3: passengers during scenes | Every persona, 3 | No phone idle for more than 20 s: a briefing pin, a revision view of the notebook during the explainer, grouped by person, place and source plus the player's own groups, never by Last Call card, your cards lighting up during the Truth, your closest call on an escape. | L4a, L4c |
| 7.4 | P27: taps that decide nothing | Every persona, 4 | Practice hunches feed the practice reveal. The briefing pin feeds the accused reveal (a consistency mark only) and, on a solved case only, an award. With the solution sealed, nothing says whether a pick was right (D-192). The builder lists every tap and what it changes. | L4a, L4c |
| 7.5 | P11, P13: no payoff for a loss | Every persona, 5 | A 35 s loss with Vesper's dressing-down, a title for the closest detective, and "Reopen case 1a" for tonight only (Continuity stays v1.1, D-051). | L4c, L2a (lines) |
| 7.6 | P21: nothing to show friends | Every persona, 6 | A case-file share card per player, with no answers on it. | L4c, L1 |
| 7.7 | P23: cost per night unknown | Every persona, 7 | Log every model call with tier, tokens, cache hits, latency and cost, and one cost line per evening. | L5b (AW-431, #690) |
| 7.8 | P18, P19: no plan to measure the design | Every persona, 8 | 11 measures with targets, split between the next rehearsal and the friend playtest. | O (next rehearsal) |

## After the friend playtest (from the 15 December handoff, not before unless the founder says)

| # | #700 line | How the design handles it |
|---|---|---|
| 7.1 | #609 Alibi Hour and the final race | **Moved before the playtest by the founder (D-204):** Alibi Hour is the round 2 game and the lock race competes for round 3. Layer L3. |
| 7.2 | #657 Gemini mini-game ports | **Moved before the playtest (D-204):** all four drafts are ported for the comparison play. MG-5 (Sudden Death) is still not delivered, so sudden death stays on today's game. Layer L3. |
| 7.3 | #644 CI wait time | Unchanged: after the playtest. |
| 7.4 | #625 routing eval hang | Unchanged: after the playtest. |
| 7.5 | #618 host guide text | Unchanged: after the playtest. The orchestrator updates the guide for the new flow (practice skip, Play again) after L4 merges, because the guide must match the game. |

## Row count check

| #700 part | Lines in #700 | Rows here |
|---|---|---|
| 1 | 8 | 8 |
| 2 | 20 | 20 |
| 3 | 8 | 8 |
| 4 | 4 | 4 |
| 5 | 3 | 3 |
| 6 | 3 | 3 |
| After the playtest | 5 | 5 |
| **Total** | **51** | **51** |
