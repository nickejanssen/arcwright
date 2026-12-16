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

> Version 3.2. Last updated: 2026-12-15.
> Status: Current for case 1a on `main`.
> - **Checked against the code:** the commands, messages and paths, in `scripts/host_game.py`, `scripts/arcwright.py`, `scripts/toolkit_command.py`, `api/auth/__init__.py`, `.env.example`, `.gitignore`, `config/arcs.json` and `docs/toolkit/`.
> - **Checked against the engine:** the mini-game rules in Part 3.5.
> - **Not yet done:** nobody has followed it end to end on a fresh PC. If a step doesn't match what you see, tell the founder which step and what you saw.
>
> Canonical path: docs/roadmap/operations/nightcap-playtest-guide.md
> Goes with: [the Arcwright command](../../toolkit/arcwright-command.md), [host cheat sheet](session-1-host-cheat-sheet.md) (every fix), [founder checklist](nightcap-founder-playtest.md)

**Nightcap** is a murder mystery party game for 2 to 4 players, about an hour long. The TV tells the story and shows the mini-games, and each player investigates on their own phone. This guide has no case answers, so players can read it too.

## Start here

| You are... | Go to | Time |
|---|---|---|
| **A player** with a phone | [Part 1: Players](#part-1-players) | 2 minutes |
| **Hosting on a PC that already has the project folder**, such as the founder's PC | [Quick start](#quick-start-you-have-the-project-already), and [Part 3](#part-3-game-night) for detail | 5 minutes |
| **Hosting on a new PC** that has never run Nightcap | [Part 2: One-time setup](#part-2-one-time-setup-on-a-new-pc), then [Part 3](#part-3-game-night) | About 45 minutes, once |
| **Testing one mini-game**, not a full game | [Part 4: Testing tools](#part-4-testing-tools) | 5 minutes |
| **Stuck right now** | [If something goes wrong](#36-if-something-goes-wrong) | |
| **Done playing** | [Part 5: Record how it went](#part-5-record-how-it-went) | 10 minutes |

### How to use this guide

Type only the lines inside the grey command boxes, one box at a time, and press Enter after each. Text in `this style` inside a sentence is something you'll see or click, not something to type. Every command uses `py`, which works whether or not you have Anaconda installed.

### Words this guide uses

- **Arcwright:** the engine that runs the game: the story, the rules, the timers and who knows what. Nightcap is the game built on it. There's no app or website yet, so the engine runs on one computer. That's why the host needs the Arcwright project, and players don't.
- **Host PC:** the one computer that runs the game and shows the TV page. Players install nothing.
- **Project folder:** the `arcwright` folder on the host PC. Every command runs inside it. You know you're in it when you can see a file called `.env`. On the founder's PC it's `C:\Users\nicke\OneDrive\Desktop\arcwright`.
- **PowerShell:** the Windows window you type commands into. It stays open all game night as the game's control panel.
- **Host player:** the first person to join on a phone. They get the **Menu** with Start game, Pause and Move on.
- **TV page:** the game's main screen. It opens in a browser on the host PC and goes on the TV.

---

## Quick start (you have the project already)

Use this if the project folder is on this PC and the game has run here before. Only type what's inside the grey boxes; each has a **Copy** button on the shared page.

1. Open **Docker Desktop** and wait until it says "Engine running".
2. Press the **Windows key**, type `PowerShell` and press Enter.
3. Go to the project folder. Copy the line for your PC:

   On the founder's PC:

   ```powershell
   cd C:\Users\nicke\OneDrive\Desktop\arcwright
   ```

   On a PC set up with [Part 2](#part-2-one-time-setup-on-a-new-pc):

   ```powershell
   cd $HOME\arcwright
   ```

   **It worked if** the text before your cursor now ends in `arcwright>`. If it says "Cannot find path", the folder is somewhere else: find it in File Explorer, click its address bar, type `powershell` and press Enter.
4. Get the latest version, then start:

   ```powershell
   git pull --ff-only origin main
   ```

   ```powershell
   py scripts/arcwright.py start --game nightcap --case agency-race-1a
   ```

5. The browser opens the TV page. Drag it to the TV, press **F11**, then click **Sound on**.
6. Players scan the QR code. When every name shows on the TV, the host player taps **Menu > Start game**.

If it lists problems instead, do the fix printed beside each one and run the start line again. Every message and its fix is in [3.2](#32-start-the-game).

**Why `py` and not `python`?** `py` is the Python launcher that comes with Python from python.org. It always finds that Python. Plain `python` can open a different one, such as Anaconda's: if your prompt starts with `(base)`, Anaconda is on, and its Python doesn't have the game's parts. `py` goes around it, so you have nothing to change.

**If `git pull` refuses:** run `git status -sb`. The first line should read `## main...origin/main`. If it names another branch, you're in a work branch: switch to main, or ask Claude Code to. If it says local changes would be overwritten, don't delete anything. Ask Claude Code in the project folder, or tell the founder.

---

## Part 1: Players

1. Join the host's Wi-Fi (ask the host for the password). Don't use mobile data or a guest network, and turn off any VPN.
2. Point your phone camera at the QR code on the TV and tap the link that appears. Use Safari on iPhone and Chrome on Android. If the QR code doesn't work, type the phone address shown on the TV into your browser, then enter the 6-character room code from the TV.
3. Type your name and tap **Join**. Use a normal browser tab, not private or incognito. **It worked if** your name appears on the TV.
4. Keep the same phone and browser all night. If your screen goes blank, reload the page and you'll get your seat back.

If your phone says **"This room is full"** or **"This game has started"**, tell the host. Their fixes are in [3.6](#36-if-something-goes-wrong).

That's all. The game teaches you as you go.

---

## Part 2: One-time setup on a new PC

### 2.0 What you need first

- **A Windows 10 or 11 PC** with internet, where you're allowed to install programs. A laptop is fine. Keep it plugged in on game night.
- **Three things from the founder.** Get the files by USB stick or another private route, never a public post or a shared link.
  1. **The `.env` values:** the keys that let the engine run.
  2. **The case file, `agency-race-1a.json`:** it holds the mystery's solution, so don't open it if you want to play. Keep its exact name.
  3. **Google access:** the game signs players in through the founder's Firebase project. Send him the Google account email you'll use. He gives that account the **Service Account Token Creator** role on the project's signing service account, the one named in `FIREBASE_TOKEN_SIGNING_SERVICE_ACCOUNT` in `.env`.

  Never share any of these, and never post them online.

### 2.1 Install five programs

Install each one, accepting the default options:

1. **Git:** https://git-scm.com/download/win
2. **Python 3.11 or newer:** https://www.python.org/downloads/ On the first screen, tick **Add python.exe to PATH**.
3. **Node.js LTS:** https://nodejs.org/
4. **Docker Desktop:** https://www.docker.com/products/docker-desktop/ It may ask you to turn on **WSL 2** or virtualisation and restart. Say yes. You don't need to sign in to Docker, so skip that screen.
5. **Google Cloud CLI:** https://cloud.google.com/sdk/docs/install It provides the sign-in from 2.0, item 3.

Then **restart the PC**, open Docker Desktop and wait until it says "Engine running".

**Check the installs.** Open PowerShell (press the Windows key, type `PowerShell`, press Enter) and run each of these:

| Type | It worked if you see |
|---|---|
| `git --version` | `git version 2...` |
| `py --version` | `Python 3.11` or higher. If it says `py` isn't recognised, reinstall Python from python.org with the default options. |
| `node --version` | `v20...` or higher |
| `docker --version` | `Docker version ...` |
| `gcloud --version` | `Google Cloud SDK ...` |

### 2.2 Sign in to Google, once

Run this, then sign in with the Google account the founder gave access to:

```powershell
gcloud auth application-default login
```

**It worked if** the browser says you're authenticated and PowerShell prints "Credentials saved to file".

### 2.3 Get the project folder

PowerShell starts in your user folder, `C:\Users\<your name>`. Paste this line (right-click pastes) and press Enter:

```powershell
git clone https://github.com/nickejanssen/arcwright.git
```

**It worked if** you now have the folder `C:\Users\<your name>\arcwright`. That's your project folder. Move into it:

```powershell
cd arcwright
```

### 2.4 Install the game's parts

Run these one at a time. Each can take a few minutes, so wait for the prompt to come back before you run the next one:

```powershell
py -m pip install -r requirements.txt
```

```powershell
npm ci --prefix sdk
```

```powershell
npm ci --prefix dashboard
```

Then check the PC:

```powershell
py scripts/arcwright.py doctor --phones
```

**It worked if:**
- it prints "Computer checks complete";
- the `lan:` line shows a number like `192.168.x.x`. If it doesn't, connect the PC to Wi-Fi.

`gh: missing` is fine, because hosting doesn't need it.

### 2.5 Add the two private files

1. **The settings file.** Run these, and Notepad opens:

   ```powershell
   copy .env.example .env
   ```

   ```powershell
   notepad .env
   ```

   - Fill in the values the founder gave you: `FIREBASE_PROJECT_ID`, `FIREBASE_TOKEN_SIGNING_SERVICE_ACCOUNT`, `FIREBASE_WEB_API_KEY` and `ARCWRIGHT_API_KEY`, plus the AI keys `ANTHROPIC_API_KEY` and `GROQ_API_KEY`.
   - Leave the `POSTGRES_` lines as they are.
   - Write each value straight after the `=`, with no quotes and no spaces.

   Save and close Notepad. **Check:** in File Explorer the file is called `.env`, not `.env.txt`. To see file endings, choose **View > Show > File name extensions**.
2. **The case file.** Put it at exactly this path inside the project folder: `nightcap\cases\local\agency-race-1a.json`. Make the `local` folder if it isn't there. Git ignores this folder, so the file is never uploaded. **Check:** File Explorer shows the name ending in `.json`, not `.json.txt`.

### 2.6 Test it once

```powershell
py scripts/arcwright.py start --sample
```

It prints a **host link** and a **player link** with a join code.
1. Open the host link on this PC.
2. On your phone, on the same Wi-Fi, open the player link and enter the code.

**It worked if** your phone joins the room. Then press **Ctrl+C** in PowerShell to stop. You're ready for [game night](#part-3-game-night).

---

## Part 3: Game night

### The day before

- [ ] Run the [Quick start](#quick-start-you-have-the-project-already) up to the TV page, to catch problems early. Then press **Ctrl+C**. The first start on a new PC downloads the database, so it can take several minutes.
- [ ] Check the host PC connects to the TV, by HDMI or casting, and that the TV plays sound.
- [ ] The PC and every phone must be on the same home Wi-Fi or router. A phone hotspot or a guest network won't work, and VPNs break it.
- [ ] Only let people you trust onto that Wi-Fi: other devices on it can reach the game's screens.
- [ ] Have the Wi-Fi password ready for guests.

### 15 minutes before guests arrive

- [ ] The laptop is plugged in, with the lid open.
- [ ] The phones are charged, with brightness up.
- [ ] Docker Desktop is open and says "Engine running".
- [ ] Start the game (3.1 and 3.2), so the TV is showing the QR code when people arrive.

### 3.1 Open PowerShell in the project folder

1. Open **Docker Desktop** and wait until it says "Engine running".
2. In File Explorer, open the project folder: `C:\Users\<your name>\arcwright`, or `C:\Users\nicke\OneDrive\Desktop\arcwright` on the founder's PC. **Check:** you can see a file called `.env`.
3. Click the address bar at the top, type `powershell` and press Enter. PowerShell opens already in that folder: the text before your cursor ends in `arcwright>`. (Or open PowerShell from the Start menu and paste the `cd` line from the [Quick start](#quick-start-you-have-the-project-already).)

### 3.2 Start the game

Get the latest version:

```powershell
git pull --ff-only origin main
```

If it says local changes would be overwritten, don't delete anything. Ask Claude Code in the project folder to sort it out, or tell the founder.

Then start:

```powershell
py scripts/arcwright.py start --game nightcap --case agency-race-1a
```

Or type `py scripts/arcwright.py start` and choose **Game**, **Nightcap**, **agency-race-1a**.

**What you'll see:**
1. First, `[..] Checking this PC.` If something is wrong, it prints **"Nothing was started. Fix these, then run the command again:"** and a numbered list. Each item says its fix:

| It says | Do this |
|---|---|
| Docker is not running | Open Docker Desktop and wait for "Engine running". |
| The screen packages are not installed, or a Python package is missing | Run the install line it prints. This is normal after an update. |
| `.env` is missing values for ... | Open `.env` in Notepad and fill in those names ([2.5](#25-add-the-two-private-files)). |
| "Case 'agency-race-1a' is missing on this PC", or "The case file is missing" | Put `agency-race-1a.json` in `nightcap\cases\local\` ([2.5](#25-add-the-two-private-files)). |
| Something else is using port ... | An old game window is still open. Press **Ctrl+C** in it, or close it. |
| This PC has no Wi-Fi address | Connect the PC to the home Wi-Fi. |

2. When the checks pass, you'll see `[..] Starting the database.`, then `[ok] The engine is up.` and `[ok] The screens are up.`. This can take two minutes.
3. A box then shows two addresses:

   ```text
   TV page:  http://...
   Phones:   http://.../join?code=...  (or scan the QR code on the TV)
   ```

   If you instead see **"[X] No game was created."**, the Google sign-in is usually missing. The game window only takes game commands, so open a **second** PowerShell window, run `gcloud auth application-default login` there ([2.2](#22-sign-in-to-google-once)), then go back to the game window and type `new` twice.

**If Windows asks** about Node.js or Python, tick **Private networks** and click **Allow access**. If you clicked Cancel by mistake, phones can't connect. Open **Windows Security > Firewall & network protection > Allow an app through firewall**, and tick **Private** for Python and Node.js.

### 3.3 Put it on the TV

1. A browser opens with the **TV page**. Drag it onto the TV and press **F11** for full screen.
2. **Click "Sound on" on the TV.** Browsers stay silent until someone clicks.
3. Leave the PowerShell window open. Closing it stops the game.

### 3.4 Players join, then start

Players follow [Part 1](#part-1-players). When every name is on the TV (2 to 4 players), the **host player** taps **Menu > Start game**. It says "Starting…" while it gets going. Nobody can join after the start.

### 3.5 How the evening goes

It takes about an hour in all.

1. **Tutorial.** A short practice case teaches looking, finding and sharing.
2. **Briefing.** Vesper, the agency boss, sets up tonight's case.
3. **Rounds.** Everyone investigates on their phone:
   - Pick a place on the map to search.
   - Your finds go in your **Notebook** and stay private.
   - **Show everyone** puts a find on the TV for the room.
   - **Sleuths** are extra searches. You earn one by winning a mini-game.
4. **A mini-game in rounds 1 to 3**, a different one each time. Each starts with a 3-2-1 count-in on the TV. A tie wins nothing.
   - **Battle of Wits:** a quiz. A wrong or missing answer costs a life. The last one standing wins, or the most lives and then the most points. Run out of lives and you go to *the van*, where you keep answering for fun but can't win.
   - **Search and Find:** race to tap the listed items on a crowded board. Tapping junk freezes you for a moment.
   - **Steady Hands:** three pins sweep across, each one faster. Tap to stop each one in the gold zone. The closest total wins.
5. **Last Call.** Everyone files a theory: who did it, and the evidence. Tap **Seal report** to lock it in.
6. **The verdict.** The TV reveals the answer and the winner. If nobody solves it, the case wins and the answer stays secret.

### 3.6 If something goes wrong

**During the game, use the host player's Menu:**
- **Pause** and **Resume**. Anyone can resume.
- **Move on**.
- **Finish mini-game now**, or **Cancel mini-game** for no winner.
- **End game**.

**Or type these in PowerShell.** They work even if the host player's phone dies:

| Type | What it does |
|---|---|
| `start`, `move-on`, `pause`, `resume` | The same as the host player's phone |
| `end`, typed twice | Ends the game |
| `new`, typed twice | A fresh game. Everyone scans the new QR code |
| `restart screens`, `restart engine` | Restarts that one part |
| `help` | Lists common problems. Type a number to read the fix |

| What you see | Do this |
|---|---|
| A phone is stuck or shows the wrong screen | Reload it. "Eyes on the TV." is normal at some moments. |
| A phone closed or dropped | On the same phone and browser, open the **Phones** address from PowerShell. It ends in `/join` and finds the seat again. |
| "This game has started. Use the phone you joined with." | That player opened a different browser. Go back to the one they joined in. If they need a new phone, type `new` twice and everyone joins again. |
| "This room is full." | All four seats are taken. Someone whose join was interrupted taps **Join** again in the same tab. |
| The TV is frozen or can't reach the game | Click the TV and press F5. Then try `restart screens`, then `restart engine`. |
| No QR code on the TV | The PC has lost internet. Type the Phones address by hand, and check the PC's connection. |
| No sound | Click **Sound on** on the TV, then check the TV's volume. |
| A phone can't load the page | Check it's on the same Wi-Fi, with VPNs off on the phone and the PC. Check the firewall (3.2). Run `py scripts/arcwright.py doctor --phones` in a second PowerShell window. |
| A mini-game is stuck for everyone | Wait about 30 seconds, because a stuck quiz cancels itself. Or use Menu > **Finish mini-game now**. |
| Anything else | Type `help`, or see the [host cheat sheet](session-1-host-cheat-sheet.md). |

### 3.7 Finish

1. Players do the short survey on their phones. Then the host player taps **Menu > End game**.
2. In PowerShell, press **Ctrl+C** and wait for "Everything has stopped. Saved games are kept."
3. To go back to a game you stopped by accident, run `py scripts/host_game.py --continue`.

The project folder now has a `.host-game` folder, which holds the game's sign-in and logs. Don't share it. If something broke, the founder may ask for the logs in it.

---

## Part 4: Testing tools

**The easy way: ask your AI.** Open Claude Code or Codex in the project folder and say what you want, for example "check this PC is ready for a case 1a playtest" or "open Battle of Wits for two phones". It runs the right commands and tells you what it found.

The same tools by hand, run in PowerShell in the project folder:

| Command | What it does |
|---|---|
| `py scripts/arcwright.py doctor --phones` | Checks this PC's tools and prints the Wi-Fi address phones need |
| `py scripts/arcwright.py start` | The menu: a full game (**Game**) or one mini-game on its own (**Mini-game**) |
| `py scripts/arcwright.py start --sample` | A small sample room, to check that phones can join |
| `py scripts/arcwright.py minigame play battle-of-wits` | One mini-game room: a **Host only** page on this PC and a **Players** address for phones |
| `py scripts/arcwright.py minigame play battle-of-wits --simulate 4` | Plays it with four pretend players and prints the standings. Pretend runs never count as a real playtest. It works for packages that use the Battle of Wits quiz rules. |
| `py scripts/arcwright.py minigame play battle-of-wits --reload` | Keeps seats while you edit the mini-game and reloads it on each save |
| `py scripts/arcwright.py minigame check --all` | Checks every mini-game package |
| `py scripts/arcwright.py status` | Shows unfinished local work and the next safe step |

More detail: [play a mini-game](../../toolkit/play-a-mini-game.md), [mini-game readiness](../../toolkit/mini-game-readiness.md), [the Arcwright command](../../toolkit/arcwright-command.md). The full-game playtest board (AW-384) and the visual testing tool (AW-391) are planned but not built yet.

---

## Part 5: Record how it went

Do this right after the game, while it's fresh. It takes about 10 minutes.

Ask each player these, and write down their exact words:

1. Would you play again? Why or why not?
2. Which mini-game was best, and which was worst? Why?
3. Was there a moment you didn't know what to do? Where was it?
4. Which Vesper line made you laugh, and which one dragged?
5. Could you say who won and why?

Then send the founder a message like this (by text or email):

```text
Playtest, <date>, <number> players, about <minutes> minutes.
Answers: <each player's answers to the five questions>
Hard to read from the sofa: <screens>
Host had to explain: <what>
Broke: <what, which screen, which phone>
```

Never post case details, suspect names or photos of phone screens.

**For the founder or an AI session:**
- The night's notes go in `docs/design/fun-redesign/playtest-YYYY-MM-DD.md`, like the 4 and 6 December files.
- A mini-game played for real can be recorded with `py scripts/arcwright.py minigame record <mini-game> --played --players <n> --verdict pass` (or `needs-work`). See [mini-game readiness](../../toolkit/mini-game-readiness.md).
