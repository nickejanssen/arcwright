---
id: nightcap.design.audio.vesper-voice-script
namespace: nightcap
title: "Vesper Voice Script and Recording Guide"
owner: Nico Janssen
status: draft
review_by: "2027-03-04"
sensitivity: internal
source: authored
tags: [audio, voice, vesper, aw-400, aw-412, aw-438]
supersedes: []
---

# Vesper's one script

**Version:** v2 draft, 16 December 2026
**For:** the founder, reading Vesper's lines at the mic; the line-review skill; Codex's adversarial review; and slice L2b, which records and wires them.
**Issues:** [#697](https://github.com/nickejanssen/arcwright/issues/697), [#635](https://github.com/nickejanssen/arcwright/issues/635), [#695](https://github.com/nickejanssen/arcwright/issues/695)

This is every line Vesper says across the evening, in the order players hear them. It replaces the 45-line script of 4 December, which is in git history. Nothing here is about a specific case. The briefing page and The Truth for case 1a are in a private script on the founder's PC (D-153).

**Where it stands:** the founder approved 10 of these lines as Vesper's voice on 16 December ([his yes](https://github.com/nickejanssen/arcwright/issues/695#issuecomment-7790089501)): LOB-06, OPEN-01, RND-08, HUNT-01, HUNT-02, SNF-03, BOW-05, LCX-06, END-08 and GOT-03. The rest are drafts for his veto at the mic (D-203). Nothing is recorded or wired into the game yet.

## How to read it

- **ID** is stable. A cut line leaves a gap and its number is never used again.
- **Plays when** says the moment. **Pool** means the game picks one of the listed IDs and doesn't repeat one in a session. When a pool is used up, he says nothing.
- **Intent** is what the line is there to do, so a reviewer can ask whether it does it.
- **Caption** is what the screen shows. Ada and Ben stand in for players' names.
- **You say** is what gets recorded. It never contains a player's name. "same" means read the caption.
- **Say it like** is a direction, not words.

## Who Vesper is, for your voice

An old former butler, the dysfunctional boss of a shabby detective agency, The Redacted Group, and your boss (D-173, D-209). Posh, dry, unhurried and in charge. His jokes come from three places: understatement, fond contempt for what his staff just did, and the reflexes of a man who used to serve. Most of his lines have no joke at all. He can drop, mid-line, into something quiet and serious, and that shift is his signature. He never jokes about the death itself. The full standard is the [comedy rule sheet](../fun-redesign/comedy-rule-sheet.md).

## How to record

You read the lines and ElevenLabs Voice Changer makes them Vesper ([#698](https://github.com/nickejanssen/arcwright/issues/698), D-203), so what we need from you is timing and sense. You don't have to do his voice.

1. **First, three lines only:** LOB-06 (dry), SNF-03 (big) and OPEN-01 (serious). Those are converted once each and you say yes or no before you record anything else.
2. **Room.** A small room with soft things in it. Close the windows, turn off fans, put the phone on airplane mode.
3. **Phone.** The voice recorder app is fine. Hold it a hand's width from your mouth, slightly to one side.
4. **Say the ID first**, pause one second, then the line. Two takes each. Say "again" if you fluff one.
5. **One file per section**, named by section: `LOB.m4a`, `HUNT.m4a` and so on. Save them in a folder called `arcwright-voice` outside the arcwright folder, so they stay out of git, and tell the orchestrator.
6. **If a line doesn't come out of your mouth easily**, change it as you read or skip it. Tell us which, and it goes on the never-list in your words.

## What we do to your recordings

- **Cleanup:** pick the take, trim the ends, remove hiss and hum, even out the volume.
- **Voice Changer:** converts your reading into the "Vesper (Nightcap) v1" voice. Your yes on the three test lines comes first, then one batch for the rest, with credits logged (D-195, D-196).
- **Never without your yes:** stitching words from different takes into a line you did not say, or training a clone of your own voice.
- Your recordings stay on your PC until you say where they should live.

## LOB: The agency office (lobby)

Before Start. He greets people by role; names are captions only.

| ID | Plays when | Intent | Caption | Voiced | You say | Say it like |
|---|---|---|---|---|---|---|
| LOB-07 | First player joins. Pool: LOB-07, 08, 09 | Confirm they're in and say what happens next | You're in, detective. Your desk is up on the television. | yes | same | Warm, unhurried |
| LOB-08 | A player joins. Pool: LOB-07, 08, 09 | Confirm another arrival | Another detective. Your name is on a desk, so technically you work here. | yes | same | Dry, pleased |
| LOB-09 | A player joins. Pool: LOB-07, 08, 09 | Confirm another arrival | Good evening, detective. Come in and take a desk. | yes | same | A butler at a front door |
| LOB-06 | Lobby. Everyone has joined and nobody has pressed Start | Get the host to press Start without nagging | That's everyone, so press Start when you're ready. Take your time. I am professionally trained to stand near a wall. | yes | same | Voice test 1, dry. Completely level. No wink on "wall" |
| LOB-10 | The wait is past a minute. Pool: LOB-10, 11, 12 | Fill the wait and show what's coming | We're waiting for the others. Tonight's four games are on the corkboard, if you'd like to size each other up. | yes | same | Conversational |
| LOB-11 | The wait is past a minute. Pool: LOB-10, 11, 12 | Fill the wait and tell latecomers how to join | If you're still on the sofa without a desk, scan the square with your telephone. | yes | same | Helpful |
| LOB-12 | The wait is past a minute. Pool: LOB-10, 11, 12 | Fill the wait | We'll give them another minute. I once waited eleven years for a duchess to come down to dinner. | yes | same | Level, reminiscing |
| LOB-13 | Host's phone joins first | Tell the host they hold Start | You're the host. When everybody has a desk, press Start on your telephone. | yes | same | Clear |

## OPEN: Cold open

The serious shift that is his signature.

| ID | Plays when | Intent | Caption | Voiced | You say | Say it like |
|---|---|---|---|---|---|---|
| OPEN-01 | Cold open. The phone has stopped ringing | Turn a chatting room into detectives in one breath | Finish your drink and fetch your coat. Somebody's been killed. In the morning their family will ask me who did it, and I should very much like to have an answer. | yes | same | Voice test 3, serious. Light for the first sentence. A full second of silence, then quiet and straight to the end |
| OPEN-02 | Cold open, last shot before the door | Move everyone into the story | Coats on. | yes | same | Quiet. Two words, then nothing |

## TUT: Around the practice case

New lines that sit around the founder's tutorial (the tutorial itself is the next section).

| ID | Plays when | Intent | Caption | Voiced | You say | Say it like |
|---|---|---|---|---|---|---|
| TUT-01 | Practice reveal, most of the room got it right. Pool: TUT-01, 02, 03 | Mark a good result | Most of you got it. That is more or less the whole job. | yes | same | Mild approval |
| TUT-02 | Practice reveal, most of the room got it right. Pool: TUT-01, 02, 03 | Mark a good result | You solved it. Now do that again on a real case. | yes | same | Brisk |
| TUT-03 | Practice reveal, most of the room got it right. Pool: TUT-01, 02, 03 | Mark a good result | Correct. I had prepared some words of comfort and shall save them for later. | yes | same | Level |
| TUT-04 | Practice reveal, most of the room got it wrong. Pool: TUT-04, 05, 06 | Mark a miss without discouraging | Most of you missed it. Read what you found before you decide who did it. | yes | same | Patient |
| TUT-05 | Practice reveal, most of the room got it wrong. Pool: TUT-04, 05, 06 | Mark a miss without discouraging | Not this time. This is why we practise on a lavatory. | yes | same | Dry |
| TUT-06 | Practice reveal, most of the room got it wrong. Pool: TUT-04, 05, 06 | Mark a miss without discouraging | That's all right. The next one has proper clues, and you'll have your notebook. | yes | same | Kind |
| TUT-07 | The room skips the practice: the 20-second Previously card | Recap the four rules in one breath | You know how this goes. Sleuths buy searches, you choose what to share, games win you more sleuths, and at Last Call you name the culprit. | yes | same | Brisk, counting on his fingers |

## HTP: The practice case (the founder's script)

These are the founder's words, copied from `nightcap/agency-race-1a.arc.json` (beat `how_to_play`) by position. They stay word for word (D-200). The line checker reports on them and never rewrites them.

One change is approved and not yet in the game: in HTP-18, "like Nico" becomes "like some of you" in the voice and a real player's name from the room in the caption ([#680](https://github.com/nickejanssen/arcwright/issues/680), founder's yes on 16 December 2026). Slice L4a builds it. The row below shows it as approved.

| ID | Speaker | Caption | You say |
|---|---|---|---|
| HTP-01 | Vesper | You’re all detectives. Your job is to catch the culprit and build the strongest case. Before I send you out, let me show you the assignment that made me stop answering calls from upstairs. | same |
| HTP-02 | Cleaning team · on the fifth flush | Go, go, go. | same |
| HTP-03 | Vesper | The cleaning team found stains in the upstairs toilet bowl. Dark amber, according to the report. They exclaimed in horror, flushed five times, and hurried out as quietly as people can while coughing and choking. | same |
| HTP-04 | Vesper | They worked in shifts. One held their breath, ran in, cleaned whatever they could reach, then came back out for air. Then the next one went in. I still hold my breath when someone says, “I’ll be quick.” | same |
| HTP-05 | Vesper | Nancy heard everything from downstairs. She was shocked, appalled, and embarrassed. And for the first time that morning, she wondered whether her husband was the perfect angel she’d always taken him for. | same |
| HTP-06 | Nancy texts | Hey… did you flush after you wrestled the porcelain into submission this morning? | same |
| HTP-07 | Nigel texts | Of course! Im just a sweet angel man… btw honey its a natural function. You can just call it going to the potty. | same |
| HTP-08 | Vesper | Nancy looked back at her own chair. It hadn’t been her butt. Surely she’d remember. Wouldn’t she? | same |
| HTP-09 | Vesper | Then she spotted Lula, their boxer. Her butt was much too skinny for the upstairs toilet. She was, however, exactly evil enough to find a way. | same |
| HTP-10 | Vesper | Freddy, their doodle, had the necessary dimensions. But he was far too sweet to leave a mess behind, or so she believed. | same |
| HTP-11 | Vesper | Nigel was out of the question. Nancy felt blessed he’d come into her life with a six-pack and never put on weight. | same |
| HTP-12 | Vesper | And Nancy herself? She had done it and forgotten before. Never in the upstairs bathroom. Except four or five times in the last year. | same |
| HTP-13 | Vesper | So Nancy hired a detective agency to get to the bottom of it. Mine. I had just sat down to lunch. | same |
| HTP-14 | Vesper | This map shows where you can investigate. Investigating things costs “sleuths.” You can pick places, people, or objects, then pick what and how you want to investigate. | same |
| HTP-15 | Vesper | For example, interviewing the cleaning team cost one sleuth. | same |
| HTP-16 | Vesper | Forgot what they said? Notebook. I had “five times” written down before I’d even taken my first bite. | same |
| HTP-17 | A detective | Five flushes? Nigel’s obviously lying. | same |
| HTP-18 | Vesper | You can keep a finding to yourself or put it in front of the whole room. Sometimes sharing helps everyone catch up (if you’re a sweet angel like Ada). If at times you’re inclined to be a little naughty like Lula, you can share something you found with everyone to cause chaos, confusion, and awe at your brilliance. | You can keep a finding to yourself or put it in front of the whole room. Sometimes sharing helps everyone catch up (if you’re a sweet angel like some of you). If at times you’re inclined to be a little naughty like Lula, you can share something you found with everyone to cause chaos, confusion, and awe at your brilliance. |
| HTP-19 | Vesper | Who flushed five times? | same |
| HTP-20 | Vesper | Exactly. And you were all ready to take the six-pack into custody. | same |
| HTP-21 | Vesper | Out of sleuths? Your findings are still in your Notebook. | same |
| HTP-22 | Vesper | A mini-game win can earn you another sleuth and keep your investigation moving. | same |
| HTP-23 | Vesper | At Last Call, file your best case: who did it, why, how, and what backs you up. More about that later... | same |
| HTP-24 | Vesper | Right. Briefing room. I’ve put us on the ground floor. | same |

## BRF: Briefing room (lines every case uses)

The case's own briefing page is in the private case script. These frame it.

| ID | Plays when | Intent | Caption | Voiced | You say | Say it like |
|---|---|---|---|---|---|---|
| BRF-01 | Page one opens | Point eyes at the case file | This is tonight's file. I'll read it once, and it stays on your telephone. | yes | same | Settling in |
| BRF-02 | The first person on page one is read out | Teach the first-read pin | I'll read you the names. Tap the one you'd bet on now. Nobody sees it but you. | yes | same | Clear |
| BRF-03 | Tonight's card appears | Present the four mini-games and that they pay | There are four games tonight, one after each stretch of work. Win one and you get more sleuths to spend. | yes | same | Game-show host, held in check |
| BRF-04 | End of the briefing, sleuth counter lands on the phones | Hand over the budget | Those are your sleuths for tonight. Please don't spend them all in the first room. | yes | same | A butler handing over petty cash |

## RND: Round cards and teases

One line per round card, one tease a minute before each mini-game.

| ID | Plays when | Intent | Caption | Voiced | You say | Say it like |
|---|---|---|---|---|---|---|
| RND-08 | Round 1 card | Tell players the one thing to do now and where the price is | Round one. Tap a place on your map to search it. The pin shows how many sleuths it costs. | yes | same | Brisk and clear. A man giving directions he has given before |
| RND-09 | Round 2 card, page two of the file | Separate shared knowledge from private | Round two. This is what the table knows. What you know is your own affair. | yes | same | Measured |
| RND-10 | Round 3 card | Raise the urgency | Round three. The police are on their way, and I should like to solve it before they can take the credit. | yes | same | Quicker, amused |
| RND-11 | One minute before Search and Find | Warn and name the game | One minute, then Search and Find. Spend your sleuths now. You can win more in the game. | yes | same | Brisk |
| RND-12 | One minute before Alibi Hour | Warn and name the game | One minute, then Alibi Hour, with a sleuth for whoever wins. Start thinking of something plausible to say about your friends. | yes | same | Sly |
| RND-13 | One minute before the lock race | Warn and name the game | One minute, then there's a lock to open, with a sleuth for whoever opens it best. Finish what you're reading. | yes | same | Brisk |
| RND-14 | One minute before Battle of Wits | Warn, name the game, state that the prize is the biggest | One minute, then Battle of Wits. It pays the most of anything tonight. | yes | same | A little grand |

## HUNT: Reactions while players search

At most one line every 40 seconds. When a pool is empty he says nothing.

| ID | Plays when | Intent | Caption | Voiced | You say | Say it like |
|---|---|---|---|---|---|---|
| HUNT-03 | First find of a round. Pool: HUNT-03, 04, 05 | Mark that the case has started moving | That's our first find of the round. It's in your notebook. | yes | same | Interested |
| HUNT-04 | First find of a round. Pool: HUNT-03, 04, 05 | Mark the first find | Somebody has found something already. The rest of you may begin. | yes | same | Dry |
| HUNT-05 | First find of a round. Pool: HUNT-03, 04, 05 | Mark the first find | And we have a find. Read all of it before you believe it. | yes | same | Advising |
| HUNT-01 | Hunt, the moment a player shows a find to the table. One of a pool of at least 3 | Get heads up to the TV to read what was shared | Ada has shared a find. It's on the TV, so have a read. | yes | One of you has shared a find. It's on the TV, so have a read. | Interested, unhurried. He wants to read it too |
| HUNT-06 | A player shows a find to the table. Pool: HUNT-01, 06, 07 | Get heads up to the TV | Something new on the table. Have a look, it may change your mind. | yes | same | Unhurried |
| HUNT-07 | A player shows a find to the table. Pool: HUNT-01, 06, 07 | Get heads up to the TV | One of you has shared. That is not at all how I trained you, and I'm very pleased. | yes | same | Mock dismay, then fond |
| HUNT-08 | A player has kept several finds in a row. Pool: HUNT-08, 09, 10 | Make hoarding visible without saying who | One of you hasn't shared a thing in some time. I mention it purely to cause trouble. | yes | same | Pleasant |
| HUNT-09 | A player has kept several finds in a row. Pool: HUNT-08, 09, 10 | Make hoarding visible | Somebody is building quite a collection and showing it to nobody. | yes | same | Observing |
| HUNT-10 | A player has kept several finds in a row. Pool: HUNT-08, 09, 10 | Make hoarding visible and remind them sharing exists | If you're sitting on something, you can put it in front of the room from your notebook. | yes | same | Helpful, pointed |
| HUNT-11 | A player has done nothing for a while. Pool: HUNT-11, 12, 13 | Unstick a player without singling them out | If you're not sure where to go, pick a place nobody has searched. | yes | same | Kind |
| HUNT-12 | A player has done nothing for a while. Pool: HUNT-11, 12, 13 | Unstick a player | If you're stuck, try talking to somebody on the map. People tell you things. | yes | same | Confiding |
| HUNT-13 | A player has done nothing for a while. Pool: HUNT-11, 12, 13 | Unstick a player | Read your notebook again. There's usually a name in it you've skated over. | yes | same | Quiet |
| HUNT-02 | Round card, a Tip-off goes to whoever has won the fewest prizes. One of a pool of at least 3 | Say who is getting help, why, and what it is, so it doesn't feel rigged | Ben has won the least so far, so the agency is paying for a search. Try somewhere nobody has looked. | yes | One of you has won the least so far, so the agency is paying for a search. Try somewhere nobody has looked. | Kind, a little formal. He is pressing a tip into someone's hand |
| HUNT-14 | A Tip-off is handed out. Pool: HUNT-02, 14, 15 | Say who is helped and why | A tip from the agency, for a detective who has won the least so far. It's on your telephone. | yes | same | Discreet |
| HUNT-15 | A Tip-off is handed out. Pool: HUNT-02, 14, 15 | Say who is helped and why | The games haven't been kind to one of you, so this search is free. Use it well. | yes | same | Kind, formal |
| HUNT-16 | A player runs out of sleuths in rounds one to three; silent in the final search. Pool: HUNT-16, 17, 18 | Say what they can still do | You're out of sleuths until you win some. You can still read, share and think. | yes | same | Plain |
| HUNT-17 | A player runs out of sleuths in rounds one to three; silent in the final search. Pool: HUNT-16, 17, 18 | Say how to get more | That's your last sleuth spent. Win the next game and you'll have another. | yes | same | Plain |
| HUNT-18 | A player runs out of sleuths in rounds one to three; silent in the final search. Pool: HUNT-16, 17, 18 | Mark it and point to the notebook | Somebody has spent everything. I recognise the look from several heirs I have dressed. | yes | same | Fond, weary |

## SNF: Search and Find

His own pools for this game. Win lines here never play after another game.

| ID | Plays when | Intent | Caption | Voiced | You say | Say it like |
|---|---|---|---|---|---|---|
| SNF-04 | Rules card | Teach the game | Search and Find. Tap each thing on the list when you spot it. First to tap it keeps it, and a wrong tap freezes you for a moment. | yes | same | Fast and clear |
| SNF-03 | Search and Find only, the winner is announced. One of Search and Find's own pool of at least 3; each mini-game gets its own pool of win lines and this one never plays after the other three | Crown the winner, say what they won, and react to what this game had everyone doing | Ada wins! Another sleuth to spend on the case. The rest of you found some really excellent floor. | yes | We have a winner! That's another sleuth to spend on the case. The rest of you found some really excellent floor. | Voice test 2, big. Full announcer for two sentences, then drop to dry for the last |
| SNF-05 | Winner announced. Pool: SNF-03, 05, 06 | Crown the winner | Ada wins Search and Find, and a sleuth with it. Beautifully spotted. | yes | Search and Find has a winner, and the winner gets a sleuth. Beautifully spotted. | Proud |
| SNF-06 | Winner announced. Pool: SNF-03, 05, 06 | Crown the winner | We have our winner. I have employed housemaids with worse eyes. | yes | We have our winner. I have employed housemaids with worse eyes. | Admiring, dry |
| SNF-07 | A player taps empty floor and freezes. Pool: SNF-07, 08, 09 | Explain the freeze as it happens | Nothing there, so you're frozen for a moment. | yes | same | Quick |
| SNF-08 | A player taps empty floor and freezes. Pool: SNF-07, 08, 09 | Explain the freeze | That was carpet, so you're frozen for a second. | yes | same | Gentle |
| SNF-09 | A player taps empty floor and freezes. Pool: SNF-07, 08, 09 | Explain the freeze | Wrong spot. You'll thaw. | yes | same | Quick |
| SNF-10 | Ten seconds left. Pool: SNF-10, 11, 12 | Signal the finish | Ten seconds. | yes | same | Sharp |
| SNF-11 | Ten seconds left. Pool: SNF-10, 11, 12 | Signal the finish | Ten seconds, and there's still something on that list. | yes | same | Urging |
| SNF-12 | Ten seconds left. Pool: SNF-10, 11, 12 | Signal the finish | Last ten seconds. Look low. | yes | same | Stage whisper |

## ALI: Alibi Hour

| ID | Plays when | Intent | Caption | Voiced | You say | Say it like |
|---|---|---|---|---|---|---|
| ALI-04 | Rules card | Teach the game | Alibi Hour. I'll ask a question about one of you. They write the true answer, everyone else writes a believable lie, and then you all vote for the one you think is true. | yes | same | Clear, one step per clause |
| ALI-05 | Writing begins, shown to the room | Tell players to write now | Write your answer on your telephone. If the question's about you, tell the truth. If it isn't, write a lie we'll believe. | yes | same | Brisk |
| ALI-06 | Voting begins | Tell players to vote now | They're all up. Vote for the one you believe. | yes | same | Brisk |
| ALI-07 | A lie takes the most votes. Pool: ALI-07, 08, 09 | Reward the best liar | Your favourite answer was made up about five feet away from you. | yes | same | Delighted |
| ALI-08 | A lie takes the most votes. Pool: ALI-07, 08, 09 | Reward the best liar | That one was a lie, and it took the room. Points to its author. | yes | same | Plain |
| ALI-09 | A lie takes the most votes. Pool: ALI-07, 08, 09 | Reward the best liar | Entirely invented. I should like that person to write my references. | yes | same | Admiring |
| ALI-10 | Most players find the truth. Pool: ALI-10, 11, 12 | Mark that the truth was found | That was the true one, and most of you found it. | yes | same | Plain |
| ALI-11 | Most players find the truth. Pool: ALI-10, 11, 12 | Mark that the truth was found | You know each other. How inconvenient for the liars. | yes | same | Dry |
| ALI-12 | Most players find the truth. Pool: ALI-10, 11, 12 | Mark that the truth was found | You found the true one. Well spotted. | yes | same | Level |
| ALI-13 | Game winner announced. Pool: ALI-13, 14, 15 | Crown the winner and name the prize | Ada wins Alibi Hour, and a sleuth with it. | yes | We have the winner of Alibi Hour. That's a sleuth for them. | Announcer |
| ALI-14 | Game winner announced. Pool: ALI-13, 14, 15 | Crown the winner | Ada is the best liar in the room. There's a sleuth in it for you. | yes | We have the best liar in the room. There's a sleuth in it for you. | Announcer, then confiding |
| ALI-15 | Game winner announced. Pool: ALI-13, 14, 15 | Crown the winner | Ada wins. I shall be counting the spoons. | yes | We have a winner. I shall be counting the spoons. | Level |

## LCK: The lock race

Written to fit either version until the founder's comparison play.

| ID | Plays when | Intent | Caption | Voiced | You say | Say it like |
|---|---|---|---|---|---|---|
| LCK-03 | Rules card | Teach the goal | There's a lock on your telephone. Open as much of it as you can before the clock stops. Whoever gets furthest wins. | yes | same | Tense, clear |
| LCK-04 | The lead changes. Pool: LCK-04, 05, 06 | Turn heads to the TV | New leader. | yes | same | Sharp |
| LCK-05 | The lead changes. Pool: LCK-04, 05, 06 | Turn heads to the TV | Somebody has just gone in front. | yes | same | Quick |
| LCK-06 | The lead changes. Pool: LCK-04, 05, 06 | Turn heads to the TV | And the lead's been stolen. | yes | same | Delighted |
| LCK-07 | A player just misses. Pool: LCK-07, 08, 09 | Mark a near miss | So close. Again. | yes | same | Urging |
| LCK-08 | A player just misses. Pool: LCK-07, 08, 09 | Mark a near miss | A hair off. | yes | same | Wincing |
| LCK-09 | A player just misses. Pool: LCK-07, 08, 09 | Mark a near miss | Nearly. Breathe out first. | yes | same | Coaching |
| LCK-10 | Winner announced. Pool: LCK-10, 11, 12 | Crown the winner and name the prize | Ada wins the lock race, and a sleuth with it. | yes | We have the winner of the lock race. That's a sleuth for them. | Announcer |
| LCK-11 | Winner announced. Pool: LCK-10, 11, 12 | Crown the winner | Ada had the steadiest hands in the room. That's a sleuth. | yes | Steadiest hands in the room. That's a sleuth. | Impressed |
| LCK-12 | Winner announced. Pool: LCK-10, 11, 12 | Crown the winner | Ada wins. I shan't ask where you learned that. | yes | We have a winner. I shan't ask where you learned that. | Level, slightly alarmed |

## BOW: Battle of Wits, including the van

Fourteen questions, so he doesn't speak after every one. When a pool is empty he says nothing.

| ID | Plays when | Intent | Caption | Voiced | You say | Say it like |
|---|---|---|---|---|---|---|
| BOW-06 | Rules card | Teach lives and scoring | Battle of Wits. You each have two hearts, and a wrong answer costs one. Outlast the others to win. | yes | same | Big, clear |
| BOW-07 | The prize is shown | State the stakes | Tonight's biggest prize. The winner takes two sleuths into the final search. | yes | same | Grand |
| BOW-08 | One player gets a hard one right. Pool: BOW-08, 09, 10 | Praise a right answer | Correct, and on your own. | yes | same | Impressed |
| BOW-09 | One player gets a hard one right. Pool: BOW-08, 09, 10 | Praise a right answer | Only one of you knew that. Well done. | yes | same | Fond |
| BOW-10 | One player gets a hard one right. Pool: BOW-08, 09, 10 | Praise a right answer | Quite right, detective. | yes | same | Level |
| BOW-11 | A fast wrong answer. Pool: BOW-11, 12, 13 | React to a wrong answer | Wrong, I'm afraid. | yes | same | Gentle |
| BOW-12 | A fast wrong answer. Pool: BOW-11, 12, 13 | React to a wrong answer | That was very quick. It was not very right. | yes | same | Dry |
| BOW-13 | A fast wrong answer. Pool: BOW-11, 12, 13 | React to a wrong answer | Not that one. | yes | same | Quick |
| BOW-14 | Everybody is right. Pool: BOW-14, 15, 16 | React to a clean sweep | All of you. Good. | yes | same | Pleased |
| BOW-15 | Everybody is right. Pool: BOW-14, 15, 16 | React to a clean sweep | Every one of you knew that. They'll get harder. | yes | same | A promise |
| BOW-16 | Everybody is right. Pool: BOW-14, 15, 16 | React to a clean sweep | Full marks, all of you. | yes | same | Wistful |
| BOW-17 | Nobody is right. Pool: BOW-17, 18, 19 | React to a blank | Nobody got that one. | yes | same | Plain |
| BOW-18 | Nobody is right. Pool: BOW-17, 18, 19 | React to a blank | Not one of you. We shall never mention it outside this room. | yes | same | Discreet |
| BOW-19 | Nobody is right. Pool: BOW-17, 18, 19 | React to a blank | That one beat the lot of you. | yes | same | Sympathetic |
| BOW-20 | A player drops to one heart. Pool: BOW-20, 21, 22 | Flag the danger | That's your last heart. | yes | same | Quiet |
| BOW-21 | A player drops to one heart. Pool: BOW-20, 21, 22 | Flag the danger | One heart left. Take your time with the next one. | yes | same | Kind |
| BOW-22 | A player drops to one heart. Pool: BOW-20, 21, 22 | Flag the danger | One more wrong answer and you're out, and into the van. | yes | same | Warning |
| BOW-05 | Battle of Wits, the lifeline is given to the player in last place. One of a pool of at least 3 | Say out loud that the player is being helped, and how (D-202) | Ben, you're in last place, so I've removed two of the wrong answers. I shall tell people you managed alone. | yes | You're in last place, so I've removed two of the wrong answers. I shall tell people you managed alone. | Low and discreet, as if returning something embarrassing found in a guest's room |
| BOW-23 | The lifeline, last place. Pool: BOW-05, 23, 24 | Announce the help | Ben, you're behind, so I've taken two wrong answers away. It's between the two that are left. | yes | You're behind, so I've taken two wrong answers away. It's between the two that are left. | Low |
| BOW-24 | The lifeline, last place. Pool: BOW-05, 23, 24 | Announce the help | Ben gets a hand with this one. Two of the wrong answers have gone. | yes | One of you gets a hand with this one. Two of the wrong answers have gone. | Plain |
| BOW-25 | A player loses their last heart. Pool: BOW-25, 26, 27 | Explain the van | That's both hearts. You're out, and in the van now. Keep answering. There's no prize, only pride. | yes | same | Consoling |
| BOW-26 | A player loses their last heart. Pool: BOW-25, 26, 27 | Explain the van | Out, and into the van. You still get every question, and I still keep score. | yes | same | Brisk |
| BOW-27 | A player loses their last heart. Pool: BOW-25, 26, 27 | Explain the van | Off to the van with you. You can keep answering. There's a blanket. | yes | same | Fond |
| BOW-28 | Game winner announced. Pool: BOW-28, 29, 30 | Crown the winner and name the prize | Ada wins Battle of Wits, and two sleuths for the final search. | yes | We have the winner of Battle of Wits. That's two sleuths for the final search. | Full announcer |
| BOW-29 | Game winner announced, only when one player is left with hearts. Pool: BOW-28, 29, 30 | Crown the winner | Ada is the last detective standing. Two sleuths. | yes | The last detective standing. Two sleuths. | Full announcer |
| BOW-30 | Game winner announced. Pool: BOW-28, 29, 30 | Crown the winner | Ada wins. Somebody has been reading in my library. | yes | We have a winner. Somebody has been reading in my library. | Proud, suspicious |
| BOW-34 | Battle of Wits ends on the question limit with players who can't be separated | Announce a shared win | That's every question, and I can't separate you. You share it. | yes | same | Impressed |
| BOW-31 | Best score in the van, at the end. Pool: BOW-31, 32, 33 | Credit the van without implying a prize | And the best detective in the van is Ben. It wins you nothing at all, and it was magnificent. | yes | And we have the best detective in the van. It wins you nothing at all, and it was magnificent. | Ceremonial |
| BOW-32 | Best score in the van, at the end. Pool: BOW-31, 32, 33 | Credit the van | Ben had the best score in the van. Very well played. | yes | And somebody had the best score in the van. Very well played. | Warm |
| BOW-33 | Best score in the van, at the end. Pool: BOW-31, 32, 33 | Credit the van | Ben kept getting them right long after it stopped mattering. | yes | One of you kept getting them right long after it stopped mattering. | Wry |

## TIE: A mini-game nobody wins

Any of the four games, when it ends level and nobody gets the prize.

| ID | Plays when | Intent | Caption | Voiced | You say | Say it like |
|---|---|---|---|---|---|---|
| TIE-01 | A mini-game ends with no winner. Pool: TIE-01, 02, 03 | Say plainly that nobody gets the prize | That's a tie, so nobody gets the prize this time. | yes | same | Plain |
| TIE-02 | A mini-game ends with no winner. Pool: TIE-01, 02, 03 | Say plainly that nobody gets the prize | Dead level. No winner, and no prize. | yes | same | Brisk |
| TIE-03 | A mini-game ends with no winner. Pool: TIE-01, 02, 03 | Say plainly that nobody gets the prize | A draw. I shall keep the prize somewhere safe, about my person. | yes | same | Level |

## SWP: Final search

| ID | Plays when | Intent | Caption | Voiced | You say | Say it like |
|---|---|---|---|---|---|---|
| SWP-01 | Final search opens | Tell players to spend everything | Last look. Spend everything, because sleuths are worth nothing after this. | yes | same | Urgent, clear |
| SWP-02 | One minute left | Time check | One minute. If there's a door you've been meaning to open, open it. | yes | same | Urging |
| SWP-03 | Thirty seconds left | Time check | Thirty seconds. | yes | same | Sharp |
| SWP-04 | Ten seconds left | Close the search | Ten seconds, detectives. Notebooks next. | yes | same | Calm |

## LCX: Last Call, explained

Draft wording for #632, to follow the approved first line.

| ID | Plays when | Intent | Caption | Voiced | You say | Say it like |
|---|---|---|---|---|---|---|
| LCX-06 | Last Call explainer, first line. Draft wording for #632 | Say what Last Call asks for and that sealing is final | This is Last Call. Answer four questions on your phone: who did it, why, how, and what proves it. Once you seal your report, you can't change it. | yes | same | Slower than the rest of the night. Let each of the four land |
| LCX-02 | Explainer, second line | Say how scoring works | Each card you get right is a point. Get all four and you've solved it. If more than one of you manages that, the mini-games decide between you. | yes | same | A clerk who enjoys the rules |
| LCX-07 | Explainer, third line | Say who wins if nobody solves it | If nobody gets all four, the most points wins, as long as it's two or more. A tie goes to sudden death. | yes | same | Even |
| LCX-08 | Explainer, fourth line | Say what happens if the culprit is missed | If none of you names the right person, they get away, and I won't tell you who it was. You'll have to come back for them. | yes | same | Quiet |
| LCX-09 | Explainer, last line: the tip | Give the one tip | One tip. Your four answers should tell the same story, so read your notebook before you start. | yes | same | Confiding |
| LCX-10 | Explainer hands over to the phones | Tell players what to tap | Press Start my report when you're ready. | yes | same | Plain |
| LCX-11 | One minute left to file. Pool: LCX-11, 12, 13 | The one nudge | One minute. If your report's finished, seal it. | yes | same | Low |
| LCX-12 | One minute left to file. Pool: LCX-11, 12, 13 | The one nudge | One minute left. A guess might score. A blank can't. | yes | same | Low |
| LCX-13 | One minute left to file. Pool: LCX-11, 12, 13 | The one nudge | One minute, detectives. Trust the first thing that made you sit up. | yes | same | Low |

## END: The reveal and a solved case

The Truth itself is in the private case script.

| ID | Plays when | Intent | Caption | Voiced | You say | Say it like |
|---|---|---|---|---|---|---|
| END-09 | All accusations flip and everyone named the same person. Pool: END-09, 26, 27 | React to the spread without hinting whether it's right | You all named the same person. You are either very good or very contagious. | yes | same | Level |
| END-10 | All accusations flip and the room is split. Pool: END-10, 11, 28 | React to the spread without hinting | You don't agree. Look at each other's answers for a moment before I say anything. | yes | same | Slow |
| END-11 | All accusations flip and the room is split. Pool: END-10, 11, 28 | React to the spread without hinting | There they are. You may begin blaming one another. | yes | same | Pleasant |
| END-26 | All accusations flip and everyone named the same person. Pool: END-09, 26, 27 | React to a unanimous room without hinting whether it's right | One name, from all of you. Let's see. | yes | same | Quiet |
| END-27 | All accusations flip and everyone named the same person. Pool: END-09, 26, 27 | React to a unanimous room without hinting | You agree. I find that deeply unnerving. | yes | same | Level |
| END-28 | All accusations flip and the room is split. Pool: END-10, 11, 28 | React to a split room without hinting | More than one name up there. Somebody is about to be unbearable. | yes | same | Anticipating |
| END-12 | Somebody named the culprit, before The Truth plays | Hand over to The Truth | Sit still for this part. Somebody deserves to have it told properly. | yes | same | Grave |
| END-08 | Verdict, the case was solved | Give the win its weight and close what the cold open started | You got them. In the morning I shall telephone that family, and because of you I'll have a name to give them. Well done. | yes | same | Quiet. Proud of them and slightly annoyed to be moved. "Well done" almost under his breath |
| END-13 | Verdict, solved. Pool: END-08, 13, 14 | Give the win its weight | That's the one. All those scraps, and you made them into the truth. I'm proud of you. | yes | same | Quiet, sincere |
| END-14 | Verdict, solved. Pool: END-08, 13, 14 | Give the win its weight | Solved. Go and have a drink, detectives. You've earned the good glasses. | yes | same | Warm |
| END-15 | Winner, one solver. Pool: END-15, 16, 17 | Say who won and why | Ada named all four, so the evening is Ada's. | yes | One of you named all four, so the evening is theirs. | Clear |
| END-16 | Winner, one solver. Pool: END-15, 16, 17 | Say who won and why | Four cards, four right. Ada wins. | yes | Four cards, four right. We have our detective. | Clear |
| END-17 | Winner, one solver. Pool: END-15, 16, 17 | Say who won and why | Only Ada had the whole of it. Stand up, please, I want to do this correctly. | yes | Only one of you had the whole of it. Stand up, please, I want to do this correctly. | Ceremonial |
| END-18 | Verdict, several solvers and one of them won more mini-games. Pool: END-18, 19, 20 | Say who won and why | More than one of you solved it. Ada won more of the games, so the evening goes to Ada. | yes | More than one of you solved it, so it goes to whoever won more of the games. | Clear |
| END-19 | Verdict, several solvers and one of them won more mini-games. Pool: END-18, 19, 20 | Say who won and why | More than one of you had it. It comes down to the games, and the games say Ada. | yes | More than one of you had it. It comes down to the games. | Clear |
| END-20 | Verdict, several solvers and one of them won more mini-games. Pool: END-18, 19, 20 | Say who won and why | An embarrassment of detectives. Ada takes it on the games. | yes | An embarrassment of detectives. This one is settled on the games. | Delighted |
| END-21 | Verdict, decided on placings: several solvers with the same number of game wins | Say how the tie was broken | More than one of you solved it and you won the same number of games, so it goes to whoever placed higher in them. | yes | same | Clear |
| END-22 | Verdict, several solvers who can't be separated | Announce a shared win | More than one of you solved it, and I can't put a card between you. You share the evening. | yes | same | Pleased |
| END-23 | Verdict, culprit named but nobody got all four, one player closest. Pool: END-23, 24, 25 | Name the closest detective as the winner | You found them, but nobody had the whole case. Ada had the most, so Ada takes the evening. | yes | You found them, but nobody had the whole case. One of you had the most, and takes the evening. | Even |
| END-24 | Verdict, culprit named but nobody got all four, one player closest. Pool: END-23, 24, 25 | Name the closest detective as the winner | Right person, unfinished case. Ada came closest, and the evening is Ada's. | yes | Right person, unfinished case. One of you came closest, and the evening is theirs. | Grudging |
| END-25 | Verdict, culprit named but nobody got all four, one player closest. Pool: END-23, 24, 25 | Name the closest detective as the winner | They won't be sleeping at home tonight, thanks largely to Ada. We'll do the paperwork properly next time. | yes | They won't be sleeping at home tonight, thanks largely to one of you. We'll do the paperwork properly next time. | Dry |

## GOT: They got away

These play only when nobody named the culprit, except GOT-08 to 10. If anybody named them, The Truth plays and the verdict comes from the END section (D-192). Nothing here may hint at who it was or which cards were right. The sample's GOT-03 is the pool's first line.

| ID | Plays when | Intent | Caption | Voiced | You say | Say it like |
|---|---|---|---|---|---|---|
| GOT-04 | Escape scene (nobody named the culprit), over the door swinging | Announce the escape | They've gone. | yes | same | Flat. Let the door finish |
| GOT-05 | The file is stamped CASE STILL OPEN (nobody named the culprit) | State that the answer stays secret | I know who it was, and I'm not going to tell you. You'll have to come back and catch them. | yes | same | Low, then a challenge |
| GOT-03 | Verdict, nobody named the culprit and one player came closest. Pool: GOT-03, 06, 07 | Announce a loss with a winner in it, without hinting at the answer | They got away. Ada got closer than the rest of you, so the evening is Ada's. I have never been so moderately proud. | yes | They got away. One of you got closer than the rest, so the evening is theirs. I have never been so moderately proud. | Flat disappointment, then warm up only as far as "moderately" |
| GOT-06 | Verdict, nobody named the culprit and one player came closest. Pool: GOT-03, 06, 07 | Name the closest detective as the winner | Nobody had all of it. Ben had the most, so Ben takes the evening. | yes | Nobody had all of it. One of you had the most, so the evening is theirs. | Even |
| GOT-07 | Verdict, nobody named the culprit and one player came closest. Pool: GOT-03, 06, 07 | Name the closest detective as the winner | Unsolved. But Ben was nearly a detective, and tonight nearly is enough. | yes | Unsolved. But one of you was nearly a detective, and tonight nearly is enough. | Grudging, fond |
| GOT-08 | Verdict, nobody got two cards right, whether or not the culprit was named. Pool: GOT-08, 09, 10 | Say nobody won and why | Nobody got two cards right, so nobody wins tonight. | yes | same | Plain |
| GOT-09 | Verdict, nobody got two cards right, whether or not the culprit was named. Pool: GOT-08, 09, 10 | Say nobody won | No winner this evening. It was a good case. It deserved a second look. | yes | same | Gentle |
| GOT-10 | Verdict, nobody got two cards right, whether or not the culprit was named. Pool: GOT-08, 09, 10 | Say nobody won | Nobody wins. I shall tell the neighbours you were all taken ill. | yes | same | Level |

## SD: Sudden death

A tie for closest when nobody solved it (D-187).

| ID | Plays when | Intent | Caption | Voiced | You say | Say it like |
|---|---|---|---|---|---|---|
| SD-03 | Tie announced | Teach what happens now | You're tied. One more game between you, and whoever wins it wins the evening. | yes | same | Clear, gleeful underneath |
| SD-04 | Sudden death won. Pool: SD-04, 05, 06 | Crown the winner | And that settles it. The evening is Ada's. | yes | And that settles it. We have our winner. | Announcer |
| SD-05 | Sudden death won. Pool: SD-04, 05, 06 | Crown the winner | Ada wins the decider, and the evening with it. | yes | We have a winner, and the evening is theirs. | Delighted |
| SD-06 | Sudden death won. Pool: SD-04, 05, 06 | Crown the winner | Ada wins it. You may all breathe again. | yes | It's decided. You may all breathe again. | Mock solemn |

## AWD: Postmortem awards

Two or three play per evening, from what the engine recorded. Each award has its own pool.

| ID | Plays when | Intent | Caption | Voiced | You say | Say it like |
|---|---|---|---|---|---|---|
| AWD-01 | Most sleuths spent in one place. Pool: AWD-01, 02, 03 | Give the award | Ben searched the same place more than anyone. Thorough. | yes | One of you searched the same place more than anyone. Thorough. | Level |
| AWD-02 | Most sleuths spent in one place. Pool: AWD-01, 02, 03 | Give the award | For devotion to a single room: Ben. | yes | And the award for devotion to a single room. | Ceremonial |
| AWD-03 | Most sleuths spent in one place. Pool: AWD-01, 02, 03 | Give the award | Ben kept going back to the same place. I've had your post forwarded there. | yes | One of you kept going back to the same place. I've had your post forwarded there. | Dry |
| AWD-04 | Biggest hoard. Pool: AWD-04, 05, 06 | Give the award | Ada kept the most to themselves all night. | yes | One of you kept the most to themselves all night. | Plain |
| AWD-05 | Biggest hoard. Pool: AWD-04, 05, 06 | Give the award | The award for telling nobody anything goes to Ada. | yes | The award for telling nobody anything. | Ceremonial |
| AWD-06 | Biggest hoard. Pool: AWD-04, 05, 06 | Give the award | Ada saw a great deal and mentioned none of it. You'd have made a superb butler. | yes | One of you saw a great deal and mentioned none of it. You'd have made a superb butler. | Admiring |
| AWD-07 | Most shares. Pool: AWD-07, 08, 09 | Give the award | Ben shared more finds than anyone tonight. | yes | One of you shared more finds than anyone tonight. | Warm |
| AWD-08 | Most shares. Pool: AWD-07, 08, 09 | Give the award | For services to everybody else's case: Ben. | yes | For services to everybody else's case. | Ceremonial |
| AWD-09 | Most shares. Pool: AWD-07, 08, 09 | Give the award | Ben told you all everything. I do hope you were grateful. | yes | One of you told the others everything. I do hope they were grateful. | Pointed |
| AWD-10 | Most mini-game wins. Pool: AWD-10, 11, 12 | Give the award | Ada won more games than anyone tonight. | yes | One of you won more games than anyone tonight. | Plain |
| AWD-11 | Most mini-game wins. Pool: AWD-10, 11, 12 | Give the award | The award for being unbearable to play against goes to Ada. | yes | The award for being unbearable to play against. | Delighted |
| AWD-12 | Most mini-game wins. Pool: AWD-10, 11, 12 | Give the award | Ada kept winning things, and the rest of you kept letting them. | yes | One of you kept winning things, and the rest of you kept letting them. | Level |
| AWD-13 | Boldest wrong accusation. Pool: AWD-13, 14, 15. Solved case only | Give the award | Ben named somebody nobody else did, and was entirely wrong. | yes | One of you named somebody nobody else did, and was entirely wrong. | Even |
| AWD-14 | Boldest wrong accusation. Pool: AWD-13, 14, 15. Solved case only | Give the award | For courage in the face of the evidence: Ben. | yes | And the award for courage in the face of the evidence. | Ceremonial |
| AWD-15 | Boldest wrong accusation. Pool: AWD-13, 14, 15. Solved case only | Give the award | Ben owes somebody an apology. I can draft it. | yes | One of you owes somebody an apology. I can draft it. | Helpful |
| AWD-16 | Called it from the briefing. Pool: AWD-16, 17, 18. Solved case only | Give the award | Ada called it in the briefing, before anybody had searched anything. | yes | One of you called it in the briefing, before anybody had searched anything. | Impressed |
| AWD-17 | Called it from the briefing. Pool: AWD-16, 17, 18. Solved case only | Give the award | For being right on absolutely no evidence: Ada. | yes | And the award for being right on absolutely no evidence. | Ceremonial |
| AWD-18 | Called it from the briefing. Pool: AWD-16, 17, 18. Solved case only | Give the award | Ada knew from the start. I should like to know how. | yes | One of you knew from the start. I should like to know how. | Suspicious |

## AGN: Play again

| ID | Plays when | Intent | Caption | Voiced | You say | Say it like |
|---|---|---|---|---|---|---|
| AGN-01 | Play again, case solved. Pool: AGN-01, 02, 03 | Offer another game | That's the case closed. If you'd like another, the host has a button for it. | yes | same | Easy |
| AGN-02 | Play again, case solved. Pool: AGN-01, 02, 03 | Offer another game | You were very good tonight. Shall we do it again, same detectives? | yes | same | Fond |
| AGN-03 | Play again, case solved. Pool: AGN-01, 02, 03 | Offer another game | Get home safely, detectives. Or stay, and I'll find you another case. | yes | same | Level |
| AGN-04 | Play again, case still open. Pool: AGN-04, 05, 06 | Offer a rematch | They're still out there. The host can reopen the case whenever you're ready. | yes | same | Quiet |
| AGN-05 | Play again, case still open. Pool: AGN-04, 05, 06 | Offer a rematch | I'll leave the file on the desk. Come back and finish it. | yes | same | Low |
| AGN-06 | Play again, case still open. Pool: AGN-04, 05, 06 | Offer a rematch | Same detectives, same murderer. I give you slightly better odds this time. | yes | same | Dry |

## Notes for the build (slice L2b)

- **How a line gets from this script into the game, today:** the words live in the arc file (for the practice case, `nightcap/agency-race-1a.arc.json`, beat `how_to_play`). The TV looks for the recording by beat and position, `<beat_id>-NN.mp3`, in `dashboard/src/tv/slots.ts`. `scripts/voice_durations.py` measures the recordings for each line's `voice_ms` timing. Nothing reads this file automatically. L2b maps each ID here to a slot. HTP rows are in the game's current order.
- A pool needs no-repeat selection for the whole session, including after Play again, and silence when it is used up.
- Where "You say" differs from the caption, the caption carries the name and the recording doesn't. Where a winner line's caption names a game or a prize the recording doesn't, that is deliberate.
- SNF-03 assumes somebody tapped empty floor. If nobody did, pick SNF-05 or SNF-06.
- BOW-05 and BOW-23 say "you". On a tie for last place, play BOW-24.
- LCX-02, LCX-07 and LCX-08 state scoring rules (D-125, D-187, D-192), and BOW-07 states a prize. If a rule or the prize changes, those lines change with it.
- IDs retired with the v1 script and never to be reused: LOB-01 to LOB-05, HOW-01 to HOW-05, RND-01 to RND-07, INT-01 to INT-03, MG-01 to MG-03, BOW-01 to BOW-04, SNF-01, SNF-02, ALI-01 to ALI-03, LCK-01, LCK-02, SD-01, SD-02, LC-01 to LC-03, END-01 to END-07, LCX-01, LCX-03, LCX-04, LCX-05, GOT-01, GOT-02. LCX-02 is kept unchanged.
