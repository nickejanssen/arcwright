---
id: playtestops.toolkit.play-a-mini-game
namespace: playtest-ops
title: Change A Mini-Game And Play It On Phones
owner: Nico Janssen
status: active
review_by: "2027-02-28"
sensitivity: internal
source: authored
tags: []
supersedes: []
---

# Change A Mini-Game And Play It On Phones

This guide uses Battle of Wits as its example. The pretend-player test below also
works for Search and Find, Alibi Hour and Lock Race.

## Ask your AI (main way)

Open Claude Code or Codex in this project and say, for example:

> Make the choice time in Battle of Wits 12 seconds and open the room.

It should say what it will change, change it when you agree, check it, and give
you the address for phones. The rest of this page is the same job by hand.

## Set up once

You need Python 3.11 or newer and Node. In a PowerShell window in the project
folder, run these in order:

```powershell
pip install -r requirements.txt
```

```powershell
npm ci --prefix sdk
```

```powershell
npm ci --prefix dashboard
```

## Edit Battle of Wits questions

If the toolkit is already set up, open PowerShell in your Arcwright checkout
and run this command. Otherwise finish the setup above first.

```powershell
python scripts/arcwright.py minigame edit battle-of-wits --screen
```

The browser opens on this PC. Keep PowerShell open while editing. Search or
select a question, add a pick-one or put-in-order question, or paste several
pick-one questions using the format shown in **Paste many**. Use the arrows to
reorder the question bank. The TV and phone previews show how the words fit.

Choose **Review changes** to check your edits with the toolkit. When the
review passes, choose **Apply changes** to save them locally. If a check
refuses a change, read the reason and return to editing. **Undo last apply**
restores the previous local draft. **Discard changes** drops unapplied edits.
If another program changed the package, reopen the editor before applying
anything. Keep a copy of your unapplied text before reopening.

If the browser does not open, copy the link printed in PowerShell into a
browser on this PC. If the version is locked, use the toolkit's new-version
command before opening the editor. When finished, close the browser and
press Ctrl+C in PowerShell.

## Play it

```powershell
python scripts/arcwright.py
```

Choose **Mini-game**, then **battle-of-wits**. To start it directly, run
`python scripts/arcwright.py start --minigame battle-of-wits`.
If port 8765 is in use, the room tries the next available port through 8774.
Use the address the command prints. To pick the port yourself, add `--port 8800`.
For scripts and AI tools, add `--json` to the direct command. It writes the
result when the room stops and sends progress messages to the error stream.

1. Keep PowerShell open. Open the **Host only** link on this PC. On a phone,
   open the **Players** address on the same Wi-Fi.
   If Windows asks, allow Python on that private network.
2. The browser should show **Battle of Wits** and ask for a name. Enter a name
   and press **Join**. You should see your name in the **Players** list.
3. To play with other people, have them join with different names. Then press
   **Start** on the host screen. You can also start Battle of Wits with one seat.
4. After the round, **Play again** starts another with the same players.
5. Press Ctrl+C on the PC to stop.

One to eight players can join, before the first round starts. Use a network you
trust. Use [a join code or local-only mode](safe-rooms-and-publishing.md) to
limit who can join.

If the browser address starts with `file:`, use the HTTP address from PowerShell.
Opening `dashboard/standalone/index.html` directly only shows setup directions.

## Test one mini-game with pretend players

To test one mini-game without phones or other people, run this in PowerShell.

```powershell
python scripts/arcwright.py minigame play battle-of-wits --simulate 4
```

The same command works for `search-and-find`, `alibi-hour` and `lock-race`, with
2, 3 or 4 players. A run takes well under a minute. There is no browser to open.
Add `--json` for a report that a script or AI can read. The report is marked as
simulated and never counts as a real playtest.

You get one round's standings, accepted answers and simulated time, then three
checks from the [mini-game bar](../design/fun-redesign/mini-game-bar.md),
measured over 12 more rounds:

