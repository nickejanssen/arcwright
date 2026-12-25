# TV picture, sound and voice slots (AW-414)

Drop a file in under the exact name below and the TV uses it. No code change and
no rebuild: `python scripts/arcwright.py start` serves this folder with Vite's
dev server, which picks up new files. Reload the TV page if it was already open.
A missing file is never an error: the screen shows and plays what it did before.
The slot names live in `dashboard/src/tv/slots.ts`.

## Local take rehearsal (AW-460)

Start here if you already run Nightcap. The example path is the rehearsal worktree. Use PowerShell in the checkout with
this change and your ignored private case. For a first setup run
`python scripts/arcwright.py doctor` from that checkout and follow its setup
checks. Under OneDrive Desktop keep `arcwright-art-inbox` and the four subfolders of `arcwright-audio-inbox` named `video`, `voice-original`, `voice-finished` and `sound-effects`, even when empty. Start Docker Desktop. Use a trusted local
network only. The dev server serves local-case to connected browsers.

```powershell
cd "$HOME\.codex\worktrees\146b\arcwright"
```

```powershell
python scripts/load_takes.py
```

Check the table for loaded, skipped, raw, held and missing files. The loader
copies the selected bytes into ignored `local-case/takes`. It removes only
unmodified copies listed in its last index. Keep originals in the inboxes.
Examples are `L-01-a.png`, `T-09_b_pick.jpg`, `V-01_a_counting-down.webp`,
`H-01_a_<subject_id>_calm.png`, `VID-02-a.mp4` and `LOB-06_a_nico.wav`.
Use the private subject ID or an unambiguous full name for portraits.
Finished MP3 or WAV takes take priority over raw. One pick wins, then the
highest letter. Two picks in the same group stop the load. Leave only one
marked pick. A missing folder stops the import and keeps the prior selection.

```powershell
python scripts/host_game.py
```

Open the printed TV link, tap **Turn sound on**, and join
from the phones using the QR code. Type `start` in the host PowerShell for the full opening. For another run skip setup and reload
the TV after loading. Use a fresh game for moments already passed.

| Moment          | Code             | Check                                                                                                          | Keep / swap / redo |
| --------------- | ---------------- | -------------------------------------------------------------------------------------------------------------- | ------------------ |
| Lobby           | L-01, VID-02     | Can you scan the code, read four names and see the phone?                                                      |                    |
| Lobby test only | LOB-06           | Add `&voiceTest=LOB-06` to the TV link, enable sound and press L. Use ? instead of & for a link with no query. |                    |
| Practice        | T-10, T-09, T-11 | Shots 2, 6 and 24. Compare with `&shot2=T-02`. Shot 3 stays on T-02.                                           |                    |
| Practice        | HTP-01 to HTP-24 | Listen for clear words above softer music. An overlong take keeps the existing voice or silence.               |                    |
| New host lines  | V-01             | Watch the face tuck away while words stay.                                                                     |                    |
| Interviews      | H-01             | Check calm and rattled on a phone.                                                                             |                    |
| Game titles     | V-02, VID-03     | Look for a readable title over four seconds.                                                                   |                    |
| Round 4         | R-01             | Check the new card behind the final sweep.                                                                     |                    |
| Unsolved        | E-01, VID-01     | Escape plays once without identifying anyone.                                                                  |                    |
| Solved          | V-03             | Check the first and last Truth pages and paintings between.                                                    |                    |

For a swap open a second PowerShell in the same folder and run the following
with an existing letter. Repeat `--take` for each override. Reload the TV or
phone. Overrides last until the next load.

```powershell
python scripts/load_takes.py --take T-09=b
```

For the endings choose the short opening on the host phone when offered.
In the host PowerShell type `move-on` one step at a time to skip early phases.
Let games finish for their results. If nobody locks the correct culprit
the case stays open. Try again and have at least one player lock the correct
culprit for The Truth. Let its pages turn and use Next only when offered.
Stop with Ctrl+C in the host window. If ports are busy, wait for the owner
of that session. If sign-in fails, run the doctor check before retrying.
If art is missing, check the load table and reload. If sound is silent
after a reload, tap the sound control again.

