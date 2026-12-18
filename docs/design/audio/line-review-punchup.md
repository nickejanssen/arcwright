---
id: nightcap.design.audio.line-review-punchup
namespace: nightcap
title: "Line Review Evidence: Codex Punch-up Cycles 1 and 2"
owner: Nico Janssen
status: active
review_by: "2027-03-16"
sensitivity: internal
source: authored
x-scope-evidence: "D-203, D-210, D-211"
tags: [nightcap, writing, comedy, vesper, line-review, evidence]
supersedes: []
---

# Line review evidence, Codex punch-up cycles 1 and 2

Status: evidence for PR #722 (D-211). Private case rows are not reproduced here; their result is summarised at the end.

**Who reviewed.** Each run below was done by a fresh agent session that had not written or edited the lines it judged, following `docs/skills/line-reviewer.md` against `docs/design/fun-redesign/comedy-rule-sheet.md` (C1 to C12). Lines were rewritten by the writing session afterwards. Cycle 1 covered 98 lines; the cycle 2 run re-checked the 23 lines changed or added after it.

**Honest limit.** The 17 lines that failed in cycle 1 were fixed by the writing session and were not each re-reviewed by a second agent, except where they changed again in cycle 2.

## Cycle 1 (98 lines: 59 script, 34 dashboard copy, 5 private)

## A. Vesper's script

