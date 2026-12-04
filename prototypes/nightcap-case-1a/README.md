# Case 1a playable prototype (AW-397)

A throwaway web game: Python runs the rules and timers, plain HTML pages show the TV and the phones. It is deleted once the real build has taken what it proved (D-175). Plan: `docs/superpowers/plans/2026-12-03-aw-397-playable-case-1a-prototype.md`. Task: issue #600.

**Milestone 1 (merged):** rooms and joining by code, lobby, the opening, how to play with a free practice look, round 1 (two looks and Done, interrogation by picked questions, share with the table), a full Battle of Wits (D-163, choice and sort questions) and the prize look.

**Milestone 2 (this build):** rounds 2 and 3 (round 3 also offers the case's fourth investigation), and three more mini-games, one a round, each a different mechanic and each skinned to the Lido and The Redacted Group: Search and Find "Before the Broom" (round 2), Alibi Hour (round 3) and the Lock Picking final race "The Locked Hut". The final race ends on a "Last Call is coming in M3" card. A practice mode plays any one mini-game on its own. The game lives in memory, so resuming after a restart of the PC program arrives in M3, with Last Call, the Verdict and the survey.

## How to play it

1. On your PC, open the **arcwright** folder in File Explorer, click the address bar, type `powershell` and press Enter.
2. Type `git pull` and press Enter (use the branch for this build until it is merged).
3. Type `python prototypes\nightcap-case-1a\play.py` and press Enter. It prints three lines: the **TV address**, the **phone address** and a four-letter **room code**. It also opens the TV page in your browser.
   - No case file yet, or you want a no-spoiler test run: add `--demo` to the end (it plays an invented case).
   - To practise one mini-game on its own, as often as you like: add `--only wits`, `--only search-find`, `--only alibi` or `--only lock`. After each game the host phone has a **Play again** button. Practice games give no prize look.
   - To jump to any step of the evening: add `--start-at` and a step name, for example `r2_search`, `r3_alibi` or `final_lock` (the names are in `PHASES` in `game/flow.py`).
4. The program listens on your home network so phones can reach it. It prints a warning: anyone on the same network could open it, so play on your home Wi-Fi, not a public one. If Windows asks whether Python may use networks, tick **Private networks** and click **Allow access**.
5. Put the browser page on the TV (HDMI cable from the PC, browser full screen with **F11**), then click **Sound on** once, bottom right.
6. On each phone (two to four of them), join the same home Wi-Fi (not a guest network), open Safari or Chrome, and type the phone address, for example `http://192.168.1.23:8790`.
7. Type the four-letter room code and your first name, then tap **Join**. You become Detective Wren, Rook, Ashcombe or Finch in order of joining.
8. When everyone is in, tap **Start the case** on the first phone that joined (the host phone).
9. Play. If a screen ever sticks, press **N** on the PC keyboard with the TV page in front, or tap **Host: move the TV on** on the host phone.
10. To stop, click the PowerShell window and press **Ctrl+C**. Stopping ends the game: there is no resume until M3.
11. Reply on #600 with what worked, what did not, and what felt boring or confusing.

### What each round plays like

- **Round 1: Battle of Wits.** Two hearts each, 15 seconds a question, last agent standing wins one prize look.
- **Round 2: Search and Find, "Before the Broom".** Every phone shows the same pool floor (10 things, 8 at two players). Tap a thing to claim it: the first tap the PC receives wins it, and your name stamps onto it on the TV and every phone. A tap on empty floor freezes your phone for 1.5 seconds. At half time Vesper gives everyone the same hints; at 10 seconds left the TV calls it. The broom arrives after 30 seconds, or sooner if every thing is claimed. Most claims wins the prize look (ties share it), and the reveal replays the closest claim with both names and the gap.
- **Round 3: Alibi Hour.** Vesper deals each phone TRUTH or LIE (always at least one LIE). Everyone picks an alibi at the same time from a short written list. Then they are read out one at a time and the others vote TRUE or LIE. A point for each agent you fool, a point for each lie you catch. Fooling counts both ways: if you tell the truth and someone doubts it, you score a point too. Most points wins the prize look (ties share it). With two players each of you gives one true alibi and one lie, and the other picks the lie. The true alibis are funny facts written for this game, never clues.
- **Final race: Lock Picking, "The Locked Hut".** A marker sweeps up and down your lock at the same speed on every phone. Tap in the gold to set a pin, in the thin cream stripe in the middle to set two, and a miss drops a pin. The gold band shrinks with every pin. First to four pins opens the hut; if nobody does in 45 seconds, most pins wins. The winner takes one prize look while everyone else has 30 seconds to read their notes. Its standing counts only in the existing tie-break (D-152).

Timing is decided by the PC, not by the phones: who tapped first, and where the lock's marker was, are judged on the PC's own clock when the tap arrives. A phone's speed only matters as how fast its owner taps.

## Where the case comes from

The case is read at run time from `nightcap/cases/local/agency-race-1a.json`, which git ignores. If this is a worktree, the main checkout's copy is used. The program refuses a case file that git would track. It never prints or logs case text. `python prototypes\nightcap-case-1a\play.py --shape` prints counts only (places, people, looks per round, fairness check).

Game logs (ids, times, scores, never case text) go to `runs/`, which git ignores.

## Changing the look

Colours and fonts are CSS tokens in `static/tokens.css`. Every drawing lives in `static/art.js` (agents, Vesper, the Lido, the office), `static/art-wits.js` (the quiz stage and hearts) and `static/art-games.js` (the pool floor and its items, the alibi stamp and card, the padlock). Game rules and timers are in `game/` and `content/settings.json` (the alibi lists are in `content/alibi_hour.json`, the floor items in `content/search_find.json`), and never touch styling. The 3 December art direction (D-176) is a trial: swap those files to try another look.

## Tests

```
python -m pytest prototypes/nightcap-case-1a/tests -q
python -m ruff check prototypes/nightcap-case-1a
python -m ruff format --check prototypes/nightcap-case-1a
```
