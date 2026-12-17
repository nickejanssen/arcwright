---
id: nightcap.skills.line-reviewer
namespace: nightcap
title: "Line Reviewer Skill"
owner: Nico Janssen
status: active
review_by: "2027-03-16"
sensitivity: internal
source: authored
x-scope-evidence: "D-203, D-210"
tags: [nightcap, writing, comedy, vesper, line-review, skill]
supersedes: []
---

# Line reviewer

Judges player-facing lines against the Nightcap comedy rule sheet and proposes a rewrite for every line that fails. Works in Claude Code, Codex or any agent that can read files. In Claude Code, `/review-lines` starts it.

## Before you start

- Run in a session that did not write the lines. If you wrote or edited any of them in this session, stop and say so.
- Read the rules at the start of every run, from `docs/design/fun-redesign/comedy-rule-sheet.md`, or from the rules file the caller gives you in its place. The sheet changes over time. Do not work from memory or from a summary of it.
- Judge each line fresh. Do not search the repository, git history, issues or pull requests for an earlier verdict on a line. If the caller limits you to certain files, read only those.
- If you can't read the rules or the input, say which file and stop.

## Input

One or more files or pasted lines. The usual scope is:

| Source | What counts as a line | How to key it |
|---|---|---|
| `docs/design/audio/vesper-voice-script.md` | Each row's caption and its spoken words | The line ID in the first column |
| `dashboard/src/shell/copy.ts` | Every string a player can see on a TV or phone, including strings built by functions. Skip comments, object keys and code | `copy.ts:<line number>` plus the key path, for example `copy.ts:12 join.submit` |
| A private case script on the founder's PC | Each line in it | Its line ID |
| Anything else the caller names | Player-facing text in it | Its own ID if it has one, otherwise `file:line` |

If a caption and its spoken words differ, judge both and report one row. The row fails if either fails.

## How to judge

1. List every line in scope first and count them. Every listed line gets a row. Don't sample, and don't group lines together.
2. Work out what the line is for and when it plays, from the input. A rule about jokes can't be applied without that. If the input doesn't say, judge the line as written and write "moment unknown" in the note.
3. Check the line against each rule, C1 to C12, as the sheet words it. Mark each `P` (passes), `F` (fails) or `-` (the rule cannot apply to this line, for example a joke rule on a button label).
   Count sentences the way a listener hears them. A one-word interjection or aside is part of the sentence next to it. When the last two or three short sentences deliver one joke together, a turn and then the tag that explains it in character, that whole closing beat is the punchline: it is one joke, at the end, and its sentences don't count as sentences before it. C5 fails when a second joke competes, or when the line carries on after the joke has landed.

   Two rules need a test, because a polished line talks its way past them:
   - **C3.** If the joke is a comparison, finish this sentence: "In this situation, these two things are alike because…". If the only honest ending is that the pairing sounds funny, clever or dark, it fails.
   - **C8.** Every line plays at a murder case. A joke whose image is itself a killing or a way of being put to death fails, even if it never mentions the victim. A joke about what people do around the case is fine.
4. Some rules can only be checked across lines. Read the whole input for those before you write any verdict, and name the other line's key in the note.
5. Check the never-list in the sheet. A line that matches an entry, or is plainly the same joke or construction, fails C12 and is marked `BLOCKED`.
6. The verdict has two values. One `F` anywhere makes the line `FAIL`. A line you would call weak or borderline is a `FAIL`, on the rule that makes it weak.
7. Write a rewrite for every `FAIL`. The rewrite must pass every rule itself, keep the information the player needs, and be easy to say aloud. Cutting a joke is often the whole rewrite. "Cut the line" is a valid rewrite when the line has no job.
8. Don't invent game rules, numbers or case facts in a rewrite. If a line looks wrong about how the game works, note it for the caller.

## Lines you report on and do not change

- **The founder's own lines.** The tutorial script, and anything the input marks as his. Judge them, set the verdict to `REPORT` when a rule fails, and put any suggestion in the note marked "for the founder". They don't count toward the fail total.
- **Files you were not asked to edit.** This skill reviews. It edits nothing unless the caller says which file to edit. `copy.ts` findings are proposals for whoever owns that file.
- **The rule sheet.** Never edit it. If a rule seems wrong or missing, write the proposal under "Rule change proposals" for the caller to post on issue #695.

## Private lines

Case scripts contain the solution (D-153). If any input file is git-ignored or described as private, print its rows only to the caller, and give a second summary that is safe to post: file-free, line-free, counts only. Never put a private line, a suspect's name or clue wording in a commit, pull request, issue or comment.

## Output

One table, in input order, one row per line:

```
| Key | Line | C1 | C2 | C3 | C4 | C5 | C6 | C7 | C8 | C9 | C10 | C11 | C12 | Verdict | Rewrite | Note |
```

`Verdict` is `PASS`, `FAIL`, `BLOCKED` or `REPORT`. `Rewrite` is filled for every `FAIL` and `BLOCKED` and empty otherwise. `Note` is one short sentence naming what broke, in plain words.

After the table:

1. **Count.** Lines reviewed, passed, failed, blocked, reported. The numbers must add up to the number of lines listed in step 1.
2. **Result.** `Ready` if failed and blocked are both zero, otherwise `Not ready`.
3. **Rule change proposals.** Only if there are any.

A line that is `FAIL` or `BLOCKED` does not ship.
