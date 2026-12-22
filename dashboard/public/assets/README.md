# TV picture, sound and voice slots (AW-414)

Drop a file in under the exact name below and the TV uses it. No code change and
no rebuild: `python scripts/arcwright.py start` serves this folder with Vite's
dev server, which picks up new files. Reload the TV page if it was already open.
A missing file is never an error: the screen shows and plays what it did before.
The slot names live in `dashboard/src/tv/slots.ts`.

## Pictures

16:9, `.png`, `.jpg` or `.webp` (tried in that order). Keep the chosen file only,
without the `_a` or `_b` letter: `T-01_a.png` is saved as `T-01.png`. The whole
picture is shown, never cropped. The bottom quarter or so sits behind the
caption (more under a very long line), so keep faces above it. Name tags and
room labels sit in the bare sides beside the picture.

| Slot             | Folder        | Where it shows                                                           | Git        |
| ---------------- | ------------- | ------------------------------------------------------------------------ | ---------- |
| `T-01`           | `images/`     | Tutorial shots 1 and 13                                                  | committed  |
| `T-02`           | `images/`     | Tutorial shots 2 and 3                                                   | committed  |
| `T-03`           | `images/`     | Tutorial shot 4                                                          | committed  |
| `T-04`           | `images/`     | Tutorial shot 5                                                          | committed  |
| `T-05`           | `images/`     | Tutorial shots 8 and 12                                                  | committed  |
| `T-06`           | `images/`     | Tutorial shots 7 and 11                                                  | committed  |
| `T-07`           | `images/`     | Tutorial shots 9 and 10                                                  | committed  |
| `T-08`           | `images/`     | Tutorial shots 14 to 21                                                  | committed  |
| `B-01`           | `images/`     | Briefing screens 1 and 5                                                 | committed  |
| `B-02`           | `local-case/` | Briefing screen 2                                                        | local only |
| `B-03`           | `local-case/` | Briefing screen 3                                                        | local only |
| `B-04`           | `local-case/` | Briefing screen 4                                                        | local only |
| `B-05`           | `local-case/` | Briefing screens 6 and 8                                                 | local only |
| `C-01` to `C-06` | none          | Character sheets the other pictures are made from. No screen shows them. | not added  |

Tutorial shots 6, 22, 23 and 24 and briefing screen 7 have no card and keep
their drawing. The briefing pictures show only when the case has eight briefing
screens.

`local-case/` is git-ignored because it holds pictures of a private case
(D-153). Create the folder in the checkout you run the game from.

## The map and portraits (L1b)

One painted picture and one `manifest.json` beside it, which says where each
place sits on the picture. The TV and every phone draw from those two files.
The fields are in `dashboard/src/art/map-manifest.schema.json`.

| Slot               | Folder                      | Where it shows                                   | Git        |
| ------------------ | --------------------------- | ------------------------------------------------ | ---------- |
| Practice map       | `maps/practice/`            | A game whose subjects the manifest pins          | committed  |
| A case's map       | `local-case/map/`           | Tried first, for a game whose subjects it pins   | local only |
| A case's portraits | `local-case/map/portraits/` | `<subject_id>.webp`, `<subject_id>-rattled.webp` | local only |
| Practice portraits | `images/portraits/`         | The same names                                   | committed  |

A case's manifest holds positions only: a pin with a `name` is refused, because
this folder is served to browsers (D-153). With no usable map the places show as
a list, and the game plays on. A new committed picture also needs a line in the
allowlist in `dashboard/tests/map-plate.test.tsx`.

## Committed so far

Made with ElevenLabs on the founder's paid Creator plan (commercial use
allowed), picked on 12 December 2026 and open to change:

