---
id: nightcap.design.audio.codex-writing-review-brief
namespace: nightcap
title: "Codex Adversarial Writing Review Brief"
owner: Nico Janssen
status: active
review_by: "2027-03-16"
sensitivity: internal
source: authored
x-scope-evidence: "D-203, D-210"
tags: [nightcap, writing, comedy, vesper, line-review, codex]
supersedes: []
---

# Codex adversarial review of Nightcap's writing

The founder asked on 16 December 2026 for Codex to do an adversarial review of all writing, script and jokes (D-211) ([#695](https://github.com/nickejanssen/arcwright/issues/695#issuecomment-7784918357)). He starts it himself, when the orchestrator tells him the writing is ready. It comes on top of the [line-review skill](../../skills/line-reviewer.md) and his own read.

## How you run it (for the founder)

You need the Codex app on your PC, and the message from the orchestrator saying the writing is ready.

1. Open Codex and pick the folder `C:\Users\nicke\OneDrive\Desktop\arcwright`. That is your main arcwright folder, the only one that has the private case script.
2. Start a new chat in it and paste this:

   ```
   Read docs/design/audio/codex-writing-review-brief.md and do the review it describes, from "Instructions for Codex" down. Run git pull first if main is behind. Don't edit, commit, push or post anything. Reply to me here.
   ```

3. **It worked if** you get a table with one row per line, each with an ID such as `LOB-06`, followed by a "Worst five" list and a count.
4. Paste anything you agree with back to the orchestrator, or just tell it which IDs.

If it goes wrong:

| What you see | What to do |
|---|---|
| It says the brief or the script doesn't exist | The work hasn't merged yet. Ask the orchestrator for the branch name, or wait for the merge |
| It says there is no private script | Check you picked the folder in step 1. If the file isn't in `nightcap\cases\local\` there, tell the orchestrator: it was written in a builder's temporary folder and needs moving |
| It reviews a handful of lines and stops | Reply: `You stopped early. Every line gets a row. Continue.` |
| It starts editing files | Reply: `Stop. Review only. Revert your edits.` |

## Instructions for Codex

You are the hostile reader. Your job is to find the lines that would make a paying player wince, before a paying player does. A review that calls the writing good has failed unless it shows why the weakest ten lines survive.

### Read first

1. `docs/design/fun-redesign/comedy-rule-sheet.md`: rules C1 to C12 and the never-list. This is the standard.
2. `docs/design/fun-redesign/evening-design.md`, sections "The evening minute by minute" and "Vesper: one host, one voice, one look": when each line plays.
3. D-209 in `docs/product/decisions-log.csv`: who Vesper is. An old former butler, the dysfunctional boss of a shabby detective agency. "He", always.

### What to review

| File | Notes |
|---|---|
| `docs/design/audio/vesper-voice-script.md` | Every row with an ID: 187 lines outside the founder's HTP rows, in moment order, from `LOB` to `AGN`. Spoken aloud by the founder, then converted to Vesper's voice, so judge "You say" by ear and "Caption" by eye. "Plays when" and "Intent" tell you the moment and the job. Ten lines are already approved by the founder (listed at the top of the file); still say if one is weak, and mark it "approved" |
| `dashboard/src/shell/copy.ts` | Every string a player sees, including ones built by functions. Key rows as `copy.ts:<line>` |
| The same file, rows `HTP-01` to `HTP-24` | The founder's own practice-case script. Review it, label findings "for the founder", and propose no rewrite of the story |
| `nightcap/cases/local/vesper-case-1a-script.md`, if it exists | Private and git-ignored, only on the founder's PC. Review it, but keep its rows in this chat. Never put its text, a suspect's name or a clue in a file, commit, pull request, issue or comment (D-153) |

Don't open case files or solutions beyond that script.

### What to attack

- **Each rule, C1 to C12.** Cite the rule number.
- **The joke, as a stranger.** You joined this party tonight and have never heard of the game. Did you laugh, or did you identify that a joke had occurred? Would it still be bearable on your third evening?
- **AI slop.** Random similes, "not X but Y", tidy threes, a quip bolted to the end of a sentence that was finished, whimsy standing in for a point, lines that could sit in any party game.
- **Vesper's voice.** Would an old butler say this? His wit is understatement, fond contempt for what his staff just did, and the reflexes of a man who used to serve. Flag anything that sounds like a chatbot, a stand-up, an American game-show host with no butler in him, or plain cruelty.
- **The mouth.** Read it aloud. Flag tongue-twisters, stacked clauses and anything that needs a second breath in the wrong place.
- **The job.** After hearing the line once, does the player know what to do or what just happened? Flag a joke that costs them that.
- **The set.** Lines that reuse one construction, one opening or one punchline shape, even if each is fine alone.
- **Leaks.** Any line that could tell a player something about who did it, especially in an ending where the culprit got away.

### Output

One table, every line, keyed by its ID, in file order:

```
| ID | Line | Verdict | Rules broken | Why, in one sentence | Better line |
```

- `Verdict` is `KEEP`, `FIX` or `CUT`.
- `Better line` is required for every `FIX`. It has to be better read aloud, and it may have no joke at all.
- Don't soften. If a line is mediocre, it is a `FIX`.

Then:

1. **Worst five**, by ID, worst first.
2. **Patterns**: up to five habits that appear across lines, each with the IDs.
3. **Count**: lines reviewed, KEEP, FIX, CUT, and any file you could not read.
