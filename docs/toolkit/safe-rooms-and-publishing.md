---
id: engineeringpractice.toolkit.safe-rooms-and-publishing
namespace: engineering-practice
title: Run Protected Rooms And Review Publishing
owner: Nico Janssen
status: active
review_by: "2027-02-28"
sensitivity: internal
source: authored
tags: []
supersedes: []
---

# Run protected rooms and review publishing

Run these commands in your Arcwright PowerShell. Follow the
[room setup](play-a-mini-game.md) if the SDK and dashboard are not installed.

## Give players a join code

```powershell
python scripts/arcwright.py minigame play battle-of-wits --join-code
```

Open the **Host only** link on the PC and join with a name. Share the
**Players** address and the **Join code** with the people playing on the
same trusted Wi-Fi. Phones enter their own names and the code. Once everyone
has joined, the **Start** and **Play again** buttons are on the host screen.
Press Ctrl+C in PowerShell to stop the room.

```powershell
python scripts/arcwright.py minigame play battle-of-wits --local
```

The local option prints the host link and keeps the room on this PC. It gives
no phone address.

## Open a private Pages preview

```powershell
python scripts/arcwright.py playtest build --serve
```

Open **Open local preview** in your browser. This replaces the last generated
local build and serves it on this PC. Drafts and taken-down tests are excluded
from the catalog and their direct and legacy URLs. Press Ctrl+C when done.

## Review a publishing change

```powershell
python scripts/arcwright.py playtest publish nightcap-paper-test-02-v3.1 --serve
```

Use this example to see a local candidate for a draft that is already on
main. Check the preview, routes and listed files. Press Ctrl+C when done. The
command shows the proposed change, its cost and the exact apply command.
These toolkit commands make no paid model calls. A later deployment can
have hosting costs.

Only copy and run the printed apply command for a test you intend to publish.
Apply opens a pull request with the reviewed catalog change. It refuses a
different source or a changed local preview. Under [D-166](https://github.com/nickejanssen/arcwright/issues/554#issuecomment-7333480433),
the founder must approve publishing PRs before merge.

| Command | What it does |
|---|---|
| `playtest cancel <id>` | Preview and cancel an outstanding local preview. If a PR is still open, close it on GitHub first. After it closes without merging, cancel the local preview before building a new one. |
| `playtest take-down <id>` | Preview removal of public routes and aliases while retaining the source and history. |
| `playtest set-current <id>` | Preview switching to a published or archived test. The previous current version stays available as an archived test. |

Apply a take-down or current-test change the same way you apply a publish
preview. A take-down affects the live site after merge and the next approved
Pages deployment. Previously downloaded or cached copies may remain.

If PowerShell closes unexpectedly, the next command clears the preview lock
when it can confirm that its process is gone. If it cannot confirm that,
the error shows exactly which folder to remove once all playtest commands
have stopped.

## Deploy only after explicit approval

Deploy API, Deploy Web and Nightcap Playtest Pages run only from GitHub's
manual **Run workflow** control on `main` when the founder selects the
approval checkbox. This is separate from approving or merging a PR.
The guard checks the GitHub account. Any tool signed in as the founder can
pass it, so the check cannot establish who operated the account. The
workflows stay disabled in GitHub. Agents must never enable or run them.
