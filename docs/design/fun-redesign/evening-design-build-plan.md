---
id: nightcap.design.fun-redesign.evening-design-build-plan
namespace: nightcap
title: "Case 1a Evening Design: Build Plan By Layer"
owner: Nico Janssen
status: draft
review_by: "2027-01-31"
sensitivity: internal
source: authored
x-scope-evidence: "D-200, D-204, D-205"
tags: [nightcap, case-1a, build-plan, layers]
supersedes: []
---

# Case 1a evening design: build plan by layer

> Version: v0.1 draft, 16 December 2026. Companion to [evening-design.md](evening-design.md) and the [traceability table](evening-design-traceability.md).
> **Nothing here starts until the founder approves the design's direction on #693.** Each layer's plan also needs his yes before code, as every build task in M7 does.
> Each slice is sized for one Sonnet builder in its own session and worktree, from a pushed brief that cites this file and the slice's issues (the "implementation in fresh sessions" practice). The orchestrator merges under the standing rule: CI green, Codex has reviewed the exact head, zero unresolved threads, branch current with main.

## The layers at a glance

| Layer | Slices | Issues | Founder's yes first | Can run alongside |
|---|---|---|---|---|
| **L1 Look and feel** | L1a design system and TV zones; L1b the one map and art slots; L1c art assets (after his yes on the samples) | #696, #633 (map), #688, #694, #677 (Sheet) | Direction (#693); Vesper look (#694) before L1c | L5, L3a, L2a |
| **L2 Vesper, voice and writing** | L2a rule sheet, line-review skill and the one script; L2b recording, conversion and wiring | #695, #635, #697, #698, #613, #647, #632 (LCX wording), #634 (van and mini-game lines), #658 (SFX picks) | Rule sheet and 10-line sample (#695); 3 voice samples (#698); his SFX picks (#658) | L2a with anything (docs only). L2b only after L3b and L4 merge. |
| **L3 Mini-games** | L3a ports: one builder per Gemini draft (MG-1, MG-2, MG-3, mg-4); L3b headline framing, lineup and comparison flag | #699, #565, #683, #691, #609, #657, #634 (bank) | The approved order (#699), one-sleuth prizes (D-214); his bank or a one-time yes (#634) | L3a with L1, L5, L2a. L3b not with L4b. |
| **L4 Flow and onboarding** | L4a practice case and the brief; L4b round flow (phone tabs, round cards, no pop-ups, undo); L4c the ending | #679, #680, #628, #633 (phone), #689, #677, #678, #632, #684 | Script change (#680); mock-ups (#693) | One slice at a time. Not with L3b. |
| **L5 Reliability and joining** | L5a joining and names; L5b errors, polling and logging | #681, #619, #686, #685, #617, #687, #682, #658 (item 9), #690 | None. These are independent fixes. | L1, L3a, L2a |

## Before wave B

- **AW-441** fair-play check (S/M, game-agnostic script) and **AW-442** economy simulation (S/M) run alongside wave A. L3b and L4c wait for AW-442's numbers. The case does not run in a rehearsal until AW-441 passes.

## Order

```
Step 0  Founder: direction, mock-ups, Vesper look, rule sheet + sample,
        3 voice samples, mini-game order + finale prize, script change
          │
Wave A  L5a ─ L5b          L1a ─ L1b ─ L1c       L3a (×4, parallel)     L2a (docs)
          │                   │                     │                      │
Wave B                     L4a ─ L4b ─ L4c  ──────  L3b (after L4b)        │
                              │                     │                      │
Wave C                        └──────── L2b recording + wiring ◄───────────┘
          │
Then    One AI rehearsal on main (D-205) + founder comparison play
        → fixes → friend playtest
```

**Why this order:**
- L5 and L1 touch different files and unblock the rest: L1's components are what L3b and L4 build with.
- The four ports (L3a) each live in their own package folder, so four builders can run at once without touching each other.
- L4 runs as three slices in sequence because all three edit the arc file and the phone frame.
- L3b waits for L4b because both edit the round screens and the arc's mini-game slots.
- L2b comes last so every line is wired before it is recorded. A line voiced but never heard is wasted (D-196).

## Files each slice owns

Two slices that share a file must not run at the same time. The last column says which.

