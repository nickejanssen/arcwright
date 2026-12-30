---
id: productroadmap.design.fun-redesign-market-and-trends
namespace: product-roadmap
title: Nightcap Market and Trends Evaluation (fun redesign input)
owner: Nico Janssen
status: draft
review_by: "2027-01-22"
sensitivity: internal
source: authored
tags: []
supersedes: []
---

# Nightcap Market and Trends Evaluation

> **Research as of 1 Dec 2026.** Market claims are time-sensitive.

> Current version: v1.2
> Last updated: 2026-12-29
> Status: Research input for the AW-390 fun gap session. A recommendation for the founder, not a decision.
> Canonical path: docs/design/fun-redesign/market-and-trends.md
> Relates to: issue #570 (AW-390, Make Case 1a Feel Like A Game)

## What This Document Is

The founder's first playtest of case 1a on 1 December 2026 found it did not feel like a game and fell below the Jackbox bar. He asked whether the product is worth finishing, who it competes with, and what it must be excellent at. This document answers with the game-trend evaluation method (comparables, lifecycle, hard gates, seven-part score) and a trend scan of party, social-deduction, mystery and couch games.

**Labels.** *Verified* means a page was opened or a search result from that page was read on 1 December 2026, with the link. *Verified (excerpt)* means only a search-result excerpt was read, so treat it as a lead. *Inferred* is my reasoning from verified facts. *Unverified* means I could not confirm it.

**Limits.** About twenty web searches and eight page reads, one afternoon. Nothing was bought, installed, signed up for or played. I did not play any competitor, so every claim about how a game feels comes from reviews. I did not open `nightcap/cases/`. Where I could not find a sales or player number, I say so rather than estimate.

## 1. Verdict (a recommendation for the founder, not a decision)

**Recommendation: NARROW. Keep Nightcap, but stop trying to be a deep detective game and a party game at once. Make the first product a fast, loud, host-led TV-and-phones party game whose every round advances one visible murder story.** I score the current build 18 of 35, the bottom of the pivot band (18 to 23) in the evaluation method; the narrowed version scores 23, one point short of a go, see section 8. I would not drop it.

Reasons:

1. **The category is alive and the room-with-phones format is now mainstream.** Netflix put party games on TVs with phones as controllers in October 2025, including a murder game, and by July 2026 lists eight party titles including a Jackbox bundle. Jackbox shipped Party Pack 12 in October 2026. (Verified, section 3.)
2. **The wedge is real but narrow.** I found no product that gives a living room one fixed, fair murder story directed by a host who reacts to the players, with phones for private information. Netflix's Dead Man's Party is the nearest and it is a ten-minute social-deduction round, not a story. (Verified for the neighbour; the absence is inferred.)
3. **Your own playtest names the actual problem, and it is not the market.** Reviews of the best competitors praise speed, a strong host voice and instant onboarding. Case 1a failed on exactly those. That is fixable by design, which is what AW-390 is for.
4. **The biggest danger is the free competitor.** Dead Man's Party is included in a Netflix subscription at no extra charge (verified). A murder-flavoured party game can no longer win on theme alone.
5. **Creator fit is the weakest score.** A solo founder with limited art and audio resources is competing on presentation against studios. Narrowing, plus open-source assets and a strong host, is the cheapest way through. Continuing as is (wide, deep, art-heavy) is the path I would stop.

**What would change this recommendation.** If a re-play after the redesign still does not make two real players laugh or argue within the first ten minutes, narrowing has not worked and the evaluation should be rerun (section 9, kill switch).

## 2. Core Loop

