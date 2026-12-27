---
id: playtestops.toolkit.story-creator
namespace: playtest-ops
title: Make A Nightcap Case In The Story Creator
owner: Nico Janssen
status: active
review_by: "2027-02-28"
sensitivity: internal
source: authored
tags: [story-creator, authoring, no-code, nightcap]
supersedes: []
---

# Make A Nightcap Case In The Story Creator

Version 1.0. Updated 2026-12-26. Canonical path `docs/toolkit/story-creator.md`.

A page on your own PC for writing a Nightcap case without code. It checks the
case as you write and tells you, in plain words, what a table could not solve.

## Start here

| You want to | Do this |
| --- | --- |
| Make your first case | Follow all the steps below |
| Carry on with a case you started | Step 1, then click the case name at the top left |
| Look around without making anything | Step 1, then **Open a case**, then the Example |
| Change case 1a | Read "Changing a case that already exists" first |

## What you need

- This project on your PC, with its Python packages already installed. If
  `python scripts/arcwright.py help` answers, you have them.
- A web browser. No account, no internet and no cost.

## Step 1: open it

In a PowerShell window, in the project folder (the one that holds `scripts`):

```powershell
python scripts/arcwright.py story
```

**It worked when** your browser opens a dark page titled Story creator and the
window says `Story creator: http://127.0.0.1:…`. Leave that window open while you
write. Press Ctrl+C in it when you are done.

## Step 2: answer six questions

Press **Start a new case**. You are asked the name, what happened, who is there,
who did it, how, and the lie everyone believes. Enter moves to the next one, and Shift+Enter
adds a line in the bigger boxes.

**It worked when** a board appears with **Fair to play** at the top. The case can
be played as it stands.

## Step 3: make it yours

Cards marked **SAMPLE** hold stand-in words. Press **Show me the next** on the
right, type over the words, and repeat until none are left.

- The **list** on the left holds people, places, clues, lies, the truth and the
  opening and ending. **+ Add** makes a new one.
- The **board** shows what opens in each round. Lines run from each clue to the
  answer it helps prove.
- The **card** on the right is what you clicked. Every change is checked about a
  second later.
- **Your editor says** lists what is wrong, why it matters, and a **Show me**
  button. **Undo** steps back through your changes.

## Step 4: save

Press **Save**, or Ctrl+S.

**It worked when** the page says **Saved**. The older copy is kept in a
`versions` folder next to your case, named with the date and time. Nothing is
ever deleted.

If something still needs fixing, the page saves a **draft** instead. Your last
fair version stays as it was, so the game can still play it.

## Step 5: play it

**Play**, or **Play from here** above a round, starts the case as a real game.
It takes about 10 seconds. Then press **Open the TV** and **Open my phone**: each
opens as a window on this PC, and robots play the other three seats. A real phone
can't join, because the game listens on this PC only. To try a change, edit and
press **Play** again: it saves, restarts at the same round and reloads those
windows. More about playing, including what it needs, is in
[Playing a case](story-play.md).

## Where your cases are

In `nightcap/cases/local/`. Git ignores that folder, so your cases and their
answers are never uploaded. It also means they are not backed up for you.

## Changing a case that already exists

The page lists every case in that folder, case 1a included. Saving rewrites the
file, with its layout tidied, after copying the old one into `versions`. To go
back, copy the version you want over the case file.

To open cases kept in another folder:

```powershell
python scripts/arcwright.py story --cases "C:\path\to\your\cases"
```

## When something goes wrong

| What you see | What to do |
| --- | --- |
| "Start the story creator again to open it" | Close the tab and run step 1 again. Each start gives a new address |
| "The story creator has stopped" | The window from step 1 was closed. Run step 1 again |
| "This case changed somewhere else" | It was edited outside the page. Open it again from the case name: you see the newer words, and **Bring them back** restores yours in their place |
| "You have changes you hadn't saved" | **Bring them back** restores them. A copy is also in the `versions` folder, as `<case>.unsaved.<date>.json` |
| "Your changes to the example will be lost" | The example keeps nothing unsaved. Press **Cancel**, then **Save my copy** |
| No Play button | Your copy of the project is older than 26 December 2026. In the project folder, run `git pull` and do step 1 again |
| `ModuleNotFoundError` | You are not in the project folder, or the packages are not installed: `pip install -r requirements.txt` |

## What it does not do yet

- It cannot add a new report card or a new question to work out. A new case has
  the game's four: Suspect, Motive, Method and Evidence. The motive starts as
  sample words, so write yours.
- It cannot start a new conversation with a person. It can change the words of
  one that already exists.
- The check proves the logic, not that the story makes sense. Play it with people.
