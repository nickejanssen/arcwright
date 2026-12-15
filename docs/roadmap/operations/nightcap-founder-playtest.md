---
id: productroadmap.roadmap.operations.nightcap-founder-playtest
namespace: product-roadmap
title: Nightcap Case 1a Founder Playtest Checklist
owner: Nico Janssen
status: active
review_by: "2027-03-09"
sensitivity: internal
source: authored
x-scope-evidence: none
tags: [nightcap, case-1a, playtest, aw-405]
supersedes: []
---

# Nightcap Case 1a Founder Playtest Checklist

> Last updated: 2026-12-15

To run a playtest without you, hand people the [playtest guide](nightcap-playtest-guide.md). This page is what the founder watches for.

## When to run

Use this checklist after the approved AW-406 through AW-412 fixes are on `main` and have passed review and checks. D-194 defers the live run until then. AW-399 M5 tracks the additional mini-games separately.

## Start a fresh game

Open Docker Desktop and wait for the engine. Connect the game PC and both phones to the same trusted home Wi-Fi. Use the local Case 1a file in its normal git-ignored location and keep each player on their own phone and browser.

```powershell
cd 'C:\Users\nicke\OneDrive\Desktop\arcwright'
git pull --ff-only origin main
python scripts/arcwright.py start --game nightcap --case agency-race-1a
```

Move the browser to the TV. Both phones scan the fresh room's TV QR code. The first to join is the host. Wait for both names to appear, then open **Menu > Start game** on the host phone.

## Watch for

1. **Notebook.** Check what each player starts with and that discoveries stay with the player who found them until shared. If anything unexpected is already in the Notebook, record which tab it appeared in, how the player joined, the count, and whether it says **At the start** or a round name.
2. **Opening and briefing.** See if newcomers can explain what to do, what a sleuth buys, where findings go, what **Show everyone** does, and what they're trying to win. Watch the briefing without tapping. Pause and resume one narration scene and check that the final page stays readable.
3. **Map, sharing and mini-games.** Ask a player to find a place, explain one symbol, and share a finding. Check that the shared finding is readable from the sofa. Note whether the move into each mini-game is clear and which rounds actually ran one.
4. **Last Call and verdict.** Ask both players to say what they will submit and how it scores. Each should be able to name the winner and explain why. If the case ends unsolved, check that the TV and both phones keep the solution secret. If it ends solved, record the unsolved branch as unobserved.
5. **Vesper and replay.** Ask which line worked, which line dragged, and whether they would play again. Record anything the host still had to explain.

## Stop and record

Use **Menu > End game** when appropriate, then press Ctrl+C in PowerShell to stop the stack. If a solution or someone else's private information appears, press Ctrl+C immediately. Record the screen, phase and affected device. Keep case text, suspect names, and private screenshots out of shared reports and GitHub.

See the [host cheat sheet](session-1-host-cheat-sheet.md) for troubleshooting and the [founder's feedback and task map](../../design/fun-redesign/playtest-2026-12-06.md) for the original issues.
