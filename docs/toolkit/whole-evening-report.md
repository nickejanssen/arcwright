---
id: playtestops.toolkit.whole-evening-report
namespace: playtest-ops
title: Play Whole Evenings With Pretend Players
owner: Nico Janssen
status: active
review_by: "2027-02-28"
sensitivity: internal
source: authored
tags: []
supersedes: []
---

# Play Whole Evenings With Pretend Players

Version 1.0. Updated 2026-12-24. Canonical path `docs/toolkit/whole-evening-report.md`.

`evening` plays whole Nightcap case 1a evenings with pretend players on the
real engine and writes a report you can read. Use it to look for long waits,
rules that do not pay off and private clues reaching the wrong player, before
people play.

It is a simulation. It never counts as a playtest, and it cannot tell you
whether the game is fun, funny, readable or a good length.

## Before you start

You need Python 3.11 or newer and the project's packages
(`pip install -r requirements.txt`). Nothing else: no live room, no database,
no phones and no AI calls.

## Run it

In PowerShell, in your Arcwright checkout:

```powershell
python scripts/arcwright.py evening --out evening-report.md
```

It takes two to three minutes and plays 14 evenings with 2, 3 and 4 players on
the invented test case. It worked if the last line ends with
`Failed: 0. Leaks: 0.`

## Options

- `--private-case` uses the real case file on your PC. The report then holds
  seats and counts only: no names, answers or clue wording. If the file is not
  in this checkout, give its path after the flag.
- `--full` plays more tables, several times each. It is much slower.
- `--json` prints the standard `arcwright` pass or fail result; the report goes to
  the error stream, or to the `--out` file. For the full results as data, run
  `python scripts/evening_simulation.py --json`.
- `--workers 2` uses less of your PC, for example while a game is running.

## Read the report

- **What stands out** gives the longest wait, rounds with nothing to do, whether
  hiding clues beat sharing them, and how evenings were decided.
- **Private fields** lists anything one player could see that belonged to
  another.
  It compares screens with what the saved game says each player was told, so
  it does not notice a clue nobody has found yet appearing on the shared screen.
- **Evenings** and **Players** show each evening and each seat.
- **How the pretend players behave** lists the assumptions. Read it before
  drawing a conclusion: a finding can come from how the robots play.

The four pretend players share every find, hide every find, win mini-games but
guess the answer, or do nothing.

## If something goes wrong

- The command ends with code 1: an evening failed to finish or a private field
  leaked. The report names which.
- "The private case file is not on this PC." (code 2): give the path after
  `--private-case`.
- It tests the engine and what the engine sends. It does not test web routes,
  real phones, screens or sound.