OPEN-01, VID-04, S-34, S-48 and SNF-03 are held for their game signals.
The lobby never assumes the minimum is everyone. The loader measures MP3
with `voice_durations.mp3_ms` and PCM WAV with the standard library. Existing
shot times stay authoritative. Do not run the committed-voice update below
on local takes.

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

Tutorial shots 22 and 23 and briefing screen 7 have no card and keep
their drawing. The briefing pictures show only when the case has eight briefing
screens.

`local-case/` is git-ignored because it holds pictures of a private case
(D-153). Create the folder in the checkout you run the game from.

## The map and portraits (L1b)

One painted picture and one `manifest.json` beside it, which says where each
place sits on the picture. The TV and every phone draw from those two files.
The fields are in `dashboard/src/art/map-manifest.schema.json`.

| Slot               | Folder                      | Where it shows                                                 | Git        |
| ------------------ | --------------------------- | -------------------------------------------------------------- | ---------- |
| Practice map       | `maps/practice/`            | A game whose subjects the manifest pins                        | committed  |
| A case's map       | `local-case/map/`           | Tried first, for a game whose subjects it pins                 | local only |
| A case's portraits | `local-case/map/portraits/` | `<subject_id>` or `<subject_id>-rattled` with PNG, JPG or WEBP | local only |
| Practice portraits | `images/portraits/`         | The same names                                                 | committed  |

A case's manifest holds positions only: a pin with a `name` is refused, because
this folder is served to browsers (D-153). With no usable map the places show as
a list, and the game plays on. A new committed picture also needs a line in the
allowlist in `dashboard/tests/map-plate.test.tsx`.

## Committed so far

Made with ElevenLabs on the founder's paid Creator plan (commercial use
allowed), picked on 12 December 2026 and open to change:

- `audio/boss.mp3` (2 s, Vesper's sting), `audio/found.mp3` (1.5 s)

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

Nico's finished effects are `audio/S-NN.flac`: lossless copies of the delivered WAVs. Two moments keep an older file: `boss.mp3` (S-03) and `found.mp3` (S-08), neither delivered.

- **What each one does, on which screen, and how loud:** [the sound map](../../../docs/design/audio/sound-map.md).
- **Where the code names the file and sets its level:** `EFFECTS` in `dashboard/src/tv/slots.ts`.
- **To replace one:** put the new file at the same name. If it is louder or quieter than the old one, change its `gain` in `EFFECTS` and its row in the sound map.
- **If a file is missing,** the old synthesised sound plays, or nothing.

They play on the TV only, after "Sound on". The one exception is S-04, the tap on a phone inside a mini-game.

## Music (AW-437, L2b)

The founder's M-01 to M-15 tracks are committed as lossless 48 kHz, 16-bit
stereo FLAC files in `audio/`, named by their checklist IDs. All 15 decoded
sample streams match the delivered WAVs exactly. The WAVs stay outside git.
The TV's existing Sound on control and voice ducking apply to the music.
Beds use a single looping Web Audio buffer at its full length. The three
one-shots play once per visit. A missing music file is silent.

| File        | TV moment                                            | Playback |
| ----------- | ---------------------------------------------------- | -------- |
| `M-01.flac` | Agency lobby                                         | Loop     |
| `M-02.flac` | Cold open (no dedicated moment in main yet)          | Once     |
| `M-03.flac` | Practice case and case briefing                      | Loop     |
| `M-04.flac` | Sleuthing / shared choices map                       | Loop     |
| `M-05.flac` | Interrogation (phone-private, no distinct TV moment) | Loop     |
| `M-06.flac` | Battle of Wits                                       | Loop     |
| `M-07.flac` | Search and Find                                      | Loop     |
| `M-08.flac` | Alibi Hour                                           | Loop     |
| `M-09.flac` | Lock Race                                            | Loop     |
| `M-10.flac` | Sudden Death                                         | Loop     |
| `M-11.flac` | Last Call                                            | Loop     |
| `M-12.flac` | The Truth and solved verdict                         | Loop     |
| `M-13.flac` | Solved evening's winner                              | Once     |
| `M-14.flac` | Existing got-away narration and sealed verdict       | Once     |
| `M-15.flac` | Awards, recap and Play again / survey                | Loop     |

The round introductions and accusation reveal have no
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
