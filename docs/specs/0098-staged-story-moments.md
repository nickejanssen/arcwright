---
id: engineeringpractice.specs.0098-staged-story-moments
namespace: engineering-practice
title: "Spec 0098: Staged Story Moments"
owner: Nico Janssen
status: draft
review_by: "2027-02-28"
sensitivity: internal
source: authored
x-scope-evidence: D-070, D-090
tags: []
supersedes: []
---

# Spec 0098: Staged Story Moments

**Status**: Draft. Not approved. Nothing here is built or decided. The open questions at the end are for the founder.

**Author**: Claude Code (Spec Author) | **Date**: 2026-12-01 | **Task**: AW-393 ([#581](https://github.com/nickejanssen/arcwright/issues/581), review and approve this spec), under AW-390 ([#570](https://github.com/nickejanssen/arcwright/issues/570))

**Canonical path**: `docs/specs/0098-staged-story-moments.md`

---

## Plain-language goal

When the story happens, the TV should put on a short show: a picture or animation, a sound, the host's line landing at the right moment, a pause, the lights dropping. Today the TV shows lines of text one after another under a clock. That is a large part of why case 1a "didnt feel like a game at all" (#570).

This spec describes how a story moment is written down as a short sequence of steps, how the TV plays it, what the phones do meanwhile, how you change and replay a moment in minutes, and how every picture and sound records where it came from and its licence. A moment must still play, with stand-in visuals, when no art or sound exists yet.

It does not decide how case 1a should flow. The coming design session with you decides that. Whatever it decides, every version needs this capability.

## What you are reviewing

- **Fixed by earlier decisions:** story moments are staged sequences of animation and audio, and content events carry presentation hints (D-070). The catch moment in an interrogation must land as sound and motion, not plain text (D-090). Staging, order and timing belong to Nightcap, never the engine (D-135). The engine stays surface-agnostic and game-agnostic (`AGENTS.md`, principles 1 to 3).
- **Open, for you:** the questions at the end (Q1 to Q8), each with a recommendation. Two of them are hard rules that need your explicit yes: a new code library (Q2) and any change to the engine's event or arc format (Q3).
- **How to review:** read "Plain-language goal", "The boundary", "A moment, written down" and "Slice plan". Then answer the questions.
- **After approval:** a build session plans slice 1 and shows you the plan before writing code.

---

# References

- Decisions: D-070 (story is animation plus audio), D-090 (interrogation presentation is a quality gate), D-135 (staging belongs to Nightcap), D-139 (spec 0095 approved, including its decision 8: no new look, motion or sound library for session 1), D-127 (prefer choices that are cheap to change), D-153 (case spoilers).
- ADRs: [0008](../decisions/0008-content-event-type-layering.md) (closed `category`, open game-owned `event_type`), [0017](../decisions/0017-narrator-slot-resolution-and-wrapper-dressing.md) (wrapper dressing outside the case model), [0029](../decisions/0029-mini-game-package-version-history.md) (package version history).
- Specs: [0093](0093-engine-spine-for-the-thin-version.md) (scene and bridge lines, Part C), [0095](0095-screens-for-the-thin-version.md) (screen 4 TV story, screen 5 phone Eyes up, decision 8, Part N reconnect), [0097](0097-toolkit-completion.md) (toolkit, M2 `add-asset` and `preview`), [0069](0069-nightcap-visual-design-system.md) (motion tokens and the five `seq-*` sequences), 0068 (game experience quality bar).
- Design: [the host](../design/the-host.md) (sections 5 and 6: authored refrains, signature beats), [art direction](../design/nightcap-art-direction.md) (section 3 motion principles, section 6.2 the host lives on the TV), [moodboards](../design/moodboards/).
- Task: AW-390 (#570), the case 1a playtest of 1 December 2026.

**x-scope-evidence**: `D-070`, `D-090`. This spec designs a capability those decisions already require. It adds no new product scope.

---

# Overview

A **staged moment** is a short, authored list of steps (beats) that the TV plays when a story phase begins: show an image, start a sound, land a host line, hold, dim the lights, reveal text. The engine says which phase has started and carries its lines and generic hints, as it does today. Nightcap's content says how that phase is staged. Nightcap's screens perform it.

---

# What the code does today (verified 1 December 2026, main `bcd04e2`)

| Claim | Evidence | Label |
| --- | --- | --- |
| `PresentationHints` has `emotion`, `urgency`, `voice_hint`, `animation_hint`, `lighting_hint` and `pause_before_ms`. Every `ContentEvent` carries one | `engine/events/models.py:34-40`, `:53` | Verified |
| An arc file's scene or bridge line (`PhaseLine`) carries text, an optional speaker and its own hints | `engine/arc/models.py:183-190` | Verified |
| Only `scene` and `bridge` phases may carry lines; every phase must have authored `seconds` greater than 0 | `engine/arc/models.py:176`, `:263-272`, `:287-289` | Verified |
| When a phase starts, the engine sends `phase_changed` (with `seconds` and `deadline_at`), then one `phase_line` event per line with that line's hints | `engine/session/phases.py:505-538` | Verified |
| The room view (the route a screen reads to rebuild) returns the current lines with their hints, `deadline_at` and `seconds_left`, but not the phase's start time or authored length | `engine/session/phases.py:210-225`, `:1240-1301` | Verified |
| A Truth scene that takes its lines from the case's `closing` builds them with text only, so they carry no hints | `engine/session/phases.py:574-585` | Verified |
| The TV story screen shows the lines one at a time and a clock. It uses `pause_before_ms` and a 2 second floor; voice, emotion and lighting hints are ignored ("no audio, spec 0095 decision 8") | `dashboard/src/screens/round/staging.ts:1-52`, `dashboard/src/screens/round/StoryTv.tsx:29-53` | Verified |
| A TV reload restarts the line staging from the beginning; reduced motion shows all lines at once | `dashboard/src/screens/round/staging.ts:71-104` | Verified |
| The phone during a scene shows "Eyes up", a clock and "I'm ready" | `dashboard/src/screens/round/EyesUpPhone.tsx:1-6`; route map `dashboard/src/screens/round/index.tsx:14-17` | Verified |
| The host can end a phase by hand | `api/routers/rounds.py:276-291` (`move-on`) | Verified |
| No image, sound or video file is tracked anywhere in the repository | `git ls-files` filtered by image, audio and video extensions returned nothing | Verified |
| The case 1a arc file sets no presentation hints; round 1 opens with a 30 second scene of one line | `nightcap/agency-race-1a.arc.json` (hint count 0; first phase `seconds` 30, one line). Wording not read | Verified |
| The toolkit's `add-asset` records source and licence, refuses vague answers, accepts images, audio and web fonts, and works only on mini-game packages | `scripts/toolkit_authoring.py:22-35`, `:168-201`; `scripts/arcwright.py:313-316` | Verified |
| `--reload` and `--simulate` are refused for full games; they work for mini-games only | `scripts/arcwright.py:516-523` | Verified |
| Arc files are cached in the API process, so an edited arc file needs an API restart to take effect | `engine/arc/registry.py:81-84` (`lru_cache`) | Verified |
| The dashboard's dev server may read only listed folders and denies `nightcap/cases/` | `dashboard/vite.config.ts:18-30` | Verified |
| The dashboard depends only on React and the SDK; no motion or audio library | `dashboard/package.json` | Verified |
| Engine scoring events still carry Couch Race hint names such as `race_track_pulse` | `engine/scoring/events.py:43-94` | Verified. Out of scope here; see Risks |

---

# The boundary

The rule from D-135, applied to every part of a moment:

| Belongs to the engine (`engine/`, `api/`) | Belongs to Nightcap content (`nightcap/`) | Belongs to the screens (`dashboard/`) |
| --- | --- | --- |
| Which phase started, when, and for how long | Which phases are staged and by which moment | Playing the sequence: timing, motion, audio, fallbacks |
| The authored lines, through the existing safety path | The steps of each moment, pictures, sounds, recorded voice | Reduced motion, sound unlock, reconnect seek |
| Generic hints (`pause_before_ms`, `animation_hint`, ...) and, if Q3 picks it, one opaque reference string | Asset source and licence records | Companion view on phones |
| Nothing else. No Nightcap names, art, sound, or murder-mystery words | Wording of captions that are presentation only | Nothing that decides an outcome |

Guards:

1. **Presentation only.** Nothing a player needs to play or solve may exist only in a moment file. Facts, clues and rules come from the engine. A moment may decorate a line; it may not add information the rules depend on.
2. **No outcome leaks.** A moment's choice or order never depends on who is right or what the solution is (the same guard as D-135).
3. **Engine names nothing.** Any engine field added for this is named for what it is (a sequence or staging reference), never for Nightcap or a genre. A test with a non-Nightcap fixture proves the engine path.
4. **Spoilers.** Moment files for a case hold story content. They live under `nightcap/staging/`, never in pull-request descriptions or commit messages (D-153). Agents that are fenced from `nightcap/cases/` remain fenced from it; moment files must not copy case solution text.

---

# A moment, written down

## Where it lives

```text
nightcap/staging/
  moments/<moment-id>.json        one file per moment
  bindings/<arc-id>.json          which phase plays which moment (Q3, option A)
  assets/<file>                   images, audio, recorded voice
  asset-sources.json              source and licence for every asset
```

The format is owned by Nightcap. Its checker lives in the toolkit (`scripts/`) and the dashboard loader, not in `engine/`.

## The format (proposal)

```json
{
  "moment_id": "opening-arrival",
  "title": "Arrival",
  "length_ms": 24000,
  "beats": [
    { "at_ms": 0,     "do": "light",  "level": "dim",        "mode": "authored" },
    { "at_ms": 0,     "do": "image",  "asset": "assets/exterior-night.webp",
      "enter": "fade", "placeholder": { "colour": "#0E1420", "caption": "Night. A house on a hill." },
      "mode": "authored" },
    { "at_ms": 400,   "do": "audio",  "asset": "assets/rain-loop.ogg", "loop": true, "volume": 0.5,
      "mode": "authored" },
    { "at_ms": 2500,  "do": "line",   "line": 0, "voice": "assets/host-open-0.ogg",
      "register": "diegetic", "mode": "authored" },
    { "at_ms": 9000,  "do": "pause",  "hold_ms": 2000 },
    { "at_ms": 11000, "do": "audio",  "asset": "assets/sting-low.ogg", "mode": "authored" },
    { "at_ms": 11000, "do": "text",   "text": "11:42 pm", "style": "stamp", "mode": "authored" },
    { "at_ms": 13000, "do": "camera", "move": "slow-push", "target": "image", "ms": 8000 },
    { "at_ms": 21000, "do": "line",   "line": 1, "mode": "authored" },
    { "at_ms": 24000, "do": "hold" }
  ]
}
```

Beat kinds, all optional except at least one `line` or `text`:

| Kind | What it does | Fallback with no asset |
| --- | --- | --- |
| `image` | Shows a still or looping image (or short muted video, Q2) with an entrance | The `placeholder` colour field with its caption, styled from the moodboard palette |
| `animation` | Plays a named animation (a CSS keyframe set, or a Lottie or Rive file if Q2 allows) | The same as `image` |
| `audio` | Plays music, ambience or a sting | Silence. The moment keeps its timing |
| `line` | Shows the phase's line by index from the arc file, with optional recorded `voice` | Text only, timed as written |
| `text` | Shows a presentation-only caption (a time stamp, a place name) | Always plays; it needs no asset |
| `pause` | Holds the stage still. "Stopping is a motion" (art direction, section 3) | Always plays |
| `light` | Dims, brightens or tints the stage | A CSS overlay; always plays |
| `camera` | A slow push, pan or shake on the current image | Skipped under reduced motion |
| `hold` | The final frame stays until the phase ends | Always plays |

Rules:

- **Host lines stay in the arc file.** A `line` beat points at a line by index, so the wording has one home, goes through the engine's existing path and is shown on reconnect by the room view. A moment never rewrites a line.
- **Authored or generative, per beat (principle 3).** Every beat with content carries `mode`. In this spec every beat is `authored`. A later slice may allow `generative` for two kinds only: a `line` whose specifics are filled into an authored refrain by the engine after state is resolved (the host design, section 5), and a `voice` produced by a text-to-speech call routed through `engine/routing/`. Images are never generated during play in this spec. Each needs its own approval (Q7).
- **A moment with no assets still plays.** Every visual beat has a placeholder; missing audio is silence; missing voice is text. The checker names every placeholder in use.
- **Length.** `length_ms` must be shorter than the phase's authored `seconds`, with time left to read. The checker warns when it is not.
- **Reduced motion.** Movement becomes crossfades and `camera` is skipped, but every pause and hold keeps its time (art direction, section 3; spec 0069, section 6).
- **Registers.** `register` uses the host's three stage registers: ambient, diegetic, dramatic (art direction, section 6.2).

---

# How the TV plays a moment

1. **Start.** On `phase_changed` for a bound phase, the TV loads the moment and its assets (preloaded when the previous phase began, so nothing stalls).
2. **Clock.** Each beat is scheduled from the phase's start time, not from when the page happened to load. The engine's room view does not yet return the start time or the phase length (`engine/session/phases.py:210-225`); slice 1 adds one of them (see "Engine changes").
3. **Clock on screen.** During a moment the TV hides the countdown (Q6). The phase still ends by its authored `seconds`, by everyone marking ready, or by the host.
4. **Sound.** Browsers do not play sound on a page until someone has interacted with it (inferred from current browser autoplay rules; not yet tested on the founder's TV). The TV's room screen gets a one-time "Turn on sound" button before the game starts. If sound is still blocked, the moment plays silently with its timing intact and a small "sound off" mark.
5. **Pause.** When the room is paused, the moment freezes, including audio, and resumes from the same point.
6. **End.** The `hold` frame stays until the phase ends. The next phase's screen replaces it.

## Phones

- **Default (Q5):** the phone shows "Eyes up" as today, with "I'm ready", plus a quiet line such as "Watch the TV". No sound and no host voice on phones (art direction, section 6.2: the host lives on the TV).
- **Options:** mirror the current caption or line on the phone (helps a player who cannot hear the TV), or a short vibration on a sting beat.

## Skipping and pacing

- **Skip:** the host's existing "move on" (`api/routers/rounds.py:276`) ends the phase, which ends the moment. No new route in slice 1 (Q8).
- **Ready:** players can mark ready during a moment. If everyone is ready before the moment ends, the phase ends as it does today. Recommendation: phones show "I'm ready" only after the moment's last `line` beat, so a moment is not cut short by a quick tap. That is a screen rule, not an engine rule.
- **Pacing check:** the toolkit warns when a moment is longer than its phase, or when the phase leaves less than 5 seconds after the moment ends.

## Reconnect

- **TV reload or new TV page:** reads the room view, computes how far into the phase it is, and jumps the moment to that point: the right image, lines already landed, the current sound from the right offset. Past the end, it shows the hold frame. Sound needs the one-time button again on a fresh page.
- **Event stream drop:** the moment runs from the TV's own clock and needs no events while it plays. On reconnect the TV rereads the room view (spec 0095, decision 5) and corrects if the phase changed.
- **Phone reconnect:** shows the Eyes up companion for the current phase, as today.
- **API restart:** the room view still returns the phase; the TV recomputes from it.

---

# Changing and replaying a moment in minutes

New toolkit verbs, following spec 0097's front door and output contract:

| Command | What it does |
| --- | --- |
| `arcwright moment list` | Lists moments and the phases bound to them, by name only |
| `arcwright moment preview <moment-id> [--reload]` | Opens a TV page on this PC that plays the moment with no game, no engine and no sign-in, plus a phone companion page. With `--reload`, saving the moment file or any asset replays it within 5 seconds |
| `arcwright moment preview <moment-id> --at 9000` | Starts the preview at a time, to tune one beat |
| `arcwright moment preview <moment-id> --no-assets` | Plays it with every placeholder, to check the fallback |
| `arcwright moment check [<moment-id>]` | Validates the format, line indexes against the bound arc, length against the phase, every asset present with a source and licence; lists placeholders in use |
| `arcwright moment add-asset <file> --source ... --licence ...` | Copies the file into `nightcap/staging/assets/` and records source and licence, with the same refusal of vague answers as mini-games (`scripts/toolkit_authoring.py:168-201`) |

Notes:

- The preview reads the arc file only for the bound phase's lines and length. It never opens `nightcap/cases/`.
- Because arc files are cached in the API (`engine/arc/registry.py:81-84`), editing a line's wording in a running game still needs an API restart. Editing a moment file or an asset does not, since the screens read those.
- **Provenance:** every file under `nightcap/staging/assets/` must have an entry in `asset-sources.json` with a specific source (creator or link) and licence. `moment check` fails without one. Recommended order of sources (AW-390): freely licensed packs first, recording our own, AI generation only with an approved budget and provider (Q4).
- **Large files:** audio and images add weight to the repository. A size limit per asset (proposal: 2 MB, compressed formats `.webp`, `.ogg`, `.mp3`) is checked by `moment check`.

---

# Options where a choice is open

## Motion runtime (Q2, founder decides)

| Option | What it is | For | Against | Dependency |
| --- | --- | --- | --- | --- |
| **A. CSS and the Web Animations API** | Built into the browser | No new library; fits spec 0069's tokens and its plan to use View Transitions; easy to test; nothing to license | Complex timelines take more code; no designer tool | None |
| **B. GSAP** | A widely used timeline animation library | Strong timeline control, seeking and pausing, which suits reconnect | A new dependency; its licence is free to use but not an open-source licence (inferred, check before adoption) | `package.json` |
| **C. Lottie** (`lottie-web`) | Plays animations exported from After Effects or LottieFiles | Many ready-made animations; designer-made motion plays exactly | Needs authoring tools; each file's licence varies; file size | `package.json` |
| **D. Rive** | Interactive animation with its own editor and runtime | Rich characters and state machines (for example a host or suspect that reacts) | A new editor to learn; larger runtime; ties art to one tool | `package.json` |

**Recommendation: A for slice 1.** It needs no new dependency, keeps within D-139 decision 8 for motion, and is cheap to replace later (D-127). The moment format names beats by kind, not by library, so a later move to B, C or D changes the player code, not the moments. Revisit at slice 3 if character animation is wanted.

Audio follows the same logic: the browser's own audio element and Web Audio first, no library. **Adding any library is an `AGENTS.md` hard rule (new dependency) and needs your explicit yes.**

## How a phase finds its moment (Q3, founder decides)

| Option | How | For | Against |
| --- | --- | --- | --- |
| **A. Nightcap binding file** | `nightcap/staging/bindings/<arc-id>.json` maps a beat ID and phase position to a moment ID; the screen looks it up | No engine change. Cheap to undo | The binding breaks silently if a beat is renamed or a phase is inserted; the checker must catch it |
| **B. One opaque engine field** | Add an optional `sequence_ref` string to the arc file's phase (or to `PresentationHints`), passed through untouched in `phase_changed` and the room view | The arc file names its staging in one place, as D-070 intended; any game can use it | Changes the arc schema and the event payload across `engine/arc`, `engine/events` and `engine/session`: a cross-module hard rule |

**Recommendation: A for slice 1, B at slice 2** once a second moment proves the format. Both keep the engine ignorant of what the reference means.

---

# Engine changes

- **Slice 1:** add the phase's start time (or authored length) to the room view, so a reloaded TV can find its place. That touches `engine/session/phases.py` (`RoundView`, `round_view`) and the response model in `api/routers/rounds.py` and `api/routers/room.py`. One engine submodule plus the API. No database change: the deadline and the authored seconds are already known to the engine.
- **Slice 2, if Q3 picks B:** one optional opaque string on the arc phase, passed through to `phase_changed` and the room view. Cross-module. Also give Truth lines from the case `closing` the hints of an optional authored default, so the Truth can be staged (`engine/session/phases.py:579-584`).
- **Never:** Nightcap names, asset paths that only Nightcap understands, or any logic that picks a moment.

---

# Slice plan

| Slice | What you see | Engine | New dependency | Hard rules |
| --- | --- | --- | --- | --- |
| **1. One staged moment** | The case 1a opening scene (Q1) plays on the TV as a sequence: image or placeholder, ambience, the host lines landing on beats, a held pause, a dim. Clock hidden. Phones show Eyes up. Reload resumes in place. `moment preview --reload`, `check` and `add-asset` work | Start time in the room view | None (option A) | API response change; founder approves the plan |
| 2. Every story phase in case 1a | Each scene and bridge in case 1a has a moment, plus the Truth | Optional opaque reference (Q3 B), Truth hints | None | Cross-module, arc schema |
| 3. Voice and the catch | Recorded host voice on key lines; the interrogation catch moment that D-090 requires | None expected | Possibly Lottie or Rive (Q2) | New dependency if chosen |
| 4. Generative elements | Refrain slots filled by the engine; optional text-to-speech through the router | Narrator and routing | None expected | Prompts and routing, cost approval |

**Recommended first slice: slice 1**, on the case 1a opening scene, with whatever assets you pick from free packs, and placeholders where none fit yet. It is the smallest change that makes one moment feel staged and proves the format, the player, reconnect and the toolkit loop together.

---

# In Scope

- The moment format, its checker, and its placeholder rules.
- The TV player for moments, the phone companion, sound unlock, pause, skip, reconnect.
- Toolkit verbs for moments: list, preview (with `--reload`, `--at`, `--no-assets`), check, add-asset.
- Asset provenance and licence records for moments.
- The one engine addition for slice 1 (start time in the room view).

# Out of Scope

- How case 1a flows, which rounds exist, and what the story says (the AW-390 design session).
- Writing or choosing the art, sound and lines themselves (founder creative work, AW-390).
- Staging mini-games (AW-389) and the accused reveal (owned by spec 0095 and D-135), though both can reuse the player later.
- Generative images during play; AI voice; AI-filled lines (slice 4, separate approval).
- Cleaning Couch Race hint names out of `engine/scoring/events.py` (a separate task if wanted).
- Deploying anything. Deploy workflows are disabled (#554).

---

# Human Collaboration Contract

**Interaction profiles:** Decision interview (Q1 to Q8 and approval). Creative collaboration (which assets, which moment, how it should feel). Independent execution (slice 1 build after its plan is approved). Facilitated live operation (the TV check).

**Classification rationale:** the format, player, reconnect and toolkit are engineering with testable results. Whether a moment feels staged, and which art and sound to use, depends on your taste and can only be judged on your TV.

**Required founder inputs:**
- Answers to Q1 to Q8 (each has a recommendation; "agree" is a valid answer).
- Approval of this spec, separately from approval of slice 1's plan.
- The assets for the first moment, or a yes to placeholders for now.
- Your verdict on the TV.

**Phase gates:**
1. Approve this spec (AW-393).
2. Approve slice 1's plan (API response change; no new dependency if Q2 is A).
3. Pick or approve the first moment's assets, with source and licence.
4. TV check on your TV and two phones.
5. Each later slice: its own plan approval; slice 2 and 4 carry hard rules.

**Review package:** this file. Read the sections named under "What you are reviewing".

**Approval evidence:** none yet.

**Owner actions:** none beyond "Your steps".

## Your steps

1. Open the pull request for this spec (the link is on issue AW-393 and on #570).
2. Click **Files changed**, then the file name `docs/specs/0098-staged-story-moments.md`, then the **...** menu on the file header and choose **View file** to read it formatted.
3. Read "Plain-language goal", "The boundary", "A moment, written down" and "Slice plan". About fifteen minutes.
4. Look at the example moment under "The format". Ask yourself: could you write or change one of these, or ask an AI to? Say if not.
5. Answer Q1 to Q8 at the end. Reply on the AW-393 issue, for example "Q1 agree, Q2 A, Q3 agree, Q4 agree, Q5 agree, Q6 agree, Q7 agree, Q8 agree".
6. Reply "approve 0098" on the same issue, or say what to change. Approving the spec does not approve any code; slice 1's plan comes to you next.

---

# Acceptance Criteria

## Checked by a person on a TV (slice 1)

- [ ] On the founder's TV, starting case 1a with `python scripts/arcwright.py start` and pressing "Turn on sound", the bound opening scene plays as a sequence: the image (or placeholder) appears, sound plays, each host line lands at its authored time, the pause holds, and the final frame stays until the phase ends.
- [ ] No countdown clock is visible on the TV while the moment plays.
- [ ] With every asset file removed, the same moment plays with placeholders and silence, in the same timing, with no error on screen.
- [ ] Reloading the TV page halfway through resumes within 1 second of the right point, not from the start.
- [ ] Pausing from a phone freezes picture and sound; resuming continues from the same point.
- [ ] The host's "move on" ends the moment and the phase.
- [ ] Two phones show the Eyes up companion; no phone plays sound.
- [ ] With the browser's reduced-motion setting on, the moment uses crossfades and keeps every pause.
- [ ] `arcwright moment preview <id> --reload` replays the moment within 5 seconds of saving a change to its file.
- [ ] The founder says in his own words that the moment feels staged, or names what is missing (recorded on AW-393 or the slice 1 issue).

## Automated

- [ ] TypeScript: the moment loader rejects a malformed file and names the problem; the scheduler gives each beat's time from the phase start; seeking to any time yields the right image, lines and audio offset; placeholders replace missing assets; reduced motion keeps every pause's duration; blocked audio does not stop the timeline; pause and resume keep position.
- [ ] Python: `moment check` fails on a missing licence, an unknown line index, a moment longer than its phase, and an oversized asset; `add-asset` refuses vague source or licence; `preview --check` builds without serving.
- [ ] Python: the room view returns the phase start time (or length); its test uses a non-Nightcap fixture arc.
- [ ] `python scripts/checks/provider_leak_check.py` passes; a search of the `engine/` diff finds no Nightcap name, asset path or genre word.
- [ ] `pytest engine/tests/`, `python -m ruff check engine api`, the dashboard `npm run typecheck`, `npm test` and `npm run build` pass.

---

# Test Plan

- **Unit (TypeScript, Node's test runner, no browser):** loader, scheduler, seek, placeholder substitution, reduced-motion timing, audio-blocked path, pause and resume.
- **Unit (Python):** moment checker and `add-asset`; the room view field.
- **Integration:** `moment preview --check` with a fixture moment that has no assets; a headless game reaches the opening scene and the room view carries the start time.
- **Manual:** the TV acceptance list above, on the founder's TV and two phones, captured at TV and phone sizes by the build session first (working model, "Visual changes").

---

# Risks and Unknowns

**Risks:**
- **Sound blocked on the TV browser.** Consequence: a silent moment. Mitigation: the one-time button and a visible "sound off" mark; test on the actual TV early.
- **Asset licences.** A pack's terms may forbid redistribution in a public repository or commercial use. Consequence: assets must be removed later. Mitigation: `moment check` requires a licence per file; prefer public-domain style licences.
- **Repository size.** Audio and images grow the repository. Mitigation: per-asset size limit; decide later whether assets move to storage outside git.
- **Binding drift (Q3 A).** Renaming a beat breaks a binding silently. Mitigation: `moment check` validates every binding against the arc.
- **Moment cut short by ready.** Quick taps end the phase mid-moment. Mitigation: show "I'm ready" after the last line beat.
- **D-139 decision 8.** It says no new look, motion or sound library for session 1. Images and sound files are a new look and sound even without a library (Q1 confirms).
- **Couch Race hint names in the engine** (`engine/scoring/events.py`) show the boundary has slipped before. Not fixed here.

**Unknowns:**
- How the founder's TV browser handles sound, video and large images. Matters for slice 1's asset formats.
- Whether the AW-390 design session keeps the opening scene. If not, slice 1 binds to whichever moment it picks; the format does not change.

---

# Open Questions

- **Q1. Which moment is first?** Recommended: the case 1a opening scene, because every game starts there and it is the first impression. Alternatives: the Truth (biggest payoff, but its lines carry no hints today and the case engine conversion is still open), or the accused reveal.
- **Q2. Motion runtime?** A: CSS and Web Animations (recommended, no dependency). B: GSAP. C: Lottie. D: Rive. B to D are new dependencies and need your yes.
- **Q3. How does a phase find its moment?** A: a Nightcap binding file, no engine change (recommended for slice 1). B: one opaque reference field in the engine (recommended for slice 2; cross-module hard rule).
- **Q4. Where do the first assets come from?** Recommended: freely licensed packs you pick, recorded with source and licence; placeholders where nothing fits. Alternatives: AI-generated images with an approved budget and provider; commissioned art later.
- **Q5. What do phones show during a moment?** Recommended: Eyes up with "Watch the TV" and no sound. Alternatives: mirror the caption for accessibility; a vibration on stings.
- **Q6. Hide the TV clock during a moment?** Recommended: yes; the phase still ends on time. Alternative: keep it visible.
- **Q7. Recorded voice for host lines in slice 1?** Recommended: no; text first, recorded voice in slice 3. Alternatives: you record a few lines yourself; text-to-speech (generative, needs routing, cost and prompt approval).
- **Q8. Skipping?** Recommended: the host's existing "move on" ends the moment and the phase. Alternative: a separate "skip the show, keep the phase" control, which needs a new route and event.
- **Also confirm:** that staged moments may use new images and sound files despite D-139 decision 8 for session 1.

---

# Changelog

- 2026-12-01: Draft written for AW-393 after the case 1a playtest (#570). Not approved.