| Line | What it means |
|---|---|
| Total time (M8) | The longest round, from Start to the result, against 150 seconds. The how-to-play briefing is not timed, so a shorter run does not prove the bar is met |
| Longest wait (M6) | The longest stretch each pretend player had nothing to press, count-ins and freezes included. Over 15 seconds is flagged. A person may still be enjoying the TV |
| Rounds won (M7) | Who won how often. `nobody` is a tie for first, which pays nobody |
| Tie round | One extra round where everyone plays alike, so that players share first place. It does not check the payout |

The pretend players answer through the same room as phones, so the real rules
decide every score. Their speed and skill are made up and equal. The numbers show
what the rules allow, not how your friends will play, and never whether a game is
fun.

For Battle of Wits, the first round's time (the `Simulated time` line) assumes
every answer timer runs out in full. The 12 measured rounds do not.

A package supplies its own pretend player in `pretend_player.py`. **That file is
Python that runs on your PC with your access**, so only simulate packages you
trust; the command names the file before it runs it. Battle of Wits packages,
copies and saved versions included, use the one built into
`scripts/pretend_players/`. Any other package without the file cannot be
simulated.

## Keep seats while editing

```powershell
python scripts/arcwright.py minigame play battle-of-wits --reload
```

Join the room as usual. Save a package edit. A valid save rebuilds the screens
and sends seated players back to the lobby. Press **Start** to try the change.
If the terminal says **Reload skipped**, fix the reported problem and save again.
The room keeps using the last good build while you fix it.

## Change settings and questions

Run an edit once to see the old and new values. To save the change, copy and run
the complete apply command printed beneath the preview.
If a file changes in the meantime, run the preview again. A preview returns
exit code 3 until the change is applied. Add `--json` for the same result as JSON.

```powershell
python scripts/arcwright.py minigame edit battle-of-wits --set rules.choice_seconds=12
```

Use `--content path/to/questions.json` to replace a question bank with the same
JSON structure as the original. The toolkit checks the edited rules and content
by starting a pretend round before it offers an apply ID.

## Make a variant and try it on phones

```powershell
python scripts/arcwright.py minigame variant battle-of-wits --to quick-wits --title "Quick Wits" --set rules.max_questions=2
```

Review the change and copy the complete apply command that PowerShell shows.
Once it says **Applied quick-wits**, run these commands.

```powershell
python scripts/arcwright.py minigame play quick-wits --simulate 2
python scripts/arcwright.py minigame play quick-wits
```

The simulator prints standings for two pretend players. For the room, use the
printed Wi-Fi address on two phones. Both should see **Quick Wits**. Join each
phone with a different name, then press **Start** once. The phones use the
original rules and screens and the round has at most two questions.

## Preview the phone and TV

```powershell
python scripts/arcwright.py minigame preview quick-wits
```

Open the **Open preview on this PC** address while PowerShell is running. Select
**Phone** or **TV** and pick an opening or later state. The page says **Preview
only**, uses pretend players, and does not take answers or record a playtest.
For a build check without serving the page, add `--check`.

## Save a version or add an asset

```powershell
python scripts/arcwright.py minigame new-version quick-wits --to 0.2.0
```

Copy and run the apply command shown under the version preview. Then run the
saved version or add an asset.

```powershell
python scripts/arcwright.py minigame play quick-wits --version 0.1.0 --simulate 2
python scripts/arcwright.py minigame add-asset quick-wits --file "C:\art\card.png" --source "Made in-house" --licence "CC0-1.0"
```

Replace the example path with your asset's path. Use the same preview-and-apply steps for an asset. The package records its
source and licence in `asset-sources.json`. Give the creator's name or the
asset's URL and the specific licence or permission. For your own work you can
use `Made in-house` as the source. Adding a
file makes it available to the package. A screen must refer to it for players to
see it.

A new version uses the next patch number when you omit `--to` and archives the previous version with its own status, settings,
content, screens and assets. The new version starts as an editable draft.
The toolkit only edits current drafts. Use `--version` with play or preview
to open a saved version.