| Slice | Main files | Do not run with |
|---|---|---|
| **L1a** design system and TV zones | `dashboard/src/styles/tokens.css`, `fonts.css`, `art.css`; `dashboard/src/tv/TvLayout.tsx`, `tv/zones.ts`; new shared components (Folder, Stamp, RedactionBar, SleuthToken, MapPlate, Sheet, AgencyLedger, VesperBar) under `dashboard/src/shell/`; `dashboard/src/index.css`; `shell/ConfirmDialog.tsx` becomes the Sheet; `shell/PhoneFrame.tsx` | L4 (all), L3b |
| **L1b** the one map and art slots | `dashboard/src/screens/round/SitePlan.tsx`, `art/sitePlan.ts`, `art/portrait.ts`, `screens/round/Portrait.tsx`; `dashboard/src/tv/slots.ts`; `dashboard/public/assets/README.md`; a hotspot manifest in the private case file (git-ignored, D-153) with a committed schema and the practice map's manifest | L4b |
| **L1c** art assets | `dashboard/public/assets/images/vesper-*`; character sheet notes in `docs/design/the-host.md` (with AW-402) | L2b (portrait in the Vesper bar) |
| **L2a** rule sheet, skill and script | `docs/design/fun-redesign/comedy-rule-sheet.md`; new `docs/skills/line-reviewer.md` and `.claude/commands/review-lines.md` (a tracked path AGENTS.md allows); `docs/design/audio/vesper-voice-script.md` (the one script); `docs/design/audio/sound-and-music-checklist.md`; private case script in `nightcap/cases/local/`; and, by the founder's instruction for the Codex punch-up (D-211), the player-facing text in `dashboard/src/shell/copy.ts`, `dashboard/src/App.tsx`, `dashboard/src/screens/round/MiniGameTv.tsx` and the dashboard tests that pin that text | Nothing. Copy only; no rules, scoring or layout change |
| **L2b** recording and wiring | `dashboard/public/assets/voice/*`, `assets/audio/*`; line text in `nightcap/agency-race-1a.arc.json` and mini-game packages' host lines; `dashboard/src/tv/sfx.ts` | L3b, L4 (arc file) |
| **L3a-1** Search and Find port (MG-1) | new package under `nightcap/mini_games/` | Nothing |
| **L3a-2** Alibi Hour port (MG-2) | new package under `nightcap/mini_games/`; the typed-text safety check in `engine/safety/` (approved on #609, 13 December; a decisions-log row is due with the PR) | L5a (`engine/safety/player_text.py`) |
| **L3a-3** lock race port (MG-3) | new package under `nightcap/mini_games/` | Nothing |
| **L3a-4** Battle of Wits port (mg-4) | new package under `nightcap/mini_games/`, or changes to `battle-of-wits/` if he picks the current one | Nothing |
| **L3b** headline framing and lineup | `dashboard/src/screens/round/MiniGameIntro.tsx`, `MiniGameTv.tsx`, `RewardCard.tsx`, `RoundMiniGameStage.tsx`; the arc's `mini_games` slots and a round 4 slot; a comparison flag in `scripts/host_game.py` and `scripts/arcwright.py`; `nightcap/mini_games/steady-hands/` result; `nightcap/mini_games/battle-of-wits/` rules and lifeline | L4b, L2b |
| **L4a** practice case and the brief | the arc's `how_to_play` and `briefing_room` beats; `screens/round/EyesUpPhone.tsx`, `ShotStage.tsx`, `shots.ts`; `screens/briefing/*`; `screens/notebook/Notebook.tsx`; lobby skip choice in `shell/StartMenu.tsx` | L4b, L4c, L3b, L2b |
| **L4b** round flow | `screens/round/PhoneRoundFrame.tsx`, `InvestigatePhone.tsx`, `StoryTv.tsx`, `TvParts.tsx`, `index.tsx`; `shell/FirstUseHelp.tsx`, `helpSeen.ts` (removed from round 1); the arc's round beats; engine reaction events in `engine/session/` (game-agnostic) | L4a, L4c, L3b, L1b, L2b |
| **L4c** the ending | `screens/endgame/*`, `screens/survey/*`; `engine/session/endgame.py`, `closing.py`, `winner.py` (awards from recorded behaviour, by rule); `api/routers` for Play again; `dashboard/src/api/endgame.ts`, `survey.ts` | L4a, L4b, L2b |
| **L5a** joining and names | `engine/safety/player_text.py`; join and lobby in `api/`; `screens/JoinScreen.tsx`, `WaitingScreen.tsx`; `api/lobby.ts`, `seatStore.ts`; `tv/TvControls.tsx` (sound label and memory) | L3a-2 |
| **L5b** errors, polling and logging | `dashboard/src/mini-games/client.ts`, `api/miniGame.ts`; `engine/routing/` logging of failed calls (the only place provider names may appear); error copy in `shell/copy.ts` | Nothing |

## Slice briefs (one paragraph each)

- **L1a** (M). Turn `tokens.css` into the case-file system: the three typefaces and panel style of the founder's Gemini drafts (D-207), the eight components, fixed TV zones at 1920x1080 and 1280x720. No screen-specific colours. Proof: a gallery page of every component and a fit check at both sizes.
- **L1b** (M). One map: one image, one hotspot manifest, the same names and icons on TV and phone, pinch to zoom on the phone, people pinned on it, a price on every pin, one key. Painted portrait slots. Proof: the same plate at 1920, 1280 and 375 px, nothing re-laid out.
- **L1c** (S). Art assets, by the "Art: what each screen needs" table in the design (D-207). Use what passes as it is. Make the rest with the Gemini image models through the ElevenLabs connection, with his art as the style and character reference: price it, make samples, get his yes, then one batch. Put each file in its slot, with no code beyond slot names. Never paste a character sheet or a concept image into a slot.
- **L2a** (M). After his yes on the sheet: build the line-review skill, write the one script (about 150 lines, by moment), run the skill on it, and give him a 10-line sample. Proof: the skill's table on the whole script with zero fails.
- **L2b** (M). After the 3 samples and his yes: the recording session (his reading), one Voice Changer batch with credits logged on #698, cleanup, naming, wiring with captions. Proof: every voiced moment in the evening table plays its line in a live run.
- **L3a-1 to 4** (M each). Port one Gemini draft into a real package: rules in Python, the screen only draws, bundled fonts, the one Vesper, `arcwright minigame check`, fit check, a winner test and a fairness test. Fix the draft's known problems listed on #657.
- **L3b** (M). The five headline beats for every game. Tonight's card. The 60 s tease. The sleuth flying to the Ledger. The lineup in the arc, with a round 4 slot. The comparison flag. Battle of Wits: the lifeline stated, every rule on the card, the prize said twice. Tip-offs at the round 2, round 3 and sweep cards, with the numbers AW-442's simulation settles. Steady Hands: the result in locks and pins. Proof: a live run of all four with the mini-game bar scored.
- **L4a** (M). The practice case per the design's table: his script on the TV, the phones taking part, 20 s action caps, the skip choice. Practice hunches that feed the practice reveal. Page one of the brief with the briefing pin, and its round updates. Proof: first tap at about 40 s, no phone idle for more than 20 s, the practice at about 3 minutes, the skip path at about 20 s.
- **L4b** (M). Phone tabs (Map, Brief, Notebook), no round 1 pop-ups, one tap with a 3 s undo that reveals nothing until the window closes (charge and reveal together after it, so undo cannot buy free information), round cards, Vesper's event reactions (the engine emits events, the screens choose the line). Proof: the rehearsal's X14 and X15 measures at zero.
- **L4c** (M). Last Call one card per screen with full evidence text, a revision view of the notebook during the explainer (grouped by person, place and source plus the player's own groups, never under the four Last Call cards), the reveal with briefing-pin marks, cards lighting up during the Truth, the 35 s loss with the closest detective's title and no scores or card results when the solution is sealed (D-219), Postmortem awards by rule ("called it from the briefing" on a solved case only, gated on `solution_sealed`; an unsolved ending remarks only on consistency between a player's own picks), the case-file share card, Play again with "Reopen case 1a" or "New case" for the same room, the survey on the side. Every tap listed in the PR with what it changes. Heavy proof for the ending logic: tests that fail if an unsolved case leaks the solution (an award, a line or a mark that confirms or rules out a pick) or names a wrong winner, and an independent review.
- **L5a** (S). Duplicate names refused with a suggestion; innocent names allowed with the bypass tests intact; the host label; the closed-room message; "Opening the office…"; the sound label and memory.
- **L5b** (S). Quiet retry and no transport errors on the TV; poll only when a mini-game is active; one log line per model call with tier, tokens, cache hits, latency and estimated cost, and one cost line per evening (AW-431).

## After the layers

1. **One AI rehearsal on main** (D-205), with the updated test plan (PR #674). Required this time: audio listened to, real phones and the QR code, reading from 3 m, 3 or more players, a mini-game tie, two games in a row, Cancel mini-game, `restart engine`, and the guide page against the markdown.
2. **The founder's comparison play** of current and ported mini-games (D-204). He picks one per slot.
3. **Fixes** for what both find, then the playtest guide updated for the new flow.
4. **The friend playtest.**

## Size and cost

12 builder slices, about M each, and most can run two or three at a time. Usage stays low because each slice gets a short brief that cites this file, a Sonnet builder and one review (D-196). ElevenLabs and Gemini are spent only after his yes, each time samples first and then one batch: the Vesper look, the voice (3 samples, then the script), and the sound effects he picks (#658).
