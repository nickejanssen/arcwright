---
id: engineeringpractice.toolkit.mini-game-readiness
namespace: engineering-practice
title: Check And Manage Mini-Game Readiness
owner: Nico Janssen
status: active
review_by: "2027-02-28"
sensitivity: internal
source: authored
tags: []
supersedes: []
---

# Check and manage mini-game readiness

Run commands from the toolkit worktree. Start with the setup in [Play a mini-game](play-a-mini-game.md).

## Check a draft

```powershell
python scripts/arcwright.py minigame check battle-of-wits
python scripts/arcwright.py minigame check --all
```

The output gives a fingerprint for the exact version and lists each check.
**Fail** gives you something to fix. **Review** means a person needs to check
screen privacy, accessibility, test results, content suitability or rights.
A passing local safety check means the authored text cleared the engine's
offline hard-stop rules. The reviewer still checks suitability for the intended
players.

For each change below, review the preview and copy the complete apply command
the toolkit prints. A new preview is required when its inputs change.

## Make a try-out copy and record real play

```powershell
python scripts/arcwright.py minigame copy battle-of-wits --to readiness-wits --title "Readiness Wits"
```

Apply the copy, run `check readiness-wits`, and play it as described in the
[room guide](play-a-mini-game.md#play-it). After two people have actually played
this version, run the following. Adjust the count or verdict to match the round.

```powershell
python scripts/arcwright.py minigame record readiness-wits --played --players 2 --verdict pass
```

Apply the record. Use `needs-work` if the round revealed a problem. An optional
note needs `--redacted` to confirm that it contains no player names or identifying
details. Pretend runs do not count. Check reports and play records
are local in `.arcwright-toolkit/`, which Git ignores. Remove a specific record
there if it must be withdrawn. A withdrawn record cannot support a new promotion.

## Mark the exact version ready

For the current fingerprint, get a GitHub comment that confirms the manual
checks. The comment should identify the mini-game, version and fingerprint.
Get a founder sign-off for that version before promotion. Review and sign-off
links must be comments in this repository. Copy the founder's exact words
from the sign-off. The pull request reviewer checks them against the comment.

```powershell
$fingerprint = Read-Host 'Paste the fingerprint printed by check'
$review = Read-Host 'Paste the GitHub comment link confirming the manual checks'
python scripts/arcwright.py minigame check readiness-wits --review $review --fingerprint $fingerprint
$signOff = Read-Host 'Paste the founder sign-off comment link'
$signOffQuote = Read-Host 'Paste the founder’s exact approval words'
python scripts/arcwright.py minigame promote readiness-wits --to playtest --fingerprint $fingerprint --sign-off $signOff --sign-off-quote $signOffQuote
```

All checks and a passing real play record must cover the current inputs.
After apply, the version is marked **playtest** and locked. Include the manifest
and `readiness-sign-offs.json` in the same pull request for the founder to
review. Use `--to active` with sign-off for release readiness.

## Manage placements and packages

| Action | What to provide | What to check in the preview |
|---|---|---|
| `add` or `remove` | `--game`, `--arc`, and `--beat` | The exact arc and beat. Released arcs require an active version. An arc registered as `test_only` can use a draft with a warning. |
| `demote` | Optional `--to` for the new draft version number | The new draft and the preserved locked version. Remove dependent placements first. |
| `retire` | The mini-game name | The new label. The toolkit lists existing uses and refuses retirement until they are removed. |
| `copy` or `rename` | `--to` for the new ID, optionally `--title` | Copy makes a new draft. Rename requires an unbound draft with no archived versions. |
| `delete` | The mini-game name | The unbound draft to remove. The toolkit needs local proof that this draft has never been played. |