- `audio/flush.mp3` (2 s), `audio/boss.mp3` (2 s, Vesper's sting),
  `audio/found.mp3` (1.5 s), `audio/tutorial.mp3` (30 s instrumental, loops)

Made by the founder in Gemini:

- `images/T-01.jpg` to `images/T-08.jpg` and `images/B-01.jpg`, all added on 12 December 2026, 1920x1080 JPEG. They replace the
  interim ElevenLabs hallway that sat in `T-02`.

- `voice/how_to_play-01.mp3` to `how_to_play-24.mp3`: a placeholder voice for
  Vesper made with ElevenLabs, added on 13 December 2026. Lines 2, 6, 7 and 17
  belong to other speakers and are Vesper's impressions for now. The founder's
  own recording replaces them file by file.

`images/vesper-head.jpg` is cut from `T-01.jpg`: the portrait in Vesper's box on
the TV.

B-02 to B-05 are in the founder's local `local-case/` folder, not in git.

## Sounds

`.mp3`, all committed, in `audio/`. They play only after "Sound on".

| Slot       | File                 | When it plays                                               | Without the file |
| ---------- | -------------------- | ----------------------------------------------------------- | ---------------- |
| `flush`    | `audio/flush.mp3`    | Each of the five flushes, tutorial shot 2                   | silent           |
| `boss`     | `audio/boss.mp3`     | Once as the tutorial starts and once as the briefing starts | silent           |
| `found`    | `audio/found.mp3`    | A finding is newly shown to everyone on the TV              | silent           |
| `tutorial` | `audio/tutorial.mp3` | Looping quiet bed under the tutorial and briefing           | the lobby tune   |
| `tick`     | `audio/tick.mp3`     | Each of 3, 2, 1 before a mini-game question                 | synthesised      |
| `question` | `audio/question.mp3` | A question appears                                          | synthesised      |
| `lock`     | `audio/lock.mp3`     | A player locks an answer                                    | synthesised      |
| `right`    | `audio/right.mp3`    | At the reveal, somebody was right                           | synthesised      |
| `wrong`    | `audio/wrong.mp3`    | At the reveal, nobody was right; a result nobody wins       | synthesised      |
| `urgent`   | `audio/urgent.mp3`   | Each of the last five seconds                               | synthesised      |
| `reveal`   | `audio/reveal.mp3`   | The answer is revealed                                      | synthesised      |
| `winner`   | `audio/winner.mp3`   | The winner lands                                            | synthesised      |
| `tension`  | `audio/tension.mp3`  | Under a timed action, rising for about six seconds          | synthesised      |
| `hit`      | `audio/hit.mp3`      | A dead-on hit, such as a Steady Hands tap in the gold       | synthesised      |
| `go`       | `audio/go.mp3`       | A timed mini-game opens after its 3, 2, 1                   | synthesised      |
| `time-up`  | `audio/time-up.mp3`  | A timed mini-game's clock runs out                          | synthesised      |

## Music (AW-437, L2b)

The founder's M-01 to M-15 tracks are committed as lossless 48 kHz, 16-bit
stereo FLAC files in `audio/`, named by their checklist IDs. All 15 decoded
sample streams match the delivered WAVs exactly. The WAVs stay outside git.
The TV's existing Sound on control and voice ducking apply to the music.
Beds use a single looping Web Audio buffer at its full length. The three
one-shots play once per visit. A missing music file is silent.

| File | TV moment | Playback |
| ---- | --------- | -------- |
| `M-01.flac` | Agency lobby | Loop |
| `M-02.flac` | Cold open (no dedicated moment in main yet) | Once |
| `M-03.flac` | Practice case | Loop |
| `M-04.flac` | Sleuthing / shared choices map | Loop |
| `M-05.flac` | Interrogation (phone-private, no distinct TV moment) | Loop |
| `M-06.flac` | Battle of Wits | Loop |
| `M-07.flac` | Search and Find | Loop |
| `M-08.flac` | Alibi Hour | Loop |
| `M-09.flac` | Lock Race | Loop |
| `M-10.flac` | Sudden Death | Loop |
| `M-11.flac` | Last Call | Loop |
| `M-12.flac` | The Truth and solved verdict | Loop |
| `M-13.flac` | Solved evening's winner | Once |
| `M-14.flac` | Existing got-away narration and sealed verdict | Once |
| `M-15.flac` | Awards, recap and Play again / survey | Loop |

The separate briefing, round introductions, and accusation reveal have no
new dedicated music file. They retain their existing stand-ins where present.

## Voices

One `.mp3` for each narrated line, named by beat and line number. They play only
after "Sound on", when the line's words show, with the music lowered. A missing
file is silent and the caption is unchanged. To replace a voice (for example
with a founder recording), save the new file under the same name, then measure
it again.

| Lines                  | Files                                              | Git        |
| ---------------------- | -------------------------------------------------- | ---------- |
| Tutorial lines 1 to 24 | `voice/how_to_play-01.mp3` to `how_to_play-24.mp3` | committed  |
| Briefing lines         | `local-case/voice/briefing_room-01.mp3` and so on  | local only |

**Measure after adding or replacing a file.** The screen holds each line for
its recording plus a short pause, and a line with no measured time stays silent
so that it is never cut off (D-194). From the repository root:

```powershell
python scripts/voice_durations.py --arc nightcap/agency-race-1a.arc.json dashboard/public/assets/voice
```

```powershell
python scripts/voice_durations.py --arc nightcap/agency-race-1a.arc.json dashboard/public/assets/local-case/voice
```

The first writes `voice_ms` into the arc file (commit it). The second prints a
`briefing_voice_ms` list to paste into the private case file beside `briefing`.
A game already running keeps the old times: start a new one.