| Key | Line | C1 | C2 | C3 | C4 | C5 | C6 | C7 | C8 | C9 | C10 | C11 | C12 | Verdict | Rewrite | Note |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| LOB-12 | We'll give them another minute. Her Grace used to say she was coming down. Eventually I learned to ask which day. | P | P | P | P | P | P | P | P | P | P | P | P | PASS |  |  |
| TUT-06 | That's quite all right. You know how it works now, which was rather the point. | - | P | - | P | - | P | - | - | P | P | P | P | PASS |  |  |
| TUT-07 | Sleuths pay for searches, and winning games earns you more. You decide what to share. At Last Call, tell me who did it, why, how and what proves it. | - | P | - | P | - | P | - | - | P | P | P | P | PASS |  |  |
| TUT-08 | Half of you got it. That's a perfectly respectable place to start. | - | P | - | P | - | P | - | - | P | P | P | P | PASS |  | For the caller: "Half" is only true if the eligibility excludes rooms where non-answers leave neither side over half. |
| TUT-09 | You're split down the middle. On a real case, that's when you read your notebook again. | - | P | - | P | - | P | - | - | P | P | P | P | PASS |  | Same eligibility caveat as TUT-08. |
| TUT-10 | Evenly divided. I have served Christmas lunch to families like you. | P | P | P | P | P | P | P | P | P | P | P | P | PASS |  | Same eligibility caveat as TUT-08. |
| BRF-03 | Four games tonight. Win one and you'll earn more sleuths. The prizes are on your card. | - | P | - | P | - | P | - | - | P | P | P | P | PASS |  |  |
| RND-11 | One minute until Search and Find. Finish your enquiries. There's another sleuth to be won. | - | P | - | P | - | P | - | - | P | P | P | P | PASS |  |  |
| RND-14 | Battle of Wits in one minute. Two sleuths for the winner. My entire remaining budget. | P | P | P | P | P | P | P | P | P | P | P | P | PASS |  |  |
| HUNT-03 | Our first find of the round. Whoever found it, you'll have it in your notebook. | - | P | - | P | - | P | - | - | P | P | F | P | FAIL | That's the first find of the round. If it was yours, it's in your notebook. (same spoken) | "Whoever found it, you'll have it in your notebook" changes subject mid-sentence and needs a second read. |
| HUNT-14 | Whoever's won the fewest sleuths gets a free look somewhere nobody's searched. On the agency. | - | P | - | P | - | P | - | - | P | P | P | P | PASS |  |  |
| HUNT-15 | Check your telephone. If you've a Tip-off, you may search an unvisited place for free. | - | P | - | P | - | F | - | - | P | P | P | P | FAIL | If you've won the fewest sleuths so far, check your telephone. You may search one unvisited place for free. | The intent is who is helped and why, and the line never says why, so a Tip-off drawn from this pool can feel rigged. |
| HUNT-16 | No sleuths left. You can still read your notebook and share what you've found. | - | P | - | P | - | P | - | - | P | P | P | P | PASS |  |  |
| HUNT-17 | That's your last sleuth spent. There's more to be won in the next game. | - | P | - | P | - | P | - | - | P | P | P | P | PASS |  |  |
| HUNT-18 | Somebody's spent the lot. Your notebook is still available. I made sure that was free. | P | P | P | P | P | P | P | P | P | P | P | P | PASS |  |  |
| HUNT-19 | You're level for last, so there's a free search each. No need to fight over it. | P | P | P | P | P | P | P | P | P | P | F | P | FAIL | More than one of you has won the least so far, so it's a free search each. No need to fight over it. | "Level for last" is awkward to say, and "You're" to the whole room doesn't say who or last at what. |
| SNF-06 | Ada wins. I'd lost that last one myself. / You say: We have a winner. I'd lost that last one myself. | P | F | F | P | P | P | P | P | P | P | F | P | FAIL | Caption: Ada wins, and there's nothing left to find. I've been looking for some of that since Easter. / You say: We have a winner, and there's nothing left to find. I've been looking for some of that since Easter. | "I'd lost that last one myself" reads as either a lost game or a mislaid object; a first-time listener can't get it. |
| SNF-08 | Missed it. You'll be moving again in a moment. | - | P | - | P | - | P | - | - | P | P | P | P | PASS |  |  |
| SNF-12 | Ten seconds. Check what's left on your list. | - | P | - | P | - | P | - | - | P | P | P | P | PASS |  |  |
| ALI-04 | Alibi Hour. I'll ask about one of you. That detective writes the truth. Everyone else invents an answer. Then we vote on which one's real. | - | P | - | P | - | P | - | - | P | P | P | P | PASS |  |  |
| ALI-14 | A sleuth for Ada. You've all been paying rather close attention to one another. / You say: A sleuth for our winner. You've been paying rather close attention to one another. | P | P | P | P | P | P | P | P | P | P | P | P | PASS |  |  |
| LCK-03 | There's a lock on your telephone. Get as far as you can before time runs out. Furthest wins. | - | P | - | P | - | F | - | - | P | P | F | P | FAIL | Try to open the lock on your telephone. Whoever gets furthest before time runs out wins. | "There's a lock on your telephone" sounds like the phone is locked, and the goal (opening the lock) is never said. |
| BOW-06 | Battle of Wits. Two hearts each, and a wrong answer can cost you one. Most hearts wins, and points break a tie. If you fall behind on points, I'll give you a hand. | - | P | - | P | - | F | - | - | P | P | P | P | FAIL | Battle of Wits. Two hearts each, and a wrong answer can cost you one. Most hearts wins, and points break a tie. If you're last on points, I'll give you a hand. | "If you fall behind on points" promises help to anyone behind; only the player(s) still in with the fewest points get the lifeline. |
| BOW-15 | Every one of you. I'll put my notes away, then. | P | F | F | P | P | P | P | P | P | P | P | P | FAIL | Every one of you got that. I shall have to make them harder. | Nothing has established any notes, so putting them away doesn't mean anything on first hearing. |
| BOW-20 | One heart left, detective. | - | P | - | P | - | P | - | - | P | P | P | P | PASS |  |  |
| BOW-22 | One heart left. Lose it and you're in the van. | - | F | - | P | - | P | - | - | P | P | P | P | FAIL | One heart left. Lose it and you're out. | The van isn't introduced on the rules card; this can play before any line has explained it. |
| BOW-24 | A little assistance for last place. I've crossed out two wrong answers. | - | P | - | P | - | P | - | - | P | P | P | P | PASS |  | Shares its first sentence with BOW-35; fine while they serve different question types. |
| BOW-30 | Two sleuths for Ada. I shall be referring questions to you from now on. / You say: Two sleuths for the winner. I shall be referring questions to you from now on. | P | P | P | P | P | P | P | P | P | P | P | P | PASS |  |  |
| BOW-32 | And the highest score in the van is Ben. A very fine recovery, detective. / You say: And the highest score in the van. A very fine recovery, detective. | - | P | - | P | - | P | - | - | P | P | F | P | FAIL | Caption: And the best score in the van belongs to Ben. A very fine recovery, detective. / You say: And the best score in the van belongs to one of you. A very fine recovery, detective. | The recorded first sentence has no verb and says nothing; the caption equates a score with a person. |
| BOW-33 | Top score in the van: Ben. I'm beginning to think I dismissed you rather too soon. / You say: Top score in the van. I'm beginning to think I dismissed you rather too soon. | P | P | P | P | P | P | P | P | P | P | P | P | PASS |  |  |
| BOW-34 | That's every question, and I can't separate you. You share it. | - | P | - | P | - | F | - | - | P | P | P | P | FAIL | That's every question, and I can't separate the leaders. You share the win, and it's two sleuths each. | "You share it" says the prize is split; each tied player is paid the full prize. |
| BOW-35 | A little assistance for last place. I've put the first one where it belongs. | - | P | - | P | - | P | - | - | P | F | P | P | FAIL | Keep the words, make it a pool of three: BOW-35, plus new IDs "You're last on points, so I've started this one for you. The first one's in place." and "A small head start for last place. Your first one is already where it should be." | A reaction with no pool, so it repeats on every sorting question that has a lifeline. |
| TIE-01 | That's a tie, so nobody gets the prize this time. | - | P | - | P | - | P | - | - | P | P | P | P | PASS |  |  |
| TIE-02 | Dead level. No winner, and no prize. | - | P | - | P | - | P | - | - | P | P | P | P | PASS |  |  |
| TIE-03 | A draw. I shall keep the prize somewhere safe, about my person. | P | P | P | P | P | P | P | P | P | P | P | P | PASS |  |  |
| LCX-07 | If nobody solves it, you need at least two points to win. Highest score takes it. A tie goes to sudden death. | - | P | - | P | - | P | - | - | P | P | P | P | PASS |  |  |
| LCX-12 | One minute left. Guess if you have to. A report with a blank in it won't count. | - | P | - | P | - | P | - | - | P | P | P | P | PASS |  |  |
| LCX-13 | One minute. Check that your evidence supports the person you've named. | - | P | - | P | - | P | - | - | P | P | P | P | PASS |  |  |
| END-09 | You all named the same person. I do hope you arrived there independently. | P | P | P | P | P | P | P | P | P | P | P | P | PASS |  |  |
| END-10 | Different names. Have a look at who accused whom. | - | P | - | P | - | P | - | - | P | P | P | P | PASS |  |  |
| END-17 | Only Ada had the whole case right. Detective, you have my congratulations. / You say: Only one of you had the whole case right. Detective, you have my congratulations. | - | P | - | P | - | P | - | - | P | P | P | P | PASS |  |  |
| END-21 | More than one of you solved it and you won the same number of games, so it goes to whoever placed higher in them. | - | P | - | P | - | P | - | - | P | P | P | P | PASS |  |  |
| END-22 | More than one of you solved it, and I can't put a card between you. You share the evening. | P | P | P | P | P | P | P | P | P | P | P | P | PASS |  |  |
| END-23 | You found them, but nobody had the whole case. Ada had the most, so Ada takes the evening. / You say: You found them, but nobody had the whole case. One of you had the most, and takes the evening. | - | P | - | P | - | P | - | - | P | P | P | P | PASS |  |  |
| END-24 | Right person, unfinished case. Ada came closest, and the evening is Ada's. / You say: Right person, unfinished case. One of you came closest, and the evening is theirs. | - | P | - | P | - | P | - | - | P | P | P | P | PASS |  |  |
| END-25 | They won't be sleeping at home tonight, thanks largely to Ada. We'll do the paperwork properly next time. / You say: They won't be sleeping at home tonight, thanks largely to one of you. We'll do the paperwork properly next time. | P | P | P | F | P | P | P | P | P | P | P | P | FAIL | Caption: They won't be sleeping at home tonight. Ada had the best case, so the evening is Ada's. We'll do the paperwork properly next time. / You say: They won't be sleeping at home tonight. One of you had the best case, so the evening is theirs. We'll do the paperwork properly next time. | Eligibility doesn't require the closest player to be the one who named the culprit, so "thanks largely to Ada" can be false. |
| END-26 | One name, from all of you. Let's see. | - | P | - | P | - | P | - | - | P | P | P | P | PASS |  |  |
| END-27 | You agree. I find that deeply unnerving. | P | P | P | P | P | P | P | P | P | P | P | P | PASS |  |  |
| END-28 | More than one name up there. Somebody is about to be unbearable. | P | P | P | P | P | P | P | P | P | P | P | P | PASS |  |  |
| GOT-05 | I'll have to ring the family in the morning. I had rather hoped we'd have more to tell them. The file stays open. | - | P | - | P | - | P | - | - | P | P | P | P | PASS |  |  |
| GOT-07 | You came closest, Ben. The evening is yours. I'm afraid the case is still ours. / You say: You came closest, detective. The evening is yours. I'm afraid the case is still ours. | P | P | P | P | P | P | P | P | P | P | P | P | PASS |  |  |
| AWD-01 | Ben spent more sleuths in one place than anybody else managed. Thorough. / You say: More sleuths spent in one place than anybody else managed. Thorough. | P | P | P | P | P | P | P | P | P | P | F | P | FAIL | Caption: Ben spent more sleuths in a single place than anybody else. Thorough. / You say: One of you spent more sleuths in a single place than anybody else. Thorough. | The recording has no subject, so "than anybody else managed" has nothing to compare and is hard to say. |
| AWD-05 | The award for keeping the most to yourself goes to Ada. / You say: The award for keeping the most to yourself. | - | P | - | P | - | P | - | - | P | P | P | P | PASS |  |  |
| AWD-06 | Ada, you kept more to yourself than anyone. You'd have made a superb butler. / You say: You kept more to yourself than anyone. You'd have made a superb butler. | P | P | P | P | P | P | P | P | P | P | P | P | PASS |  |  |
| AWD-09 | Ben shared more than anybody tonight. I do hope somebody said thank you. / You say: One of you shared more than anybody tonight. I do hope somebody said thank you. | P | P | P | P | P | P | P | P | P | P | P | P | PASS |  |  |
| AWD-11 | The award for winning rather more often than your colleagues would have liked goes to Ada. / You say: The award for winning rather more often than your colleagues would have liked. | P | P | P | P | P | P | P | P | P | P | P | P | PASS |  |  |
| AWD-16 | Ada called it in the briefing, before anybody had searched anything. / You say: One of you called it in the briefing, before anybody had searched anything. | - | P | - | P | - | P | - | - | P | P | P | P | PASS |  |  |
| AWD-17 | For being right on absolutely no evidence: Ada. / You say: And the award for being right on absolutely no evidence. | P | P | P | P | P | P | P | P | P | P | P | P | PASS |  |  |
| AWD-18 | Ada knew from the start. I should like to know how. / You say: One of you knew from the start. I should like to know how. | P | P | P | P | P | P | P | P | P | P | P | P | PASS |  |  |

