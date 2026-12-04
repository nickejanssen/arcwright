# Case 1a playable prototype (AW-397)

A throwaway web game: Python runs the rules and timers, plain HTML pages show the TV and the phones. It is deleted once the real build has taken what it proved (D-175). Plan: `docs/superpowers/plans/2026-12-03-aw-397-playable-case-1a-prototype.md`. Task: issue #600.

**Milestone 1 (this build):** rooms and joining by code, lobby, the opening, how to play with a free practice look, round 1 (two looks and Done, interrogation by picked questions, share with the table), a full Battle of Wits (D-163, choice and sort questions) and the prize look. The game lives in memory, so resuming after a restart of the PC program arrives in M3. Rounds 2 and 3, the final race and Last Call come in M2 and M3.

## How to play it

1. On your PC, open the **arcwright** folder in File Explorer, click the address bar, type `powershell` and press Enter.
2. Type `git pull` and press Enter (use the branch for this build until it is merged).
3. Type `python prototypes\nightcap-case-1a\play.py` and press Enter. It prints three lines: the **TV address**, the **phone address** and a four-letter **room code**. It also opens the TV page in your browser.
   - No case file yet, or you want a no-spoiler test run: add `--demo` to the end (it plays an invented case).
   - To jump straight to the quiz: add `--start-at r1_wits`.
4. The program listens on your home network so phones can reach it. It prints a warning: anyone on the same network could open it, so play on your home Wi-Fi, not a public one. If Windows asks whether Python may use networks, tick **Private networks** and click **Allow access**.
5. Put the browser page on the TV (HDMI cable from the PC, browser full screen with **F11**), then click **Sound on** once, bottom right.
6. On each phone (two to four of them), join the same home Wi-Fi (not a guest network), open Safari or Chrome, and type the phone address, for example `http://192.168.1.23:8790`.
7. Type the four-letter room code and your first name, then tap **Join**. You become Detective Wren, Rook, Ashcombe or Finch in order of joining.
8. When everyone is in, tap **Start the case** on the first phone that joined (the host phone).
9. Play. If a screen ever sticks, press **N** on the PC keyboard with the TV page in front, or tap **Host: move the TV on** on the host phone.
10. To stop, click the PowerShell window and press **Ctrl+C**. Stopping ends the game: there is no resume until M3.
11. Reply on #600 with what worked, what did not, and what felt boring or confusing.

## Where the case comes from

The case is read at run time from `nightcap/cases/local/agency-race-1a.json`, which git ignores. If this is a worktree, the main checkout's copy is used. The program refuses a case file that git would track. It never prints or logs case text. `python prototypes\nightcap-case-1a\play.py --shape` prints counts only (places, people, looks per round, fairness check).

Game logs (ids, times, scores, never case text) go to `runs/`, which git ignores.

## Changing the look

Colours and fonts are CSS tokens in `static/tokens.css`. Every drawing lives in `static/art.js` (agents, Vesper, the Lido, the office) and `static/art-wits.js` (the quiz stage and hearts). Game rules and timers are in `game/` and `content/settings.json`, and never touch styling. The 3 December art direction (D-176) is a trial: swap those files to try another look.

## Tests

```
python -m pytest prototypes/nightcap-case-1a/tests -q
python -m ruff check prototypes/nightcap-case-1a
python -m ruff format --check prototypes/nightcap-case-1a
```