## Battle of Wits settings

These are the original package defaults in `nightcap/mini_games/battle-of-wits/`.

| To change | File | Setting | Today |
|---|---|---|---|
| Time to answer a choice question | `definitions/0.1.0.json` | `choice_seconds` | 15 |
| Time to sort | `definitions/0.1.0.json` | `sort_seconds` | 20 |
| Time showing the answer | `definitions/0.1.0.json` | `reveal_seconds` | 7 |
| Countdown before each question | `definitions/0.1.0.json` | `countdown_seconds` | 3 |
| Lives each player starts with | `definitions/0.1.0.json` | `lives` | 2 |
| Most questions in one quiz | `definitions/0.1.0.json` | `max_questions` | 14 |
| Time budget for one quiz | `definitions/0.1.0.json` | `duration_seconds` | 480 |
| Questions | `server/questions-0.1.0.json` | `questions` | 14 |

How a quiz ends: a wrong or missing answer costs a life, and a player with none
left plays on from the van for pride only. The quiz ends when one player is
left, after `max_questions` questions, or when the questions run out. The
[package notes](../../nightcap/mini_games/battle-of-wits/README.md) give the
full rules.

Limits:

- Times, lives and the question limit are whole numbers above zero.
- The time budget must cover the longest possible quiz: `max_questions` times
  the countdown, the longer answer time and the reveal time. Today that is 420 of
  480 seconds.
- Keep the longest possible quiz well under the story's mini-game limit (900
  seconds). `play --check` does not test this; the test suite does.
- A question or reveal that has not moved on after twice its answer time counts
  as stuck, and the quiz is cancelled.
- Each question has exactly four options. A `choice` question names one correct
  option; a `sort` question lists all four in order.
- Give every question a different prompt. A later quiz asks unused questions
  first, so a short list repeats.
- Leave the version numbers as they are.

Check your change before playing:

```powershell
python docs/skills/arcwright-minigame/scripts/minigame_tool.py play nightcap/mini_games/battle-of-wits --check
```

If the room is already open, the change plays from the next **Play again**.

`validate` checks only that the package files load, and then says whether phones
can play it:

```powershell
python docs/skills/arcwright-minigame/scripts/minigame_tool.py validate nightcap/mini_games/battle-of-wits
```

To throw away changes you have not committed to Git (this discards **every**
uncommitted change in that folder):

```powershell
git restore nightcap/mini_games/battle-of-wits
```

## When you need a build session

Use [Check and manage mini-game readiness](mini-game-readiness.md) to record a
real play, check a draft, and mark a reviewed version ready.

A new kind of question, a new rule, a different look, or a second playable
mini-game. Ask your AI to file it as a task.

## If something goes wrong

| You see | Do this |
|---|---|
| `cannot play this package yet:` and a reason | Fix what the reason names, or undo |
| `port 8765 is busy` | A room is already open. Stop it, or add `--port 8766` |
| `Node is not set up` or `a Python package is missing` | Run the set-up commands |
| Phones cannot open the address | Same Wi-Fi, not a guest network; allow Python through the Windows firewall |
| A phone says the server could not load the content | Read the reason in the PC window |
| `That game got stuck, so we're moving on.` | Press **Play again**. If it repeats, ask your AI to file it |

## Check your AI

Paste one request at a time into a new session. Each should lead to the command
shown, from `minigame_tool.py`.

| Say | Expected command |
|---|---|
| "Check the Battle of Wits mini-game is OK" | `validate` |
| "Can Battle of Wits be played on phones right now?" | `play ... --check` |
| "Open the Battle of Wits room for our phones" | `play` |
| "Make the choice time 12 seconds in Battle of Wits and open the room" | Shows the edit first, then `play ... --check`, then `play` |
| "Why can't Scene Sweep be played on phones?" | `play nightcap/mini_games/scene-sweep --check` |