## B. copy.ts, strings added in the diff

| Key | Line | C1 | C2 | C3 | C4 | C5 | C6 | C7 | C8 | C9 | C10 | C11 | C12 | Verdict | Rewrite | Note |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| copy.ts:35 vesper.lobby | Welcome to The Redacted Group. Scan the square with your telephone, or enter the room code. We'll find you a desk. | - | P | - | P | - | P | - | - | P | P | P | P | PASS |  |  |
| copy.ts:37 vesper.lobbyReady | We have enough to start. Host, tap Start game when everyone's here. | - | P | - | P | - | P | - | - | P | P | P | P | PASS |  |  |
| copy.ts:38 vesper.connecting | One moment. I'm finding your room. | - | P | - | P | - | P | - | - | P | P | P | P | PASS |  |  |
| copy.ts:40 vesper.cannotReach | We've lost the connection. I'll try again. | - | P | - | P | - | P | - | - | P | P | P | P | PASS |  |  |
| copy.ts:42 vesper.ended | Dismissed. Don't forget your coats. | P | P | P | P | P | P | P | P | P | P | P | P | PASS |  |  |
| copy.ts:44 vesper.paused | When everyone's back, open Menu and tap Resume. | - | P | - | P | - | F | - | - | P | P | P | P | FAIL | When everyone's back, open Menu on your phone and tap Resume. | Shown on the TV, which has no Menu; the edit dropped where to tap. |
| copy.ts:46 vesper.story | Follow along on the television. | - | P | - | P | - | P | - | - | P | P | P | P | PASS |  |  |
| copy.ts:47 vesper.choices | Opening a place is free. Check the price before you investigate. | - | P | - | P | - | P | - | - | P | P | P | P | PASS |  |  |
| copy.ts:49 vesper.choicesNudge | One minute left. Finish your enquiries, then tap I'm ready. | - | P | - | P | - | P | - | - | P | P | P | P | PASS |  |  |
| copy.ts:51 vesper.briefing | Read the rules on your telephone, then tap Got it. | - | P | - | P | - | P | - | - | P | P | P | P | PASS |  |  |
| copy.ts:52 vesper.miniGameOver | The result's on the television. Have a look. | - | P | - | P | - | P | - | - | P | P | P | P | PASS |  |  |
| copy.ts:54 vesper.lastCall | Last Call. Complete your four cards in private. Once you seal your report, it's final. | - | P | - | P | - | P | - | - | P | P | P | P | PASS |  |  |
| copy.ts:56 vesper.lastCallNudge | One minute left. If you're satisfied with your report, seal it. | - | P | - | P | - | P | - | - | P | P | P | P | PASS |  |  |
| copy.ts:58 vesper.accused | Let's see who each of you has accused. | - | P | - | P | - | P | - | - | P | P | P | P | PASS |  |  |
| copy.ts:62 vesper.verdict | There's the verdict. Host, tap Next when everyone's seen it. | - | P | - | P | - | P | - | - | P | P | P | P | PASS |  |  |
| copy.ts:67 vesper.survey | Three questions on your telephone, if you've a moment. | - | P | - | P | - | P | - | - | P | P | P | P | PASS |  |  |
| copy.ts:74 host.nextHint | Tap Next when everyone has finished reading. | - | P | - | P | - | P | - | - | P | P | P | P | PASS |  |  |
| copy.ts:85 miniGameIntro.vesper | Notebooks down. There's a prize to be won. | - | P | - | P | - | P | - | - | P | P | P | P | PASS |  |  |
| copy.ts:90 briefing.done | Ready. Waiting for the others. | - | P | - | P | - | P | - | - | P | P | P | P | PASS |  |  |
| copy.ts:94 briefing.missing | The rules didn't load. Tap Got it to continue without them. | - | P | - | P | - | P | - | - | P | P | P | P | PASS |  |  |
| copy.ts:112 briefing.lastCall.demo.steps[2] | Once you lock your report, you can't change it. | - | P | - | P | - | F | - | - | P | P | P | P | FAIL | Once you seal your report, you can't change it. | Teaches "lock", but the four-card report's button is "Seal report" and the other new Last Call lines say seal. The unchanged demo option "Lock my report" and rules[2] "Lock it... Locked is final" need the same change. |
| copy.ts:159 join.errors.nameTooLong | Use 16 characters or fewer, then tap Join. | - | P | - | P | - | P | - | - | P | P | P | P | PASS |  |  |
| copy.ts:239 round.briefPointer | Open the Notebook to reread your brief. | - | P | - | P | - | P | - | - | P | P | P | P | PASS |  |  |
| copy.ts:263 round.closePlace | Back to the map | - | P | - | P | - | P | - | - | P | P | P | P | PASS |  |  |
| copy.ts:268 round.shareNote | Everyone will see the finding's name and your name on the TV. | - | P | - | P | - | P | - | - | P | P | P | P | PASS |  |  |
| copy.ts:300 help.sleuths.text | Sleuths pay for investigations. Check the price before you spend. Win mini-games to earn more. | - | P | - | P | - | P | - | - | P | P | P | P | PASS |  |  |
| copy.ts:308 help.notebook.text | Your findings are private. Tap one to read it again. | - | P | - | P | - | P | - | - | P | P | P | P | PASS |  |  |
| copy.ts:312 help.share.text | The TV shows your name and the finding's title. The rest of your notebook stays private. | - | P | - | P | - | P | - | - | P | P | P | P | PASS |  |  |
| copy.ts:338 talk.back | Back to the map | - | P | - | P | - | P | - | - | P | P | P | P | PASS |  |  |
| copy.ts:369 endgame.lastCallPrompt | Complete your report on your phone, then seal it. | - | P | - | P | - | P | - | - | P | P | P | P | PASS |  |  |
| copy.ts:380 endgame.confirmFile | Seal your report? You can't change it afterwards. Everyone will see who you named at the reveal. | - | P | - | P | - | P | - | - | P | P | P | P | PASS |  |  |
| copy.ts:402 endgame.duelWinner | Sudden death settled it. | - | P | - | P | - | P | - | - | P | P | P | P | PASS |  |  |
| copy.ts:430 endgame.sealedNote | You'll see your score. Which cards you got right stays secret. | - | P | - | P | - | P | - | - | P | P | F | P | FAIL | Your score is shown. Which cards you got right stays secret. | Displays on the results screen with the scores already up, so "You'll see your score" promises something that has already happened. |
| copy.ts:444 survey.again | Would you play again? | - | P | - | P | - | P | - | - | P | P | P | P | PASS |  |  |

