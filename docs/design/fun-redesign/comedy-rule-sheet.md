---
id: nightcap.design.fun-redesign.comedy-rule-sheet
namespace: nightcap
title: "Nightcap Comedy Rule Sheet"
owner: Nico Janssen
status: active
review_by: "2027-01-31"
sensitivity: internal
source: authored
x-scope-evidence: "D-171, D-188, D-203"
tags: [nightcap, writing, comedy, vesper, line-review]
supersedes: []
---

# Nightcap comedy rule sheet

> Version: v1.0, 16 December 2026
> Status: **Approved, a living standard (D-210).** The founder, 16 December 2026: "looks like a great start! Lets work with this and improve it over time!" It grows through the never-list and his later edits. The 10-line sample (D-203) is the next step.
> Canonical path: `docs/design/fun-redesign/comedy-rule-sheet.md`
> Issues: [#695](https://github.com/nickejanssen/arcwright/issues/695) (this sheet and the review skill), [#635](https://github.com/nickejanssen/arcwright/issues/635) (AW-412, the full writing pass).
> Used by: the line-review skill (design in `evening-design.md`), every writer of player-facing text, and the founder at the mic.

## Why

The founder, 15 December 2026: "The script has bad nonsensical jokes throughput the entire game. They are off putting and make it feel like AI slop." The AI rehearsal flagged 2 of them and called the rest "specific and in voice". The rehearsal wasn't checking against any written standard, so it could only guess. This sheet is the standard.

Tone references stay as decided: Archer, Knives Out, Slow Horses, Psych, Sherlock, Jackbox (D-171) and Dungeon Crawler Carl (D-188). They describe the feel. These rules describe the line.

## Who Vesper is funny as

A posh old butler who runs a shabby agency. His humour comes from three places only:
1. **Understatement.** Something awful, said as if it were mildly inconvenient.
2. **Contempt for his staff.** Fond, specific and about what they just did, never about who they are.
3. **His own past as a butler.** The reflexes and standards of a man who used to serve.

If a line's joke does not come from one of the three, it isn't Vesper's joke.

## The rules

| # | Rule | Fails when |
|---|---|---|
| C1 | **No joke by default.** A line's job is to inform or to react. A joke has to earn its place. | The line is there "for flavour", or would be fine with the joke cut. |
| C2 | **A stranger gets it on first hearing.** No inside references, real people's names or private jokes. | Someone who joined tonight would need it explained. |
| C3 | **It makes literal sense.** The image or comparison has to fit the situation. | A random image ("a startled deer with a mortgage") stands in for wit. |
| C4 | **It reacts to something specific** that just happened on screen or at the table. | It could be said at any moment of any game. |
| C5 | **One joke a line, at the end.** At most two sentences before it. | Two jokes compete, or the punchline is buried mid-line. |
| C6 | **Instructions first.** A line that teaches says the rule plainly, and any wit comes after. It never undercuts the instruction. | The joke makes the rule unclear or tells players to ignore it ("Tap it when you don't, too"). |
| C7 | **Aimed at the agent, never the person.** Tease what a player did, never their looks, intelligence, identity or body. | It would sting someone who isn't enjoying the game. |
| C8 | **Never about the death.** The case is serious (GDD 12). Everyone around it is fair game. | The victim or the killing is the punchline. |
| C9 | **No stock phrases or clichés.** | "The game is afoot", "close counts in horseshoes and hand grenades", any phrase you have heard a hundred times. |
| C10 | **No repeat in a session.** Every reaction comes from a pool of at least 3. | The same line plays twice in one evening. |
| C11 | **Read it aloud.** If it is awkward to say or needs a second read, cut it. | The founder stumbles at the mic (D-203). |
| C12 | **Never-list.** Any line the founder rejects goes on the never-list below, with his words, and the skill blocks it and lines like it. | It matches a never-list line. |

## Today's lines, judged against the draft

From `docs/design/audio/vesper-voice-script.md` (generic lines, no case content). These are examples to calibrate the rules, not the founder's own flags. His list comes from him.

| ID | Line (shortened) | Verdict | Rule | Note |
|---|---|---|---|---|
| SNF-01 | "…you freeze, like a startled deer with a mortgage." | Fail | C3 | A random image. Cut the simile. "Tap empty floor and you freeze" is clear on its own. |
| HOW-05 | "Tap 'I'm ready' when you understand. Tap it when you don't, too. It's what I'd do." | Fail | C6 | The joke tells players to ignore the instruction. |
| RND-01 | "Sleuth something. With your eyes, ideally." | Fail | C3, C4 | It doesn't mean anything. |
| RND-07 | "…the way a guillotine says 'mind your head'." | Fail | C3, C8 | A strained comparison, and an execution joke at a murder case. |
| BOW-04 | "…Sit down. You were already sitting. Sit down harder." | Fail | C3, C5 | Three beats and no landing. |
| END-05 | "Close counts in horseshoes, hand grenades, and this agency." | Fail | C9 | A cliché. |
| MG-03 | "…The rest of you get my disappointment, which is also a bonus." | Weak | C1 | An anti-joke. The line works without it. |
| Rehearsal | "Eyes up, thumbs ready. Hesitation is so unattractive." every question | Fail | C10 | It repeats all quiz long (#565). |
| Tutorial shot 14 | "…if you're a sweet angel like Nico" | Fail | C2 | A real person's name (#680). It is the founder's script, so the fix needs his yes. |
| GOT-01 | "…I held it open for them. Reflex. I was a butler for a very long time." | Pass | All | Specific (the culprit left), in character (the butler), lands at the end. This is the model. |
| ALI-02 | "Fooled. Utterly. I'd hire whoever wrote that. I'd also watch them." | Pass | All | A reaction to a real event, with a small turn at the end. |
| LCX-02 | "Each card you get right is a point…" | Pass | C1, C6 | No joke, clear rule. That is the right default for instructions. |

## The never-list

Empty until the founder adds to it. Each entry: the line, his words, the date.

## How it is used

- **Writers** (any agent) check their own lines against C1 to C11 before a PR.
- **The line-review skill** runs in a separate reviewer session on every PR that touches player-facing text, and before every recording batch. It outputs one row per line: pass or fail on each rule, plus a rewrite for each fail. A line with any fail does not ship.
- **The founder** approves this sheet and a 10-line sample once. After that his veto is at the mic: he can cut or reword any line as he records it, and that line goes on the never-list (D-203).