**Input:** players on phones answer and act in short, host-explained mini-games. **Action:** results hand out clues, advantage and sabotage tied to one authored murder. **Feedback:** the TV and host stage each result as a story beat. **Goal:** be the player who names the killer, with the truth fixed in advance so it is fair. **Fail state:** a wrong accusation, or losing the race to a rival (GDD and issue #570; the exact rules sit in `docs/gdd/nightcap/01-authoritative-gdd/`). (Verified in repo.)

## 3. Trend Fit

Lifecycle placement uses the method's four stages. Each line names the titles behind the claim, because one hit can look like a trend.

| Trend | Evidence | Stage | What it means for Nightcap |
| --- | --- | --- | --- |
| **TV plus phones party games from big platforms** | Netflix launched party games on TV in October 2025 (LEGO Party!, Pictionary, Boggle Party, Tetris Time Warp, Party Crashers) ([Netflix](https://www.netflix.com/tudum/articles/netflix-party-games-play-on-tv), verified; search excerpt on launch month, [Netflix newsroom](https://about.netflix.com/en/news/level-up-your-holidays-with-party-games-coming-to-netflix-on-tv)). By July 2026 the list includes Overcooked, Netflix Minigolf and The Jackbox Party Essentials (same Tudum page, verified). Phones scan a QR code to join (verified). | Rising | The format is validated and the players are trained. It also means a free, big-brand rival sits one tab away. |
| **Murder-mystery party games on TV** | Dead Man's Party: A Knives Out Game, 4 to 8 players, about ten minutes a round, by The Game Band, released around Christmas 2025, included with a Netflix plan ([What's on Netflix](https://www.whats-on-netflix.com/news/netflix-games/netflix-releases-its-knives-out-tie-in-game-just-in-time-for-christmas), verified). | Emerging | One licensed title, no sequels yet. The slot is open, but not empty. |
| **Social deduction** | Steam ran a Social Deduction Fest in July 2026; Goose Goose Duck is described as the largest title ([search excerpt, WASDLAND](https://www.wasdland.com/games/social-deduction/), verified (excerpt)). New entries in 2025 and 2026 include Forest of Deceit (4 to 8, Jackbox-style) and Republic of Jungle (free, werewolf-style) ([Game Developer](https://www.gamedeveloper.com/press-release/jackbox-esque-social-deduction-game-forest-of-deceit-releases-today-on-steam-and-consoles); [Game*Spark](https://www.gamespark.jp/article/2025/11/25/159849.html), both verified (excerpt)). Among Us on Steam: about 8,600 average players over 30 days in August 2026 against a 447,476 peak in September 2020 ([Steam Charts via search](https://steamcharts.com/app/3168600), verified (excerpt); other sources vary). | Peaking to saturated | Hidden-role play is crowded and Among Us has decayed from its peak. Nightcap should use secrecy as a spice, not be a social-deduction clone. |
| **Jackbox as the benchmark** | Party Pack 11 (late 2025) and 12 (15 October 2026, $29.99) both shipped on schedule. Pack 12: OpenCritic top-critic average 75 and 63 percent recommend; Steam 77 percent from 82 reviews ([OpenCritic](https://opencritic.com/game/21509/the-jackbox-party-pack-12), [Raijin](https://raijin.gg/app/4199960/The_Jackbox_Party_Pack_12), verified (excerpt)). Trivia Murder Party 3 is a standalone early-access release, Steam score Mixed from 134 reviews ([TheSixthAxis, 22 Sept 2026](https://www.thesixthaxis.com/?p=476606), read; the Steam score is from a search excerpt). | Peaking, durable | The established leader is shipping at a steady rate with uneven reception. The bar is high but beatable on one dimension: a story. |
| **Mystery as a mass-market hobby** | The murder-mystery game market is estimated at US$1.36 billion (2025) in one report and $2.02 billion in another, so the size is unsettled ([search excerpts, Coherent / Business Research Company](https://www.thebusinessresearchcompany.com/report/murder-mystery-games-global-market-report)). Hunt A Killer was bought by Relatable in February 2024 ([Hunt A Killer](https://www.huntakiller.com/our-story), verified (excerpt)). A retailer cites the true-crime podcast boom as a driver ([inkl](https://inkl.com/news/dead-good-gifts-true-crime-games-are-a-hit-amid-podcast-boom), verified (excerpt)). | Rising, unquantified | Real appetite, no reliable numbers. Do not put market-size figures in an investor deck from these. |
| **Solo daily deduction (Murdle)** | I found only web-traffic estimates for murdle.com (about 593 thousand visits in September 2025, [Semrush via search](https://nl.semrush.com/website/murdle.com/overview), verified (excerpt)). Sales, awards and licensing: **unverified**, not found. | Unknown | Confirms the founder's inspiration but gives no number to build on. Solo stays out of scope. |
| **Couch co-op for two** | The Jackbox Pack 12 review says two people can start but cannot play most of its games ([Pixeltwelve](https://pixeltwelve.com/articles/the-jackbox-party-pack-12-review), verified (excerpt)). | Gap | Jackbox is weakest at two players. Nightcap's floor of two is a differentiator if it is actually good at two. |
| **Phone-controller platforms** | AirConsole claims over 16 million players and has a murder-mystery page; named titles and any hit were not found ([AirConsole](https://corp.airconsole.com/), [mystery page](https://www.airconsole.com/games/mystery-party-games), verified (excerpt)). A Hacker News post says it has been acquired by a car-software company, which I could not confirm; its own site describes a BMW in-car partnership. | Stagnant (inferred) | Not a threat or a channel I can recommend on this evidence. |

## 4. Competitors

**Closest rival on sale.** Mordsteam already sells a competitive murder mystery for a group of friends, each playing detective on their own phone (vendor pages read 29 December 2026, not played).

| Product | Maker, date | Format | Where it beats Nightcap today | Where Nightcap can win | Source and label |
| --- | --- | --- | --- | --- | --- |
| **Weapons Drawn** (Jackbox Party Pack 8) | Jackbox Games, 2021 | 4 to 8 players, drawing plus murder | Instant phone join, mature onboarding | Story is one shared mystery, not drawings with a theme | [Jackbox](https://jackboxgames.com/weapons-drawn), [Shacknews](https://shacknews.com/article/127087/the-jackbox-party-pack-8-review-eight-is-enough), verified (excerpt) |
| **Trivia Murder Party 1, 2, 3** | Jackbox Games, 2017 to 2026 | Trivia, elimination, killer host | Pacing, tone, host voice, momentum (inferred from reviews) | Stakes tied to a plot, not to a score | [TheSixthAxis](https://www.thesixthaxis.com/?p=476606), verified |
| **Jackbox Party Pack 11 and 12** | Jackbox Games, Oct 2025 and Oct 2026 | Ten games across two packs | Breadth, brand, trust, price $29.99 | A single continuing story that a pack of unrelated games cannot give | [OpenCritic](https://opencritic.com/game/21509/the-jackbox-party-pack-12), [Gaming Age](https://gaming-age.com/2025/11/the-jackbox-party-pack-11-review-for-pc-xbox-playstation-nintendo/amp), verified (excerpt) |
| **Dead Man's Party: A Knives Out Game** | The Game Band for Netflix, Dec 2025 | 4 to 8, social deduction, about 10 minutes | Free with Netflix, licensed IP, short sessions | Depth: a case that lasts an evening and changes with the group | [What's on Netflix](https://www.whats-on-netflix.com/news/netflix-games/netflix-releases-its-knives-out-tie-in-game-just-in-time-for-christmas), verified |
| **Party Crashers: Fool Your Friends** | Netflix (Next Games), Oct 2025 | 3 to 6, bluffing | Free with Netflix, simple rules | Same as above | [Netflix](https://help.netflix.com/en/node/486021420610148), verified (excerpt) |
| **Among Us** | Innersloth, 2018 | Online and local social deduction | Brand, size, free-to-play play | No always-online dependence; a story, not only a game of lies | [Steam Charts via search](https://steamcharts.com/app/3168600), verified (excerpt) |
| **Blood on the Clocktower** | The Pandemonium Institute, 2022 | Social deduction with a human storyteller, plus an official web app | A human storyteller is the best "host" there is; deep community | Nightcap replaces the storyteller so nobody has to learn the role | [Wikipedia](https://en.wikipedia.org/wiki/Blood_on_the_Clocktower), [Meeple Mountain](https://www.meeplemountain.com/reviews/blood-on-the-clocktower/), verified (excerpt); user numbers unverified |
| **Hunt A Killer** | Relatable (acquired Feb 2024) | Physical subscription boxes, six episodes per season | Real objects, a season-long hook | Needs no boxes, no postage, replay | [Hunt A Killer](https://www.huntakiller.com/our-story), verified (excerpt) |
| **Mysterium** | Libellud, 2015; digital version on Steam, Mostly Positive (526) | Co-op deduction with a silent ghost | Art and atmosphere | A host that talks and reacts | [Tabletop Gaming](https://tabletopgaming.co.uk/reviews/mysterium-review), [GamesRadar](https://www.gamesradar.com/games/board-games/mysterium-review), verified (excerpt) |
| **Murdle** | G.T. Karber, around 2022 | Solo logic puzzles | Pure deduction without noise | Group, voice, spectacle | More than a million English-language copies in the first year, per the author's own law firm ([Loeb](https://www.loeb.com/en/newsevents/news/2024/11/loeb-represents-g-t-karber-in-sale-of-television-adaptation-rights-of-murdle-to-legendary-television), added 29 December 2026) |
| **Culprit** | Needler Digital Ltd, 2026 | Up to six, own phones, AI plays the suspects; one mode is a race in the same room | Free, and a new case in about two minutes | A hosted TV show, mini-games and a hand-written story | [playculprit.com](https://www.playculprit.com/), vendor page read 28 December 2026, not played. Added 29 December 2026 |
| **Mordsteam** | Mordsteam, seen 2026 | Friends version: 4 to 8 on their own phones, everyone for themselves, first to catch the culprit. Team and solo versions too | Closest to Nightcap's competitive detective race. On sale now from $33 a group ($9.99 solo, EUR 89 to 149 a team), uses the players' names, needs no game master | A hosted TV show, mini-games and a hand-written story. Being a race where everyone is the detective is no longer unique | [mordsteam.com](https://mordsteam.com/en/), [friends page](https://mordsteam.com/en/friends.html), vendor pages read 29 December 2026, not played; no TV screen or continuing group memory mentioned. AI suspect questioning is only in the dearer version |
| **Twenty** | twentyroll.com, seen 2026 | 2 to 12 players, AI game master for party games, storylines that carry on for the same group | $3.99 a night, group memory already on sale | An authored mystery with a fixed truth | [twentyroll.com](https://twentyroll.com/ai-game-master), vendor page read 29 December 2026, not played |
| **The Roottrees are Dead** and **The Past Within** | Evil Trout, 2025; Rusty Lake, 2022 | Story detective games on Steam: one player, and a pair who each need a copy | Proven demand for detective stories below group size: 100,000 copies by July 2025, and a million by November 2023, both as announced | A group evening | [Steam announcement](https://steamcommunity.com/app/2754380/eventcomments/597405723930927227/), [GameDiscoverCo](https://newsletter.gamediscover.co/p/how-rusty-lakes-immersive-puzzle?open=false), read 29 December 2026 |
| **AI murder mysteries** (Perdify, Auferet, DetectivesGame) | Small studios | Solo chat with AI suspects | Instant to try | Fixed truth, group in a room (per the Nov 2026 comparison) | [docs/product/2026-11-15-competitor-and-prior-art.md](../../product/2026-11-15-competitor-and-prior-art.md) section 2, repo (search excerpts only there) |

The 15 November comparison covers the engine-level neighbours (Hidden Door, TableForge and others). This page covers the games a player would choose between on a Friday night.

## 5. What Players and Critics Praise and Complain About

All of this is from critic reviews and listing pages, not from interviews or Reddit threads, which I did not reach. Treat counts as unknown.

**Praise (and which games earn it)**

- **A strong, theatrical host.** Trivia Murder Party 3's narrator and schlock-horror tone are called a highlight; the "formula" is "still such a good formula" with lead changes ([TheSixthAxis](https://www.thesixthaxis.com/?p=476606), verified).
- **Swings.** Lead changes late in a round keep everyone in it (same review, verified).
- **Freshness inside a familiar frame.** Pack 12's MegaPals and Hyperface are praised for feeling new ([Gaming Trend](https://gamingtrend.com/reviews/the-jackbox-party-pack-12-review/), verified).
- **Murder as a theme works in a drawing game.** Inverse said the murder-mystery theming mixes well with Jackbox mechanics ([Inverse](https://inverse.com/gaming/jackbox-party-pack-8-weapons-drawn-review-better-than-among-us/amp), verified (excerpt)).
- **Anybody can join fast.** Scan a code, play. Netflix and Jackbox both depend on it ([Netflix](https://www.netflix.com/tudum/articles/netflix-party-games-play-on-tv), verified).

**Complaints (and which games get them)**

- **Rules that are unclear or slow to explain.** Weapons Drawn was ranked last in one Pack 8 list for pacing, rule clarity, length and drawing skill; another said the rules are confusing for beginners ([Shacknews](https://shacknews.com/article/127087/the-jackbox-party-pack-8-review-eight-is-enough), [PC Gamer excerpt](https://pcgamer.com/40-games-later-im-amazed-jackbox-party-packs-are-still-this-good), verified (excerpt)). This is exactly the "no understanding of what to do" complaint from case 1a.
- **Lost track of who is winning.** Nintendo World Report on Weapons Drawn: hard to see progress or who is ahead ([search excerpt](https://www.nintendoworldreport.com/review/58721), verified (excerpt)).
- **Dragging.** Legends of Trivia in Pack 11 was called too long for a party trivia game and shallow ([Gaming Age](https://gaming-age.com/2025/11/the-jackbox-party-pack-11-review-for-pc-xbox-playstation-nintendo/amp), verified (excerpt)).
- **Not new enough.** Reviewers said Suspectives resembled Fakin' It and Doominate resembled Quiplash (same source, verified (excerpt)). Pack 12 games were called close to Talking Points and Quiplash ([Gaming Trend](https://gamingtrend.com/reviews/the-jackbox-party-pack-12-review/), verified).
- **Poor with two players.** Pack 12 two-player note above ([Pixeltwelve](https://pixeltwelve.com/articles/the-jackbox-party-pack-12-review), verified (excerpt)).
- **Technical roughness at launch.** TMP3 early access: heavier CPU use, scene changes and phone connection lag, narrator not reading questions (TheSixthAxis, verified).
- **A game that depends on its host.** Blood on the Clocktower play "can suffer or soar depending on the strength of the storyteller" (search excerpt of Meeple Mountain and others, verified (excerpt)). Mysterium's silent ghost is a common annoyance (Tabletop Gaming and PocketGamer, verified (excerpt)). Both support the case for an automated host that is always good.
- **Weak writing.** Common Sense Media flagged typos and poor writing in the Mysterium app ([Common Sense Media](https://www.commonsensemedia.org/app-reviews/mysterium-the-board-game), verified (excerpt)). This is the same family of complaint as "AI slop".

**What I could not find.** No hands-on review of Dead Man's Party or Party Crashers from a critic; no Reddit or Steam-discussion sampling; no sales data for any title except the Pack 12 Steam score. Reception of Netflix's party games is therefore unknown to me. (Unverified.)

## 6. Nightcap's Wedge

**The wedge, in one sentence: a murder story that a whole room plays together and that stays one story from the first clue to the reveal, run by a host who talks back.** Inferred from sections 3 to 5 and the 15 November comparison:

| What the neighbours do | What none of them does (as far as I found) | Nightcap's claim |
| --- | --- | --- |
| Jackbox: unrelated games in a pack | One arc across the evening | A single case with a fixed truth that every round moves forward |
| Dead Man's Party: ten-minute social deduction | A long, authored mystery with real deduction | A fair puzzle that can be solved by reasoning, not only lying |
| Hunt A Killer: a season in a box | A mystery without objects, shipping or setup | Digital, replayable, new case each night |
| Blood on the Clocktower: human storyteller | A storyteller that never needs to be learned | Vesper as an always-ready host |
| Solo AI mysteries | The social room | Phones as private secrets in a shared room |

**Honest caveats.** (1) "Nobody does it" is either a gap or a warning; only a played session can say which. (2) Netflix has the distribution, the IP and a price of zero, and could add a long-form mystery. (3) The wedge is only worth anything if the first ten minutes are fun on their own, which today they are not.

## 7. The Five Things Nightcap Must Be Excellent At

These are what the evidence says decide a party game, ordered by how much the 1 December playtest suggests they are failing.

1. **A first minute that needs no explanation.** Scan, join, understand what to do next in one sentence from the host. Weapons Drawn lost reviewers on exactly this (section 5). Test: someone who has never seen the game can play round one without asking a question.
2. **A host with a voice that carries the story.** Vesper is the product. Trivia Murder Party's narrator is praised as its high point. The 468 written lines need to be heard, timed and reacted to, not displayed (the audit's finding F9, verified in repo). Test: the host line produces a laugh or a groan within the first two minutes.
3. **Pacing like a show, not a queue of timers.** Short rounds, visible scoreboard, big swings, no dead air. Complaints about dragging and unseen progress recur across Jackbox titles (section 5). Test: no round over three minutes; the room can say who is winning at any moment.
4. **One story that visibly advances every round.** The playtest's "where is the story unfolding?" is the wedge itself. Every mini-game result must change something the room can see about the murder. Test: after each round a player can say what they now know that they did not before.
5. **A presentation that looks authored, not generated.** The founder's "AI slop" finding, plus the writing complaints in section 5, say taste is part of the product. Open-source packs, a tight art direction, and human-edited lines are the cheap route (issue #570). Test: a muted 15-second clip of the TV looks like a game someone would stop scrolling for.

Two things I would explicitly put second: depth of deduction and the engine's knowledge-graph rigour. They matter for the wedge but only after the five above work. (Inferred.)

## 8. Scorecard (evaluation method, 7 criteria out of 5)

Rubric anchors: take the lower score unless there is evidence for the higher.

| Criterion | Current build | Narrowed | Reason (evidence) |
| --- | --- | --- | --- |
| Simplicity (build effort for this creator) | 2 | 3 | Phones, TV, room codes, server and a mini-game runner exist but nothing is deployed and there is no art or sound (audit F2, issue #570). Narrowing to one case and fewer mini-games cuts scope. |
| Content cost (the 100th case) | 2 | 3 | Each case is hand-authored with a fixed truth; the engine checks fairness but writing and staging are manual. Reusable beats and line libraries help. |
| Virality | 2 | 3 | The shareable moment is the reveal; today it has no visuals or audio. A staged reveal is a clip. |
| Monetization | 3 | 3 | Case packs and sessions are a natural unit, but Netflix is free and Jackbox is $29.99 a pack, so the ceiling is capped. Pricing is undecided. (Inferred.) |
| Competition gap | 3 | 4 | Several competitors, clear complaints about rule clarity and pacing, and no long-form story rival found (sections 4 to 6). |
| Trend timing | 4 | 4 | TV-and-phone party and murder-party titles are emerging to rising (section 3). Window is open for months, not years. |
| Creator fit | 2 | 3 | One founder, limited creative assets, 10 to 15 hours a week (audit section 2); fit improves with open-source assets and a clear host-led format. |
| **Total (of 35)** | **18** | **23** | Current is in the pivot band, so narrow. The narrowed total is one point short of the go threshold of 24 and counts only if the first-minute and pacing tests pass. Treat as a hypothesis. |

Both columns are judgement calls from the evidence cited, not measurements. The rubric says to take the lower score when unsure, so I did.

**Hard gates.** Third-party IP: pass (original story). Budget and skills: borderline; art and audio are the risk, handled by the asset plan in issue #570. Build time against the trend window: pass if the redesign stays within months. Saturated with no visible twist: pass only if the wedge in section 6 shows on screen; it does not yet. **Distance to a shippable first session** (as the method asks): not estimable by me; the build exists but fails the fun bar, so treat it as weeks of redesign, not days. (Inferred.) **Reusable parts:** the engine, knowledge graph, room join, host line libraries and art direction document carry over in full. Sunk cost is not a reason to keep any of it, and I am not recommending that.

## 9. Risks

| Risk | Why it matters | Evidence | Mitigation to consider |
| --- | --- | --- | --- |
| **A free, big-brand rival adds a long-form mystery** | Netflix already distributes murder-party games at no extra cost | Dead Man's Party (verified) | Win on depth and host quality; do not compete on price or IP |
| **The wedge is unfun** | Players may not want a story at a party; trivia plus murder already works | Jackbox's reception is uneven when it stretches (section 5) | Test with strangers early; kill switch below |
| **Presentation cost** | Art, sound and animation are the visible gap | Issue #570: no assets in the repo | Open-source packs first, human-edited lines, a tight style guide |
| **Two-player quality** | The floor of two is a promise Jackbox breaks | Pixeltwelve (verified (excerpt)) | Design and playtest two-player first, not as a degraded four |
| **Session length** | Netflix's rounds last about ten minutes; a case that runs an evening can feel like homework | Dead Man's Party (verified) | Short rounds, an early payoff, and a clear stop point |
| **Over-building the engine** | Platform ambition can starve the game | Audit F17, F18 and F24 | Hold scope to one experience until it is fun |
| **Name and trademark conflict** | Unresolved Nightcap name conflicts | Audit F31 (repo) | Counsel before any public launch |
| **Market-size claims are shaky** | Two reports disagree by about 50 percent | Section 3 | Do not quote them |
| **My evidence is thin on players** | No community sampling, no sales numbers, nothing played | Section 5 limits | Founder plays Dead Man's Party and one Jackbox game for twenty minutes each (the audit's AW-323 step) and notes where each loses the room |

**Kill switch (hand-off to metrics).** I propose, for the founder to accept or change: after the redesign, run the case with at least three groups of two to four people who have not seen it. Stop and re-evaluate if fewer than two of three groups (a) reach the reveal, (b) can name what the story gave them after each round, and (c) say they would play another case. These thresholds are my proposal, not sourced benchmarks. (Inferred.)

## 10. Assumptions and Unknowns

- Nothing here was played. Fun claims are from reviews.
- I read the founder's quoted issue text and the repo; I did not read the cases, as instructed.
- Sales, player counts and review totals were mostly unavailable. Pack 12's 82 Steam reviews and the 134 TMP3 reviews are small samples.
- Dates in this scan are as reported in search results on 1 December 2026; some pages were excerpts only.
- Netflix's party titles, Jackbox's standalone entries and AirConsole's catalogue change monthly; re-check before relying on a row.

## What to Do Next

1. Founder: read sections 1 and 7 and tell me which of the five you would reorder. That is the direction approval for the fun gap session, not an approval of anything in the build.
2. Founder: twenty minutes each on Dead Man's Party and a Jackbox murder game, with a note on where the room wakes up and where it drifts (repo owner AW-323).
3. Orchestrator: feed the five items and the section 5 complaints into the fun-bar criteria from the benchmarks pull request.
4. Re-run this evaluation after the redesign storyboard, with the founder's own play notes.
