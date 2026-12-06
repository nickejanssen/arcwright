---
id: engineeringpractice.design.party-game-benchmarks
namespace: engineering-practice
title: Party Game Benchmarks For The Nightcap Fun Bar
owner: Nico Janssen
status: draft
review_by: "2027-03-01"
sensitivity: internal
source: authored
tags: []
supersedes: []
---

# Party Game Benchmarks For The Nightcap Fun Bar

> Current version: v0.1 (research input, not a decision)
> Last updated: 2026-12-01
> Status: Draft for the founder. Nothing here is approved scope.
> Canonical path: docs/design/fun-redesign/party-game-benchmarks.md
> Tasks: AW-390 (#570, make case 1a feel like a game), AW-389 (#565, make Battle of Wits fun)

## Why this exists

On 1 December 2026 the founder playtested case 1a and said the game was "no where near" the entertainment bar of Jackbox murder trivia. This file studies 13 well-loved games to find what they do that case 1a and Battle of Wits do not. Its output is a list of candidate "fun bar" criteria for the founder to cut down, rewrite and approve.

Commercial games are a bar to beat, never something to copy. This file records mechanisms (why something works). It copies no names, characters, art, music, jokes, question text or round structures into Nightcap.

## How to read the labels

- **Verified**: stated in a source I opened and read, linked in section 7.
- **Search-only**: stated in a search-result summary of a page I did not open. Weaker evidence.
- **Recollection**: I know it from general knowledge of the game and did not find a source for it in this research. Likely, but check before relying on it.
- **Inferred**: my own conclusion from the facts above it.

Several pages I tried were blocked or empty (an Among Us board-game article, the Obra Dinn demo-versus-launch article, the Blood on the Clocktower news pages, and Detective Club). Where that left a gap, the teardown says so. Detective Club is skipped; Decrypto covers the clue-giving slot.

---

## 1. Teardowns

For each game: how a first-timer learns what to do, the voice that carries pace, timers, staged moments, stakes and the "I outsmarted you" feeling, story between turns, cheap-but-premium craft, and length.

### 1.1 Jackbox house rules (behind every Jackbox title)

- **Onboarding.** Players join on a phone web page with a room code and download nothing. Inputs are limited to drawing, picking a button or typing. Players are never asked for several choices at once. (Verified, [Built In](https://builtin.com/media-gaming/jackbox-games-design-party-pack).) Pre-game tutorials are kept as short as possible. (Search-only.)
- **The "Jack Principles".** Three ideas: keep pacing, create the illusion of awareness, maintain that illusion. The game reacts to what players actually did, so the host seems to be watching. (Verified, Built In.)
- **Pacing.** Players are "pulled along" with a clear next step, and the game waits for them. Transitions and dialogue are borrowed from television. (Verified, Built In.)
- **Director test.** Directors keep asking in playtests: does this make sense to the player, is it fun. (Verified, [Jackbox PP10 directing](https://jackboxgames.com/blog/behind-the-scenes-of-pp10-directing).)
- **Scoring guardrails.** One game added year ranges so no single question could sink a player, and alternated score gains and losses to feel dynamic. (Verified, same page.)
- **Group-size testing.** Playtests at three and at eight players, and watching streamers for laughter and frustration. (Verified, Built In.)

### 1.2 Trivia Murder Party 1 and 2

- **Teaches itself by doing.** Each round is a multiple-choice question. A miss sends you to a "Killing Floor" mini-game that can kill you; the dead keep playing as ghosts. (Verified, [Wikipedia, Party Pack 6](https://en.wikipedia.org/wiki/Jackbox_Party_Pack_6) and [Trivia Murder Party](https://en.wikipedia.org/wiki/Trivia_Murder_Party).)
- **Host.** A voice-changed, serial-killer host in horror-movie style, auditioned and re-recorded until intelligible. (Verified for the sequel's method, [TMP3 dev diary 5](https://www.jackboxgames.com/blog/trivia-murder-party-3-dev-diary-5).) That the host's mood and jokes carry the pace between questions is a Recollection.
- **Timers.** I could not verify timer lengths. What is verified is that outcomes branch (a miss triggers a different scene), so the gap between questions is filled with consequence, not waiting.
- **Staged moments.** Each Killing Floor has its own music and camp-song style. Sound is "naturalistic, tactile, and aggressive" with per-environment ambience, and one hype track is deliberately set against dull arithmetic. (Verified, TMP3 dev diary 5.)
- **Stakes.** Death and an escape race. The escape barrier needs a correct answer and the leader sees a hint. The audience counts as its own player. (Verified, Wikipedia, PP6.)
- **Weak spots.** One reviewer says players do not know how long a game will last and some felt unfairly treated or bored over time. (Search-only, [Game Industry](https://www.gameindustry.com/?p=55193).) Solo play is much less fun. (Search-only, [Destructoid](https://www.destructoid.com/review-the-jackbox-party-pack-6/).)
- **Cheap but premium.** One strong theme (a hotel, a camp, VHS grain) applied everywhere. (Inferred.)

### 1.3 Quiplash and Fibbage

- **Ten-second understanding.** Quiplash has two phases per round: write quips, then vote. (Search-only, [TechRaptor](https://techraptor.net/content/quiplash-review-perfect-friends-strangers-internet).) Fibbage shows a true-fact question with a blank; you secretly write a believable fake; then everyone picks the truth. (Verified, [Wikipedia, Fibbage](https://en.wikipedia.org/wiki/Fibbage).)
- **Rescue for blank players.** If you cannot think of a lie before the timer ends, a "lie for me" button gives two game-written options. Players who type the true answer are told so and asked for a lie. (Verified, Wikipedia, Fibbage.) The game helps the stuck player; it does not punish them.
- **Staged reveal.** All fakes and the truth are shown together in random order, players choose, and points flow to the truth-pickers and to whoever fooled them. Picking the lie the game wrote costs points. (Verified.) Host narration of the reveal is a Recollection.
- **"I outsmarted you".** Points for each person who picks your fake. A direct, visible, named win: a friend was fooled by what you wrote. (Verified fact, Inferred reading.)
- **Final round.** Quiplash gives everyone the same prompt and three votes; Fibbage ends with one last question. (Search-only and Verified respectively.)
- **Length.** Three rounds each. (Verified for Fibbage, Search-only for Quiplash.) Minutes per game, roughly 15 to 25, is a Recollection.

### 1.4 Push The Button and Weapons Drawn (the two Jackbox deduction games)

- **Push The Button (4 to 10 players, spaceship).** Humans get one prompt, aliens a different confusing one. Any player can press the button before the timer ends to accuse; a unanimous vote ejects. Aliens win if humans eject a human, humans run out of pushes, or nobody pushes in time. (Verified, Wikipedia, PP6.) Inferred: the clock makes doing nothing a loss, so the talking phase has a built-in deadline.
- **Weapons Drawn (4 to 8).** You are both murderer and detective in a drawing game. (Search-only, [Jackbox](https://jackboxgames.com/weapons-drawn).) One outlet called the theming the main source of fun; another said rules clarity, pacing and length hurt it; PC Gamer said the rules are slightly confusing for beginners. (Search-only, [Gaming Trend](https://gamingtrend.com/feature/reviews/the-jackbox-party-pack-8-review-a-decent-distraction/), [Shacknews](https://shacknews.com/article/127087/the-jackbox-party-pack-8-review-eight-is-enough), [PC Gamer](https://pcgamer.com/40-games-later-im-amazed-jackbox-party-packs-are-still-this-good).)
- **Lesson for Nightcap (Inferred).** A murder theme alone does not rescue unclear rules or slow pacing. This is the closest commercial cousin to what we are building, and its critics hit the same two weak spots the founder hit.

### 1.5 Among Us

- **Ten-second understanding.** Two jobs: Crewmates do tasks, Impostors fake them and sabotage. Win by finishing tasks or ejecting all impostors. (Verified, [Wikipedia](https://en.wikipedia.org/wiki/Among_Us).) One starting verb (do a task) and one interrupting verb (call a meeting).
- **Rhythm.** Quiet task time breaks into a loud meeting when a body is reported or the button pressed; discussion, then a vote ejects the top-voted player. (Verified, Wikipedia.) Inferred: the alternation of private tension and public argument does the pacing; no host is needed.
- **Stakes and outsmarting.** Impostors lie and frame; crew use cameras, door logs and vitals. (Verified.) The "got you" moment is a successful frame or a caught lie. (Inferred.)
- **Cut to protect the talk.** An early version where the impostor also did tasks felt stressful and left less room for detective work and meetings, so it was dropped. (Verified, Wikipedia.)
- **Cheap but premium.** Small flat art, clear silhouettes, a sound for every event. (Recollection.) Built by a three-person team in about seven months. (Search-only, [Nintendo Everything](https://nintendoeverything.com/innersloth-reveals-how-among-us-changed-during-development-and-more/).)
- **Round length.** Not in my sources; roughly 10 minutes is a Recollection.

### 1.6 One Night Ultimate Werewolf

- **One night, one vote.** A single night, one day of talking, one vote. Eliminated players are not sidelined. Games last a few minutes. (Verified, [Wikipedia, Ultimate Werewolf](https://en.wikipedia.org/wiki/Ultimate_Werewolf).)
- **Narrator as app.** The phone app reads the script so no player must be the neutral moderator. After the night actions (about a minute in all) it tells everyone to wake up and starts a timer to the vote. (Verified for the narrator; Search-only for the timing, [Boing Boing](https://boingboing.net/2014/06/27/a-better-version-of-werewolf.html/amp).)
- **Lesson (Inferred).** A narrator voice that runs the rhythm frees players to play, and a short game costs almost nothing to lose, so people replay at once.

### 1.7 Blood on the Clocktower

- **A human storyteller.** A neutral gamemaster picks the script and roles, wakes players one at a time at night, and may feed false information to drunk or poisoned players. By day players talk, then nominate in the town square and execute by majority vote. Dead players keep one vote for the rest of the game. Length 30 to 120 minutes. Polygon is cited as praising how a skilled Storyteller creates memorable stories. (Verified, [Wikipedia](https://en.wikipedia.org/wiki/Blood_on_the_Clocktower).)
- **Lesson (Inferred).** Nobody is out; the dead stay in the conversation. The Storyteller controls tempo and drama, which is the closest analog to Vesper. The cost is that quality depends on a skilled human.
- **Gap.** The designer's own pages on explaining rules and pacing were unreachable, so how new groups get going in ten seconds is not verified here.

### 1.8 Mysterium

- **Setup.** One player is a silent ghost who sends illustrated vision cards; the others are mediums who work out suspect, place and weapon in three stages, then vote secretly on the final answer. Listed play time 42 minutes. (Verified, [Wikipedia](https://en.wikipedia.org/wiki/Mysterium_(board_game)).) A clock board limits turns; eight turns for three guesses. (Search-only, Common Sense Media.)
- **Staged moments.** The vision cards are the standout; it won a Golden Geek award for art and presentation. (Verified, Wikipedia; Search-only, [Co-op Board Games](https://coopboardgames.com/cooperative-board-game-reviews/mysterium-board-game-review).) One critic called it a mix of Dixit and Clue. (Verified.)
- **Weak spots.** One outlet says the atmosphere is lost against the computer or strangers; another notes poor writing and typos. (Search-only, [Pocket Gamer](https://www.pocketgamer.com/mysterium/review/), Common Sense Media.) Inferred: art without a performing voice only goes so far.

### 1.9 Decrypto

- **Core loop.** Each round one player gives clues for a secret three-digit code; teammates guess it; after round one the other team also tries to intercept. Two interceptions win; two own-team miscommunications lose. 15 to 45 minutes. (Verified, [Wikipedia](https://en.wikipedia.org/wiki/Decrypto).)
- **Stakes.** The interception token is a visible, countable "I read you" moment. Polygon is cited as describing dramatic highs and lows. (Verified.) The designer says he keeps things simple, a habit from music. (Search-only, [Mojo Nation](https://mojo-nation.com/thomas-dagenais-lesperance-bridge-music-simplicity-aided-design-decrypto/).)

### 1.10 Sherlock Holmes Consulting Detective

- **Delivery.** A case file is read aloud and you take notes. You choose where to go using a London directory, map and newspapers; each location has a matching case-file entry; clues can overturn a theory. A sealed envelope holds the solution. (Verified, [Kotaku](https://kotaku.com/sherlock-holmes-consulting-detective-is-my-favorite-wa-1792719622); Search-only, [God Is A Geek](https://www.godisageek.com/2013/08/sherlock-holmes-consulting-detective-review).)
- **Stakes.** You try to solve it in fewer locations than Holmes. One reviewer visited about 20 to his six, and says she forgets the points once absorbed. (Verified, Kotaku.) Inferred: a named rival with a visible number makes failure funny rather than hurtful.
- **Weak spots.** A lot of reading; cases are playable once. (Search-only.)
- **Length.** Not in the sources I read.

### 1.11 Hunt A Killer

- **Story between sessions.** Monthly letters, clippings and encoded messages make the world feel lived in. Paper is praised; small objects feel tacked on. (Verified, [Room Escape Artist](https://roomescapeartist.com/2017/11/27/hunt-killer-season-1-review/).)
- **What failed.** Little confirmation of what you solved, so players could not tell when a box was done; clues needing logic leaps; a growing pile that made backtracking depressing; never clear what mattered. (Verified, same.) Another reviewer said the monthly structure made pacing feel like killing time. (Search-only, [No Proscenium](https://www.noproscenium.com/hunt-a-killer-murder-on-ice-diary/).)
- **Lesson (Inferred).** A mystery that never confirms you did something right is not fun. Atmosphere without feedback fails.

### 1.12 Return of the Obra Dinn

- **Self-teaching by one loop.** Wander, find remains, replay the death with the pocket watch, record who, how and by whom. (Verified, [Em Short](https://emshort.blog/2019/06/06/return-of-the-obra-dinn-lucas-pope/).) The core activity is "filling out a matrix of features for your list of identities." (Verified, [Game Developer](https://gamedeveloper.com/design/for-lucas-pope-i-return-of-the-obra-dinn-i-was-a-bunch-of-appealing-design-problems).)
- **Structure.** Chapters ("disasters"); access is metered by how many discoveries you have made, not by keys. (Verified, Game Developer, Em Short.)
- **Payoff.** Each death scene is the reward for the work, and the execution scene is singled out. Enjoyment dropped when new discoveries stopped, and some found the guidance so strong they felt they were not investigating. (Verified, Em Short.)
- **Notebook.** Added mid-development because the designer underestimated how hard 60-odd characters told out of order would be. (Search-only, [Automaton interview](https://automaton-media.com/articles/interviewsjp/20190719-97599/2/), Japanese.)
- **Cheap but premium.** One severe visual constraint (1-bit dithering) carries the whole look. (Search-only, [PC Gamer](https://www.pcgamer.com/uk/lucas-pope-on-the-challenge-of-creating-obra-dinns-1-bit-aesthetic/).)

### 1.13 Her Story

- **Ten-second understanding.** One verb: type a keyword, get a video clip. A period computer interface makes searching a database instantly legible. Barlow wanted something anyone can pick up. (Verified, [Game Informer](https://gameinformer.com/b/features/archive/2015/07/03/inside-her-story-the-indie-mystery-game-that-people-can-t-stop-analyzing).)
- **Story delivery.** Short live-action clips found out of order draw the player in. Only five results show per search, so you get cleverer with keywords. (Verified, Game Informer; Search-only, [Vice](https://www.vice.com/en/article/watching-as-detectives-the-truth-behind-her-story).)
- **Reward.** Eureka moments from connecting clips; ambiguity keeps the characters alive after the credits. Barlow refused extra features to protect the concept. (Verified, Game Informer.)
- **Lesson (Inferred).** One tiny action, repeated, each time returning a small piece of story.

---

## 2. Recurring patterns

1. **One verb, learned by doing.** Fibbage (write a lie), Her Story (search a word), Among Us (do a task or report), Obra Dinn (replay, then record). Nobody reads rules first. (Verified, 1.3, 1.5, 1.12, 1.13.)
2. **A voice or a mechanism sets the tempo, and each timer has a reason the player understands.** ONUW's narrator app, Jackbox hosts, the Storyteller, Among Us's task-then-meeting cycle. Push The Button's timer is the last chance to accuse; ONUW's timer leads to the vote. (Verified for ONUW and Push The Button; Inferred for the rest.)
3. **Rescue the stuck player.** Fibbage's "lie for me", Obra Dinn's notebook. Nobody sits blank under a timer. (Verified.)
4. **The reveal is the show.** Fibbage shows every lie then who fooled whom; Obra Dinn plays the death; Decrypto shows the interception. Time and sound go to the reveal, not the question. (Verified and Inferred.)
5. **A visible, countable "I got you".** Points when your lie is picked, an interception token, an ejected impostor, Holmes's location count. (Verified.)
6. **Nobody is out.** TMP ghosts, Clocktower dead votes, ONUW's short games, the Jackbox audience. (Verified.)
7. **Short and replayable, with a clear end.** ONUW minutes, Decrypto 15 to 45, Mysterium 42. Titles that dragged or hid their length (Weapons Drawn, Hunt A Killer, TMP2 for some reviewers) were criticised for it. (Verified and Search-only.)
8. **Feedback on whether you are right.** Hunt A Killer fails where Obra Dinn and Consulting Detective succeed: a sealed answer, a confirm step, a score. (Verified.)
9. **One strong theme in sound and look, applied everywhere.** TMP camp horror, Obra Dinn 1-bit, Mysterium's vision cards. Quality comes from consistency and constraint, not asset volume. (Verified for TMP audio; Search-only for Obra Dinn; Inferred overall.)
10. **Theme is not a substitute for clarity.** Weapons Drawn, Mysterium against strangers, Hunt A Killer. (Search-only and Verified.)
11. **Story is delivered inside turns, shaped by what players did.** Jackbox hosts react to specific choices; Consulting Detective ties each place to a case entry; Her Story rewards each search with a clip. (Verified.)
12. **Playtest questions are plain.** "Does this make sense? Is this fun?" Our fun bar should be testable the same way. (Verified, Jackbox directing.)

---

## 3. Candidate fun-bar criteria

Each is a pass or fail question a person can answer after playing once. Suggested method: a first-timer plays with no coaching while a second person watches and logs. This is a **proposal for the founder** to keep, merge, reword or cut.

| # | Criterion | How one play tests it | Evidence |
|---|---|---|---|
| F1 | **Ten-second start.** A first-timer can say what to do within about 10 seconds of any new screen, without reading rules. | Observer notes anyone who asks "what do I do?" or waits. Target: nobody, on any screen. | Pattern 1; Fibbage, Her Story, Built In |
| F2 | **One ask per screen.** Each screen asks for one thing. | Count decisions per screen; two or more fails. | Built In |
| F3 | **A voice runs the tempo.** Between beats, a host line or sound says what just happened and what comes next. No unexplained silence over about 3 seconds. | Observer marks every silent or unexplained gap. | Pattern 2; ONUW, Clocktower, Jackbox |
| F4 | **Every timer has a reason.** Players can say why a timer exists and what happens at zero; no timer runs with nothing to decide. | Ask each player "what was that timer for?" about three timers. | Push The Button, ONUW |
| F5 | **Nobody stares blank.** Anyone stuck gets a rescue (hint, pick-for-me, skip) before the clock ends. | Observer logs anyone who ran out the clock with no answer. | Fibbage "lie for me", Obra Dinn notebook |
| F6 | **Staged reveal.** Each key answer, vote or discovery has build-up, beat, result and reaction, and takes longer than the input did. | Time input versus reveal for the five biggest moments. | Pattern 4 |
| F7 | **A visible "I got you".** After each round every player can point to a specific moment where they outsmarted someone or were outsmarted, shown on screen. | Ask each player for their best moment; blank answers fail. | Fibbage, Decrypto, Among Us |
| F8 | **The story moves every few minutes.** In any 5-minute stretch something changes in the case, and players can say what. | Pause at random: "what do we know now that we did not know 5 minutes ago?" | Her Story, Consulting Detective; Hunt A Killer as the failure case |
| F9 | **You know your action mattered.** Players can tell what each action changed (a clue found, an opportunity won or lost, a lie caught), with feedback tied to what they did. This is about consequence, not about whether a theory is correct (see section 6, conflict 1). | Ask "did anything you did change what happened?" | Pattern 8 |
| F10 | **Nobody is out or idle.** No player waits more than about 60 seconds with nothing to do or influence. | Observer logs idle stretches per player. | TMP ghosts, Clocktower dead vote |
| F11 | **Moments you remember.** Without prompting, each player names three specific moments afterwards, and laughs, groans or arguments were heard during play. | Debrief with no prompts; count moments and heard reactions. | Jackbox streamer-watching |
| F12 | **One look, one sound.** Art, host voice, music and UI feel like one world, with nothing that looks like a generic template. | Show three screenshots to a stranger: same game? Plus the founder's own "AI slop" check. | Pattern 9 |
| F13 | **Clear end, fair length.** Players know roughly how long the evening is and where they are in it. | At the midpoint ask "how much is left?"; answers should be close. | TMP2 reviewer, Hunt A Killer |
| F14 | **No manual.** If a rule needs more than two sentences it is staged as a host demo or practice round. | Count players who needed a rule repeated mid-game. | Weapons Drawn critics |

Proposal for the founder: keep F1, F3, F6, F7, F8, F9, F11 as the core seven. F2, F4, F5, F10, F13 could merge into those or into a mini-game bar. F12 and F14 may belong with the art and writing passes (AW-390 scope items 3 and 4).

---

## 4. What the patterns imply for Nightcap

These are **proposals for the founder**. Nothing here is decided.

### 4.1 Case 1a (the whole evening)

1. **Make the story the spine and the mini-games the motor.** (Patterns 8, 11.) The founder asked "where is the story unfolding?" Proposal: every round opens with a short staged story beat and ends with a reveal that visibly changes the case board. Each mini-game result changes what the case reveals (a clue unlocked, a suspect shifted, a lie caught), and the host says so out loud.
2. **Use Vesper as the tempo.** (Pattern 2.) One host line to open each segment, one to say what happened, one to say what is next. This is the Jackbox "illusion of awareness" aimed at the founder's "timer after timer" complaint. The engine already holds resolved session state, so lines can cite what players did without any AI deciding state.
3. **Fewer timers, each with a story reason.** (Pattern 2, F4.) For example, a timer tied to a scene event the host announces. A timer with no reason is cut or hidden.
4. **A one-verb, ten-second rule for every round.** (Pattern 1.) If a round needs a rules screen, restage it as a host demo.
5. **A named rival and a score.** (1.10.) Consulting Detective turns failure into a joke by comparing you to a rival with a number. Nightcap could compare the group's deduction to a count of its own, in its own words.
6. **Nobody is out.** (Pattern 6.) Idle or eliminated players keep a role (a voting ghost, a clue-holder). Check against the 2 to 4 player scaling in the GDD.
7. **Close the loop on consequence.** (Pattern 8.) After each clue, action or accusation the host says what changed. It must not say whether a theory is right: the GDD forbids correctness confirmation before final commitment (section 6, conflict 1). No silent boxes.
8. **One night, with a marked midpoint.** (Pattern 7.) The sources point to a clear arc of roughly 30 to 45 minutes. The founder should set the target; the GDD holds the number.
9. **Art on a budget through one constraint.** (Pattern 9.) Pick one visual treatment and apply it everywhere. This supports the founder's open-source pack idea only if one pack, or a few with a shared treatment, is chosen, not a mix of styles.

### 4.2 A quiz mini-game (Battle of Wits)

Proposal for the founder, to settle in the fun gap session.

1. **Make some questions about people, not facts.** (Pattern 5.) "I outsmarted you" is easier to feel when a person fooled a person than when a person beat a question. Do not copy any existing mechanic; the principle is that points come from other players' choices.
2. **Rescue and fairness first.** (Pattern 3, F5.) Every question has a hint or pick-for-me, and is answerable from the case or common knowledge. This answers AW-389 finding 1.
3. **The reveal is the show.** (Pattern 4.) Build-up sound, a host line, the result, then a reaction to who was fooled. Spend more time on the reveal than the question.
4. **Stakes inside the story.** (Pattern 5.) A wrong answer costs something visible and plot-relevant (a clue lost, an alibi believed); a right answer wins something players can see. Tie results to case state.
5. **A timer with a reason and a heartbeat.** (Pattern 2.) Short, visible, with a host line at the halfway point. Window length is to be tuned in playtests; I have no verified number.
6. **One screen, one ask.** (F1, F2.) Question, timer, one input. How-to-play is a 10-second host demo.
7. **A closing flourish.** (Pattern 4; Quiplash and Fibbage final rounds.) A bigger last question gives the segment a finish.
8. **Keep it short.** (Pattern 7, Inferred.) One mini-game inside case 1a should run a few minutes, not take over the evening.

### 4.3 Limits of this research

- Most sources are Wikipedia or review summaries. Few give timer lengths or minutes per round. Before locking numbers, play and time one or two of these games in the founder session.
- Detective Club and the Blood on the Clocktower designer sources were not reachable, so those are thin or missing.
- There is no data from our own audience. F1 to F14 need the next playtest to calibrate.
- Ideas such as a named rival score or a story reason for a timer are my proposals, not findings from any source.

---

## 5. The founder's inspirations against the fun bar

Repo sources (Verified): the fourteen inspirations and their first lessons are in `docs/product/2026-11-15-reset-audit.md` section 3. The founder called that mapping "accurate but simplistic"; the deeper study is task AW-315 (open, due 2027-01-30). This section does not replace AW-315. It only asks what each inspiration teaches about F1 to F14. Web evidence is labelled as in section 1; the link from each inspiration to a criterion is Inferred.

### 5.1 Jackbox

Covered in sections 1.1 to 1.4. Teaches F1, F2, F3 (illusion of awareness), F5 (lie for me), F6, F7 and F11. The recorded first lesson (phones, room code, humour) is already Nightcap's shape. The gap is host-driven pacing and staged reveals, not the platform.

### 5.2 Mario Party

- **What it does.** Board turns, then a mini-game after each full round or on certain spaces, in free-for-all, 2v2, 1v3 and duel formats. Coins from winners; end-of-game bonus stars for things like most mini-games won. Stars can be stolen and items can set traps, which creates swings. Games run a set 20, 40 or 60 turns. (Verified, [Wikipedia](https://en.wikipedia.org/wiki/Mario_Party).)
- **What critics say.** The series leans on luck: IGN is quoted as saying it is "dictated by the dice roll," and some entries were called too long or too short. (Verified, same.)
- **Teaches.** F7 and F6: the swing is the point, but it must be visible and staged. F13: a fixed turn count tells players the end. F10: a mini-game for everyone each round keeps all four players active. Warning for the founder's "big swings, short half-life" law: luck-driven swings were the series' main complaint, so the swing should come from player choices (F7), not dice.
- **Decision it informs.** The beat rule (D-113, a mini-game after every round).

### 5.3 It Takes Two and Split Fiction

- **What the makers say.** The director designs co-op games around two players from the start rather than adding co-op later, and wanted communication to be essential. He pushed for many mechanics and set pieces because repeated mechanics would become "less special." (Verified, [Wikipedia, It Takes Two](https://en.wikipedia.org/wiki/It_Takes_Two_(video_game)).) Abilities are tied to each chapter's theme, and each mechanic takes months of polishing for sequences that may last only minutes. (Verified, [Wikipedia, Split Fiction](https://en.wikipedia.org/wiki/Split_Fiction).)
- **What critics say.** GameSpot praised pacing because new ideas arrive often. (Verified, It Takes Two page.) Split Fiction drew near-universal praise for multiplayer. Script and tone were more mixed. (Verified.)
- **Teaches.** F1 and F14: a new verb each scene, taught in place. F8: the story changes with the mechanic. F11: set pieces create remembered moments. F10: both players always have a job. Counterpoint: Nightcap uses a repeating mini-game loop, so it cannot change verbs every scene without a large content cost; the choice is how many distinct verbs session 1 needs.
- **Decision it informs.** The two-player floor and the "do not use one mechanic three times in session 1" caution already in the audit.

### 5.4 Murdle

- **What it is.** A daily murder-mystery puzzle website and book series modelled on logic grid puzzles; it was a UK Christmas 2023 bestseller and won a British Book Award in 2024. (Verified, [Wikipedia](https://en.wikipedia.org/wiki/Murdle).) The page does not say how first-timers learn or how answers are checked, so those points are not researched here; recall of a grid you fill in and then check is a Recollection.
- **Teaches.** F8 and F9: small steps of deduction, each step reducing the field. F1: one clear task. The risk is that a group evening is not a solo puzzle.
- **Decision it informs.** The Daily Case idea and the one-player question (the audit keeps solo out of sessions 1 to 3).

### 5.5 Dungeon Crawler Carl

- **What it is.** A novel series where the dungeon's controlling system gives crawlers information, adjusts difficulty and manages rewards, including loot boxes for achievements. The contest is streamed to the universe as a game show, and crawlers chase audience favor to attract sponsors. (Verified, [Wikipedia](https://en.wikipedia.org/wiki/Dungeon_Crawler_Carl).) Critics call it funny and never boring, with some jokes and repetition criticised. (Verified.)
- **Teaches.** F3, F7 and F12: the host as voice that comments, rewards and judges every action. The "audience" idea also supports F11 (staged moments with a show feel) and F4 (a game-show clock has a reason). Vesper's design already shares this: she is a character who runs the evening, with a signature "shift" (`docs/design/the-host.md` section 2) and a wink to the couch (section 6.2). The Wink and Reveal are two of her three beats; the fun bar asks for host presence in every segment, not three moments.
- **Decision it informs.** How often Vesper speaks, and how much of the system (rewards, rank) she announces.

### 5.6 Others that bear on party fun

- **Civilization V, RollerCoaster Tycoon.** "One more turn" and the replay goal (D-116). Teaches F13 and F11: a clear end and memorable moments drive a second game. (Recorded lesson only; not researched.)
- **Unravel 2.** Built for two. Same lesson as It Takes Two for F10. (Recorded lesson only.)
- **Skyrim, No Man's Sky, Pokemon, Roblox, Minecraft.** Worlds, companions and creation. Little to say about the fun bar for a first evening; Skyrim, No Man's Sky and Pokemon suggest only that the world keeps changing in view (F8). (Recorded lesson only.)

---

## 6. Candidate criteria against the current GDD

Sources: `docs/gdd/nightcap/01-authoritative-gdd/04-minigame-competitive-pulse.md` (MCP), `.../02-investigation-deduction.md` (INV), `.../09-player-count-scaling.md` (PCS), `docs/gdd/nightcap/04-supporting-design/minigame-idea-bank.md` (Idea bank), and `docs/design/the-host.md` (Host). The three most important conflicts come first. These are readings by me for the founder; nothing is decided here.

### 6.1 The three most important conflicts

1. **F9 as first drafted versus "No correctness confirmation before final commitment."** INV, "Evidence & Fairness" forbids telling players that a theory is right before final commitment, and INV "Progressive Contextual Teaching" forbids explaining "whether their emerging theory is correct." A Murdle-style or Consulting Detective-style confirm step is therefore out for the investigation. I reworded F9 to "your action mattered" (what changed), which the GDD allows ("what state or opportunity changed afterward"). Founder decision needed: is that enough to avoid the Hunt A Killer problem of never knowing where you stand?
2. **F7 (visible "I got you" every round) versus opportunity-first rewards and no hidden outcome manipulation.** MCP, "Reward Boundary" says rewards are priority, access, information, not points, and MCP "Core Laws" says same challenge for all players. The "got you" has to be shown as an opportunity won or lost, in plain view. Most idea-bank cards have rivals play the same fixture independently and compare at a reveal (Idea bank, "Common fixture"), which makes the staged reveal (F6) carry the whole feeling; only the bluff card (Idea bank, "Of Course I Work Here") creates a direct person-versus-person moment.
3. **Beat rule (D-113, a mini-game after every round) versus a fresh verb per scene (It Takes Two).** MCP "Trigger Model" calls for a story-triggered hybrid, not a scheduled transition, which is a third pull: frequency is listed as still TESTING in MCP. Frequent mini-games plus a narrow pool risks the repetition the audit warns about. The fun bar needs a rule for how many distinct verbs session 1 requires.

### 6.2 Agreements

| Criterion | GDD location | How it agrees |
|---|---|---|
| F1, F14 | MCP "Story Fit Rule"; INV "Progressive Contextual Teaching" | The GDD requires plain contextual explanation before first use: what the player is doing, what success or failure changes. Same bar, in the founder's own words. |
| F12 and the "fun first" attitude | MCP "Story Fit Rule" (D-143) | Fun first, openly a game when that is more natural. Supports a distinct look and voice per moment without forcing story skin. |
| F8, F9 (as reworded) | MCP "Design Checks" | "If the score screen vanished, what changed in the murder game?" is the same test. |
| F6, F7 | MCP "Core Laws" | "Big swings, short half-life" fits staged, visible swings. |
| F3 | Host sections 2, 3, 6 | Vesper's shifts, voice rules and the opening, wink and reveal beats already describe a voice-led tempo. |
| F10 | PCS "Core-Loop Parity", "Two-Player Espionage" | Parity at every player count is already a rule; F10 turns it into a stopwatch test. |
| Plain playtest questions | Idea bank, "First playtest question" lines | Same style as F1 to F14. |

### 6.3 Extensions (new to the GDD)

| Criterion | What it adds |
|---|---|
| F3 and F4 | The Host document has three signature beats; the fun bar asks for host presence between every beat and a stated reason for each timer. The MCP page has no timer rule. |
| F5 | The GDD's Accessibility section filters the pool but has no rule for rescuing a stuck player. Compatible if help is open and the same for everyone. |
| F13 | No GDD page I read sets a session length or a visible progress cue. Needs a number from the founder. |
| F2 | No one-ask-per-screen rule. |
| F11 | No test for "memorable moments" in the GDD pages I read. |
| 4.2 item 1 (questions about people) | A new quiz shape, not in the idea bank or MCP. |

### 6.4 Other tensions

| Candidate | GDD location | Tension |
|---|---|---|
| 4.1 item 5, named rival score | MCP "Core Laws": graduated ranking; speed not a standard tie-breaker | Keep it as flavour inside the host's voice, not a second scoreboard. |
| F10, idle under 60 seconds | PCS "Spotlight / Public Attention" | Spotlight moments mean someone is watching while others wait; F10 asks how long. Open. |
| F4, timer needs a reason | MCP "Trigger Model" | Natural windows already exist; a timer should come from the story window. Compatible. |

---

## 7. Sources

Opened and read:

- Jackbox design principles: https://builtin.com/media-gaming/jackbox-games-design-party-pack
- Jackbox directing (PP10): https://jackboxgames.com/blog/behind-the-scenes-of-pp10-directing
- Trivia Murder Party 3 dev diary 5 (audio): https://www.jackboxgames.com/blog/trivia-murder-party-3-dev-diary-5
- Wikipedia: Jackbox Party Pack 6, Trivia Murder Party, Fibbage, Among Us, Ultimate Werewolf, Blood on the Clocktower, Mysterium, Decrypto, Mario Party, It Takes Two, Split Fiction, Murdle, Dungeon Crawler Carl
- Repo: `docs/product/2026-11-15-reset-audit.md`, `docs/roadmap/tasks/AW-315-*.md`, the GDD pages named in section 6, `docs/design/the-host.md`
- Her Story, Game Informer: https://gameinformer.com/b/features/archive/2015/07/03/inside-her-story-the-indie-mystery-game-that-people-can-t-stop-analyzing
- Obra Dinn, Game Developer: https://gamedeveloper.com/design/for-lucas-pope-i-return-of-the-obra-dinn-i-was-a-bunch-of-appealing-design-problems
- Obra Dinn, Em Short: https://emshort.blog/2019/06/06/return-of-the-obra-dinn-lucas-pope/
- Consulting Detective, Kotaku: https://kotaku.com/sherlock-holmes-consulting-detective-is-my-favorite-wa-1792719622
- Hunt A Killer, Room Escape Artist: https://roomescapeartist.com/2017/11/27/hunt-killer-season-1-review/

Seen only as search-result summaries (weaker evidence): Destructoid, Gaming Trend, Shacknews and PC Gamer reviews of Party Packs 6 and 8; Game Industry; Boing Boing; Vice; Automaton; PC Gamer on Obra Dinn; Nintendo Everything; Mojo Nation; Co-op Board Games; Pocket Gamer; No Proscenium; TechRaptor; God Is A Geek.
