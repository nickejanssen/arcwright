---
id: engineeringpractice.superpowers.plans.2026-12-17-l3a-minigame-ports
namespace: engineering-practice
title: "L3a plan: port MG-1, MG-3 and MG-2 (issue #657)"
owner: Nico Janssen
status: draft
review_by: "2027-02-03"
sensitivity: internal
source: authored
tags: []
supersedes: []
---

# L3a plan: port MG-1, MG-3 and MG-2 (issue #657)

Status: draft for the founder's yes. No code is written until he approves.
Order: MG-1 Search and Find, then MG-3 the Lock Race, then MG-2 Alibi Hour. One PR each. mg-4 is out of scope (#634).

## What I found

The repo already has an engine mechanic close to each draft, so the ports extend these and do not start from scratch.

| Draft | Closest existing | What the draft adds |
|---|---|---|
| MG-1 Lost Property Office | `search-and-find` package on the `evidence-search-race` mechanic (`most_claims` shape: freeze on a miss, count-in) | A painted Lido board with 22 hand-placed objects, 3 wanted at a time, a "lights out" last 15 s worth double, a 300 ms dead-heat grace |
| MG-3 Lock Race | `pin-precision` on `precision-tap` (pins, sweep, gold line) | A race: 4 pins in order, first to set all 4 wins. A miss drops the last pin, 2 misses in a row jam you for 2 s. The gold line drifts |
| MG-2 Alibi Hour | `tell-me-something-true` on `social-truth-bluff` | Turn per player: the subject writes the truth, the others write a lie, everyone votes for the truth, and a staged card-by-card reveal. Typed text is checked |

## Shared pattern (built in MG-1, reused by the others)

- Package folder `nightcap/mini_games/<id>/`: `manifest.json`, `definitions/<semver>.json`, `client/renderer.ts` (draws only), `client/briefing.json`, `assets/` (art and fonts), `README.md`.
- One shared client kit file, `nightcap/mini_games/_shared/` or the existing `dashboard/src/mini-games/` kit (I'll reuse whichever the other packages already import and add nothing new): the 3-2-1, the one-line verb card, the staged result card, Vesper's approved portrait, tap feedback (sound cue, buzz, motion that respects reduced motion), the tie card.
- Rules stay in `engine/mini_games/plugins/`. Names there stay generic (`evidence-search-race`, `lock-race`, `alibi-vote`). No game names in `engine/`.
- Every game reports a result of `winners: []` on a tie. No payout code (that is #721).
- Time: the server stamps every submission when it arrives. Where a game needs the phone's own time (MG-3), the phone sends its clock offset, and the server accepts it only within the existing `CLOCK_SKEW_MS` bound. The winner is never "whoever's message arrived first".
- Fonts and art are bundled in `assets/`. No network calls. The draft's Google Fonts links are dropped. The three display faces from the draft (Cinzel, Cormorant Garamond, DM Sans) are used only if their licence allows bundling (all three are SIL OFL); else the L1a system fonts.
- The one approved Vesper portrait from L1a is used. The cartoon versions in the drafts are not copied.
- Layout: fixed 16:9 stage that scales to 1920x1080 and 1280x720. Phone is one column at 375 wide. Checked by screenshots at 1920, 1280 and 375.

## MG-1 Search and Find (PR 1)

Rules (Python, `evidence-search-race`, new `board` shape): 3 objects are wanted at once. First tap inside an object's hit circle claims it. A second tap within 300 ms is also counted (dead heat). A miss freezes that player 1.5 s. The last 15 s are "lights out": a find is worth 2. Most points wins. A tie pays nobody and the card says so. 90 s of play, a 3 s count-in. Taps are judged on the server against object positions the server owns; the phone only sends the tap position.
Fixes: #691 (stock emoji replaced by objects drawn from the L1b art slots on the L1b map; if an object has no art yet I will say so and use a clearly labelled stand-in, never emoji), the clipped TV title, no web fonts, the one Vesper, the draft's per-event Vesper lines kept only if they pass `/review-lines`.
Board art (decided, not a question): MG-1 plays on the one map merged in L1b (#715), never the picture embedded in the draft. The founder wants the map "consistent always". The map is git-ignored at `dashboard/public/assets/local-case/map/` (`map.jpg`, `manifest.json`) in the main checkout; the package reads it from there at run time and nothing from it goes into git. Anything case-specific (where each wanted object sits on the map) goes in the git-ignored `nightcap/cases/local/`, and the committed package holds only generic rules and a loader for that file. The Lido painted-scene objects from the draft are dropped.
Tests: winner, fairness (the same taps in a different arrival order give the same result), tie pays nobody, miss freeze, lights-out double, dead-heat grace.

## MG-3 Lock Race (PR 2)

Rules (Python, new `lock-race` mechanic, small, built on the pin sweep maths from `precision-tap`): 4 pins in order. The gold line position comes from the server clock, so every phone sees the same line. A hit sets a pin. A miss drops your last pin. Two misses in a row jam you for 2 s. First to set pin 4 wins. At 60 s the most pins wins, and ties on pins are broken by who set their last pin first. If still equal it is a tie and pays nobody.
Fixes: the draft sends the marker position from the phone, which the player could fake. The port sends only the tap time. #683: the result shows "4 pins in 31.2 s" and "3 pins", never raw numbers. Practice pin and 3-2-1 kept.
Tests: winner, fairness (tap order does not decide it, server time does), jam, drop, timeout tie-break, true tie.

## MG-2 Alibi Hour (PR 3)

Rules (Python, new `alibi-vote` mechanic): one turn per player (2 to 4 players). A party-safe question about the subject. The subject writes the truth, others write a lie (40 characters). All answers are shuffled and everyone but the subject votes for the truth. Liar +1 per vote on their lie. Voter +1 for the truth. Subject +1 per voter who found the truth. A missing or blocked answer is replaced by a Vesper decoy worth nothing. Most points wins. A tie pays nobody.
Safety: typed text goes through `engine/safety/player_text.py` (approved on #609). A blocked answer is replaced and never shown. I add a decoy-reason code, no new word list, and the decisions-log row. The question bank for the first port is written fresh and generic (nothing from any case, D-153).
Fixes: TV cut off on the right at 1600 wide, one Vesper.
Tests: scoring per rule, blocked text replaced and never shown, subject cannot vote, voter never sees their own card, 2-player decoy, tie pays nobody.

## Writing

Every new player-facing line is checked with `/review-lines`, the humanizer and plain-english, and listed in the PR for the founder's Codex adversarial review (D-211).

## Proof per PR

`arcwright minigame check` and the fit check, the three tests above, the bar M1 to M11 scored pass or fail with evidence, TV screenshots at 1920 and 1280 and phone screenshots at 375 (start, mid-play, result) on a private page, one `HANDOVER.md` line (CRLF kept), then one independent `reviewer` pass over the diff, then `@codex review` once. I do not merge.

## What I need from the founder

1. Your yes to this plan.
2. (Answered: MG-1 uses the L1b map.)
3. MG-3: a miss drops the last pin (draft). OK to keep?
4. Anything you want changed in the draft rules. I have kept them as written except where the bar or a decision forces a change (ties, server time).

## What L3b will need (not built here)

Each game exposes a one-line "what to do", a tease line, its prize, and a result with `winners` and a readable summary string, so the headline card and the lineup can read them without game-specific code.
