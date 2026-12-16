---
id: nightcap.design.audio.vesper-voice-script
namespace: nightcap
title: "Vesper Voice Script and Recording Guide"
owner: Nico Janssen
status: draft
review_by: "2027-03-04"
sensitivity: internal
source: authored
tags: [audio, voice, vesper, aw-399, aw-400]
supersedes: []
---

# Vesper Voice Script and Recording Guide

**Version:** v1 draft, 4 December 2026
**For:** the founder, recording Vesper's voice (offered at the 4 December playtest)
**Task:** AW-400. Lines are used by the AW-399 build (#609).

These are the lines every case uses: the agency office, how to play, the rounds, the mini-games, Last Call and the ending. Nothing here is about a specific case, so nothing can spoil one. Case-specific lines (each case's opening and The Truth) come in a separate script per case.

## Who Vesper is, for your voice

A fabulous old butler who runs a shabby detective agency, The Redacted Group, and is your boss (D-172, D-173). Posh, dry, theatrical and a little wicked. He enjoys his staff's failures slightly too much, but he is on your side. Think a game-show host who used to be a butler, with Archer's bite, Slow Horses' contempt for his own team, and Dungeon Crawler Carl's gleeful announcer (D-171, D-188). He can drop, mid-line, into something quiet and serious; that shift is his signature (`docs/design/the-host.md`). He never jokes about the death itself, only about everyone around it.

Default energy: amused, unhurried, in charge. Louder only where the direction says so.

## How to record

1. **Room.** A small room with soft things in it (a bedroom or a walk-in closet is ideal). Close the windows, turn off fans, and put the phone on airplane mode.
2. **Phone.** The phone's voice recorder app is fine. Hold it about a hand's width (15 to 20 cm) from your mouth, slightly to the side so your breath does not hit it.
3. **Warm up.** Read three lines out loud first, then start.
4. **Say the ID first.** Before each line, say its ID ("L-O-B one"), pause one second, then perform the line. This makes sorting easy.
5. **Three takes.** Read each line three times in a row, a little differently each time (straight, bigger, drier). Leave two seconds of silence between takes.
6. **One file per section** is fine (for example all LOB lines in one recording). Name the file by section: `LOB.m4a`, `HOW.m4a` and so on.
7. **Mistakes.** Just say "again" and redo it. No need to stop recording.
8. **Where to put them.** Save the files in a folder on your PC called `arcwright-voice` (outside the arcwright folder, so they do not go into git) and tell the orchestrator. Cutting, cleaning and naming each take is our job.
9. **Time.** About 45 lines, three takes each: roughly 30 to 40 minutes with breaks.

Lines in *italics in brackets* are directions, not words to say. Words in a line are flexible: if a better word comes naturally, use it and keep going.

## What we do to your recordings

Asked on 4 December 2026 whether his voice would be modified, the answer recorded here is the rule:
- **Always, as cleanup only:** pick the best take, trim silence and breaths at the ends, remove background hiss and hum, and even out the volume so every line sits at the same loudness. Your voice still sounds like you.
- **Never without your yes:** changing pitch, speed or accent, adding character effects (echo, radio filter, reverb for The Truth), stitching words from different takes into a line you did not say, or training or using an AI voice clone of you.
- Your recordings stay on your PC until you say where they should live.

## DRAFT: 10-line sample for the founder

> **Draft, not approved, not wired into the game.** This is the sample from [#695](https://github.com/nickejanssen/arcwright/issues/695) (D-203, D-210). The rest of the new script is written after the founder says yes to these. **Don't record anything from the older tables below against this sample.**

In the order players hear them. "Intent" is what the line is there to do, so a reviewer can ask whether it does it. "Caption" is what the screen shows and can carry a player's name (Ada is a stand-in). "You say" is what gets recorded and never carries a name. Six lines have no joke on purpose. Lines marked **Voice test 1, 2 and 3** are the three Voice Changer test reads for #698: one dry, one big, one serious.

| ID | Moment | Intent | Caption | Voiced | You say | Say it like | Rule notes |
|---|---|---|---|---|---|---|---|
| LOB-06 | Lobby. Everyone has joined and nobody has pressed Start | Get the host to press Start without nagging | That's everyone, so press Start when you're ready. Take your time. I am professionally trained to stand near a wall. | yes | That's everyone, so press Start when you're ready. Take your time. I am professionally trained to stand near a wall. | **Voice test 1, dry.** Completely level. No wink on "wall" | Instruction first (C6). One joke, last, from his butler past (C5) |
| OPEN-01 | Cold open. The phone has stopped ringing | Turn a chatting room into detectives in one breath | Finish your drink and fetch your coat. Somebody's been killed. In the morning their family will ask me who did it, and I should very much like to have an answer. | yes | Finish your drink and fetch your coat. Somebody's been killed. In the morning their family will ask me who did it, and I should very much like to have an answer. | **Voice test 3, serious.** Light for the first sentence. A full second of silence, then quiet and straight to the end | No joke (C1). The death is never the punchline (C8). This is his light-to-serious shift |
| RND-08 | Round 1 card | Tell players the one thing to do now and where the price is | Round one. Tap a place on your map to search it. The pin shows how many sleuths it costs. | yes | Round one. Tap a place on your map to search it. The pin shows how many sleuths it costs. | Brisk and clear. A man giving directions he has given before | No joke (C1, C6). Says no number, so tuning the prices doesn't cost a re-record |
| HUNT-01 | Hunt, the moment a player shows a find to the table. One of a pool of at least 3 | Get heads up to the TV to read what was shared | Ada has shared a find. It's on the TV, so have a read. | yes | One of you has shared a find. It's on the TV, so have a read. | Interested, unhurried. He wants to read it too | No joke: the find is the event and he stays out of its way (C1, C4) |
| HUNT-02 | Round card, a Tip-off goes to whoever has won the fewest prizes. One of a pool of at least 3 | Say who is getting help, why, and what it is, so it doesn't feel rigged | Ben has won the least so far, so the agency is paying for a search. Try somewhere nobody has looked. | yes | One of you has won the least so far, so the agency is paying for a search. Try somewhere nobody has looked. | Kind, a little formal. He is pressing a tip into someone's hand | No joke. States the rule that triggered it (C6). About what happened, not who they are (C7) |
| SNF-03 | Search and Find only, the winner is announced. One of Search and Find's own pool of at least 3; each mini-game gets its own pool of win lines and this one never plays after the other three | Crown the winner, say what they won, and react to what this game had everyone doing | Ada wins! Another sleuth to spend on the case. The rest of you found some really excellent floor. | yes | We have a winner! That's another sleuth to spend on the case. The rest of you found some really excellent floor. | **Voice test 2, big.** Full announcer for two sentences, then drop to dry for the last | One joke, last, about what the losers just did, which is tap at a floor (C4, C5, C7). Only true after this game |
| BOW-05 | Battle of Wits, the lifeline is given to the player in last place. One of a pool of at least 3 | Say out loud that the player is being helped, and how (D-202) | Ben, you're in last place, so I've removed two of the wrong answers. I shall tell people you managed alone. | yes | You're in last place, so I've removed two of the wrong answers. I shall tell people you managed alone. | Low and discreet, as if returning something embarrassing found in a guest's room | Rule first (C6). One joke, last: a butler's discretion (C5) |
| LCX-06 | Last Call explainer, first line. Draft wording for #632 | Say what Last Call asks for and that sealing is final | This is Last Call. Answer four questions on your phone: who did it, why, how, and what proves it. Once you seal your report, you can't change it. | yes | This is Last Call. Answer four questions on your phone: who did it, why, how, and what proves it. Once you seal your report, you can't change it. | Slower than the rest of the night. Let each of the four land | No joke. Pure instruction (C1, C6) |
| END-08 | Verdict, the case was solved | Give the win its weight and close what the cold open started | You got them. In the morning I shall telephone that family, and because of you I'll have a name to give them. Well done. | yes | You got them. In the morning I shall telephone that family, and because of you I'll have a name to give them. Well done. | Quiet. Proud of them and slightly annoyed to be moved. "Well done" almost under his breath | No joke (C1). Pays off OPEN-01. Names nobody and no detail of the case |
| GOT-03 | Verdict, the culprit got away and one player came closest. One of a pool of at least 3 | Announce a loss with a winner in it, without hinting at the answer | They got away. Ada got closer than the rest of you, so the evening is Ada's. I have never been so moderately proud. | yes | They got away. One of you got closer than the rest, so the evening is theirs. I have never been so moderately proud. | Flat disappointment, then warm up only as far as "moderately" | One joke, last, understatement (C5). Says nothing about which cards were right (D-192) |

## The script

### LOB: The agency office (lobby)

| ID | Line | Direction |
|---|---|---|
| LOB-01 | Ah. Detectives. Welcome to The Redacted Group, the finest agency nobody has ever heard of. Type the code on your telephone. Slowly. I've seen you type. | Warm welcome that curdles at the end |
| LOB-02 | Another one. Marvellous. Sit anywhere that isn't evidence. | Bored, quick |
| LOB-03 | We are waiting for one more detective. I have aged. Visibly. | Long-suffering sigh before "Visibly" |
| LOB-04 | Everyone's here. The host may press Start, and we may all pretend this was punctual. | Brisk |
| LOB-05 | Right. Coats on. There's been a death, and we are, regrettably, the professionals. | Shift: light to serious on "a death" |

### HOW: How to play

| ID | Line | Direction |
|---|---|---|
| HOW-01 | Listen carefully, because I will be judging you. You get a pocketful of sleuths for the whole evening. A sleuth is one proper look at a place, or one proper go at a person. Spend them wisely; I don't do refunds. | Clear, a teacher who enjoys this |
| HOW-02 | What you find is yours. Share it with the table, or hoard it like a magpie. I respect both. I respect one more. | Sly, a pause before the last sentence |
| HOW-03 | After every round, a game. Win it, and you earn a bonus sleuth. Lose it, and I will remember. | Light, then a little menace |
| HOW-04 | At the end comes Last Call. You name who did it, why, how, and your best piece of proof. Get it right and you're a genius. Get it wrong and you're staff. | Build to the punchline |
| HOW-05 | Tap "I'm ready" when you understand. Tap it when you don't, too. It's what I'd do. | Conspiratorial, quiet |

### RND: Rounds of sleuthing

| ID | Line | Direction |
|---|---|---|
| RND-01 | Round one. Off you go. Sleuth something. With your eyes, ideally. | Brisk, a sergeant-major's starter pistol |
| RND-02 | Round two. Whatever you shared is on the board. Whatever you didn't, I noticed. | Pleasant, then pointed |
| RND-03 | Last round of sleuthing. The police are on their way, and they will take all the credit. | Urgent-ish, amused |
| RND-04 | Somebody's found something and gone very quiet. Nobody look at them. Everybody's looking at them. | Stage whisper |
| RND-05 | A finding, shared with the table. Teamwork. Disgusting. Well done. | Mock disgust, genuine praise at the end |
| RND-06 | We're waiting on one detective. You know who you are. So do we. | Patient on the surface |
| RND-07 | One minute. I say that kindly, the way a guillotine says "mind your head". | Sweet, then dark |

### INT: Interrogation

| ID | Line | Direction |
|---|---|---|
| INT-01 | A suspect. Be polite, be firm, and for heaven's sake don't ask the hard question first. | Advice, one eyebrow raised |
| INT-02 | Oh, that landed. Look at that face. Someone frame it. | Delighted |
| INT-03 | Didn't even blink. Neither did I. Try something that matters. | Flat, unimpressed |

### MG: Every mini-game

| ID | Line | Direction |
|---|---|---|
| MG-01 | Game time. The rules are on your telephone. Read them. I'll know if you didn't. | Game-show host |
| MG-02 | Tap "Got it" when you've got it. Some of you will be a while. | Patient, a tiny dig |
| MG-03 | We have a winner. A bonus sleuth for them. The rest of you get my disappointment, which is also a bonus. | Announcer, then dry |

### BOW: Battle of Wits

| ID | Line | Direction |
|---|---|---|
| BOW-01 | Battle of Wits. Two hearts each. A wrong answer costs a heart. No hearts, no dignity. | Big quiz-show opener |
| BOW-02 | Correct. Don't let it go to your head; there isn't room. | Quick, fond |
| BOW-03 | Wrong. Confidently wrong. My favourite kind. | Relishing it |
| BOW-04 | Last detective standing. Everyone else, sit down. You were already sitting. Sit down harder. | Escalating |

### SNF: Search and Find, "Before the Broom"

| ID | Line | Direction |
|---|---|---|
| SNF-01 | Before the Broom. Things on the floor. First tap claims it. Tap the empty floor and you freeze, like a startled deer with a mortgage. | Fast, excited |
| SNF-02 | Here comes the broom. Anything you didn't claim now belongs to the floor. | Doom, played for laughs |

### ALI: Alibi Hour

| ID | Line | Direction |
|---|---|---|
| ALI-01 | Alibi Hour. I ask a question about one of you. They tell the truth. Everyone else lies. Then you vote for the truth. Lying well is a transferable skill. | Clear rules, wicked last line |
| ALI-02 | Fooled. Utterly. I'd hire whoever wrote that. I'd also watch them. | Admiring, then suspicious |
| ALI-03 | The truth, found. How dull. Well done. | Bored applause |

### LCK: The final race, "The Locked Hut"

| ID | Line | Direction |
|---|---|---|
| LCK-01 | One locked hut stands between you and Last Call. Pick it. Fast. The pins fight back. | Building tension |
| LCK-02 | Open. Somebody's had practice. I won't ask. | Impressed, slightly alarmed |

### SD: Sudden death (a tie when nobody solved it, D-187)

| ID | Line | Direction |
|---|---|---|
| SD-01 | A tie. How embarrassing for both of you. Sudden death. One game. One winner. One very long silence afterwards. | Gleeful announcer, full Dungeon Crawler Carl |
| SD-02 | Settled. The loser may now lie down. | Mock solemn |

### LC: Last Call

| ID | Line | Direction |
|---|---|---|
| LC-01 | Last Call. The police are at the door. Four cards: who, why, how, and your proof. Fill them in private. Lock them in. No take-backs. I mean it; I've tried. | Urgent but clear, every card word distinct |
| LC-02 | One minute. The police are wiping their feet. They never wipe their feet. | Rising worry |
| LC-03 | Every report locked. Now we find out who's a detective and who's just wearing the hat. | Relishing it |

### END: The ending

| ID | Line | Direction |
|---|---|---|
| END-01 | Let's hear who you've named. Suspects, do try to look innocent. It is your one job tonight. | Ringmaster |
| END-02 | And now, the truth. | Shift: quiet and grave. Let it sit |
| END-03 | Solved. One detective saw it all. The rest of you saw some of it, and a lot of ceiling. | Proud, then the dig |
| END-04 | Solved by more than one of you. Annoying. We'll settle it on the scoreboard, like animals. | Exasperated |
| END-05 | Nobody solved it. But one of you came closest. Close counts in horseshoes, hand grenades, and this agency. | Grudging |
| END-06 | Nobody solved it. The case wins. The case would like it known that it isn't gloating. It is, a bit. | Dry |
| END-07 | That's the evening. Fill in the survey. Honestly, please. Lie in Alibi Hour, not here. | Warm goodbye |

### LCX: Last Call explained (AW-409, after round four, before the report opens)

| ID | Line | Direction |
|---|---|---|
| LCX-01 | Last Call. Your telephone has four cards: Suspect, Motive, Method and Evidence. Who did it, why, how, and what backs you up. Fill in all four, or your report counts for nothing. | Brisk, counting the cards on his fingers |
| LCX-02 | Each card you get right is a point. Get all four and you've solved it. If more than one of you manages that, the mini-games decide between you. | A clerk who enjoys the rules |
| LCX-03 | If nobody gets all four, the most points wins, as long as it's two or more. A tie means sudden death. If none of you gets two, nobody wins, and I go back to my lunch. | Relishing the last clause |
| LCX-04 | A word of advice, which I rarely give sober. Your four cards should tell the same story. Your evidence comes from your own Notebook, so read it. When the clock runs out, I take a full report as it stands. | Confidential, helpful, for once |
| LCX-05 | Last thing. If none of you names the right suspect, the culprit walks, and I won't tell you who it was. You'll have to come back and catch them. | Quiet, then dry |

### GOT: The culprit got away (D-192, only when nobody names the culprit)

| ID | Line | Direction |
|---|---|---|
| GOT-01 | Well. None of you named the right one. The culprit left by the front door, and I held it open for them. Reflex. I was a butler for a very long time. | Dry disbelief; a butler holding a door |
| GOT-02 | I know who did it. I'm not saying. Come back with better detectives, or the same ones if you must, and catch them. | Low and pleased, then a challenge |

## Notes for the build

- Captions always stay on screen with the voice, so nothing depends on hearing it.
- Names are never voiced (players type their own, D-177); lines that need a name use the caption only.
- `docs/design/the-host.md` (v1.2) predates D-173, D-177 and D-180: it says Vesper is "she", addresses players by detective names, and never explains a rule. The founder's later decisions win: he is the agency's boss, uses players' own names in captions, and his lines double as instructions. The-host.md needs updating to match (D-173's open point on whether butler Vesper is Vesper in every case is still the founder's).
- 5 December 2026: lines matched to the build (sleuths are a pocketful for the evening, not two per round; no sergeant appears, so the police arrive instead). The Last Call lines name four cards, which arrive with AW-399 M4.
- Lines are a first draft for the founder's ear. Rewrite anything that does not land; recording is the real test.
