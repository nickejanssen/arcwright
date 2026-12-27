---
id: playtestops.toolkit.arcwright-command
namespace: playtest-ops
title: The Arcwright command
owner: Nico Janssen
status: active
review_by: "2027-02-28"
sensitivity: internal
source: authored
tags: []
supersedes: []
---

# The Arcwright command

Version 1.2. Updated 2026-12-25. Canonical path `docs/toolkit/arcwright-command.md`.

In your `(arcwright)` PowerShell in the Arcwright checkout, install the
command once in that Python environment.

```powershell
python -m pip install --no-deps -e .
arcwright help
arcwright doctor --phones
```

Help lists the command groups and an example. Doctor lists this PC's tools
and phone connection checks. Open the player address on a real phone to
verify the Wi-Fi and firewall path.

The command uses the worktree you run it in. You can pass `--root` to choose
a different checkout. `python scripts/arcwright.py` is still available.

## Host a Nightcap case 1a playtest from a new PC: which commands help

The full walkthrough is the [Nightcap playtest guide](../roadmap/operations/nightcap-playtest-guide.md).
When a game night goes wrong, use the
[host cheat sheet](../roadmap/operations/session-1-host-cheat-sheet.md).
These are the commands that help the host:

- `python -m pip install --no-deps -e .` installs the `arcwright` command once.
- `arcwright doctor --phones` checks this new PC's tools and the phone connection.
- `arcwright start --sample` opens a sample room to prove phones can join.
- `arcwright start` asks which game or mini-game to host. Pick Nightcap, case 1a.
- `arcwright help` lists the other command groups.

## A second game, the engine log and what the night cost

These apply to `python scripts/host_game.py`, the full Nightcap game.

- **Starting again after a game.** A game that has played to its last page no
  longer blocks the next one, even if nobody typed `end`. A game still being
  played is protected: the window says to use `--continue`.
- **After Try again.** The window controls the new game: `start`,
  `move-on`, `pause`, `resume`, `end` and `new` all reach it, and
  `--continue` picks it.
- **Logs.** Each launch writes a new `.host-game/engine.log`. The last five
  are kept as `engine.1.log` (the newest) to `engine.5.log`.
  `python scripts/tap_times.py` looks back through them for the last race.
- **Cost.** When you press Ctrl+C, the window shows the AI calls since it
  opened, how many used the cache, and the estimated cost.

## Try a room and check your work

```powershell
arcwright start --sample
```

The sample room prints a host link for this PC and a player link and join
code for phones. Keep PowerShell open. Use the host link to start the game.
On the same Wi-Fi, use the player link on the phones and enter the code.
Press Ctrl+C in PowerShell to stop. Use `arcwright start` to pick another game
or mini-game.

```powershell
arcwright status
arcwright resume
arcwright undo
```

Status and resume show local draft work or an unfinished publishing preview.
They flag a changed catalog or draft and show the next safe step. Undo
previews reversing the most recent tracked draft edit, asset addition, or
draft catalog registration. Undo keeps playtest source files. Use the
publishing actions to review a change to a public page.

To propose sharing a change, name each file with `--file`. The preview
lists the selected files that differ from `origin/main`. When you copy and
run the printed apply command, it proposes a draft pull request. Save
accepts mini-game files, toolkit guides, and draft playtest changes. The
publishing commands handle changes to public pages.
When sharing a new draft catalog entry, also select a file from its source
folder if that folder is new to main.

## Whole evenings with pretend players

```powershell
arcwright evening
```

Plays whole case 1a evenings on the engine and writes a report. It is a
simulation, never a playtest. See
[Play whole evenings with pretend players](whole-evening-report.md).

## Playtest pages

```powershell
arcwright playtest list
arcwright playtest check nightcap-paper-test-02-v2.2
arcwright playtest new --help
arcwright playtest register --help
arcwright playtest archive --help
```

List shows each catalog row and its status. Check reports local catalog and
page checks, survey evidence, and what you still need to verify on a real
device. Use `new` to preview a metadata-only draft scaffold. Use `register`
with the same fields to preview adding an existing source folder. Register
keeps the existing files. Both exclude drafts from the public build.

Archive keeps the source and versioned history. The current test must have a
replacement before it can be archived. Use `--archived-on YYYY-MM-DD`. Review
the preview before applying. Apply proposes a publishing PR that needs the
founder's approval under D-166. See [Safe rooms and publishing](safe-rooms-and-publishing.md).

`--json` emits one result with `schema_version`, `ok`, `data`, and `errors`.
Exit code `3` means review a preview and copy the exact apply command when
ready. Codes `0`, `1`, `2`, and `4` mean success, failed operation or check,
bad input, and missing setup, respectively.
[Make a Nightcap case in the story creator](story-creator.md) (`arcwright story`).
