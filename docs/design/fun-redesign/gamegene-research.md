---
id: nightcap.design.fun-redesign.gamegene-research
namespace: nightcap
title: "GameGene Research for the Case 1a Fun Redesign"
owner: Nico Janssen
status: draft
review_by: "2027-02-02"
sensitivity: internal
source: authored
x-scope-evidence: D-167, D-168, D-169, D-170
tags: [case-1a, fun-gap, aw-390, aw-389, research, minigames, gamegene]
supersedes: []
---

# GameGene Research for the Case 1a Fun Redesign

> **Research input (3 Dec 2026).** Its proposals are partly overtaken by the AW-399 rebuild and D-177 to D-188.

> Current version: v0
> Last updated: 2026-12-02
> Status: Draft. Research only. Every "what this means" item is a proposal for the founder, not a decision. Nothing here is approved or built.
> Canonical path: docs/design/fun-redesign/gamegene-research.md
> Tasks: AW-390 (#570, make case 1a feel like a game), AW-389 (#565, make Battle of Wits fun)
> Companions: the case 1a storyboard (branch `claude/case-1a-storyboard`, `docs/design/fun-redesign/mocks/case-1a-storyboard.html`), the fun bar draft (branch `claude/fun-bar-draft`, `docs/conventions/fun-bar.md`), the mini-game library audit (branch `claude/minigame-plan`, separate session), and `docs/design/fun-redesign/interrogation-patterns.md` (D-170).

## Bottom line

GameGene holds makers' own words that speak directly to each thing that failed on 1 December. The ten findings that matter most for case 1a:

1. **The mini-game should move the story, not interrupt it.** Ghost Trick's director built puzzles that advance the story's mystery when solved, to avoid puzzles that kill interest. It Takes Two turned the couple's problems into the abilities you play with. (Verified.)
2. **Use a mechanic once, briefly, then move on.** It Takes Two spent most mechanics on a single level; a six-month fighting-game scene plays for one to two minutes, because repetition is why story games go unfinished. This backs D-167. (Verified.)
3. **Leave room to talk; do not keep players in permanent crisis.** Among Us cut its "always in crisis" ship because players had no time left to deduce and argue. That is the "timer after timer" failure, solved by removing pressure, not explaining it. (Verified.)
4. **Teach by playing, in very few words.** Sakurai ranks long rule text worst and a lifeless practice area second worst. Marvel Snap's lead counted every word in the first fifteen minutes after hearing that players do not read more than eight words on a screen. (Verified.)
5. **Weak quiz players must still be able to win, but not so easily that the quiz stops mattering.** Trivia Murder Party pairs the quiz with mini-games so trivia-weak players can win; one critic said its last-race comeback made the quiz before it feel pointless. (Verified, with a disputed reception.)
6. **Build for the people watching, not only the person acting.** Fall Guys' makers required every course to be fun to watch as well as to play. (Verified.)
7. **Controls must never be the luck.** Fall Guys made the jump always work and put the chaos in the landing (about 80 percent skill, 20 percent chaos). Slay the Spire showed enemy intent because random enemy turns felt like luck. (Verified.)
8. **A host voice wears out fast if lines repeat or run long.** Trivia Murder Party's host was called long-winded and hard to hear; a 2026 preview of its third game heard the same jokes several times within three games. Biomutant's narrator interjections thin out as play time grows. (Verified.)
9. **Deduction feels clever when the final answer is a judged act built from your own reasoning.** Obra Dinn confirms only three correct fates at once; Golden Idol checks a written account and only says "two or fewer wrong"; Kamaitachi no Yoru made you type the culprit's name to stop guessing from a list. (Verified.)
10. **A strong, cheap, consistent look beats generic polish.** Obra Dinn chose one-bit 3D partly because a solo maker could not do polished 3D; Kamaitachi put blue silhouettes over photographs; Persona treats its menus as the star of the screen. (Verified.)

The biggest proposed storyboard changes (section 4): turn the investigation countdown into a soft limit ended by looks or a ready vote; cut the how-to text to eight words a panel; let Alibi Hour players write at the same time and reveal one by one; give Lock Picking a risk-and-return choice; make the Last Call theory a fill-in account; and give Vesper a no-repeat rule with fewer interjections as the evening goes on.

## 1. How to read this file

**Evidence labels.**

- **Verified (GameGene record)**: the point is in a GameGene record I opened, linked next to it. Where the record's source is an interview or talk with the maker, I say "the maker said". Where the source is a critic or GameGene's own reading, I say so.
- **Inferred**: my conclusion from one or more records. Not stated by the record.
- **Unverified**: from my own knowledge, not from GameGene. Kept to a minimum and always marked.

**Reception notes.** Many records carry "reception": how critics and players took the decision. That is GameGene's assessment, labelled as such when used. It does not say how many people felt so.

**Links.** Every link is the record's English page on GameGene (`https://gamegene.app/en/...`). Quotes are under fifteen words; Japanese quotes are my translation.

**What GameGene does not hold (checked, nothing found).** WarioWare, Murdle, Paradise Killer, You Don't Know Jack as its own record, 早押し (buzzer quiz) and hidden-object games. For those, this file uses the nearest records and says so. The parallel mini-game audit (`claude/minigame-plan`) covers web prior art for them.

**No case solutions.** I did not open `nightcap/cases/`. Nothing here names a culprit or method.

## 2. Findings by topic

### 2.1 Party mini-game collections

**Mario Party: plain rules so families play as equals.** Nishiya, on the series from its second game, said the aim was a year-end family game with rules anyone understands, built so parents need not lose to children on purpose. Verified, interview: [Mario Party keeps rules plain](https://gamegene.app/en/library/records/claims/95829afa-8a94-43ca-ac4a-6c8396e7da2c). GameGene's reception reading: four people could play with almost no instructions; a critic noted random elements regularly cause upsets; and fans call the first game the most "sadistic", citing loser-shaming scenes and lopsided one-against-three games.

**Mario Party: the mini-game comes every round and feeds the main goal.** Its working title was "Mario Board": a mini-game after every round of turns, each a chance to earn coins toward stars. Verified, interview: [mini-games built into a board game](https://gamegene.app/en/library/records/claims/f4297d43-05f3-4e7b-857d-9a366fef4944). Reception (GameGene's reading): the board segments were called slower and less fun than the mini-games, and sessions felt long.

**Jackbox: a pack of different games so players try something new.** Evan Jacover (GDC talk) said bundling five games avoided the trap of only making sequels to one hit. Verified: [five games to try new ideas](https://gamegene.app/en/library/records/claims/996396ef-b815-4a11-b842-99766ef0a1ea). Reception: players judged packs by "how many of the five are good", and called some games dull. Inferred: variety only helps if every game in the evening holds up; one weak game is remembered.

**Jackbox: phones in the browser, no app.** Jackbox moved from an app to the phone browser because installs and same-Wi-Fi limits were a wall. Verified, interview: [players join through phone browsers](https://gamegene.app/en/library/records/claims/2c518fdd-23c3-43c5-a32a-651890a540f1). Reception: a phone that drops its connection for a moment falls out of the round; old phones lose speed races. Inferred: speed-scored mini-games (Battle of Wits speed points, Lock Picking) are unfair to slow phones unless the server times from when the question reached each phone.

**Jackbox: timers were stretched when they met the real room.** When players streamed games and viewers joined with delay, the team lengthened Drawful's timer. Verified, interview: [timers stretched for stream viewers](https://gamegene.app/en/library/records/claims/72333346-5026-49ec-8c1d-19c659bed0f3). Inferred: timers are tuning values to change after play, not fixed design.

**Trivia Murder Party: quiz plus mini-games so weak quiz players can win.** Jackbox's dev diary calls the game a yin and yang of trivia and mini-games, where not being good at trivia is no bar to winning. Verified, weak (critic and company blog): [weak trivia players can win by mini-games](https://gamegene.app/en/library/records/claims/feb41281-caa3-49ba-8c8a-1baecc1aed02). How it works, per a critic: wrong answers send players to a short mini-game; losing it kills you, but ghosts keep answering. Verified, weak: [elimination added to the quiz show](https://gamegene.app/en/library/records/claims/3a2a8882-8e43-4e7f-bcc7-a21ad818338a).

**Trivia Murder Party: the comeback was kept simple for tempo.** The art director said richer ghost-comeback ideas did not work; a simple body swap in the final race was best for pace. Verified, company article: [ghost comeback kept simple for pace](https://gamegene.app/en/library/records/claims/ef3131c6-dce0-4cba-8cef-2b4f6d3c3d49). Reception (GameGene's reading): critics loved the back-and-forth final; one said it "makes the quiz that comes beforehand feel pointless"; another was confused that the final round started without explanation.

**Trivia Murder Party, the whole record.** The game page digest ([Trivia Murder Party](https://gamegene.app/en/game/trivia-murder-party)) gathers critics and players: the questions were "so American" that UK and other players could not answer with confidence; the host was called long-winded at times; the voice changer made instructions hard to hear over chatter; a 2026 preview of the third game heard the same jokes several times within three games and could not skip explanations; credits show funny causes of death for the losers, and players say to watch them. Verified (GameGene digest of reviews). The host's voice changer was in the comedy from the rough concept. Verified, dev diary: [voice changer at the core of the comedy](https://gamegene.app/en/library/records/trivia/f664acf2-d492-4c6d-a314-eee800aff5b8).

**Fall Guys: a game show first, made to be watched.** Joe Walsh's team matched an episode to Takeshi's Castle and required courses to be fun to watch, not only to play. Verified, interview: [rounds built to be watched like a show](https://gamegene.app/en/library/records/claims/e8d643c2-ee0d-43df-963d-31ef70e3b72c). The idea started from TV obstacle shows, pitched as four GIFs of crowds colliding. Verified: [crowds against obstacle courses](https://gamegene.app/en/library/records/claims/7aa38513-a414-4c61-8027-b4320cce0cbf).

**Fall Guys: fairness lives in the controls, chaos lives in the outcome.** Walsh: a competitive game cannot have a character you cannot trust, so jump always jumps; the fun chaos went into landings; courses aimed at about 80 percent skill, 20 percent chaos. Verified, interview: [trustworthy jump, chaotic landing](https://gamegene.app/en/library/records/claims/c5e01fa0-17a8-452a-9356-61fbf90e0a81). Some courses let fallen players come back, because all-or-nothing everywhere would be frightening. Verified: [respawns soften one-mistake knockouts](https://gamegene.app/en/library/records/claims/f80eedd4-07f5-4039-af81-50d336faaf48). Interference was kept as the grab (on TV, the person who grabs is always the villain) and the shove was cut. Verified: [keeps the grab, cuts the shove](https://gamegene.app/en/library/records/claims/d978480c-8567-45b3-9aec-115519bb9a66).

**Among Us: from a phone party to room for talk.** Bromander tied the hidden killer to the Jackbox-style "friends together on phones" format. Verified, interview: [Jackbox-style phone party](https://gamegene.app/en/library/records/claims/fd4c1af8-aaaa-4fde-a203-71a4da16542e). Early builds kept the ship always in crisis; Willard said it was too tense and left little time for deduction and meetings, so tasks were reworked. Verified, interview: [drops the always-in-crisis ship](https://gamegene.app/en/library/records/claims/e491bff3-3312-4467-9282-109d0c38d1c6). A critic reads tasks as doing double duty as alibis. Verified, weak: [tasks read as alibi](https://gamegene.app/en/library/records/claims/8323330a-3c26-45dd-aa5a-a9c67dd10f01).

**Variety, length, fairness and the "I got you", summed up.** Inferred from the records above:

- Variety is a promise that each game is good; a weak one is what players remember (Jackbox reception).
- Short beats long: the mini-game is the peak, the connective tissue is what drags (Mario Party reception, It Takes Two in 2.3).
- Catch-up should come from a second kind of skill or a little luck, never from the controls (Trivia Murder Party, Fall Guys).
- The "I got you" is visible to the room: a grab, a body swap, a koala. Build it for the watchers (Fall Guys).
- Teasing losers works when it is affectionate and aimed at the character; Mario Party's first game shows how fast it reads as cruel (Mario Party reception). This matches the roast rule in `docs/design/the-host.md` (D-081).

### 2.2 The four mechanics, and alternatives

#### Quiz and trivia (Battle of Wits)

GameGene has no record of buzzer quizzes or of You Don't Know Jack on its own. What it has:

- The quiz-plus-mini-game pairing and its two readings (2.1, Trivia Murder Party). Verified.
- **Regional questions shut players out.** UK and non-US players said Trivia Murder Party's questions were too American to answer with any certainty; later versions let groups cut US-specific questions, which a Party Pack 6 reviewer welcomed. Verified (GameGene digest, [game page](https://gamegene.app/en/game/trivia-murder-party)). Inferred: Battle of Wits questions set in 1970s Britain (a Minister for Drought, Spangles, lidos) risk the same wall for American players. The fix is not to drop the era but to write each question so the answer can be reasoned from the screen or is funny to get wrong (fun bar M9).
- **A quiz bolted onto a story can fail even when cut late.** 80 Days spent most of development on a fact-trading conversation mini-game nobody enjoyed; the makers cut it under three weeks before launch and replaced it with something between a parlour game and a quiz. Verified, interview: [80 Days cuts the fact-trading game](https://gamegene.app/en/library/records/claims/57ada1d1-4150-4965-8634-84e49b5ed97a). Inferred: test the quiz with real players early; do not wait for the full build.

#### Search and find (Before the Broom)

GameGene holds no hidden-object record. Nearest records:

- **Make the search itself the story.** It Takes Two replaced collectibles with things to touch and play with (25 mini-games), and early testers did not miss coins. Verified, interview: [interactions instead of collectibles](https://gamegene.app/en/library/records/claims/a88e1d22-6eed-4968-98a2-4889cf9efb95).
- **Make it fun to watch.** Fall Guys' "fun to watch" rule (2.1). Inferred: the TV during Before the Broom should show the broom advancing and each agent's finds landing, so non-tappers have a show.
- **Reliable input.** Fall Guys' trustworthy jump (2.1). Inferred: a missed tap on a phone must never be the reason someone loses; generous hit areas.
- **Realism is not the fun.** Judgment's planners found real-life tailing was not fun and fought to make it a game. Verified, weak: [tailing built from the chase alone](https://gamegene.app/en/library/records/claims/f2810b27-29ab-47d4-9da3-8ee856024c99). Inferred: Before the Broom should be a clear race with a visible threat (the broom), not a realistic search.

#### Bluffing and lying (Alibi Hour)

- **Bluffing is poker, not chess.** Chris Hecker meant SpyParty to be a perfect-information strategy game like Go; watching players, he found it was closer to poker, read through odds, suspicion and bluff, and followed that. Verified, interview: [from Go to poker](https://gamegene.app/en/library/records/claims/02ad9eae-d3f3-440d-b605-909774ba5ea1). Critics described hunting the other player's "tell".
- **Keep a moment of relief inside the tension.** Hecker kept the obvious "hard tells" because the relief of getting away with one is a breather this tense game needs. Verified, interview: [hard tells kept for relief](https://gamegene.app/en/library/records/claims/cae0d753-4938-4195-a411-b061cb4199ad).
- **Elimination should narrow, then the last step is a gut call.** SpyParty's sniper can rule people out but never down to one, so the shot is intuition. Verified, weak: [Clue-style elimination kept unsolvable](https://gamegene.app/en/library/records/claims/e129a813-940b-43ac-b1c8-f85e7cd023ef).
- **Uneven roles let each side commit.** Hecker found symmetric hunt-and-be-hunted kept everyone looking over their shoulder; giving each side one job let each commit to it. Verified, interview: [fully asymmetric roles](https://gamegene.app/en/library/records/claims/4264177e-10d7-4be7-9d77-81eff48e8424).
- **Reveal everyone's choice at once.** Diplomacy's simultaneous reveal of written orders is what makes it work, says one critic; another reads it as raising the sting of betrayal, since there is no time to adjust. Verified (designer article, weak claim): [all orders revealed at once](https://gamegene.app/en/library/records/claims/1920c386-1620-48ec-b9eb-3e0b4b992f30).
- **Real betrayal between friends can go too far.** Diplomacy allows any lie; one player who played it with close friends called that kind of game "too dangerous". Verified (designer article; player reception): [every promise unenforced](https://gamegene.app/en/library/records/claims/3b601cee-65ad-4626-b085-c1f9675d7d32). Inferred: Alibi Hour being about the agents' silly alibis, not real secrets or the case, is the right call for a friendly party.

#### Lock and timing (The Locked Hut)

- **The timing press is a bet, not a chore.** Gears of War turned the waiting time of a reload into a second press on a mark: hit it and you reload faster and hit harder; miss and you fumble. Cliff Bleszinski compared it to a basketball free throw, keeping your cool mid-fight. Verified, interview: [Gears invents active reload](https://gamegene.app/en/library/records/claims/edb96e08-89f8-452a-a2d8-756dac3e4aa6). GameGene links this to the joseki "risk and return".
- **Too much for beginners if it is always on.** Enter the Gungeon's first prototype put active reload on every gun; the team moved it to an item, because beginners already had too much to watch. Verified, interview: [active reload moved onto an item](https://gamegene.app/en/library/records/claims/a49d9303-ebfe-4d9a-ba64-66d42e693eb5).
- **It can make players avoid the main act.** In Mercenary Kings, one player avoided shooting just to avoid reloading. Verified (player reception): [active reload in 2D](https://gamegene.app/en/library/records/claims/7aeb56a2-c93c-4413-af78-a9758795dd83).
- **Two verbs plus timing.** Ghost Trick's director kept only two commands for reach, then added timing so it was not trivially easy. Verified, interview: [two commands plus timing](https://gamegene.app/en/library/records/claims/7e8d47f8-f270-43e7-8489-bad2277f61c9).

Inferred for Lock Picking: one verb (tap in the gold) is right for a final race; add the Gears bet so skilled players can risk a "perfect pin" for a bigger step, while a safe tap still makes progress.

#### Strongest alternatives GameGene suggests for 2 to 4 players on phones and a TV

All inferred from the records cited, offered as candidates for the parallel mini-game audit:

1. **Hidden role at a party (SpyParty pattern).** One agent is told a secret task in the room shown on the TV (for example, swap a programme on the bandstand) and must do it through a phone action while the others watch the TV and try to spot who moved. Builds the "tell" hunt and the relief moment. Records: [inverse Turing test](https://gamegene.app/en/library/records/claims/8b534f20-8913-4916-a7ac-82f391e48c18), [hard tells for relief](https://gamegene.app/en/library/records/claims/cae0d753-4938-4195-a411-b061cb4199ad), [clockwork party](https://gamegene.app/en/library/records/claims/8835536c-e8c3-462f-9331-09007286b447). Close to the idea bank's "Of Course I Work Here".
2. **Present the contradiction (Ace Attorney and Deadline pattern), as a race.** A witness statement scrolls on the TV; first phone to stop it on the line a shown exhibit disproves wins. Records in 2.3.
3. **Timeline from your own clock (Deadline pattern).** Suspects move on their own schedule; a mini-game shows a minute of the evening once and asks who was where. Verified: [suspects on their own clock](https://gamegene.app/en/library/records/claims/45fdd98a-d548-467d-abf6-808f32b89723).
4. **Simultaneous sealed orders (Diplomacy pattern).** Each agent secretly picks where to send the one torch in a blackout; reveal together. Short, tense, readable.

### 2.3 Deduction and mystery design

**The investigation-then-trial split.** Ace Attorney split play into collecting evidence and then using the same items in court. Verified, interview: [investigation and trial split](https://gamegene.app/en/library/records/claims/a4ab72c9-f674-46a7-82d6-9fd9f5988a0e). It made finding the contradiction the player's only verb: testimony scrolls, you stop it on the line your evidence disproves. Verified, interview: [contradiction pointing](https://gamegene.app/en/library/records/claims/91545d2a-45b3-4e95-8929-f7d8cee1babe). Professor Layton's makers studied Ace Attorney as their main rival. Verified, interview: [Layton descends from Ace Attorney](https://gamegene.app/en/library/records/claims/db59b6df-f38b-4812-b9ad-2319f49efa57).

**Danganronpa made the contradiction an action.** A pitch for an adventure game without action was hard to sell, so the team turned pointing at a contradiction into firing evidence "bullets" into a flowing debate. Verified, conference report: [contradiction pointing as action](https://gamegene.app/en/library/records/claims/3243a69f-3afb-4341-8b07-bee02ddbe203). Its trials end in a group vote with shared stakes. Verified (in-game): [verdict by vote](https://gamegene.app/en/library/records/claims/e658c6a7-0796-456e-b9de-e83d9e09e5e7). Kodaka described the idea as a mystery crossed with Battle Royale. Verified, interview: [closed circle plus death game](https://gamegene.app/en/library/records/claims/c937ae8e-23b1-41c8-9af7-e31a08c7f3d7).

**The answer must be earned, not guessed.**

- Obra Dinn confirms fates only when three are right at once, so guessing does not pay but a sound cluster is rewarded. Verified (article): [three at a time](https://gamegene.app/en/library/records/claims/998f0f97-7ab8-4ada-936d-a8c548a91d53). Lucas Pope first planned a cause-of-death game, saw it was too easy when you witness the death, and switched to identifying the dead, like Clue. Verified, interview: [Obra Dinn descends from Clue](https://gamegene.app/en/library/records/claims/c3259e6a-f1fd-46cf-9838-104f9c24e7f1). The Roottrees are Dead copied the three-at-once lock-in. Verified, interview: [Roottrees refines the lock-in](https://gamegene.app/en/library/records/claims/152c5309-5d2d-4e31-a1fb-cdeab575387a).
- Golden Idol checks a whole written account and only says whether there are two or fewer mistakes, so you know you are close without brute forcing. Verified (interview): [verifies a written account](https://gamegene.app/en/library/records/claims/1e28ef2f-79d7-4de4-9603-99d9a8f87f3d). Its makers set out to make the player a detective through play, not flavour. Verified: [answering a gap named via Obra Dinn](https://gamegene.app/en/library/records/claims/d10f2bb1-faa6-4f8f-89de-dda31991215f).
- Kamaitachi no Yoru's writer answered brute force by making players do something other than pick: the culprit's name is typed letter by letter. Verified, interview: [typed culprit name](https://gamegene.app/en/library/records/claims/cad26a18-b8fc-43bf-9d67-7a1816e1d29a). Portopia already ended with naming the culprit as a judged move. Verified (in-game): [Portopia's named culprit](https://gamegene.app/en/library/records/claims/92f0eadc-7574-4c23-b18f-a29dbd22a922).
- Clue made a wrong accusation cost you the game, and printed a finite suspect list. Verified (rules): [wrong accusation loses](https://gamegene.app/en/library/records/claims/eda6cc5e-2355-4acf-aca1-e8f5e4f0dc95), [finite printed list](https://gamegene.app/en/library/records/claims/c471de9b-b229-4b6f-a511-c82d5a4fdfd4). Deadline judged an accusation on whether your evidence would convict. Verified (article): [accusation judged by evidence](https://gamegene.app/en/library/records/claims/f07c9958-f74f-4838-8b00-8f53fa25251d).
- Her Story removed verification entirely; the player decides when it is solved. Verified, interview: [no verification](https://gamegene.app/en/library/records/claims/ee1d35cd-0289-433b-bd5c-b6ebf11aa529). Inferred: that suits a solo, reflective game, not a party with a winner.

**The closed circle.** Kamaitachi used a snowstorm to cut off the pension so the guests are the whole suspect list. Verified (interview, writer's framing): [closed circle](https://gamegene.app/en/library/records/claims/ddcb12cb-5cdc-43dd-82aa-56c5ea35f058). The Lido's shut gate does the same job (inferred).

**Interrogation and testimony.** Deadline already let you show a suspect evidence that breaks their alibi. Verified (article): [evidence breaks the alibi](https://gamegene.app/en/library/records/claims/3b5eacb9-7eea-422f-be2c-db835ccc0284). Telling Lies' first pitch was that watching the listener's face is interesting, so calls show only the listener while the other speaks. Verified, interview: [films the listener](https://gamegene.app/en/library/records/claims/4da560c9-66f1-4dcc-a823-f716c24e76d6). Disco Elysium's lead made failure the best role-play moment: a failed check should not lock you out but colour what follows. Verified, interview: [failure as the best roleplay](https://gamegene.app/en/library/records/claims/e8852ba5-b310-411f-a0d6-eb1a6448a98a). Its whole game grew from the lead's favourite RPG part, detective quests. Verified, interview: [built from detective quests](https://gamegene.app/en/library/records/claims/371cf5bc-1cc5-4af9-a3b5-665136588fec). These extend `interrogation-patterns.md` and fit D-170 (authored lines first).

**When stuck, do not stop.** Ghost Trick's first prototype room was called too hard, so the team added hint conversations with souls, which also became a story rule. Verified, interview: [hint souls from the prototype](https://gamegene.app/en/library/records/claims/c56dafb2-61b2-4790-9336-21b93cff596f). GameGene files this under the joseki [let players get stuck without stopping them](https://gamegene.app/en/joseki/let-players-get-stuck-without-stopping-them).

**Puzzle and story as one act.** Ghost Trick's director wanted no puzzles unrelated to the story; solving each one also moves the story's mystery. Verified, interview: [puzzle and story fused](https://gamegene.app/en/library/records/claims/f524afb4-2d96-4124-ba3f-708f41cb6a6f). It Takes Two put the couple's troubles into the mechanics (attraction as split magnets, time pressure as time control), though the maker says the link was sometimes only a metaphor. Verified, interview, with two opposing sources: [troubles into abilities](https://gamegene.app/en/library/records/claims/264aa3b0-9a6e-44c7-a541-ebc572785767).

**How these make players feel clever (inferred).** Each record above gives the player a moment where their own reading of evidence is put to a test the game judges: stopping a testimony on the wrong line, three fates locked at once, a typed name. The feeling comes from committing, then seeing it confirmed. Case 1a's Last Call is that moment; the interrogation catch (D-090) is a small one inside each round.

### 2.4 Host, narrator and staging

**A host voice is part of the joke, and a risk.** Trivia Murder Party's voice-changed host was central to its comedy from the first concept, and its voice casting took many tries. Verified (dev diary trivia, linked above). Jackbox tried voices across games; a rejected Drawful host voice became a You Don't Know Jack host. Verified (trivia): [Drawful host voice](https://gamegene.app/en/library/records/trivia/f4514edc-25c0-49be-8df5-33eb4bda44b4). The reception risks are in 2.1: long-winded, hard to hear over the room, repeated jokes, unskippable explanations.

**Narration should thin out as players learn.** Biomutant's narrator translates and comments; story-critical lines stay, but interjections during play decrease with play time, and players can turn them down. Verified (pre-release interviews): [narrator fades with play time](https://gamegene.app/en/library/records/claims/a405b7ff-200a-4279-ae18-57ebcda46a3c).

**The interface can be the narrator.** Metaphor: ReFantazio's UI lead tried to make the UI itself a narrator of the world. Verified, interview, with two opposing sources: [UI as world narrator](https://gamegene.app/en/library/records/claims/8b7e92a9-cace-424d-8b7d-d377f9b2c869). Persona 3 made menus and battle displays the star of the screen from day one. Verified, interview: [menu design as showpiece](https://gamegene.app/en/library/records/claims/1b9697ad-b7c3-4251-b50a-3c1a693f7859). Clair Obscur made every skill choice set off sound, camera, animation and UI, instead of a plain list. Verified, interview: [every selection reacts](https://gamegene.app/en/library/records/claims/48bd905f-fdb4-4c8a-a306-f00fcd46b9de).

**Story beats between rounds are intermissions.** Ms. Pac-Man's makers wrote new intermission films as a three-act love story between mazes; one said they give the player a breather and make them wonder if there is a fourth act. Verified (interview, moderate): [intermissions as a love story](https://gamegene.app/en/library/records/claims/5775ede4-7e82-422c-9d0a-d02e449886bc). World in Conflict borrowed Call of Duty's directed campaign so characters ask for help, get scolded and grumble levels later, a story at every step. Verified, interview: [directed campaign](https://gamegene.app/en/library/records/claims/35ab618d-bc48-436b-83ad-5fdbb8ab5ff4).

**Keep the reveal shape the same.** Hearthstone kept one pack-opening animation because players would look for meaning in which animation preceded a rare card. Verified, interview: [one pack-opening animation](https://gamegene.app/en/library/records/claims/34b99032-898b-4770-a934-c8b899603a3e). Inferred: the storyboard's "same staged reveal shape every mini-game" is right.

**Staging can make a simple act feel big.** Ueda made the colossi slow and beatable without fast reflexes, and let the camera and staging make them feel more powerful than they are. Verified, interview: [colossi solved, not reflex](https://gamegene.app/en/library/records/claims/d4097839-dfb1-4403-844d-513b936fe626). The Caligula Effect adds vocals to a track the moment battle starts, done cheaply by muting a stem. Verified: [vocals join at battle start](https://gamegene.app/en/library/records/claims/69d2581c-df02-4e23-b0fb-f16646b0d4e6). Inferred: the shift from investigation to mini-game can be signalled by music changing layer, not by a new screen with a timer.

**Never "timer after timer": tension needs waves.** GameGene's joseki [shape tension and release into waves](https://gamegene.app/en/joseki/shape-tension-and-release-into-waves) collects makers who place a breather after each peak: Left 4 Dead's crescendo events as break points, because fighting all the time exhausts; Ori's team rebuilt back-to-back hard sections into calm story spaces in the last months ([Ori breathers](https://gamegene.app/en/library/records/claims/4a5c1491-302a-413c-835e-203d6074db7e)); Islands of Insight mixed easy puzzles and action between hard ones, though players read some of it as filler ([Islands of Insight](https://gamegene.app/en/library/records/claims/f8c64ffa-980b-4a2e-9729-136da4a170f9)). Verified. Linked joseki: [pair a safe home with a dangerous outside](https://gamegene.app/en/joseki/pair-a-safe-home-with-a-dangerous-outside). Inferred: the agency office (Vesper's phone calls, the biscuit tin) is case 1a's safe home; the Lido is the outside.

### 2.5 Struggles and joseki that match the 1 December failures

| Our failure | GameGene struggle or joseki | What makers did (verified) | Proposal (inferred) |
| --- | --- | --- | --- |
| "The gameplay is confusing", rules read but not understood | Joseki [teach through play](https://gamegene.app/en/joseki/teach-through-play) (44 cases) | Sakurai: long text worst, sterile practice next worst; drop players into real play. George Fan: no visible line between tutorial and game. Marvel Snap counted every word after hearing players do not read past eight ([Marvel Snap](https://gamegene.app/en/library/records/claims/854bdf54-71b8-4f74-85f5-6819a538c8d3)). It Takes Two used few pop-ups even though each level changes mechanics ([It Takes Two](https://gamegene.app/en/library/records/claims/929be939-6e02-4cd6-a584-fecf50b58d3d)). Overcooked skipped teaching recipes because everyone knows a burger ([Overcooked](https://gamegene.app/en/library/records/claims/88d20acf-f7fc-479a-b05a-613c3b237471)). Cultist Simulator found story logic teaches better than markers ([Cultist Simulator](https://gamegene.app/en/library/records/claims/684ef682-8e9a-448f-a574-0ab3d9b9bd90)). | Eight words a panel; the practice look is real play; rules framed in story logic ("the broom is coming"). |
| Onboarding that drags on repeat play | Joseki teach through play, reception | Potionomics taught one system a day; on a second play the careful first week became an unskippable chore ([Potionomics](https://gamegene.app/en/library/records/claims/d69c75d6-d157-407d-948c-090ef9c2d97b)). Trivia Murder Party 3 preview criticised unskippable explanations (game page). | Skip button for the how-to once any player in the room has finished a case. |
| "Timer after timer" | Among Us crisis claim; joseki tension waves | Among Us removed the constant crisis to leave time to talk. Left 4 Dead crescendos as break points. | Investigation without a hard countdown; timers only inside mini-games, where the story gives a reason (G4). |
| Players idle | Struggle "idle while the game plays" (no page yet; cases linked) | Answers: put players into the action (Kingdom Rush, [keeps players busy](https://gamegene.app/en/library/records/claims/f225e0e4-cd14-4f50-af2a-7b813d28dee8)); give knocked-out players a role (Among Us [guardian angel](https://gamegene.app/en/library/records/claims/30c22ffc-2587-40e7-94b0-ca6bae8408a1)); hand a running process back (The Sims made its people a little dumber so players step in, [The Sims](https://gamegene.app/en/library/records/claims/8ce652db-6cac-46b3-9004-9bafb2ea346a)). Trivia Murder Party's ghosts keep answering. | Everyone acts in every mini-game; in Alibi Hour everyone writes at once. |
| A late game that is a formality | Struggle "endgame is a formality" | Race for the Galaxy ends at twelve cards because the leader almost never changed after ([Race for the Galaxy](https://gamegene.app/en/library/records/claims/c9578e45-fe48-4866-a275-efa4d623c3da)). Into the Breach capped battle turns to cut the mop-up ([Into the Breach](https://gamegene.app/en/library/records/claims/f075e7a8-665d-49f9-961d-9ad8747f2885)). XCOM 2 keeps pressure to the end ([XCOM 2](https://gamegene.app/en/library/records/claims/6d4a29e1-9467-4482-a0f6-4c068c9fc8f7)). | End case 1a while the result is still open; Last Call is short and the accused reveal is the peak. |
| Results felt like luck, or unfair | Struggle "luck overrides skill"; joseki [reduce output randomness](https://gamegene.app/en/joseki/reduce-output-randomness), [show the odds](https://gamegene.app/en/joseki/show-the-odds-to-judge-by) | Slay the Spire shows enemy intent ([Slay the Spire](https://gamegene.app/en/library/records/claims/cdb7785b-e82b-4f35-804c-ff2867dfe054)). Hades: luck you cannot steer feels like a slot machine ([Hades](https://gamegene.app/en/library/records/claims/211fdf9a-c22d-4812-b832-79a9bf7e45ec)). Peggle added aim to pachinko's pure luck ([Peggle](https://gamegene.app/en/library/records/claims/4dc48937-84c0-449b-af2d-5ceb782ab20a)). Darkest Dungeon keeps poker-style bad beats on purpose ([Darkest Dungeon](https://gamegene.app/en/library/records/claims/599a899a-9dea-49c1-8b73-dfbe26e92a3f)). | Luck only in what comes up, never in whether a tap counted; show what each mini-game prize is before it starts (M8). |
| A story players cannot see | It Takes Two, Ghost Trick, Ms. Pac-Man, World in Conflict (2.3, 2.4) | Mechanics carry the story; intermissions between rounds tell a short arc; characters react at every step. | Every round opens and closes on a short staged beat; the mini-game's theme is a real moment in the case (the clear-up, the quiz that never happened). |
| "Felt like AI slop", a generic look | Joseki [pick cheap-to-make subjects and styles](https://gamegene.app/en/joseki/pick-cheap-to-make-subjects-and-styles) (not read in full); Obra Dinn, Kamaitachi, Persona records | Obra Dinn picked one-bit 3D because polished 3D was beyond a solo maker, and it stood out ([Obra Dinn style](https://gamegene.app/en/library/records/claims/d67f720a-4713-40ac-be4c-288c2699284d)). Kamaitachi put blue silhouettes over photographed rooms when the cast grew ([silhouettes](https://gamegene.app/en/library/records/claims/8fa2df3e-82b1-41c6-b9cc-156ce54999a5)). Persona 5 dropped secondary colours so its red would own the screen ([Persona 5](https://gamegene.app/en/library/records/claims/aecf4ce6-2e79-45b9-98b0-a6aa7de668dc)). Animal Well had no cutscenes because its engine could not script them, and art and level design carried it ([Animal Well](https://gamegene.app/en/library/records/claims/7ee4337b-9374-4755-8721-022f7a2be423)). | One cheap, strict visual rule per case (for The Lido, for example, council signage type and a drought palette), applied to every screen and to the phone UI. |
| A weak mini-game drags the whole night | Jackbox reception | Players judged packs by how many games were good. | Keep the final race cuttable, as the storyboard already says, and cut any mini-game that fails M1 or M4 after one replay. |
| Missed inputs block the room | Diplomacy | Calhamer let a missing order count as "hold" so careless players never stop a seven-player game ([missed orders stand](https://gamegene.app/en/library/records/claims/03466612-ce06-4684-b3cd-8fd885f9360a)). | A phone that does not answer gets a sensible default, shown on the TV with a light Vesper line, never a stall. |

## 3. What this means for case 1a (proposals for the founder)

All of this section is **proposal**, built on the findings above. The founder decides.

### Opening (lobby-join to open-frame)

- Keep the staged opening before the how-to, as the founder directed. The Ms. Pac-Man and World in Conflict records support short story beats that end on a hook (inferred).
- The phone during the opening should show something to look at, not "watch the TV". Fall Guys built for watchers; Among Us found players must have something to do (inferred).
- `open-frame` should end on the stake in one line: the commission goes to whoever names the killer. That is the "reason to care about winning" (fun bar M8).

### How to play (howto-loop, howto-practice, howto-ready)

- Merge `howto-loop` into `howto-practice`: the free look is the lesson (Sakurai, George Fan). Keep at most three panels of eight words each if the loop stays (Marvel Snap).
- Add a "We have played before" skip on `howto-ready` (Potionomics, Trivia Murder Party 3 reception).

### Investigation (r1-board, r2-board, private findings)

- Replace the 4:00, 3:00 countdowns with a soft limit: the round ends when looks are spent or everyone taps "Done", and the sergeant's car is a backstop clock that only appears in the last minute (Among Us crisis; tension waves). This directly answers "timer after timer". Keep the sergeant as the story reason when the clock does appear (G4).
- Keep the shared TV feed (D-169). Make it fun to watch: each move gets a Vesper reaction or a sound, as the storyboard shows (Fall Guys; Clair Obscur's every-choice reaction).
- Treat the agency office calls as the safe home between Lido rounds (joseki pair a safe home).

### Interrogation (r1-interrogate, r2-interrogate, r3-interrogate)

- Within D-170 (authored lines, no typing): add a "show a finding" button on the phone during questioning. Showing the right finding triggers the catch and squirm (D-090); showing a wrong one gets a funny authored deflection, not silence (Ace Attorney, Deadline, Disco Elysium failure as role-play).
- On the TV, show the suspect's reaction while the agent's question is read (Telling Lies' listener face). Cheap: one reaction pose per suspect per answer.
- If an agent is stuck, Vesper nudges rather than the round stalling (Ghost Trick hint souls; nudge ladder D-087).

### Round 1: Battle of Wits (r1-trigger to r1-handback)

- Keep themed trivia and logic per D-168. Add a fairness pass for non-British players: every era question should be answerable by reasoning from the screen or be funny when wrong (Trivia Murder Party "so American" reception; fun bar M9). Question 1 (Minister for Drought) passes as a reasoning-and-joke question; Spangles-style questions would not.
- Keep five questions with the last one double (Mario Party style upset, Trivia Murder Party final). Time speed points from when each phone showed the question (Jackbox old-phone reception).
- Make the standings reveal the same shape as every other mini-game (Hearthstone).

### Round 2: Before the Broom (r2-trigger to r2-handback)

- Keep the visible threat (the broom) and the race; generous tap areas; no penalty for a mis-tap beyond a short wobble (Fall Guys trustworthy controls).
- The TV shows the broom's progress and each agent's count rising; Vesper calls the halfway point (Fall Guys watchability; fun bar M3).
- Optional, for the founder: one of the six items could be a callback to a fact everyone saw (never a clue to the solution), so the search touches the story (Ghost Trick, It Takes Two). The gnome callback already does this lightly.

### Round 3: Alibi Hour (r3-trigger to r3-result)

- Change the turn order: all four agents write or pick their alibi at the same time, then the TV reveals one agent at a time and the others vote (Diplomacy simultaneous reveal; idle struggle). This removes three waits and keeps everyone busy.
- Keep it about the agents, not the case (Diplomacy "too dangerous" reception supports a silly, low-stakes subject).
- Make the reveal of a fooled vote the big "I got you" (SpyParty relief moment; fun bar M5).

### Final race: The Locked Hut (final-trigger to final-reveal)

- Keep one verb. Add the Gears bet: tapping inside a small "perfect" zone sets two pins, the normal gold zone sets one, a miss costs a short wobble (Gears active reload; Ghost Trick two commands plus timing). Show both zones so luck is not hidden (Slay the Spire).
- Watch the comeback weight. Trivia Murder Party's critics split on a final race that can erase the quiz. Two looks right before Last Call may be too strong; consider one look plus first pick of where to look (Inferred; the storyboard already asks this).

### Endgame (lc-open to post-close)

- Make `lc-theory` a fill-in account: "[person] did it with [item] because [reason]", chosen from what the agent found (Golden Idol written account; Kamaitachi no Yoru "do something other than pick from a list"). No correctness hint before commit, per the GDD's "no correctness confirmation before final commitment".
- Keep the accused one at a time (`lc-accused`) as the peak, then the truth. Do not add steps after the result is known (Race for the Galaxy, Into the Breach).
- In `post-reviews`, add Trivia Murder Party's credits idea: a funny line per agent about how their evening went (the game page's players said to watch the credits). Aim the joke at the detective, not the person (D-081; Mario Party reception).

### Vesper across the whole evening

- No line repeats within a session; interjections get rarer as the evening goes, while story lines stay (Biomutant; Trivia Murder Party 3 preview).
- Every spoken line also appears as text on the TV, short enough to read over room noise (Trivia Murder Party voice-changer reception).

## 4. Concrete storyboard changes (by screen id)

Each is a proposal. "Source" names the finding.

| Screen | Change | Source |
| --- | --- | --- |
| `open-frame` | End on one line naming the stake (the commission) and that mini-games win looks, never answers. | Fun bar M8; Mario Party coin-to-star link |
| `howto-loop` | Merge into `howto-practice`, or cut each panel to eight words or fewer. | Teach through play; Marvel Snap |
| `howto-practice` | Keep; make the TV mirror read as the real board, so practice is play. | Sakurai origin in teach through play |
| `howto-ready` | Add a "We have played before" skip. | Potionomics; Trivia Murder Party 3 |
| `r1-beat`, `r2-beat`, `r3-beat` | Replace the countdown copy ("Clock: 4:00") with "The round ends when your looks run out or the sergeant arrives". | Among Us crisis; tension waves |
| `r1-board` | Show the sergeant's clock only in the last minute. | Among Us; Left 4 Dead crescendos |
| `r1-interrogate` | Add a "Show a finding" button on the phone; add a suspect reaction pose on the TV. | Ace Attorney; Deadline; Telling Lies |
| `r2-interrogate` | Show the wrong-finding path: a funny deflection, then the right one triggering the catch. | Disco Elysium; D-090 |
| `r1-q1` to `r1-q5` | Fairness note per question: answerable by reasoning or funny when wrong, for non-UK players. | Trivia Murder Party "so American" |
| `r1-howto` | Keep. Add "speed counts from when your phone shows it". | Jackbox old-phone reception |
| `r2-play` | Larger tap targets; a mis-tap only wobbles. TV shows counts and broom. | Fall Guys controls and watchability |
| `r3-howto`, `r3-play` | Everyone picks an alibi at the same time; spotlight is only for the reveal. | Diplomacy; idle struggle |
| `r3-reveal` | Keep the vote-by-vote flip; make a fooled majority the loudest moment. | SpyParty relief |
| `r3-result` | Show all four reveals in short form instead of skipping them. | Idle struggle; fun bar M5 |
| `final-howto`, `final-play` | Add a small "perfect" zone worth two pins; show both zones. | Gears active reload; Slay the Spire |
| `final-reveal` | Revisit the two-look prize (see open question 3). | Trivia Murder Party final race reception |
| `lc-theory` | Fill-in sentence from the agent's own findings, no correctness hint before commit. | Golden Idol; Kamaitachi |
| `post-reviews` | One funny "how your evening went" line per agent, like Trivia Murder Party's credits. | Trivia Murder Party game page |
| `open-questions` | Add the questions in section 5. | This file |

## 5. Open questions (not already decided)

Each has a recommendation. None is decided.

1. **Investigation clock.** Should rounds end on spent looks or a ready vote, with the sergeant's clock only as a last-minute backstop? Recommendation: yes, for the first replay; measure how long rounds run.
2. **Alibi Hour order.** Simultaneous writing with staged one-by-one reveals, or one agent in the spotlight at a time? Recommendation: simultaneous.
3. **Final race weight.** Two looks right before Last Call risks making earlier rounds feel pointless. Recommendation: one look plus first pick, then test.
4. **Battle of Wits for non-British players.** Is case 1a written for a UK table first, or must every question work for Americans? Recommendation: every question answerable by reasoning or funny when wrong; keep the British flavour.
5. **How-to skip.** Allow skipping once anyone in the room has finished a case? Recommendation: yes.
6. **Vesper repetition budget.** How often may an interjection repeat across sessions, and should she speak less as the night goes on? Recommendation: never within a session; fewer interjections after round 1.
7. **Story inside mini-games.** Beyond the trigger and the prize, may a mini-game's content touch the case (a callback item, never a solution clue)? Recommendation: callbacks yes, clues no.
8. **Lock Picking risk zone.** Add a perfect zone worth two pins? Recommendation: yes; drop it if first-timers fail M1.
9. **Speed fairness.** Should speed scoring be measured per phone from display time? Recommendation: yes; it is an engine rule, owned by Python per ADR 0018.
10. **Per-case visual rule.** Founder already said the look follows each case. Open: how strict one rule per case should be, and whether the phone UI follows it too. Recommendation: one strict rule, phone included.

## 6. Records used

All links above. Distinct GameGene records cited: 98 (88 design claims, 2 trivia, 7 joseki, 1 game page with its review digest). Coverage gaps (no GameGene record found): WarioWare, Murdle, Paradise Killer, You Don't Know Jack as a standalone record, buzzer quiz (早押し), hidden-object games.
