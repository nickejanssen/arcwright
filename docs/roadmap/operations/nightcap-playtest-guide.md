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
tags: [nightcap, case-1a, playtest, guide, toolkit]
supersedes: []
---

# Nightcap Playtest Guide

> Version 2.0. Last updated: 2026-12-15.
> Status: Current for case 1a on `main`. Setup steps were checked against `scripts/host_game.py`, `scripts/arcwright.py` and `docs/toolkit/`. Nobody has followed it end to end on a fresh PC yet.
> Canonical path: docs/roadmap/operations/nightcap-playtest-guide.md
> Goes with: [the Arcwright command](../../toolkit/arcwright-command.md), [host cheat sheet](session-1-host-cheat-sheet.md) (every fix), [founder checklist](nightcap-founder-playtest.md)

This guide has no case answers, so players can read it too.

**Nightcap** is a murder mystery party game for 2 to 4 players. The TV tells the story and shows the mini-games, and each player investigates on their own phone. A game night takes about an hour.

**Why you need Arcwright to play Nightcap.** Arcwright is the engine that runs the game: the story, the rules, the timers and who knows what. Nightcap is the game built on it. There's no app or website to download yet, because nothing is deployed to the cloud. So one computer, the **host PC**, runs the engine from the Arcwright project folder, and everyone else plays in their phone's browser. Players need nothing installed.

---

## Part 1: Players (phone only, 2 minutes)

1. Join the same Wi-Fi as the host PC. Don't use mobile data or a guest network.
2. Scan the QR code on the TV with your camera. If it doesn't open, type the phone address and room code shown on the TV into your browser.
3. Type your name and tap **Join**. Use a normal browser tab, not private or incognito.
4. Keep the same phone and browser all night. If your screen goes blank, reload the page and you'll get your seat back.

That's all. The game teaches you as you go.

---

## Part 2: Host, one-time setup on a new PC (about 30 minutes)

**Who can host.** Anyone with a Windows PC, but you need two private things from the founder:
- the **`.env` values**, the keys that let the engine run;
- the **case file** (`agency-race-1a.json`), which holds the mystery's solution.

Never share either one, and never post them online.

**On the founder's PC** this is already done. The project folder is `C:\Users\nicke\OneDrive\Desktop\arcwright`, so skip to Part 3.

### 2.1 Install four programs

Install each one, accepting the default options:

1. **Git**: https://git-scm.com/download/win
2. **Python 3.11 or newer**: https://www.python.org/downloads/ On the first screen, tick **Add python.exe to PATH**.
3. **Node.js LTS**: https://nodejs.org/
4. **Docker Desktop**: https://www.docker.com/products/docker-desktop/ Open it once and wait until it says the engine is running.

Then restart the PC, so every program is found.

### 2.2 Get the project folder

1. Press the **Windows key**, type `PowerShell` and open it. A window opens in your user folder, `C:\Users\<your name>`.
2. Copy this line, paste it into PowerShell (right-click pastes) and press Enter:

   ```powershell
   git clone https://github.com/nickejanssen/arcwright.git
   ```

   This creates the folder `C:\Users\<your name>\arcwright`. That folder is **the project folder**, and every command below runs inside it.
3. Move into it:

   ```powershell
   cd arcwright
   ```

### 2.3 Install the game's parts

Still in PowerShell, in the project folder, run these one at a time. Each one can take a few minutes:

```powershell
python -m pip install -r requirements.txt
```

```powershell
npm ci --prefix sdk
```

```powershell
npm ci --prefix dashboard
```

```powershell
python -m pip install --no-deps -e .
```

The last one installs the **`arcwright` command**. Check it works:

```powershell
arcwright doctor --phones
```

It lists the tools it found and prints this PC's Wi-Fi address. If PowerShell says `arcwright` isn't recognised, use `python scripts/arcwright.py` instead wherever this guide says `arcwright`. It's the same tool.

### 2.4 Add the two private files

1. Make your settings file from the example:

   ```powershell
   copy .env.example .env
   notepad .env
   ```

   Paste in the values the founder gave you, then save and close Notepad.
2. Put the case file the founder gave you at exactly this path inside the project folder: `nightcap\cases\local\agency-race-1a.json`. Git is set to ignore it, so it is never uploaded.

### 2.5 Try it before game night (optional, 5 minutes)

- `arcwright start --sample` opens a small sample room, so you can check that phones can join.
- `arcwright minigame play battle-of-wits --simulate 4` plays the quiz with four pretend players.

Press **Ctrl+C** in PowerShell to stop either one.

---

## Part 3: Host, game night

### 3.1 Open PowerShell in the project folder

1. Open **Docker Desktop** and wait until it says the engine is running.
2. Open the project folder in File Explorer: `C:\Users\<your name>\arcwright`, or on the founder's PC `C:\Users\nicke\OneDrive\Desktop\arcwright`. You're in the right folder if you can see a file called `.env` there.
3. Click the address bar at the top, type `pwsh` (or `powershell`) and press Enter. PowerShell opens already in that folder.

### 3.2 Start the game

Get the latest version, then start:

```powershell
git pull --ff-only origin main
```

```powershell
arcwright start
```

Choose **Game**, then **Nightcap**, then **agency-race-1a**. To skip the menu, run `arcwright start --game nightcap --case agency-race-1a`.

The command checks the PC first. If it lists problems, nothing has started. Do the fix printed beside each one, then run it again. The usual ones are:
- Docker isn't running;
- a key is missing in `.env`;
- the case file is missing;
- the PC isn't on Wi-Fi.

If Windows asks about Node.js or Python, allow them on **private networks**.

