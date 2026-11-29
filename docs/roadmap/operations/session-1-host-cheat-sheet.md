---
id: productroadmap.roadmap.operations.session-1-host-cheat-sheet
namespace: product-roadmap
title: Session 1 Host Cheat Sheet
owner: Nico Janssen
status: active
review_by: "2026-12-24"
sensitivity: internal
source: authored
x-scope-evidence: none
tags: []
supersedes: []
---

# Session 1 Host Cheat Sheet

> Current version: v2.0
> Last updated: 2026-11-28
> Status: Current. One-command start (AW-367). Not yet run on a TV and phones.
> Canonical path: docs/roadmap/operations/session-1-host-cheat-sheet.md
> Serves: AW-308, AW-367. Nightcap case 1, version 1a, at home.

**Two rules**

1. Connect phones over your home Wi-Fi, on the same network as the PC.
2. Each player stays on the same phone and the same browser all game. No private tabs.

Do not run `make rehearsal` for this game. It starts the old Couch Race. Only let people you trust onto the Wi-Fi: other devices there can reach the screens program ([#510](https://github.com/nickejanssen/arcwright/issues/510)).

## Start

1. Open Docker Desktop and wait until it says the engine is running.
2. In File Explorer, open the `arcwright` folder (the one that holds `.env`). Click the address bar, type `pwsh`, press Enter.
3. Run:

```powershell
python scripts/arcwright.py
```

Choose **Game**, **Nightcap**, then **agency-race-1a**. To skip the menu, run
`python scripts/arcwright.py start --game nightcap --case agency-race-1a`.

The command checks the PC, starts everything, creates the game and opens the TV page. If it lists problems, nothing was started: do the fix beside each one and run it again. The first time, Windows may ask about Node.js: allow it on private networks.

4. Drag the browser to the TV and press F11.

## Play

Players scan the TV's QR code. Wait for every name (2 to 4, no extras). The first to join taps **Menu**, **Start game**. After the last recap and the survey, the host taps **Menu**, **End game**.

## Type in the PowerShell window

| Type | What it does |
| --- | --- |
| `start`, `move-on`, `pause`, `resume` | The same as the host's phone |
| `end` (twice) | Ends the game |
| `new` (twice) | Creates a new game. Everyone scans the new QR code |
| `restart engine`, `restart screens` | Restarts that one part |
| `help` | Lists the problems below; type a number to read the fix |

## Stop

Press Ctrl+C in the PowerShell window and wait for "Everything has stopped". Saved games are kept. To come back to the last game:

```powershell
python scripts/host_game.py --continue
```

## When it breaks

The command prints the matching row by itself when the engine, the screens or the database fails, or the PC's address changes.

| What you see | What to do | Give up when |
| --- | --- | --- |
| **A phone dropped or the browser closed** | Same phone, same browser: open the phone address the command printed (it ends in `/join`). It shows "Finding your seat..." and returns to the seat with its notebook. | The phone is dead, was swapped, or its browser data was cleared. That seat cannot be recovered. The game still moves on by its clocks. Continue without them, or start a new game. |
| **The host's phone is lost** (host = first to join) | Type `move-on`, `pause`, `resume`, `start` or `end` in the PowerShell window. | A command is refused twice. The game still moves on by its clocks. |
| **A phone shows the wrong or a stuck screen** | Reload the page. "Eyes on the TV." is normal in some parts. If it says "This game is no longer running.", tap **Join another game**. | Still wrong after two reloads while other phones are right. |
| **The host's menu has no Start game or Move on** | Reload the host's phone. It checks who is host only when the page opens. | Still missing: type the command in the PowerShell window. |
| **A phone shows the join form during the game** | They opened a different browser or app. Go back to the browser they joined in. | "This game has started. Use the phone you joined with." appears there too. Treat as a lost phone. |
| **TV frozen**, or "Cannot reach the game. Trying again." | Click the TV browser and press F5. If the message stays, type `restart screens`, then `restart engine` if needed, and reload. | Two reloads and both restarts do not help. |
| **TV says "This game is no longer running."** | The address is wrong or old. Open the TV page address the command printed last. | The same message after that: type `new`. |
| **Player cannot join: no page loads** | Phone on the same Wi-Fi, not mobile data or a guest network. VPN off on phone and PC. Type the phone address by hand. If Windows asks, allow Node.js on private networks. No QR code on the TV means no internet: type the address and room code. | No phone at all can load it after checking Wi-Fi and the firewall. |
| "That code did not work. Check the TV." | Retype the room code from the TV. | The right code is refused twice. |
| "This game has started. Use the phone you joined with." | Nobody can join after Start game. | They must play: type `new`. |
| "Something went wrong. Try again." | Check the internet, then tap **Join** again in the same tab with the same room code. It gets the same seat back, not a second one. | A name appears that no phone holds. Type `new` before pressing Start game. |
| "This room is full." | All four seats are taken. A player whose join was interrupted taps **Join** again in the same tab. | A name appears that no phone holds. Type `new` before pressing Start game. |
| "This phone would not save your seat..." | Allow the site to store data, then tap **Join** again. | It repeats. Use another browser or phone. |
| **Start game does nothing**, "That did not work. Try again." | Type `start` in the PowerShell window and read the answer. | It fails twice. |
| **Mini-game stuck** on one phone | Reload that phone. | It stays stuck after two reloads. |
| **Mini-game stuck** for everyone | Wait: a quiz that stays on one question or answer for twice that question's answer time (30 seconds for a 15-second question) is cancelled by itself, with no winner, and the screens say "That game got stuck, so we're moving on." Any other stuck mini-game ends at the 10-minute limit. Or host: **Menu**, **Finish mini-game now**. If that fails, **Cancel mini-game** (no winner), then **Move on**. Reload screens that stay behind. | It happens in two rounds running. Note it and decide whether to carry on. |
| **A timer seems stuck** | Is it paused? Anyone can tap **Menu**, **Resume**. Otherwise reload that screen. Host can tap **Move on** (during Last Call it asks first and locks every theory). | The TV and phones all stay at 0:00 for 30 seconds after reload: type `restart engine`. |
| **Resume fails** and the game stays paused | If the writing service fails, the game resumes anyway with a short written line. Check the internet and type `resume`. Read the answer in the window. | Three failed tries. Type `new`. |
| **Engine stopped** (the PowerShell window says so, or the TV cannot reach the game) | It restarts by itself, in under a minute. When the window says it is back, reload every screen. Saved progress stays. A part whose time ran out while it was down ends at once. | It stops three times in five minutes. Type `restart engine` once; if it stops again, note it and end the evening's game. |
| **Database stopped answering** | The command restarts it by itself. Check Docker Desktop is open. | Still failing after one minute: press Ctrl+C, restart Docker Desktop, run the command with `--continue`. |
| **Screens program stopped** | It restarts by itself. When the window says it is back, reload every screen. Seats stay if the PC address is unchanged. | It stops three times in five minutes. Type `restart screens` once. |
| **PC restarted or Wi-Fi changed** | After a restart, run the command with `--continue`. If the address is unchanged, reload screens. | The address changed. Phones lose their seats. Type `new`. |
| **Private information or the case solution on the TV or another player's phone** | **Stop at once.** Press Ctrl+C in the PowerShell window. Say "we hit a bug". Write down what showed. | Do not resume. |

After a game ends, write down the time, who it hit and what you saw. The full logs are in the `.host-game` folder.

---

## How each step was checked (not needed during a game)

"Tested" means an automated or local check ran. "Read" means checked by reading the code.

| Claim | How checked |
| --- | --- |
| Checks, restart of one part, three-crash limit, typed commands, clean stop, `--continue` | **Tested** with stand-in processes and a stand-in server: `scripts/tests/test_host_game.py`, `scripts/tests/test_host_supervisor.py` |
| The engine and screens program start, restart and stop under the command | **Tested** on 28 November 2026 with the real programs and no database. Engine back in about 35 seconds |
| Same phone rejoins with its own notebook and findings; nobody else's | **Tested** through the real routes: `api/tests/test_rejoin_api.py` (Firebase stand-ins) |
| Seat is tied to one browser and one address | Read: `dashboard/src/api/seatStore.ts`; spec 0095 Part N |
| Home Wi-Fi route | Read: `dashboard/vite.config.ts`, `DisplayScreen.tsx` (`join_base_url`). **Not run from a real phone** |
| Quoted screen messages and button names | Read: `dashboard/src/shell/copy.ts`, `StartMenu.tsx`, `ConfirmDialog.tsx` |
| Stuck quiz is cancelled after twice a question's answer time; 10-minute limit otherwise | Read: ADR 0027 (D-163), PR #540 and its tests |
| Engine restart keeps saved progress; expired part ends at once | Read: `api/tick_loop.py`, `engine/session/phases.py` |
| Resume carries on with a written line if the writing service fails; an interrupted join gets its seat back; a full room refuses a new seat | Read: `engine/narrator/bridge.py`, `engine/session/service.py`, `dashboard/src/screens/JoinScreen.tsx` and their tests (PR #545) |
| Windows firewall prompt, guest Wi-Fi, VPN | General Windows and router behaviour. **Not checked** |

**Not verified:** a whole game start with the database and real settings; Ctrl+C in a real window; Firebase sign-in from a phone on a plain `http` home address; anything on a real TV or phone; the "give up" limits, which are recommendations. `.host-game/game.json` holds the host sign-in, so do not share the `.host-game` folder.
