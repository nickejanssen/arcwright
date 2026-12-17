---
id: engineeringpractice.superpowers.plans.2026-12-16-nightcap-l1a-case-file-design-system
namespace: engineering-practice
title: "Nightcap L1a: The Case-File Design System And TV Zones"
owner: Nico Janssen
status: draft
review_by: "2027-01-31"
sensitivity: internal
source: authored
tags: [nightcap, case-1a, design-system, l1a, aw-436, aw-410, aw-418]
supersedes: []
---

# L1a: the case-file design system and TV zones. Build plan

**Status:** Approved by the founder on 16 December 2026 ([#696 comment](https://github.com/nickejanssen/arcwright/issues/696#issuecomment-7782291280)) and built in [#708](https://github.com/nickejanssen/arcwright/pull/708). Approval of the plan is not approval of the look, which he judges from the screenshots on #708.
**Issue:** part of [#696](https://github.com/nickejanssen/arcwright/issues/696) (AW-436). Touches [#633](https://github.com/nickejanssen/arcwright/issues/633) (AW-410) and [#677](https://github.com/nickejanssen/arcwright/issues/677) (AW-418).
**Design it builds:** [evening-design.md](../../design/fun-redesign/evening-design.md), "One look and feel". Direction approved (D-208). Slice L1a in the [build plan](../../design/fun-redesign/evening-design-build-plan.md).
**Interaction profile:** creative collaboration (the look is his taste) plus a decision interview (the font files). The gallery screenshots are the cheap artifact he reviews before merge.

## Goal, in plain words

Today each screen looks a bit different. After this slice, every TV and phone screen uses the same colours, the same three typefaces and the same panels, taken from your Gemini drafts. We also build the eight parts that later slices assemble screens from: the folder, the stamp, the redaction bar, the sleuth token, the map plate, Vesper's bar, the Agency Ledger and the phone sheet.

This slice does not redesign any screen's content. It changes the paint, fixes where things sit on the TV, and fixes the unreadable "Seal report" box (#677).

## Your steps

1. Read "Goal", "What you will see change" and "Two questions for you" in this file. About 3 minutes.
2. Open [issue #696](https://github.com/nickejanssen/arcwright/issues/696) and reply to the latest comment with one of:
   - `Approve L1a plan, yes to the fonts` (recommended), or
   - `Approve L1a plan, no new fonts`, or
   - your changes, in your own words.
3. Nothing else now. When the build is done, the pull request will show screenshots of every part at TV and phone size. You will be asked separately whether it looks right. Approving this plan does not approve the look.

## Two questions for you

**Q1. May the builder download three font files into the repo?** The design names Cinzel (titles and stamps), Cormorant Garamond italic (Vesper) and DM Sans (reading). None of them is in the repo today.

- Source: `github.com/google/fonts`, the same repository and method you approved for today's fonts (#609, yes 6 and 7).
- Licence: SIL Open Font License 1.1 for all three (recalled; the builder confirms each licence file before committing it). Free, commercial use allowed.
- Files: `Cinzel[wght].ttf`, `CormorantGaramond-Italic[wght].ttf`, `DMSans[opsz,wght].ttf`, plus their licence texts. Expected to be well under 2 MB in total (estimate). No npm package. Nothing is fetched while a game runs.
- **Recommendation: yes.** They are the faces in your MG-1 draft.
- If no: everything else ships on today's fonts (Fraunces and Work Sans), and the faces become a later one-file change. Titles will not look like your drafts.

**Q2. Until L1c makes the new Vesper portraits, what sits in his bar?** The new VesperBar component ships with an empty portrait slot and no art.

- **Recommendation: the live game keeps passing it the small Vesper picture it shows today** (`vesper-head.jpg`, already in the game). Otherwise he loses his face for a while. No new image is added, and nothing from his character sheet is used.
- Alternative: show an empty gold ring until L1c.

## Where the look comes from

I opened the drafts in `arcwright-art-inbox` on 16 December: MG-1, MG-3 and mg-4 rendered at 1920x1080 (network blocked), the CSS of all four, the Lido map and the briefing room.

| Claim | Evidence |
|---|---|
| Plum and ink grounds, bone text, amber and gold accents, oxblood for the prize pill | Observed in all four drafts. `--plum #3a1f3d`, `--amber #e0a33a`, `--teal #1f4b4f` are identical in all four. |
| Cinzel, Cormorant Garamond, DM Sans | Observed in MG-1's CSS only. MG-2, MG-3 and mg-4 use Georgia and Trebuchet MS. MG-1 is also the source the design doc names. MG-1's fourth face, JetBrains Mono, is not adopted: the design says three. |
| Thin gold border on rounded plum panels; pill for the prize; one border colour per player | Observed in MG-1, MG-3, mg-4. |
| Four bands: title strip, stage, player strip, Vesper bar (round portrait, gold label, serif line) | Observed in MG-1, MG-3, mg-4. |
| Player colours gold, teal, coral, violet | Observed in MG-1's CSS: `#e0a33a`, `#48b89f`, `#e86f52`, `#9b87f5`. |
| Exact rectangles, type sizes, muted text, border mix | Inferred from the drafts, then adjusted to whole pixels and to WCAG contrast. |
| Manila folder and stamp styling | Inferred. The drafts have no folder. Manila and paper values are today's tokens. |

## Tokens

Existing token names stay, so no screen has to change to pick up the new look. Values change in `tokens.css`. New names are added for new jobs.

| Token | Today | Proposed | Source |
|---|---|---|---|
| `--bg` | `#0d1920` | `#120b14` | ink, MG-2 |
| `--bg-2` | `#13242d` | `#1d0f20` | inferred, between ink and panel |
| `--surface` | `#1a2f3a` | `#2b152e` | plum panel, MG-2 |
| `--surface-2` | `#213a47` | `#3a1f3d` | plum, all four |
| `--border` | `#4a6b7a` | `#9a7230` | inferred: amber at panel strength |
| `--text` | `#f3e6c4` | `#f3ece4` | bone, MG-2/3/4 |
| `--text-dim` | `#d8cba8` | `#cbbba8` | bone dim, MG-1 |
| `--text-muted` | `#adbdc2` | `#b3a597` | inferred |
| `--accent` | `#f3a53a` | `#e0a33a` | amber, all four |
| `--on-accent` | `#0d1920` | `#120b14` | ink |
| `--gold` | `#f6c453` | `#ffd67a` | amber glow, MG-1 |
| `--red` | `#ffb3a5` | `#ff9ba8` | MG-2 |
| `--danger`, `--oxblood` | `#7e2616`, `#7a2430` | `#7a2430` both | oxblood, MG-2/3/4 |
| `--teal-deep` | `#10494e` | `#143336` | mg-4 |
| `--plum`, `--lido`, `--bone`, `--paper`, `--manila`, `--paper-ink`, `--venom` | | unchanged | already match. Venom stays Vesper-only. |
| `--player-1` to `--player-4` (new) | | `#e0a33a` `#48b89f` `#e86f52` `#9b87f5` | MG-1 |
| `--stamp-ink` (new) | | `#7a2430` | oxblood |
| `--scrim` (new) | | ink at about 72% | mg-1's shadow strength |
| `--radius-panel`, `--radius-pill`, `--border-w` (new) | | `0.75rem`, `999px`, `2px` | inferred from the drafts |

Contrast, computed for the proposed values: body text is 12.4:1 or better on all four grounds; muted text 6.1:1 or better; the lowest player colour on the lightest plum is coral at 4.73:1; oxblood on manila is 6.35:1. All pass WCAG AA (4.5:1). The existing contrast test re-checks every pair in CI.

## Typefaces

| Job | Token | Face |
|---|---|---|
| Titles, stamps, headings | `--font-title` (new); `--font-disp` aliases it | Cinzel |
| Vesper's lines only | `--font-vesper` (new) | Cormorant Garamond italic, 600 |
| Anything people read, buttons, labels | `--font-read` (new); `--font-ui`, `--font-voice`, `--font-type` alias it | DM Sans |

Today's `--font-voice` (Fraunces) is also used for ordinary titles and lines, so it aliases to DM Sans and only Vesper's caption moves to `--font-vesper`. Shrikhand, Fraunces, Work Sans and Special Elite files are deleted once nothing references them. The builder greps `nightcap-web/` and the standalone build first.

## TV zones

Fixed rectangles, stored as fractions in `zones.ts`. Every number divides cleanly, so 1280x720 is exactly two thirds of 1920x1080. Safe margin: 48 px left and right, 30 px top and bottom (at 1080).

| Zone | 1920x1080 (x, y, w, h) | 1280x720 (x, y, w, h) | Holds |
|---|---|---|---|
| `title` | 48, 30, 1824, 90 | 32, 20, 1216, 60 | NIGHTCAP, round or game title, timer, prize |
| `stage` (with ledger) | 48, 135, 1824, 594 | 32, 90, 1216, 396 | scene, map, mini-game, brief |
| `stage` (no ledger) | 48, 135, 1824, 714 | 32, 90, 1216, 476 | same, when a screen supplies no player strip |
| `players` | 48, 744, 1824, 105 | 32, 496, 1216, 70 | AgencyLedger |
| `host` | 48, 864, 1440, 186 | 32, 576, 960, 124 | VesperBar |
| `controls` | 1503, 864, 369, 186 | 1002, 576, 246, 124 | who we are waiting for, notices, Sound button |

`TvLayout` gets one new optional prop, `players?: ReactNode`. When a screen passes nothing, the strip is not drawn and the stage takes its space. All existing screens pass nothing today, so their stage gets taller (616 px to 714 px) and loses 19 px of width. L3b and L4 turn the strip on screen by screen. The zone keeps the name `host`, so existing tests and callers keep working.

## The eight components

The build plan's file table lists seven. The eighth, in the design's component table, is the **Map plate**. L1a builds its empty frame only. L1b owns the map image, pins and zoom.

All live in `dashboard/src/shell/`. They draw what they are given: no fetching, no game logic, no copy of their own, no colours outside tokens. Class prefix `cf-`.

| Component | Props | States |
|---|---|---|
| `Folder` | `tab: string`, `title?: string`, `tone?: "manila" \| "plum"`, `as?: "section" \| "fieldset"`, `children` | manila, plum |
| `Stamp` | `label: string`, `tone?: "danger" \| "gold" \| "ink"`, `size?: "s" \| "m" \| "l"`, `animate?: boolean` | still, landing (skipped under reduced motion) |
| `RedactionBar` | `label: string` (read by screen readers), `width?: "s" \| "m" \| "l"`, `children?` | redacted (black bar), revealed (shows children) |
| `SleuthToken` | `count: number`, `kind: "price" \| "prize" \| "balance"`, `label: string`, `size?: "s" \| "m" \| "l"` | each kind, plus `disabled`. Kind is shown by shape and sign (`2`, `+1`), never by colour alone |
| `MapPlate` | `title: string`, `legend?: ReactNode`, `aspect: number`, `children` | empty, with content. Keeps its aspect ratio at every width |
| `VesperBar` | `name: string`, `role?: string`, `line: string \| null`, `portraitSrc?: string` | empty slot, with portrait, long line, no line. One `aria-live="polite"` caption |
| `AgencyLedger` | `players: { id: string; name: string; seat: 1\|2\|3\|4; sleuths: number; wins: number; note?: string }[]`, `labels: { sleuths: string; wins: string }` | 2, 3 and 4 players, long name, leader note. Seat number and name are shown as well as the border colour |
| `Sheet` | `text: string`, `title?: string`, `actions: { label: string; onPress: () => void; quiet?: boolean; disabled?: boolean }[]`, `onDismiss?: () => void`, `children?` | open, busy, long text (scrolls inside, buttons stay visible). `role="alertdialog"`, focus moves in and returns, Escape calls `onDismiss` |

## How existing screens adopt it

- **Colours and fonts:** automatic, through the unchanged token names. No screen file is edited for this.
- **TV screens:** automatic, through `TvLayout`. `TvLayout`'s host box is re-implemented with `VesperBar`; its `vesper` prop does not change.
- **Phone screens:** `PhoneFrame` gets the new header and panel style and a thumb-reach bottom padding. Its props do not change. The three tabs (Map, Brief, Notebook) are L4b.
- **`ConfirmDialog`:** becomes a thin wrapper that renders `Sheet`. Same file, same default export, same five props (`text`, `yesLabel`, `noLabel`, `onYes`, `onNo`). Its only caller, `StartMenu.tsx` (an L4a file), is not edited.
- **#677, the Seal confirmation:** it does not use `ConfirmDialog`. It is its own markup in `screens/endgame/ReportCards.tsx` (an L4c file), with a near-identical one in `TheoryPhone.tsx`. L1a fixes both with CSS only: the existing confirm `role="dialog"` blocks get the Sheet surface (opaque panel, gold border, fixed to the bottom). No copy or logic changes. L4c later swaps in the `Sheet` component when it rebuilds Last Call.

## What you will see change

| In this PR | In a later slice |
|---|---|
| Plum, ink, bone and gold on every screen | The Gemini map as the one map (L1b) |
| The three typefaces, if Q1 is yes | New Vesper portraits and poses (L1c) |
| Gold-bordered panels and gold pill buttons | The Ledger appearing in real games (L3b, L4b) |
| New TV layout: wider Vesper bar, taller stage | Phone tabs, round cards, no pop-ups, undo (L4b) |
| The Seal confirmation is readable (#677) | Last Call one card per screen (L4c) |
| Start-menu confirmations slide up as a sheet | Folders and stamps used in the brief and the ending (L4a, L4c) |

## Exact files

Create, under `dashboard/`:

- `src/shell/Folder.tsx`, `Stamp.tsx`, `RedactionBar.tsx`, `SleuthToken.tsx`, `MapPlate.tsx`, `VesperBar.tsx`, `AgencyLedger.tsx`, `Sheet.tsx`
- `src/styles/case-file.css` (component styles; imported from `index.css`)
- `gallery.html` and `src/gallery/main.tsx` (the proof page)
- `tests/case-file-components.test.tsx`, `tests/sheet.test.tsx`, `tests/browser/gallery-fit.entry.tsx`, `tests/gallery-fit.test.ts`
- `third_party/fonts/` three fonts and their licences (only if Q1 is yes)

Modify, under `dashboard/`:

- `src/styles/tokens.css`, `fonts.css`, `art.css` (art.css: font references only)
- `src/index.css` (import, TV zone styles, phone frame, the #677 rule). Not named in the build plan's file table, but every screen style lives here.
- `src/tv/TvLayout.tsx`, `src/tv/zones.ts`
- `src/shell/ConfirmDialog.tsx`, `src/shell/PhoneFrame.tsx`
- `tests/tv-zones.test.tsx`, `tests/browser/tv-fit.entry.tsx`, `tests/contrast.test.ts`
- `third_party/README.md` (font sources and licences)

Outside `dashboard/`: a `HANDOVER.md` log line after merge, and the screenshots folder named under "Proof".

## Files this slice must not touch

- **L3b:** `screens/round/MiniGameIntro.tsx`, `MiniGameTv.tsx`, `RewardCard.tsx`, `RoundMiniGameStage.tsx`; the arc's `mini_games` slots; `scripts/host_game.py`, `scripts/arcwright.py`; `nightcap/mini_games/steady-hands/`, `nightcap/mini_games/battle-of-wits/`.
- **L4a:** the arc's `how_to_play` and `briefing_room` beats; `screens/round/EyesUpPhone.tsx`, `ShotStage.tsx`, `shots.ts`; `screens/briefing/*`; `screens/notebook/Notebook.tsx`; `shell/StartMenu.tsx`.
- **L4b:** `screens/round/PhoneRoundFrame.tsx`, `InvestigatePhone.tsx`, `StoryTv.tsx`, `TvParts.tsx`, `index.tsx`; `shell/FirstUseHelp.tsx`, `shell/helpSeen.ts`; the arc's round beats; `engine/session/`.
- **L4c:** `screens/endgame/*`, `screens/survey/*`; `engine/session/endgame.py`, `closing.py`, `winner.py`; `api/routers`; `dashboard/src/api/endgame.ts`, `survey.ts`.
- **L1b's files too:** `SitePlan.tsx`, `art/sitePlan.ts`, `art/portrait.ts`, `Portrait.tsx`, `tv/slots.ts`, `public/assets/`.

If a re-skin problem can only be fixed inside one of these, the builder lists it on #700 for the owning slice and does not edit the file.

## Accessibility and reading from the sofa

No TV minimum text size is recorded in the docs today. This slice sets one for the new components.

- TV, at 1080 (scales with screen height): Vesper's line 34 px or more, body 28 px or more, small labels 22 px or more, titles 44 px or more. MG-1 uses 38 px for Vesper and 21 px for his label.
- Phone: 16 px or more; tap targets 48 px or more; the existing Large and Extra large text settings keep working.
- Contrast: 4.5:1 or better for every text and ground pair, enforced by the existing test, extended to read `case-file.css`.
- Colour is never the only signal (players have names and seat numbers; token kinds have signs).
- Reduced motion, from the system or the phone's setting: the stamp appears without landing and the sheet appears without sliding.
- Cinzel is for short titles only. It is all capitals and slow to read in sentences.

## Tests

Written with the code. CI runs them (`npm test --prefix dashboard`); they are not run as a heavy suite on the founder's PC.

| Test file | Asserts | Acceptance criterion it serves |
|---|---|---|
| `contrast.test.ts` (extend) | Every pair passes 4.5:1 with the new values; `case-file.css` and the new components write no colour outside tokens | #696 one design system; "no screen-specific colours" |
| `case-file-components.test.tsx` (new) | Each component renders each state above; VesperBar with no `portraitSrc` has no `img`; AgencyLedger shows seat and name; RedactionBar does not render its children while redacted | #696 one design system |
| `sheet.test.tsx` (new) | Sheet has its own role, focus handling and Escape; `ConfirmDialog` still calls `onYes` and `onNo` once each with the same labels; the two Last Call confirm blocks resolve to an opaque background | #677 confirmation on its own readable surface |
| `tv-zones.test.tsx` (extend) | Zones match the table at both sizes, in both stage modes; no overlap; all inside the safe margin; the existing "no words cut off" browser run still passes for every TV screen | #696; #633 "one TV check" for layout |
| `gallery-fit.test.ts` (new) | Headless Chrome, using the finder already in `tv-zones.test.tsx`: the gallery has no overflow or overlap at 1920x1080, 1280x720 and 375 px; fonts report loaded; text meets the minimum sizes | #633 "one live run at a narrow phone size and on the TV" (the component half) |
| `case-file-components.test.tsx` (new) | No file under `src/` except `src/gallery/` imports the gallery, so it cannot ship to players | Proof page stays out of the game |

Not proved by L1a, and not claimed: "shared clues read from the sofa" and "fewer controls on the phone" (#633, L4b), and "the Gemini map is the one map" (#696, L1b).

## Proof

1. **Gallery page** at `dashboard/gallery.html`, open with `npm run dev` then `http://localhost:5173/gallery.html`. Vite builds only `index.html` by default, so it is not in the player build. All text in it is invented ("The case of the missing trifle", players Ada, Ben, Cy, Dot). No case content (D-153).
2. **Fit check** in CI at 1920x1080, 1280x720 and 375 px.
3. **Screenshots in the PR:** the gallery at all three sizes, one TV screen and one phone screen before and after, and the Seal confirmation before and after at 375 px. Saved as compressed images under `docs/design/fun-redesign/l1a-proof/` on the branch and embedded in the PR body. Placeholder games only.
4. **One live run** of a practice room in the browser at TV and phone size, once, before the PR leaves draft.

## Build order

1. Tokens and fonts, with the contrast test.
2. The eight components and `case-file.css`, with their tests, test first.
3. The gallery page and its fit test.
4. TV zones and `TvLayout`, with the zone tests.
5. `ConfirmDialog`, `PhoneFrame` and the #677 rule.
6. Screenshots, the live run, format, typecheck. Push and let CI run the suite.

## Out of scope

| Not here | Owner |
|---|---|
| Map image, hotspots, pins, pinch zoom, portrait slots | L1b |
| Any art: Vesper portraits and poses, icons, textures, stamp paper grain | L1c |
| Vesper's new lines, voice, sound | L2a, L2b |
| Mini-game screens' layout and ports, the flying sleuth token | L3a, L3b |
| Brief page, practice case | L4a |
| Phone tabs, round cards, pop-up removal, undo | L4b |
| Last Call flow, verdict, awards, Play again, the share card | L4c |
| Joining, names, the Sound button's label | L5a |
| `nightcap-web/` styling | Not in the evening design; AW-300 owns which screen set stays |

## Risks and open questions

| Risk or question | Recommendation |
|---|---|
| Cinzel is much wider than today's display face, so existing headings may wrap or overflow | The existing browser fit test catches it on every TV screen. Fix by size in `index.css`. If one heading still fails, that selector uses DM Sans bold and is logged for its owning slice. |
| The Vesper bar is shorter (232 px to 186 px) and the controls zone narrower, so a long line or notice may not fit | Same test. If it fails, take height from the stage, which gains 98 px in no-ledger mode. |
| Battle of Wits and other mini-game screens are styled from `index.css` and will re-skin before L3 touches them | Accept. That is the point of one set of tokens. The PR screenshots include one of them. |
| The #677 CSS fix styles markup owned by L4c | Accept: CSS only, no edit to L4c's files, and L4c replaces it with the component. It gets an S2 bug off the list now. |
| L1b and L5a run alongside and may also edit `index.css` or `third_party/` | Keep L1a's additions in `case-file.css`; merge L1a first and let the others rebase. |
| D-209 (Vesper's look) is in open PR #706, not on main | No effect. L1a adds no Vesper art. |

## A better way for the whole evening

**Have the four mini-game ports (L3a) start only after L1a's tokens and components are merged.** The build plan lets L3a run alongside L1. But three of the four drafts use Georgia and Trebuchet, each with slightly different plum and bone values, and a port copies what is in front of it. If ports start first, we get four near-identical looks and pay to unify them later, which is the "bolted on" problem again. L1a is one slice, so the wait is short. **Recommendation: yes; the orchestrator holds L3a until L1a merges.** This changes the build plan's order, so it is raised here and not done silently. Nothing in this plan depends on the answer.

## Knowledge-base fixes to make in the build PR

Found while writing this plan (D-199). Not edited now, because this step is plan-only.

1. The `nightcap-sme` agent could not find where the founder's Gemini drafts live. The path is in `docs/conventions/approved-tools.md`, outside its namespace. Fix: link it from `evening-design.md` "One look and feel", and add an eval probe in `team-ai/evals/` ("where are the founder's Gemini drafts").
2. The same agent is refused `docs/design/fun-redesign/mini-game-bar.md`, which the evening design cites as a rule (M9). Fix the namespace routing or front matter, with a probe.
3. `evening-design.md` says "your mini-game drafts already chose the faces". Only MG-1 uses them. Correct the sentence.
4. The L1a row in the build plan's file table lists seven of the eight components and omits `index.css`. Add `MapPlate` and `index.css`.