When it's ready:

1. A browser opens with the **TV page**, the game's main screen. Drag it onto the TV and press **F11** for full screen.
2. **Click "Sound on" on the TV.** Browsers stay silent until someone clicks.
3. Keep the PowerShell window open all night. It's the game's control panel, and closing it stops the game.

### 3.3 Players join, then start

Players follow Part 1. **The first person to join is the host player.** When every name is on the TV, they tap **Menu > Start game** on their phone.

### 3.4 How the evening goes

1. **Tutorial.** A short practice case teaches looking, finding and sharing.
2. **Briefing.** Vesper, the agency boss, sets up tonight's case.
3. **Rounds.** Everyone investigates on their phone:
   - Pick a place on the map to search.
   - Your finds go in your **Notebook** and stay private.
   - **Show everyone** puts a find on the TV for the room.
   - **Sleuths** are extra searches. You earn one by winning a mini-game.
4. **A mini-game in rounds 1 to 3**, a different one each time, each with a 3-2-1 count-in on the TV. A tie wins nothing.
   - **Battle of Wits:** a quiz. A wrong or missing answer costs a life. The last one standing wins, or the most lives and then the most points. Run out of lives and you go to *the van*, where you keep answering for fun but can't win.
   - **Search and Find:** race to tap the listed items on a crowded board. Tapping junk freezes you for a moment.
   - **Steady Hands:** three pins sweep across, each one faster. Tap to stop each one in the gold zone. The closest total wins.
5. **Last Call.** Everyone files a theory: who did it, and the evidence. Tap **Seal report** to lock it in.
6. **The verdict.** The TV reveals the answer and the winner. If nobody solves it, the case wins and the answer stays secret.

### 3.5 Controls

On the host player's phone, under **Menu**: **Pause** and **Resume** (anyone can resume), **Move on**, **Finish mini-game now** or **Cancel mini-game** (no winner), and **End game**.

Or type these in the PowerShell window:

| Type | What it does |
|---|---|
| `start`, `move-on`, `pause`, `resume` | The same as the host player's phone |
| `end`, typed twice | Ends the game |
| `new`, typed twice | A fresh game. Everyone scans the new QR code |
| `restart screens`, `restart engine` | Restarts that one part |
| `help` | Lists common problems. Type a number to read the fix |

### 3.6 If something goes wrong

| What you see | Do this |
|---|---|
| A phone is stuck or shows the wrong screen | Reload it. "Eyes on the TV." is normal at some moments. |
| A phone closed or dropped | On the same phone and browser, open the phone address PowerShell printed (it ends in `/join`). |
| The TV is frozen or can't reach the game | Click the TV and press F5. Then try `restart screens`, then `restart engine`. |
| No sound | Click **Sound on** on the TV, then check the TV's volume. |
| A phone can't load the page | Check it's on the same Wi-Fi, with VPNs off on the phone and the PC. Run `arcwright doctor --phones` in a second PowerShell window. |
| Anything else | Type `help`, or see the [host cheat sheet](session-1-host-cheat-sheet.md). |

### 3.7 Finish

1. Players do the short survey on their phones. Then the host player taps **Menu > End game**.
2. In PowerShell, press **Ctrl+C** and wait for "Everything has stopped". Saved games are kept. To come back to the last one, run `python scripts/host_game.py --continue`.

---

## Part 4: Testing tools (optional, for the host or an AI session)

**The easy way: ask your AI.** Open Claude Code or Codex in the project folder and say what you want, for example "check this PC is ready for a case 1a playtest" or "open Battle of Wits for two phones". It runs the commands below and tells you what it found.

The same tools by hand, run in PowerShell in the project folder:

| Command | What it does |
|---|---|
| `arcwright doctor --phones` | Checks this PC's tools and prints the Wi-Fi address phones need |
| `arcwright start` | The menu: a full game (**Game**) or one mini-game on its own (**Mini-game**) |
| `arcwright minigame play battle-of-wits` | Opens one mini-game room: a **Host only** page on this PC and a **Players** address for phones |
| `arcwright minigame play battle-of-wits --simulate 4` | Plays it with four pretend players and prints the standings. Pretend runs never count as a real playtest. Today this works for Battle of Wits only. |
| `arcwright minigame play battle-of-wits --reload` | Keeps seats while you edit the mini-game and reloads it on each save |
| `arcwright minigame check --all` | Checks every mini-game package |
| `arcwright status` | Shows unfinished local work and the next safe step |

More detail: [play a mini-game](../../toolkit/play-a-mini-game.md), [mini-game readiness](../../toolkit/mini-game-readiness.md), [the Arcwright command](../../toolkit/arcwright-command.md). The full-game playtest board (AW-384) and the visual testing tool (AW-391) are planned but not built yet.

---

## Part 5: Record how it went (10 minutes, right after)

Ask each player these, and write down their exact words:

1. Would you play again? Why or why not?
2. Which mini-game was best, and which was worst? Why?
3. Was there a moment you didn't know what to do? Where was it?
4. Which Vesper line made you laugh, and which one dragged?
5. Could you say who won and why?

Also note any screen that was hard to read from the sofa, and anything the host had to explain. Send the notes to the founder. Never post case details, suspect names or photos of phone screens.

**For the founder or an AI session:**
- The night's notes go in `docs/design/fun-redesign/playtest-YYYY-MM-DD.md`, like the 4 and 6 December files.
- A mini-game played for real can be recorded with `arcwright minigame record <mini-game> --played --players <n> --verdict pass` (or `needs-work`). See [mini-game readiness](../../toolkit/mini-game-readiness.md).