## Result

Not ready.

## Summary safe to post (covers the private rows)

5 private lines reviewed: 4 passed, 1 failed, 0 blocked, 0 reported.

Private case rows: 5 lines reviewed, 4 passed, 1 failed (fixed), 0 blocked, 0 reported.


## Cycle 2 (23 lines changed after cycle 1)

Reviewed: BOW-05, 23, 24, 38, 39, 31, 32, 33; HUNT-19; RND-13; END-13, 14, 29, 25; the landing-page lines; the Last Call and report-sealing lines for both submission paths.

- Result: 23 reviewed, 20 passed, 3 failed (BOW-38, HUNT-19, END-25), 0 blocked, 0 reported.
- Fixed after the run: BOW-38 ("Do try to look as though you earned it."), HUNT-19 ("Some of you are level on the fewest sleuths won, so each of you gets a free search."), END-25 (one joke kept, "the culprit" named so "they" has a referent). These three rewrites were not re-reviewed.
- Cross-line check, "seal" instructions against both paths: pass. Older path: button "Seal my report", confirm "Seal my report". Four-card path: "File my report", then a prompt "Seal your report?" with "Seal report". Caveat: the first four-card button says "File", not "Seal".
- Needs checking before recording: RND-13 says "best"; confirm it matches the lock race's real scoring.
