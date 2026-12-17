---
description: Review player-facing lines against the Nightcap comedy rule sheet, in a separate reviewer session
argument-hint: [files or line IDs; defaults to the voice script and shell/copy.ts]
---

Start a fresh subagent that has not seen this conversation, so the reviewer is not the writer. Give it only this instruction:

> Read `docs/skills/line-reviewer.md` and follow it exactly. Scope: $ARGUMENTS (if that is empty, review `docs/design/audio/vesper-voice-script.md` and `dashboard/src/shell/copy.ts`). Edit nothing.

Show the user its table, count and result unchanged.
