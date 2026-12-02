---
id: nightcap.design.fun-redesign.interrogation-patterns
namespace: nightcap
title: "Interrogation Patterns Research and Options for Nightcap"
owner: Nico Janssen
status: draft
review_by: "2027-02-02"
sensitivity: internal
source: authored
x-scope-evidence: D-090, D-091
tags: [case-1a, interrogation, research, aw-390]
supersedes: []
---

# Interrogation Patterns Research and Options for Nightcap

> Status: draft, 2026-12-02. Research for AW-390 (issue #570). Nothing here is approved or built. The recommendation is a proposal for the founder.
> Canonical path: docs/design/fun-redesign/interrogation-patterns.md

## Bottom line

Interrogation is fun when the player catches a lie by showing something they found, and the suspect visibly reacts. It goes wrong when the player has to guess what the designer wants, or when the suspect can say anything. Both failures show up in the games below. I propose the engine decides every outcome and an AI only words the line (Option B). That keeps D-090 intact and avoids the failure the LLM games suffer.

Labels used: **verified** (a source I read, linked), **inferred** (my reading of verified facts), **unverified** (a lead I could not confirm). Most player complaints below come from forum posts and reviews, so they show what some players felt, not how many. Several sources reached me through a search summary, not a full read; those are marked "search summary".

## Teardown per game

### L.A. Noire (2011)
- **Loop.** Per question you pick Truth, Doubt or Lie, and Lie needs evidence. Verified: the options were first tested as Coax, Force and Accuse, and the remaster renamed them ([Edge retrospective, search summary](https://www.pressreader.com/australia/edge/20200813/283918820184538); [Wikipedia](https://en.wikipedia.org/wiki/L.A._Noire)).
- **What works.** Reading a face for a tell is a strong idea, and reviews praised the interrogations overall (search summary).
- **What went wrong.** Verified as player complaints, not measurements: the game never signals which answer it wants, so players guess the designers' intent ([GameFAQs](https://gamefaqs.gamespot.com/boards/988983-la-noire/59785911)); Doubt often triggers an angry accusation ([Steam thread](https://steamcommunity.com/app/110800/discussions/0/626329186910360732/)); faces and words disagree ([ResetEra](https://www.resetera.com/threads/counter-intuitive-and-impractical-game-design-elements-a-long-rant-about-la-noire-and-its-interrogation-system.791241/)).
- **Lesson.** Ambiguous verbs plus subtle tells make players distrust the system. A catch must be legible on a TV across a room (inferred).

### Ace Attorney
- **Loop.** A witness gives a testimony, one statement per line. You press a line for more, or present evidence that contradicts it. A wrong present costs a penalty. Verified ([StrategyWiki](https://strategywiki.org/wiki/Phoenix_Wright:_Ace_Attorney/Gameplay)).
- **What works.** The payoff is the catch: you show the item, the witness cracks. The evidence is on screen and the target is one line of text (inferred).
- **What went wrong.** The series added hint coins and a Consult button after repeated failures, which shows trial and error was a real risk (verified, same wiki page and its search summary). One fan says pressing sometimes needs leaps of logic ([GameFAQs](https://gamefaqs.gamespot.com/boards/925589-phoenix-wright-ace-attorney/49736198?page=8)); that is one forum voice.
- **Lesson.** Pick-a-line plus present-an-item is the cleanest catch mechanic. Pair it with a rescue for stuck players.

### Her Story (2015)
- **Loop.** A police database of interview clips. You type keywords and watch the clips that match. Verified ([Wikipedia](https://en.wikipedia.org/wiki/Her_Story_(video_game))).
- **What works.** The player does the deduction by connecting clips. A cap on results per search keeps it from being a dump (search summary of [Emily Short](https://emshort.blog/2015/06/24/her-story-sam-barlow/)).
- **What went wrong.** Progress depends on guessing the next word, and some reviewers found the search arbitrary or the script contorted to hold searchable words (reviewer opinion, [Cubed3](https://www.cubed3.com/games/reviews/pc/her-story)).
- **Lesson.** Free-text input is the "guess the designer's keyword" failure. It also does not work for a group around a TV (inferred).

### Return of the Obra Dinn (2018)
- **Loop.** No dialogue to interrogate. You study frozen death scenes and fill in who each person was and how they died. The game confirms fates only in groups of three. Verified ([TV Tropes](https://tvtropes.org/pmwiki/pmwiki.php/VideoGame/ReturnOfTheObraDinn), [The Register](https://www.theregister.com/offbeat/2019/09/27/lucas-pope-indie-games-visionary-makes-pen-pushing-feel-like-an-exciting-career-choice/1301050)).
- **What works.** Confirming in threes blocks brute-force guessing and makes a right answer feel earned (players say so in a [Steam discussion](https://steamcommunity.com/app/653530/discussions/0/1741104717711187168); I found no designer interview on the reason, so that is inferred).
- **What went wrong.** Nothing in what I found. The cost is that it is slow and solitary (inferred).
- **Lesson.** Deduction from physical observation is strong, and it fits Nightcap's own rule that the game presents observations and the player owns the implications. It is the model for the finding a player later shows a suspect.

### Disco Elysium (2019)
- **Loop.** Dialogue where inner voices (skills) interject and dice-style checks gate lines. Verified ([Slant](https://www.slantmagazine.com/games/disco-elysium-review/), [Wikipedia](https://en.wikipedia.org/wiki/Disco_Elysium)).
- **What works.** Failing a check often opens a new path instead of a dead end (reviewer opinion).
- **What went wrong.** Reviewers and players note chance-based checks, and quest-gating checks with no alternative path ([Gamers.wiki](https://gamers.wiki/en/games/disco-elysium/review), opinion). The voices also lengthen scenes.
- **Lesson.** Do not gate the catch on a dice roll. The wall of text is fine solo and wrong on a shared TV (inferred).

### Danganronpa (2010 onward)
- **Loop.** Non-Stop Debate: characters talk, you fire a Truth Bullet (an evidence item) at the line it contradicts. Verified ([GameFAQs review](https://gamefaqs.gamespot.com/switch/559188-danganronpa-2x2/reviews/171766)).
- **What works.** Players like using their own evidence to break the other characters' assumptions (reviewer opinion). It is the same catch shape as Ace Attorney, with action pacing.
- **What went wrong.** Unclear feedback about which phrase to shoot and with which bullet, and filler mini-games that hurt pacing from the second game ([GameFAQs](https://gamefaqs.gamespot.com/switch/559188-danganronpa-2x2/reviews/171766), [NeoGAF thread](https://www.neogaf.com/threads/would-you-enjoy-the-dangan-ronpa-games-more-if-they-didnt-have-minigames.910415/); opinion).
- **Lesson.** Make the target and the item both obvious. Do not pad the catch with unrelated tricks.

### Shadows of Doubt (2023, early access)
- **Loop.** Walk up to any citizen and ask where they were and who they saw. Verified ([developer devblog](https://colepowered.com/shadows-of-doubt-devblog-10-gameplay-loop/)).
- **What works.** Systemic questioning of every citizen from a simulated world (devblog and a 2023 review in the search summary).
- **What went wrong.** A 2023 forum post says it could not yet present evidence to get a specific reaction ([Something Awful thread](https://forums.somethingawful.com/showthread.php?threadid=4030805&pagenumber=1)). Unverified: whether this was added later. I found no source on its current interrogation.
- **Lesson.** Systemic knowledge alone is not a payoff. The reaction to shown evidence is what is missing (inferred).

### Vaudeville (2025, LLM suspects)
- **Loop.** Free-typed or spoken interrogation of suspects driven by an LLM. Verified ([Game8](https://game8.co/articles/reviews/vaudeville-review), [Drastik Measure](https://www.thedrastikmeasure.com/2026/02/25/vaudeville-pc-review/)).
- **What works.** Some players loved the freedom to talk ([Steam review](https://steamcommunity.com/profiles/76561197986185208/recommended/2240920/)).
- **What went wrong.** Game8 rated the interrogation 3 out of 10. One reviewer said four hours yielded no sensible information, and a Steam reviewer said suspects do not respond properly when you are close to the answer. All are reviews, so opinion, not measurement.
- **Lesson.** Free text with an unconstrained model gives unreliable answers and a vague sense of progress. The cause is inferred from the reviews and the paper below.

### Research testbed: The Interrogation of Adrian Gale (arXiv preprint)
- **What it is.** A playable test of LLM suspects with an authored tree of clue nodes (reveal state, prerequisites, contradictions): one model picks the clue, one speaks, one checks the line carried the clue. 33 participants, within-subjects. Verified ([arXiv 2609.23043](https://arxiv.org/html/2609.23043v1), Rahmati and Zhao). It is a preprint with a small sample, and a search tool flagged the date as odd, so confirm before citing outside this repo.
- **Findings.** Hallucinations fell from 17.80% to 6.27% with the tree. 10 of 33 players got an early confession from the plain LLM, none from the tree. The tree version scored worse on clues appearing "out of nowhere" because reveals were forced. Failures listed: invented alibis, caving to bluffs, role-play exploits.
- **Lesson.** This is close to our knowledge graph rule. Constraining the model works, and the cost is some stiffness (the paper's own finding).

### Uncracked City (2026 Show HN, LLM suspects)
- **What it is.** Browser game: suspects lie, you place a clue against a statement, the lie cracks. The developer says conversation is guarded by each suspect's timeline and known facts. Verified only as a developer's comment in a [Hacker News thread](https://news.ycombinator.com/item?id=50358352). Unverified: how well it plays. I did not play it or find reviews.
- **Lesson.** Even a small indie landed on the same catch shape as Ace Attorney, with an LLM for the talk (inferred).

## Patterns that make interrogation fun on a TV with phones

1. **The catch is the payoff, not the question.** This is D-090, and the Ace Attorney and Danganronpa shape. Verified for those games; inferred for Nightcap.
2. **Show an item you found, at a line you picked.** Both parts visible, so nobody guesses (inferred from the games above).
3. **Pick from a short list, not a text box.** Avoids the Her Story and Vaudeville failures and suits phones (inferred).
4. **The room is the audience.** On the TV the squirm is a performance everyone sees, and the asker's phone holds the private reason. This matches the interactions engine's public answer plus private feedback split (verified in repo, below).
5. **A wrong item is cheap but visible.** A small cost, never a dead end (Ace Attorney penalty, Disco Elysium failing forward; inferred).
6. **A rescue for a stuck table.** Ace Attorney added hints for a reason (verified).
7. **Short lines.** One or two sentences per exchange, since four people wait on one TV (inferred).

## Failure modes to design against

| Failure | Seen in | Evidence |
|---|---|---|
| Guess the designer's keyword or verb | Her Story, L.A. Noire | Player and reviewer complaints |
| Unclear target or item | Danganronpa, L.A. Noire | Reviewer complaints |
| Walls of text | Disco Elysium (solo), chat UIs | Inferred for a shared TV |
| Suspect says anything | Vaudeville | Reviews; failure types listed in the testbed paper |
| Caves to a bluff, or confesses early | LLM-only testbed | Verified (10 of 33 players) |
| Forced reveal feels stiff | Tree-constrained testbed | Verified in the paper |
| Filler mini-games around the core | Danganronpa | Opinion |

## What the repo already has

- **Authored menus and public/private split.** `engine/interactions/` has authored option menus, never model-generated, with public answers and private feedback. Verified: [`interrogation-experience-review.md`](../authoring/interrogation-experience-review.md) and the module's file list.
- **Deterministic contradictions.** `engine/case/contradiction.py` compares typed anchors (time and place) and never reads prose. Verified in the file. So a catch is a state check, not an AI judgement.
- **Composition within knowledge state.** AW-283 composes answers and contradiction metadata within routing boundaries. Verified in the memo above; I did not re-read the code.
- **Rules.** The investigation GDD says the game shows observations, the player owns the implications, and a contradiction is stated only when the player performs an action that establishes it ([`02-investigation-deduction.md`](../../gdd/nightcap/01-authoritative-gdd/02-investigation-deduction.md)). The decision ledger says interrogation exposes character knowledge through authored interaction, and that the fiction may lie but the game must play fair ([`00-decision-ledger.md`](../../gdd/nightcap/00-governance/00-decision-ledger.md)).
- **D-090.** The catch and squirm must land as high-quality audio and animation and may not degrade to flat text (`docs/product/decisions-log.csv`).
- **Storyboard.** PR #593 shows pick-a-question with one free follow-up, three textures (deflector, catch, stonewall) and a catch made by showing a finding. I did not re-open the storyboard; I rely on the brief.

## Three options for Nightcap

In all three, the engine decides whether a shown item catches a claim (principle 2).

### Option A: Fully authored lines
Every question, answer, follow-up and squirm is written per case and per suspect, and the engine picks by state.
- **Engine support.** Nearly all of it: menus, gating by evidence, contradiction check, public and private events.
- **Cost.** Highest authoring cost per case, low replay variety, no runtime model cost.
- **Risk.** Content volume as cases scale, and it weakens the infinite-case differentiator named in D-090. No hallucination risk.
- **D-090 fit.** Strongest for the squirm: hand-staged and fully predictable.

### Option B: Authored structure, AI-composed wording inside the knowledge graph
The engine resolves who knows what, which texture applies (deflector, catch, stonewall) and whether the shown item catches the claim. A model then phrases one short line from that resolved state, in the character's voice. The player never types. Lines are checked against known facts before use, with an authored fallback line.
- **Engine support.** Most of it: menus, gating, anchor contradictions, knowledge queries, AW-283 composition. New work: texture selection per question, a line check with fallback, and squirm cue hints for audio and animation.
- **Cost.** Low per session on a small, cheap model tier (inferred; needs a measured estimate). Authoring shrinks to facts, textures and voice notes.
- **Risk.** Medium. A composed line could leak or invent a fact. Mitigated by composing only from resolved facts, as the testbed's tree did. Some stiffness is likely (the testbed reported it).
- **D-090 fit.** Good if the squirm is a library of authored performances (audio and animation) triggered by the engine, with the AI line as the spoken words only. If voice is generated per line, it risks the AI-slop speech D-090 warns about. Test in Rehearsal 1.

### Option C: Free-typed questions to an AI suspect, constrained by the knowledge graph
Players type or speak questions. A model picks the relevant fact and replies, as in Vaudeville and the testbed.
- **Engine support.** Knowledge queries and contradiction checks exist. Missing: matching free text to intent, anti-bluff and anti-exploit guards, phone text entry, and a way to show it on the TV.
- **Cost.** Highest runtime and build cost, and the most evals (safety, leaks).
- **Risk.** High. This is where Vaudeville's reviews went wrong, and the testbed still had 6.27% hallucinations with a tree. Four players typing at one TV is also awkward (inferred).
- **D-090 fit.** Weak. The catch becomes unpredictable, so the staged squirm cannot be guaranteed.

## Founder decision (D-170, 2 December 2026)

The founder accepted the recommendation below. The orchestrator restated it as: case 1a starts with fully authored lines; AI wording comes only after the first rehearsal shows the squirm lands; no free-typed questions in version 1. His words: "I like your recommendation." and, confirming that reading, "That's what I meant. Don't skimp on the research." Questions 1 and 2 below remain open.

## Recommendation (accepted as D-170)

Take **Option B**, built so it falls back to **Option A** per case. Ship the first playable with authored lines and add AI-composed wording only after Rehearsal 1 shows the squirm reads. Skip free text (C) for v1.

Why: it matches the three textures and show-a-finding catch in the storyboard, it keeps the engine deciding what happened, and it keeps the infinite-case differentiator D-090 names. Confidence is moderate. The evidence for the catch design is strong. The evidence that composed lines hold the quality bar is one preprint plus my inference.

Questions only the founder can answer, one at a time:
1. Is a fixed set of authored squirm performances per suspect acceptable, with AI writing only the words? I recommend yes.
2. Should a stuck table get a hint after repeated wrong items, as Ace Attorney does? I recommend yes, as a Vesper nudge.

## Follow-ups to record (D-119)

- Measure the cost of one composed line on the cheapest adequate tier.
- Rehearsal 1 check: does a table read the squirm and the catch without being told?
- Confirm the arXiv preprint's publication details before quoting it outside this repo.
