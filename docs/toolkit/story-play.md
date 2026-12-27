---
id: playtestops.toolkit.story-play
namespace: playtest-ops
title: Play any case from any round
owner: Nico Janssen
status: active
review_by: "2027-02-28"
sensitivity: internal
source: authored
tags: [story-creator, authoring]
supersedes: []
---

# Play any case from any round

Version 1.1. Updated 2026-12-26. Canonical path `docs/toolkit/story-play.md`.

One command opens your case file as a real Nightcap game, at the round you
pick. You play one seat. Three robots play the others, up to that round and on
to the ending.

## Start here

- **You want to see it work:** follow "Before you start", then run it with no
  `--case`. It plays the invented case that ships with the repo.
- **You have your own case file:** add `--case` with its path.
- **Your case is refused:** see "When it does not work".
- **You are building a tool on top of it:** see "From Python".

## Before you start

You need the same things as for a home game.

| Need | How to get it |
| --- | --- |
| Python packages | `python -m pip install -r requirements.txt` |
| Node.js LTS | from nodejs.org |
| The screen packages, once per checkout | the three commands below |
| `.env` with `FIREBASE_PROJECT_ID`, `FIREBASE_TOKEN_SIGNING_SERVICE_ACCOUNT`, `FIREBASE_WEB_API_KEY` | the one you already use for home games, in the Arcwright folder |
| Google sign-in on this PC | `gcloud auth application-default login` (already done if home games work) |
| Internet | the phone page signs in with Google |

Run these in PowerShell, in the Arcwright folder:

```powershell
npm ci --prefix sdk
```

```powershell
npm run build --prefix sdk
```

```powershell
npm ci --prefix dashboard
```

Docker, the database and model keys are not needed. No AI model is called.

## Run it

In PowerShell, in the Arcwright folder:

```powershell
python scripts/story_play.py --round 2
```

With your own case:

```powershell
python scripts/story_play.py --case "C:\path\to\case.json" --round 2
```

**It worked when:** the window prints a TV page and a phone page, and your
browser opens both. The TV shows "Round 2". The phone shows "Opening your
seat..." for a moment, then "The Writer" (your seat's name) and "Round 2",
and after the round's opening line, the places you can search. Tap one and
read the clue.

- The phone page is a browser window on this PC. Make it narrow to see it as a
  phone would. A real phone cannot reach it: the game listens on this PC only.
- You are the host seat, so pause and "Start now" are yours. Pause if you want
  more time to look.
- To see a change you made to the case, stop with Ctrl+C and run the command
  again.
- To end, press Ctrl+C.

It does not touch a game on ports 8000 and 5173. It uses ports 8468 and 5468,
or two free ones if those are taken, and keeps its game in memory, so the game
is gone when you stop it.

### What the robots do

They search and share, file their reports, and say they are ready, a few
seconds after each step opens. In a mini-game that the first finisher ends,
they wait 30 seconds so you can win it, then play at a middling pace. On a page only the host can turn, they
turn it if you have not after 90 seconds. These waits are guesses to tune by
use.

## From Python

```python
from pathlib import Path
from scripts.story_play import start, stop

urls = start(Path("case.json"), 2)  # {"tv_url": ..., "phone_url": ...}
stop()
```

Calling `start` again replaces the game, and reads the file afresh.
`StoryPlayError` carries a message you can show to a person. The game also ends
if your program exits.

## What a case needs for the screens to look right

A case that passes the check opens and plays:

```powershell
python -m engine.case.authored "C:\path\to\case.json" --arc-id nightcap-agency-race-1a --full
```

The check does not ask for these, but the screens look bare without them.

| Field | What it fills | Without it |
| --- | --- | --- |
| `briefing`: a list of lines | the opening narration | two general lines are read |
| `brief_page`: `summary`, `where`, `when`, `people` (`cast_id` of a `nameable` person, `description`, `line`: the briefing line that introduces them, from 0) | the Brief page on phone and TV | no Brief page content |
| `cast`: `display_name`, `nameable` | names and suspect answers | the person cannot be accused |
| `subjects`: `plan: {x, y}` in percent, and a short `name` | the site plan and its labels | no map, only a list |
| `subjects`: `kind` (`person`, `record`, `object`, `place`) | how the phone groups them | |
| `concepts`: short `name`, `drawing` | the found object and its picture | the full `label` and a plain tag |
| `solution`: four slots (Suspect, Motive, Method, Evidence), with `options` | the four report cards the narration talks about | the words and the cards disagree |
| `account`: text with one `{slot_id}` blank per slot, in order | the written account in the report | no account |
| `closing` (required) | the ending lines | |

`drawing` is one of: tag, letter, key, glass, ledger, receipt, photo, tool,
cloth, shoe, watch, bottle, ticket, cup, clipboard, rope, booklet, streamers,
towel, tin, valve, hose, swimsuit, frames, deed, lid, turnstile, slip, marker,
box, speech.

Use `round_1` to `round_4` in each opportunity's `beats`. The tutorial, the
lines that open and close each round, and the ending rules belong to the
evening, so a case cannot change them.

## When it does not work

| You see | Do this |
| --- | --- |
| "Phones cannot sign in: ... not found" | Run from the folder that has your `.env`, or add `--env-file "C:\path\to\.env"`. |
| "The screen packages are not installed" | Run the three `npm` commands above in this folder. |
| "The case fails the check" | The lines under it say what to fix. Run the check command above for the full report. |
| The phone says "Could not open your seat" | Check the internet, then run `gcloud auth application-default login` and start again. |
| "Open the whole phone link" | Copy all of the printed phone link. The part after `#` is the key to your seat. |
| The phone shows an older game | Open the phone link that was printed last, not an old tab. |
| The TV is silent | Press "Sound: off" on the TV page. |
| "The game did not start" or "The game stopped" | Read `dashboard/node_modules/.story-play/game.log`; the screens' log is `screens.log` beside it. |

## How long it takes

Measured on Nico's PC on 2026-12-26 with the invented case, while other work was
running:

| | Round 1 | Round 3 |
| --- | --- | --- |
| Command or `start()` until the links are ready | 7 to 8 s | 9 to 12 s |
| Opening the phone link until the round shows | 4.5 s | 6 s |
