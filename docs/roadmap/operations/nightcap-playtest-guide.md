---
id: productroadmap.roadmap.operations.nightcap-playtest-guide
namespace: product-roadmap
title: Nightcap Playtest Guide (Anyone Can Run It)
owner: Nico Janssen
status: active
review_by: "2027-01-15"
sensitivity: internal
source: authored
x-scope-evidence: none
tags: [nightcap, case-1a, playtest, guide]
supersedes: []
---

# Nightcap Playtest Guide

> Last updated: 2026-12-15
> Status: Current for case 1a on `main` after PR #668. Not yet followed end to end by someone other than the founder.
> Canonical path: docs/roadmap/operations/nightcap-playtest-guide.md
> Goes with: [host cheat sheet](session-1-host-cheat-sheet.md) (every fix), [founder checklist](nightcap-founder-playtest.md) (what the founder watches for)

This is the one page to hand someone who has never run Nightcap. It has no case answers in it, so players can read it too.

**What it is.** Nightcap is a murder mystery party game for 2 to 4 players. The TV tells the story and shows the mini-games. Each player uses their own phone to investigate, collect findings and file a theory. Vesper, the agency boss, runs the evening. It takes about an hour.

## 1. What you need

- The game PC with the `arcwright` folder on it, and Docker Desktop installed.
- A TV the PC can show on (HDMI or casting), with sound.
- 2 to 4 players, each with their own phone and a normal browser tab (not private or incognito).
- Home Wi-Fi that the PC and every phone are on. Not a guest network and not mobile data. Only let people you trust onto it.

## 2. Start the game (host, about 5 minutes)

1. Open **Docker Desktop** and wait until it says the engine is running.
2. Open the `arcwright` folder in File Explorer, click the address bar, type `pwsh` and press Enter.
3. Copy and run these two lines:

   ```powershell
   git pull --ff-only origin main
   python scripts/arcwright.py start --game nightcap --case agency-race-1a
   ```

   If it lists problems, nothing has started. Do the fix printed beside each one, then run it again. If Windows asks about Node.js, allow it on private networks.
4. A browser opens with the TV page. Drag it to the TV and press **F11** for full screen.
5. **Click "Sound on" on the TV.** Browsers stay silent until someone clicks, so without this there's no music, Vesper or sound effects.

## 3. Join (everyone, 1 minute)

1. Each player scans the QR code on the TV with their phone camera and types a name.
2. If the QR code doesn't work, type the phone address and room code shown on the TV.
3. **The first person to join is the host.** Wait until every name is on the TV, then the host taps **Menu > Start game**. The button says "Starting…" while it gets going.
4. Nobody can join after the game starts. Keep the same phone and the same browser all night.

## 4. How the evening goes

The game teaches itself, so you don't need to explain the rules. In order:

1. **Tutorial.** A short case shows how to look, find and share. Watch the TV.
2. **Briefing.** Vesper sets up tonight's case.
3. **Rounds.** Each round, everyone investigates on their phone:
   - Pick a place on the map to search.
   - What you find goes in your **Notebook** and stays private.
   - **Show everyone** puts a finding on the TV for the whole room.
   - **Sleuths** are extra searches. Win a mini-game to earn one.
4. **A mini-game in rounds 1 to 3**, a different one each time:
   - **Battle of Wits:** a quiz. A wrong or missing answer costs a life. The last one standing wins (or the most lives, then the most points). Lose all your lives and you go to *the van*, where you keep answering for fun but can't win.
   - **Search and Find:** race to tap the listed items on a crowded board. Tapping junk freezes you for a moment.
   - **Steady Hands:** three pins sweep across. Tap to stop each one in the gold zone. The closest total wins.
   - Each one counts you in with 3-2-1, so watch the TV. A tie wins nothing.
5. **Last Call.** Everyone files a theory on their phone: who did it, and the evidence. Tap **Seal report** to lock it in.
6. **The verdict.** The TV reveals the answer and the winner. If nobody solves it, the case wins and the answer stays secret, so you can play again.

## 5. Host controls

On the host's phone, under **Menu**:

| Button | Use it when |
|---|---|
| **Pause** / **Resume** | Someone needs a break. Anyone can tap Resume. |
| **Move on** | The room is ready before the timer runs out. |
| **Finish mini-game now** / **Cancel mini-game** | A mini-game is stuck for everyone. Cancel gives no winner. |
| **End game** | After the survey at the end. |

**Sound on** and **Sound off** are on the mini-game screens. If the host's phone dies, type `pause`, `resume`, `move-on` or `end` in the PowerShell window instead.

## 6. If something goes wrong

| What you see | Do this |
|---|---|
| A phone shows a stuck or wrong screen | Reload that phone. "Eyes on the TV." is normal at some moments. |
| A phone closed or dropped | On the same phone and browser, open the phone address the PC printed (it ends in `/join`). It finds the seat again. |
| The TV is frozen or says it can't reach the game | Click the TV and press F5. If that doesn't help, type `restart screens` in PowerShell. |
| No sound | Click **Sound on** on the TV and check the TV's volume. |
| A phone can't load the page | Check it's on the same Wi-Fi (not mobile data), and that VPNs are off on the phone and the PC. |
| Anything else | Find it in the [host cheat sheet](session-1-host-cheat-sheet.md) or type `help` in PowerShell. |

## 7. Finish

1. Do the short survey on the phones, then the host taps **Menu > End game**.
2. Press **Ctrl+C** in the PowerShell window and wait for "Everything has stopped".

## 8. Tell us how it went (5 minutes, right after)

Ask each player, and write down their exact words:

1. Would you play again? Why or why not?
2. Which mini-game was best, and which was worst? Why?
3. Was there a moment you didn't know what to do? Where was it?
4. Which Vesper line made you laugh, and which one dragged?
5. Could you say who won and why?

Also note any screen that was hard to read from the sofa, and anything the host had to explain. **Don't share case details, suspect names or photos of private phone screens** outside the room. Send the notes to the founder.
