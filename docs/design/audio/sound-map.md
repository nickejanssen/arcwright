---
id: nightcap.design.audio.sound-map
namespace: nightcap
title: "Sound Map: what each effect does in the game"
owner: Nico Janssen
status: draft
review_by: "2027-03-24"
sensitivity: internal
source: authored
tags: [audio, sound-effects, tv, aw-400, aw-414]
supersedes: []
---

# Sound Map: what each effect does in the game

**Version:** v1, 24 December 2026
**Tasks:** AW-400 (#613), AW-414 (#647)
**The sounds and their meanings:** [the checklist](sound-and-music-checklist.md). **The code:** `dashboard/src/tv/sfx.ts` (playing) and `dashboard/src/tv/slots.ts` (files and levels).

This page says which sound effect plays at which moment in Nightcap, and which are not wired. Nico delivered 44 of the 47 effects, plus four extra sounds. **39 of the 44 play in the game. S-07, S-10, S-28, S-34 and S-35 do not, because the TV has no such moment.** Nobody has judged any of this by ear yet. The levels are worked out from measurements.

## The rules every effect follows

1. **The TV is the speaker.** Phones stay quiet, with one exception: S-04 replaces the small beep a phone already makes when its player taps inside a mini-game. Each phone has its own Sound off button there.
2. **Vesper comes first.** While he speaks, effects drop to 30% and music to 27% of their usual level (Decided: existing ducking, AW-414).
3. **Files play whole and unaltered**, from their first sample. Only the playback volume changes. A sound may be faded early when the screen moves on, or when the same sound is needed again.
4. **No pile-ups.** The same sound asked for again within its gap is dropped. After the gap, the new one replaces the old one. At most four effects sound together; a fifth fades the oldest.
5. **A moment sounds once.** A redraw, or a lost and regained connection, does not repeat it. A reloaded TV stays silent until someone taps, then plays only new moments.
6. **A new screen starts clean.** Effects from the screen before fade out over a quarter of a second. Pausing the game, or turning sound off, stops them too.
7. **One sound per arrival.** A new screen turns a page (S-05) only if it does not open with a sound of its own.
8. **A missing file is never an error.** The old synthesised sound plays, or nothing if there was none.

Levels come in four sizes, by how loud 0.4 seconds of the sound is before the TV's master volume. The targets are a **Guess**, to be settled by Nico's ear in a real room: headline -13 LUFS, moment -17, action -20, quiet -24. Music sits near -25 to -35, and drops for the headline sounds marked "music dips".

## Which sound effect plays at which moment

"Gap" is the shortest time between two plays of the same sound.

| Code | Plays when | Trigger in the code | Gap | If the file is missing |
| --- | --- | --- | --- | --- |
| S-01 A player joins | A new name appears in the lobby. Several arriving in one update make one sound. | `Lobby` in `DisplayScreen.tsx`: a player ID not seen before | 400 ms | silent |
| S-02 The game starts | The lobby gives way to the practice case. Vesper's sting (S-03) plays over it. | `useStartCue` in `DisplayScreen.tsx`: status `created` becomes `active` | once | silent |
| S-03 Vesper's signature | **Not delivered.** `boss.mp3` stays: once as the practice case opens and once as the briefing opens. | `StoryTv.tsx` | once each | silent |
| S-04 Tap on a phone | **Phone only**, inside mini-games, on a tap that sends an answer. It replaces the beep there today. Other screens stay silent, as Nico's guide suggests. | `phoneFx().tap` in `mini-game-kit/fx.ts` | none | today's beep |
| S-05 The screen changes | The TV moves to a new part of the evening, or from a mini-game's title to its rules. | `useTvCues` in `DisplayScreen.tsx`; `BriefingTv.tsx` | 400 ms | the old chime |
| S-06 A sleuth is spent | Someone spends a sleuth on a place on the map that is new to them, as the TV shows them walk there. A visit to anything off the map is private, so it is silent. | `ThinkingTv.tsx`: the engine's `whereabouts` moves | 250 ms | silent |
| S-07 Found something | **Not wired.** The find is private to one phone. On the TV it would give the player away. | none | | |
| S-08 A finding is shared | **Not delivered.** `found.mp3` stays: a shared card goes up on the TV. | `ThinkingTv.tsx` | none | silent |
| S-09 A suspect is caught out | The squirm takes over the side of the TV. | `ThinkingTv.tsx`: a new squirm | 1 s | the old sting |
| S-10 A suspect brushes you off | **Not wired.** The engine tells the TV only when a suspect is caught, never when one shrugs it off. | none | | |
| S-11 Waiting for someone | Exactly one player has held the room up for 20 seconds (Guess). Never in Last Call, and never during mini-game play. | `useTvCues` in `DisplayScreen.tsx`: `waitingFor` has one name | once a part | silent |
| S-12 Right answer | Battle of Wits: at least one player was right. Alibi Hour: the truth is shown and someone spotted it. Rules card: once, when the example finishes. | cue `right` | 250 ms | synthesised |
| S-13 Wrong answer | Battle of Wits: nobody was right. Alibi Hour: nobody believed the truth. Any mini-game that ends in a tie. | cue `wrong` | 250 ms | synthesised |
| S-14 A heart is lost | Battle of Wits, 0.7 s after the verdict, if anyone lost a heart. | cue `heart` | once a question | silent |
| S-15 Countdown tick | 3, 2, 1 before a question or a timed game, and the last 10 s of Last Call on the TV. | cue `tick` | 250 ms | synthesised |
| S-16 Time's up | Search and Find and the lock race end. | cue `time-up` | once a game | synthesised |
| S-17 An object is claimed | Search and Find: a player gets an object. Two in one update make one sound. | cue `claim` | 90 ms | synthesised `right` |
| S-18 Frozen for a wrong tap | Search and Find: a player taps junk or bare floor. | cue `freeze` | 250 ms | synthesised `wrong` |
| S-19 The broom | **Not delivered**, and the game has no broom. | none | | |
| S-20 An answer is handed in | Alibi Hour: a player's written answer arrives. | cue `filed` | 120 ms | synthesised `lock` |
| S-21 A vote is cast | Alibi Hour: a player's vote arrives. New: votes were silent. | cue `vote` | 120 ms | silent |
| S-22 You fooled them | Alibi Hour: a lie is shown and somebody fell for it. **Music dips** for 2.5 s. | cue `fooled` | once a card | synthesised `reveal` |
| S-23 A pin clicks in | Lock race: a well-timed tap. Sudden death: a tap in the gold. | cue `hit` | 90 ms | synthesised |
| S-24 The pin drops | Lock race: a missed tap, a dropped pin or a jam. | cue `slip` | 120 ms | synthesised `wrong` |
| S-25 The lock opens | Lock race: a player finishes the lock. | cue `open` | 250 ms | synthesised `lock` |
| S-26 Sudden death begins | The title of the tie-break game. **Music dips** for 2.5 s. | `MiniGameIntro.tsx`, game `pin-precision` | once | the old sting |
| S-27 Mini-game winner | The winner's name lands. **Music dips** for 2 s. | cue `winner` | once a game | synthesised |
| S-28 First read pinned | **Not wired.** First reads are made and kept on each phone. The TV only shows a count at the end of the practice. | none | | |
| S-29 A report is locked in | Last Call: a player locks a report. | `useTvCues`, in the `commit` phase | 400 ms | the old lock sound |
| S-30 An accusation is shown | Each player's accusation, as it appears. | `AccusedTv.tsx` | once each | the old drum roll |
| S-31 The big reveal | The Truth opens on a solved case. **Music dips** for 5.5 s. The TV is not told which line names the culprit, so it cannot wait for the name. | `StoryTv.tsx`: the Truth scene, unless they got away | once | the old chime |
| S-32 Case solved | The SOLVED stamp appears. | `WinnerTv.tsx` | once | the old stamp |
| S-33 Case still open | The unsolved ending's last screen. The door creaks, and the picture's stamp lands on the thud at 4.9 s. | `WinnerTv.tsx` | once | the old stamp |
| S-34 The telephone | **Not wired.** The cold open is not built. | none | | |
| S-35 A Tip-off arrives | **Not wired.** Tip-offs exist only in the economy simulation, not in the game. | none | | |
| S-36 One minute to go | One minute before a mini-game, during a search. | `ThinkingTv.tsx`: the nudge, with a next game | once a round | silent |
| S-37 The prize flies | The sleuth flies to the winner. It now waits 1.6 s for the fanfare, and the catch lands with the token. | `SleuthAward` in `MiniGameTv.tsx` | once a game | silent |
| S-38 The lifeline | Battle of Wits, 0.7 s after a question on which two wrong answers are removed. | cue `lifeline` | once a question | silent |
| S-39 Into the van | Battle of Wits, 0.7 s after the verdict, if anyone is out. It replaces S-14. | cue `van` | once a question | silent |
| S-40 An award | Each award, 1.6 s apart. Each now appears with its own sound. | `PostmortemTv.tsx` | once each | silent |
| S-41 A question appears | Battle of Wits: starts 0.57 s early, so its stab lands with the question. Alibi Hour: voting opens. | cue `question` | 400 ms | synthesised |
| S-42 An answer is locked in | Battle of Wits: each player's answer. Sudden death: a tap outside the gold. Elsewhere: a player says they are ready. | cue `lock` | 120 ms | synthesised |
| S-43 Go! | Search and Find, the lock race and Alibi Hour's writing open after 3, 2, 1. | cue `go` | 400 ms | synthesised |
| S-44 The last five seconds | Once a second in all timed games. Was ten in Search and Find, three in Alibi Hour, none in the lock race. | cue `urgent` | 250 ms | synthesised |
| S-45 The answer is revealed | Battle of Wits, before the verdict. Alibi Hour: a card nobody picked. Sudden death: the table. | cue `reveal` | 250 ms | synthesised |
| S-46 Rising tension | Sudden death: each pin's sweep. It is cut when the next thing happens. The lock race has no single timed tap for it to climb under. | cue `tension` | once a pin | synthesised |
| S-47 The flush | The five flushes of the practice case. | `ShotStage.tsx` | 400 ms | silent |

### Taken out

- Alibi Hour ticked every second while players wrote and voted. Now only the count-in and the last five seconds tick.
- Alibi Hour played six seconds of rising tension over a 1.4 second pause before every card. The pause is now quiet, so the reveal has room.
- The rules card rang its "right" sound every time the example looped. Now it rings once.
- The accusations played one extra drum roll after the last name.

## The four extras (not wired; Nico decides)

| File | Suggestion | Why |
| --- | --- | --- |
| `coin_flick.wav` and `hand catch coin.wav` | A pair: the flick when a sleuth is spent (instead of S-06), and the catch when one is won. | The same coin leaving and coming back tells the room what a sleuth is worth. |
| `drama.wav` | The title card of each ordinary mini-game, which still uses a synthesised sting. | It is the last old stand-in the room hears every round. It is 8 seconds long and the card lasts 4, so it would be faded or need a shorter version. |
| `glass break.wav` | A heart lost, if S-14 stays too quiet. | S-14 is the weakest recording in the set. |

A separate "look up at the TV" sound and phone buzz is not approved and not built. If it ever is, S-36 (the theatre bell) suits it best.

## What the files measure

Measured on 24 December 2026 from the original WAVs. All are 48 kHz, 16-bit, stereo, with no clipped samples. "Starts" is when the sound first passes a tenth of its own peak. "Loudness" is the loudest 0.4 seconds, in LUFS. "Quiet end" is how long it stays below -50 dBFS at the end.

| File | Length | Peak dBFS | Loudness | Starts | Quiet end | Playback gain |
| --- | --- | --- | --- | --- | --- | --- |
| S-01 | 0.49 s | -7.0 | -31.2 | 34 ms | 294 ms | 2.24 (quiet) |
| S-02 | 3.00 s | -11.3 | -32.5 | 269 ms | 311 ms | 3.67 (action) |
| S-04 | 0.49 s | -11.7 | -34.8 | 29 ms | 296 ms | 3.47 (quiet) |
| S-05 | 0.81 s | -8.4 | -28.1 | 312 ms | 128 ms | 1.60 (quiet) |
| S-06 | 0.49 s | -2.4 | -23.6 | 46 ms | 279 ms | 1.32 (action) |
| S-07 | 1.00 s | -1.7 | -12.1 | 18 ms | 167 ms | not wired |
| S-09 | 4.00 s | -1.8 | -17.4 | 376 ms | 511 ms | 1.05 (moment) |
| S-10 | 1.00 s | -7.5 | -19.8 | 166 ms | 0 ms | not wired |
| S-11 | 2.00 s | -4.9 | -26.9 | 23 ms | 281 ms | 1.40 (quiet) |
| S-12 | 3.00 s | -3.5 | -17.9 | 21 ms | 88 ms | 1.11 (moment) |
| S-13 | 0.81 s | -1.3 | -14.8 | 20 ms | 87 ms | 0.78 (moment) |
| S-14 | 0.49 s | -24.3 | -43.7 | 168 ms | 6 ms | 16.41 (moment) |
| S-15 | 0.49 s | -28.1 | -42.5 | 0 ms | 383 ms | 8.41 (quiet) |
| S-16 | 2.00 s | -8.5 | -20.7 | 0 ms | 336 ms | 1.53 (moment) |
| S-17 | 2.00 s | -3.1 | -10.9 | 21 ms | 999 ms | 0.35 (action) |
| S-18 | 1.48 s | -1.0 | -10.7 | 135 ms | 366 ms | 0.48 (moment) |
| S-20 | 0.49 s | -14.8 | -27.6 | 0 ms | 42 ms | 2.40 (action) |
| S-21 | 0.49 s | -8.3 | -24.9 | 7 ms | 155 ms | 1.76 (action) |
| S-22 | 4.00 s | -12.1 | -18.8 | 100 ms | 543 ms | 1.23 (moment) |
| S-23 | 0.49 s | -15.3 | -38.9 | 307 ms | 140 ms | 5.82 (action) |
| S-24 | 0.49 s | -12.4 | -29.2 | 223 ms | 171 ms | 2.88 (action) |
| S-25 | 1.00 s | -11.2 | -30.1 | 283 ms | 469 ms | 3.63 (moment) |
| S-26 | 5.00 s | -14.1 | -21.9 | 8 ms | 953 ms | 1.76 (moment) |
| S-27 | 2.00 s | -1.8 | -10.9 | 0 ms | 424 ms | 0.79 (headline) |
| S-28 | 0.49 s | -5.2 | -24.4 | 21 ms | 269 ms | not wired |
| S-29 | 1.00 s | -7.4 | -26.0 | 122 ms | 450 ms | 2.34 (moment) |
| S-30 | 1.00 s | -12.4 | -29.4 | 0 ms | 427 ms | 4.17 (moment) |
| S-31 | 9.35 s | -0.4 | -8.5 | 96 ms | 797 ms | 0.60 (headline) |
| S-32 | 0.49 s | -0.9 | -20.8 | 68 ms | 7 ms | 1.11 (headline) |
| S-33 | 6.00 s | -1.1 | -16.6 | 201 ms | 488 ms | 1.14 (headline) |
| S-34 | 4.00 s | -5.1 | -13.9 | 1436 ms | 0 ms | not wired |
| S-35 | 2.00 s | -5.6 | -22.1 | 398 ms | 323 ms | not wired |
| S-36 | 4.00 s | -2.4 | -10.5 | 52 ms | 1083 ms | 0.47 (moment) |
| S-37 | 1.00 s | -2.0 | -20.3 | 45 ms | 161 ms | 1.04 (action) |
| S-38 | 1.00 s | -7.1 | -20.5 | 344 ms | 0 ms | 1.50 (moment) |
| S-39 | 2.00 s | -3.8 | -18.1 | 448 ms | 450 ms | 1.14 (moment) |
| S-40 | 2.00 s | -0.1 | -25.7 | 26 ms | 410 ms | 1.01 (moment) |
| S-41 | 1.00 s | -4.5 | -27.0 | 570 ms | 338 ms | 1.68 (action) |
| S-42 | 0.49 s | -10.3 | -32.8 | 197 ms | 259 ms | 3.27 (action) |
| S-43 | 0.49 s | -1.3 | -6.9 | 4 ms | 13 ms | 0.22 (action) |
| S-44 | 0.49 s | -9.9 | -27.4 | 0 ms | 285 ms | 1.48 (quiet) |
| S-45 | 0.49 s | -10.8 | -26.2 | 14 ms | 93 ms | 2.88 (moment) |
| S-46 | 6.00 s | -18.0 | -28.4 | 430 ms | 446 ms | 2.63 (action) |
| S-47 | 4.00 s | -1.0 | -13.2 | 256 ms | 756 ms | 0.65 (moment) |
| coin_flick.wav | 3.00 s | -7.2 | -28.0 | 138 ms | 1881 ms | not wired |
| drama.wav | 8.00 s | -2.4 | -10.5 | 36 ms | 855 ms | not wired |
| glass break.wav | 2.00 s | -0.6 | -16.7 | 96 ms | 418 ms | not wired |
| hand catch coin.wav | 2.00 s | -1.0 | -25.5 | 452 ms | 541 ms | not wired |

### Files with a problem

These need Nico: a trim or a new take cannot be done with playback volume.

| File | Problem | What the room will notice |
| --- | --- | --- |
| **S-23** | 0.3 s of near silence before the click | The pin click feels late. This is the one the guide says must be instant. |
| **S-24** | 0.2 s of near silence first | The dropped pin feels late. |
| **S-42** | 0.2 s of near silence first | The lock-in click feels a little late. |
| **S-25** | 0.3 s before the lock springs | The open lands after the picture. |
| **S-12** | A second sound from 1.9 s to 3 s, perhaps another take | The right-answer bell seems to play twice, over the heart sound. |
| **S-14** | Very quiet, with hiss only 23 dB below it | Turned up 16 times to be heard, so the hiss comes up too. |
| **S-15** | Very quiet | Turned up 8 times. Listen for hiss. |
| **S-17** | 2 s long; the guide asked for a quarter of a second | Fast finds cut each other off. |
| **S-46** | Climbs until about 3.6 s, then fades | The tension sags before the end. |
| **S-31** | 9.4 s long; the guide asked for 2 to 3 s | The tail runs under the first lines of The Truth. |
| **S-34** | Ends abruptly while still ringing | Not used yet. |

## Findings the screens cannot fix

Each needs an engine or design decision, so nothing was built:

1. **S-31 cannot wait for the culprit's name.** The Truth's lines reach the TV with nothing marking which one names the culprit.
2. **S-10** needs the engine to publish a brushed-off confrontation. That may tell rivals too much, so it is a design question first.
3. **S-34, S-35 and S-28** wait for features: the cold open, Tip-offs, and a public first read.
4. **Two solvers crash the verdict** on every screen ([AW-458](https://github.com/nickejanssen/arcwright/issues/757)). Until that is fixed, S-26, S-46 and S-32 cannot be heard after a solver tie in the real game.

What is left for sound is in [AW-459](https://github.com/nickejanssen/arcwright/issues/758).

## The map against what really played

On 24 December 2026 pretend players played the real API with this branch's TV in headless Chrome. The log is what Web Audio was told to play. Nobody listened.

| Run | What it covered |
| --- | --- |
| Unsolved evening | Whole evening, four mini-games, Last Call, the unsolved ending |
| Solved evening | Whole evening up to the verdict, with the round clock left to run out once. It stopped there on AW-458. |
| Solved ending | The same evening carried on from its saved state, with AW-458 worked around in the test only: sudden death twice, SOLVED, two awards. |
| Sudden death again | The solved ending on the new mini-game TV layout (PR 755), with both solvers tapping: tension, reveal, the winner's fanfare, SOLVED, two awards |
| Lock race again | The first three rounds, after the lock race fix, with the TV's connection cut for 5 seconds in Alibi Hour |

- **Every wired TV effect played at its mapped moment in at least one run.** No unwired code played.
- **The lock race was silent in both whole evenings.** The TV did not listen for taps, so S-23, S-24, S-25 and the last-seconds ticks never came. Fixed here, and all of them played in the last run.
- **Count-in ticks doubled in the first evening.** Fixed here; three ticks per count-in since.
- **A tap in case 1a's sudden death has no TV sound.** It is the one-tap version, and where a tap landed stays secret until the reveal. The tap sounds (S-23 on the gold, S-42 off it) belong to the three-pin version, which case 1a does not use.
- **The cut connection** replayed nothing and doubled nothing.
- **At most five effects** were live at once, counting one fading out.
- **By design, some sounds are cut short:** the last player's report (S-29) gives way to the next screen, and a fast repeat fades the one before it.
