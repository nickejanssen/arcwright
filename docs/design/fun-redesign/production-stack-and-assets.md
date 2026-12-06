---
id: engineeringpractice.design.fun-redesign.production-stack-and-assets
namespace: engineering-practice
title: "Production Stack and Assets for Case 1a (AW-390 Research)"
owner: Nico Janssen
status: draft
review_by: "2027-02-28"
sensitivity: internal
source: authored
x-scope-evidence: none
tags: []
supersedes: []
---

# Production Stack and Assets for Case 1a (AW-390 Research)

> **Research input (1 Dec 2026).** Art path is a trial per D-176; spending is deferred per D-174. Licences were checked on 1 Dec 2026; re-verify before buying anything.

> Version: v0.1 (research input, not a decision)
> Written: 2026-12-01
> Canonical path: `docs/design/fun-redesign/production-stack-and-assets.md`
> Task: AW-390 (issue #570)
> Nothing here is approved. No tool was installed, no account created, nothing downloaded and no money spent. Every new dependency, spend and secret needs the founder's explicit approval.

## Labels used

- **Verified (date):** read on the vendor or licence page on 2026-12-01 through the research tools.
- **Secondary:** from a blog, forum or aggregator. Treat as a lead and re-check before relying on it.
- **Inferred:** my reasoning from the facts above it.
- **Memory:** from my own prior knowledge, not checked today.

Prices are in US dollars and dated 2026-12-01 unless stated. Licence text changes; the licence in force on the day an asset is downloaded is the one that counts, so the toolkit's asset record (spec 0097, ADR 0029) must capture source URL, licence name, author and download date for every file.

## 1. The short answer

1. The founder's instinct is right. Free packs are the fastest way to get real files into the game, and they cost nothing. The catch is style: free packs come in many styles, and a game stitched from five styles looks worse than one with a plain, consistent look.
2. The "AI slop" feeling most likely comes from three things I can fix with code and writing (generic layout, generic type, flat motion) and two I cannot fix with code (no original art, no real voice or music). Inferred.
3. Best value for case 1a: spend effort on **staging** (timing, camera moves, light, type, sound cues) and a **small, consistent set of hand-picked or commissioned assets**, not on a large art library. A noir style helps here: dark frames, strong silhouettes, type and light carry a scene, so you need fewer illustrations. Inferred.
4. A game engine for the TV (Godot and similar) is not worth switching to for case 1a. The web screens can do the job with one motion library. Detail in section 4.

## 2. Candid limits of Claude Code and Codex

Both tools write code and text. Neither sees or hears the result the way a player does. Inferred from how the tools work, and from the 1 December playtest.

| Work | Can they do it well? | Notes |
| --- | --- | --- |
| Layout, spacing, responsive screens, accessibility | Yes | Strong when given a clear design system. The existing spec 0069 tokens are a good base. |
| CSS and SVG motion, code-driven animation (GSAP, Motion, canvas) | Yes, with review | Good at the mechanics: timelines, easing, sequencing. Weak at judging whether it feels good. A human must watch it on the real TV. |
| Wiring assets, timers, sound cues, preloading, fallbacks | Yes | This is plumbing and they are good at it. |
| Writing host and story lines to a line library | Yes, with a human editor | Fast first drafts. The "AI voice" tics are the failure; the founder's approval pass and the line libraries are the defence. |
| Procedural art: SVG shapes, patterns, silhouettes, noise textures, light and shadow effects, title cards | Partly | Can produce clean geometric noir (venetian blind shadows, rain, grain, vignette). Cannot produce expressive original illustration. |
| Original illustration, character portraits, painted backgrounds | No (not reliably) | Code tools do not draw. Image models can, but with consistency and ownership problems (section 6). |
| Consistent character art across many poses and expressions | No | The hardest problem for AI images. A human illustrator or a rigged, shared character set solves it. |
| Voice acting for the host and suspects | No | Text-to-speech services exist (section 6), but tuning delivery needs a human ear and the founder's taste. |
| Music and a sound identity | No | Can wire music in. Cannot compose something you would pay for. Libraries or a composer do this. |
| Judging feel: pacing, whether a reveal lands, how loud, how readable from the sofa | No | Needs the founder or players on the real TV. Build it so it is cheap to change and watch it live. |

What this means: Claude and Codex can build the stage and the plumbing. The founder, a library, or a hired person supplies the pieces that need taste, a voice or a hand.

## 3. Free and open assets

Rule for everything below: only take files with a clear licence on the file's own page, log each one in the toolkit asset record, and never take a file whose licence is non-commercial, share-alike or unclear.

### 3.1 Summary table

| Source | What | Licence (verified 2026-12-01 unless noted) | Attribution | Fit with noir direction | Risk |
| --- | --- | --- | --- | --- | --- |
| [Kenney](https://kenney.nl/support) | 2D and 3D game art, UI kits, icons, audio | CC0, commercial use allowed | Not required | Low to medium. Clean "game-y" style, bright and generic. Good for UI sounds, icons, prototypes. Not noir. | Very recognisable look, can read as "asset pack" |
| [Quaternius](https://quaternius.com/faq.html) | Low-poly 3D characters, props, environments, animations | Each kit is CC0 or the QAL licence; both allow commercial use, no attribution, QAL bans direct resale | Not required | Low. Stylised low-poly cartoon. Does not match the cinematic brief. | Needs 3D rendering; style mismatch |
| [Poly Haven](https://polyhaven.com/license) | HDRIs (lighting images), textures, 3D models | CC0 | Not required (they ask you to say they are free, a request not a condition) | Medium for textures and light. Photoreal; good for backgrounds and grain. | 3D focus, heavy files |
| [OpenGameArt](https://opengameart.org/content/faq) | Mixed 2D, 3D, audio, music from many authors | Mixed: CC0, CC-BY, CC-BY-SA, GPL and others. Secondary reading: for a closed commercial game take only CC0, or CC-BY / OGA-BY with credit; avoid CC-BY-SA and GPL | Required for anything except CC0 | Mixed, mostly retro and fantasy | **Unsafe licences sit beside safe ones.** Filter to CC0 first. Per-file checks needed. |
| itch.io CC0 packs | Huge range: portraits, backgrounds, UI, sounds | Set by each author; many are CC0 or "free for commercial use". Check each page (memory) | Varies | Some very good noir, pixel and ink packs exist. Hit and miss. | Per-asset licence, author may change terms, no central guarantee |
| [game-icons.net](https://game-icons.net/about.html) | 4,000+ single-colour SVG icons (magnifier, dagger, key, mask) | CC BY 3.0 | **Required**, "Icons made by {author}" | Good: single-colour glyphs recolour to any palette. Suit evidence and clue chips. | Credit screen needed. A few icons have other terms (memory); check per icon. |
| Google Fonts | Open-source typefaces | SIL Open Font Licence for almost all families (memory, not re-checked today) | Not required | High. Many noir display and serif faces exist. Typography is where a cheap project can look expensive. | Confirm each font's licence line; do not self-host variants with a changed name |
| [Freesound](https://freesound.org/help/faq/) | Sound effects and ambience, user uploaded | Per file: CC0 (free), CC-BY (credit, commercial ok), CC-BY-NC (**not allowed for a commercial game**) | CC-BY needs credit | Good for room tone, rain, footsteps, doors | Account needed to download; **CC-BY-NC is a trap**; quality varies |
| [Sonniss GDC bundles](https://sonniss.com/gameaudiogdc) | Professional sound libraries, yearly free bundles (2015 to 2024, tens of GB each; a 2026 bundle is at gdc.sonniss.com) | Royalty-free, commercial use, no attribution. May not resell or redistribute the sounds on their own. No AI/ML training use | Not required | High. Real professional recordings (impacts, ambience, foley, stingers). Best free sound source. | Huge downloads, needs sorting; do not republish the raw files in a public asset pack |
| [LottieFiles](https://lottiefiles.com/page/license) | Vector animations (loaders, icons, small effects) | LottieFiles Simple License: commercial use allowed, attribution encouraged not required; modified files stay under the same terms; cannot be used to build a competing service | Not required | Low to medium. Mostly bright UI motion. A few overlays (smoke, rain, sparks) could work. | Style is generic; read the licence per file, some creators publish under others |
| [Mixamo](https://community.adobe.com/t5/mixamo-discussions/mixamo-faq-licensing-royalties-ownership-eula-and-tos/td-p/13234775) | Rigged 3D humanoid characters and motion capture animations | Secondary (Adobe forum answers): free for commercial games when embedded in the product; not for resale as raw files; credit optional. Official terms page reported missing | Optional | Low for a 2D-first noir TV game. Generic characters. | **Unclear official terms**; Adobe account needed; 3D pipeline we do not have |

### 3.2 Notes on fit

- **Noir needs few things done well, not many things done adequately.** The brief asks for dark stage, warm light, strong frames and type that carries (art direction sections 1 and 6). Free packs rarely deliver that look. Plan to use packs for **sound, icons, textures and fonts**, and be slower to use them for **characters and key art**.
- **Free character packs are the weakest part of the idea.** Free sets are typically one style, a few poses, no expressions for a murder-mystery cast. Inferred. A suspect gallery of eight distinct faces in one style is hard to get free and consistent. Options are in section 6.
- **Pair packs with processing.** Code can unify mismatched assets: a single colour grade, grain, a duotone, a vignette and a shared shadow turn a mixed bag into one look. This is cheap and plays to what Claude and Codex do well. Inferred.

### 3.3 Licences to flag as unsafe or risky for a commercial game

- **CC-BY-NC** (any "non-commercial" tag, common on Freesound and itch.io): not allowed. Verified for Freesound.
- **CC-BY-SA and GPL / LGPL art** (common on OpenGameArt): share-alike or copyleft terms may force the derived work to carry the same licence. Secondary. Avoid.
- **"Free for personal use" or "free with credit, not for games"** on random sites: avoid.
- **Assets ripped from games, films or other licensed material, or packs that include fan art of brands:** avoid. Never use anything that resembles a named commercial murder-trivia game (AW-390 rule).
- **CC-BY (not NC):** allowed, but credits must show somewhere players can reach. Needs a credits screen and a record of authors.
- **Terms that can change:** Mixamo, itch.io packs and Kenney can change later. The asset record and a saved copy of the licence page at download time are the defence.

## 4. Staging and motion runtimes for the TV

The goal (D-070): a narrative moment is a short staged sequence of image, sound, text and timing, driven by a content event with presentation hints (`voice_hint`, `animation_hint`, `lighting_hint`, `pause_before_ms`). The engine emits the event; the TV screen performs it. No staging code goes in `engine/` (architecture principle 1).

Current state: the dashboard has React 18, Vite, TypeScript and no motion library (`dashboard/package.json`, verified). Spec 0069 defines `seq-*` sequences in the web layer. Architecture section 2.11.2 lists Rive, PixiJS, Phaser and Howler as candidates.

### 4.1 Options compared

| Tool | What it is | Licence and cost | Fit for case 1a | Verdict |
| --- | --- | --- | --- | --- |
| **GSAP** | Timeline animation for the DOM, SVG and canvas. Sequencing, easing, scroll and text splitting | Free for commercial use, including the former paid plugins (SplitText, MorphSVG). Restriction: cannot be used in a visual animation builder that competes with Webflow ([licence](https://gsap.com/community/standard-license/), verified 2026-12-01). Licence is vendor-controlled and revocable (memory of past change) | Excellent. Timelines map straight to "pause, fade, line, sting". Claude and Codex know it well | **Recommended core.** A new dependency: needs approval. |
| **Motion** (motion.dev, formerly Framer Motion) | React-first animation library | MIT (memory, not re-checked) | Good for React component transitions. Less suited to long multi-step sequences than GSAP | Alternative if the founder prefers React-native style. Pick one, not both. |
| **CSS and the Web Animations API** | Built into the browser | Free, no dependency | Fine for fades, slow zooms, grain, light sweeps. Sequencing gets unwieldy | **Use first**, add GSAP only for sequencing. Costs nothing. |
| **Lottie** (via lottie-web or dotLottie) | Plays After Effects style vector animations | Player MIT (memory); files carry their own licence (see 3.1) | Good for pre-made overlays (rain, smoke, a stamp). Needs someone to author in After Effects, or free files | Optional, for one-off overlays. |
| **Rive** | Interactive vector animation with a state machine and an editor | Runtimes MIT. Free plan with a splash screen on exports; Cadet $9 per seat per month removes it ([pricing](https://rive.app/pricing), verified 2026-12-01) | Strong for a reusable character or UI that reacts to game state (host Vesper's face, a stamp, a dial). Needs someone to animate in the Rive editor | **Best later bet** if a persistent animated host or suspect is wanted. Needs an artist; code alone does not create the animation. |
| **PixiJS** | 2D WebGL renderer | MIT (memory, listed in 2.11.2) | Good if screens need particles, many sprites or shaders (rain, smoke, light cones). Overkill for text and portraits | Add only if CSS and GSAP cannot hit the look. |
| **Phaser** | Full 2D game framework | MIT (memory, listed in 2.11.2) | Heavier than needed. Duplicates what React already does for layout | Not needed for the TV stage. Possible for a special mini-game. |
| **Spine** | Skeletal 2D character animation, industry standard | Paid editor: Essential $69, Professional about $369 to $379 (secondary, sources differ; check [the page](https://esotericsoftware.com/spine-purchase)); Enterprise licence above $500,000 revenue; runtimes need a licensed editor | Excellent for expressive 2D characters if we had artwork to rig. It does not create art. | Not for case 1a. Revisit with a hired illustrator. |
| **Theatre.js** | Visual timeline editor for animation in JS, with a studio UI | Open source (Apache 2.0 or MIT, memory) | Interesting: the founder could scrub timelines and tune timing himself, without code | Worth a short trial **if** founder wants hands-on timing control. Unverified maturity. |
| **Howler.js** | Web audio playback | MIT (listed in 2.11.2) | Needed for sound cues. Browser autoplay rules mean audio must start after a tap | Recommended with sound work. |

### 4.2 Should the TV surface be a game engine (Godot web export)?

Short answer: **no, not for case 1a.** Inferred, with these checks:

- Godot 4 web exports now default to single-threaded and are reported to work on desktop and mobile browsers, but they render through WebGL 2 only, with no Forward+ or Mobile renderer, and the threadless audio path lacks audio effects such as reverb. C# projects cannot export to the web. Secondary (Godot docs and forum threads read through search 2026-12-01; the docs disagree across versions on iOS support). The TV may be a smart TV browser or a cast tab, and web-export problems on such devices are likely (inferred; test before betting).
- A Godot build is a large download (memory) and lives in a canvas. Text, accessibility, layout and the SDK connection all become custom work. Our SDK, phone screens and events are TypeScript and web.
- A game engine does buy real things: a proper animation editor, particles, cameras, shaders, audio buses, and artist-friendly tools. If the game later needs heavy real-time visuals or a console release, a native engine becomes sensible (architecture 2.11.2 already says Godot is for a second game or later).
- The staging approach in this document keeps that door open: screens only consume events, so the TV surface can be swapped for a game-engine client later without touching `engine/`.

Decision for the founder: stay on web screens for case 1a, and revisit an engine only if the first staged version proves the web cannot reach the bar. (Cheap to change; matches D-127.)

### 4.3 Proposed shape of the stage (inferred, for the spec writer)

- One **sequence player** in the TV screen that reads a content event and a small "staging recipe" file (data, not code): background layer, light, text lines with timing, sound cue ids, hold times. Authored and generated content both fill the recipe.
- Recipes live with the game content (not `engine/`), so the toolkit can preview them like mini-games (spec 0097 M2 preview).
- Reduced motion and no-sound fall back to the held-frame text pass already required by the art direction (motion is meaning; the pauses survive).
- First test on the real TV before building more recipes.

## 5. Paid and AI options

### 5.1 AI image tools

| Tool | Cost (secondary unless noted, 2026-12-01) | Commercial and ownership | Fit | Risks |
| --- | --- | --- | --- | --- |
| Midjourney | Basic $10, Standard $30, Pro $60, Mega $120 a month, 20% off yearly; secondary reading of Midjourney's own plans page dated October 2026 | Paid plans carry commercial rights; a company over $1m a year must use Pro or Mega; trial images not covered (secondary) | Strong look and mood, good for **noir key art and backgrounds** | **Character consistency is weak** across many images; no API; terms and ownership wording need reading in full |
| Adobe Firefly | Tiers disputed across sources; enterprise tiers carry IP indemnification for eligible non-beta features ([Adobe](https://helpx.adobe.com/legal/product-descriptions/adobe-firefly.html), secondary summary) | Trained on licensed or public-domain material; designed for commercial use | Safer legally; style is cleaner and less cinematic | Indemnity is for eligible enterprise plans only. Price not confirmed. |
| Open models (Flux, Stable Diffusion) run locally or through an API | Variable (memory); no new price checked today | Licences differ per model: some are non-commercial or restricted. Must read each | Control over style via custom training; consistency tools exist | Needs a GPU or paid API, setup time, and a **secrets and spend decision** under the repo rules |

**Ownership law (verified-secondary):** The US Copyright Office's January 2025 report says material generated from prompts alone is not protected by copyright, while a human's own edits, selection and arrangement can be ([Skadden](https://skadden.com/insights/publications/2025/02/copyright-office-publishes-report), [Jones Day](https://www.jonesday.com/en/insights/2025/02/copyrightability-of-ai-outputs-us-copyright-office-analyzes-human-authorship-requirement)). Practical meaning: **pure AI art may be copyable by anyone**, so it is a weak base for a brand character like Vesper. Use AI art for backgrounds and mood, and have a human own the signature character art. This is information, not legal advice.

**Worth knowing:** AI-image consistency is the biggest practical limit. Eight suspects, each with three or four expressions, in one style, is exactly where AI image tools fall over (inferred). It is also what a freelancer does well.

### 5.2 AI voice for host and narrator

| Tool | Cost (verified 2026-12-01 for ElevenLabs; others from 2.11.2 notes) | Terms | Fit |
| --- | --- | --- | --- |
| [ElevenLabs](https://elevenlabs.io/pricing) | Free 10k credits a month (**no commercial licence**); Starter $6, Creator $22, Pro $99, Scale $299 a month; a character is about one credit on standard models, so roughly $0.17 to $0.20 per 1,000 characters, half that on Flash or Turbo (derived by the fetch tool, not stated by the vendor) | Commercial licence from Starter | Best quality in this group for a character like Vesper; range of emotion and a voice-design feature |
| Inworld | Pay as you go, about 70 free minutes (2.11.2, verified 2026-11-14) | Check before use | Built for game characters; worth a listening test |
| Kokoro (self-hosted) | Free, Apache-2.0 (2.11.2, verified 2026-11-14) | Own the output | Decent but flatter; no custom character voice. Good for placeholder or non-host lines |

Key risks: a voice is a brand asset and a legal one. Use a stock voice from the service licence or a **consented, contracted** voice, never a clone of a real person or an actor imitation. Host delivery needs a human to direct emotion line by line. The router has no voice task yet (2.11) and adding one is an engineering decision for later. Latency matters: pre-render host lines that are authored, generate live only where the line is generative. Inferred.

### 5.3 Music and sound

- **Library subscriptions:** Epidemic Sound lists a Commercial plan, but its pricing page does not clearly cover use inside a game, and third-party prices conflict (about $10 to $50 a month, secondary). Artlist similar, around $25 a month on yearly billing (secondary). **Confirm in writing that in-game use is covered** before buying. ([Epidemic Sound](https://epidemicsound.com/our-plans))
- **AI music (Suno, Udio):** terms are moving. Suno grants commercial rights to songs made on paid plans, not to free-plan songs, and has changed terms after the Warner Music settlement; sources disagree on whether it is "ownership" or a licence; Sony is still in litigation; Udio's terms are in flux ([Music Business Worldwide](https://www.musicbusinessworldwide.com/warner-music-group-settles-with-suno/), secondary). **Not recommended as the base for a shipped game** until terms settle. Fine for private mood demos.
- **Free music:** OpenGameArt CC0 tracks and Freesound CC0 loops exist; quality is uneven. Few noir jazz or tension beds are good enough free (inferred).
- **Composer or sound designer:** the real answer for a signature sound. Cost ranges in 5.4.

### 5.4 Hiring a freelance illustrator or sound designer

- Illustrator hourly rates range from about $20 to $220 an hour, mid-level around $58 and senior about $103 (Fueler guide, secondary). A pricing guide lists game character design at $500 to $2,500 per character and a full game art package at $5,000 to $25,000 (secondary, same research). Marketplace averages are far lower (Fiverr, around $40 to $60 a job) but quality and consistency vary a lot (secondary).
- Sound design and music: I found no reliable 2026 rate card; this needs a direct quote (not verified).
- **Contract terms that matter:** a **work-for-hire or full assignment** of copyright; the right to modify; no use of the work to train AI by either side unless agreed; a statement that the artist did not use unlicensed AI output; delivery as layered files and rigged assets, not flattened images.
- **Style bible first.** Hand the illustrator the art direction, a mood board and a character sheet request. Pay for a paid test piece before committing to the set.

## 6. Recommendation: three budget tiers for case 1a

Case 1a scope (from issue #570): arrival to reveal on TV plus phones; the founder wants visible story, clear rounds, and no generic look. These tiers say what each buys. They are inputs for the founder, not decisions.

### Tier 0: Zero spend

- **Buy:** nothing. New dependency GSAP is free but still needs approval; without it, use CSS and the Web Animations API.
- **Art:** type-led noir. Fonts from Google Fonts, SVG icons from game-icons.net (credit shown), procedural light and grain, silhouettes drawn in SVG, title cards. CC0 textures from Poly Haven, CC0 pieces from Kenney and itch.io where the style fits. One colour grade over everything.
- **Sound:** Sonniss GDC bundles and Freesound CC0 for ambience, stings, UI sounds. Music from CC0 sources, kept sparse.
- **Voice:** browser or self-hosted text to speech (Kokoro) as placeholder, or text-only host lines on screen with strong timing. Vesper stays text-first.
- **Gets you:** a clear, consistent, moody stage and real sound. No custom characters or portraits. Suspects shown as silhouettes, initials, objects or hands, which is a legitimate noir device (inferred).
- **Cost of time:** the founder or a session curates and logs assets; this is real work.

### Tier 1: Small (roughly $50 to $300 one-off plus up to about $30 a month for a month or two; inferred from the rates above)

- Everything in Tier 0, plus:
- A **commissioned style test**: one illustrator paid for one key-art frame and one suspect portrait set (say 4 to 8 faces, one style). Use the 5.4 guide range as a planning figure, and expect the top of it for 8 consistent faces. Treat this figure as unverified until quotes arrive.
- **Midjourney Standard ($30 a month)** for one month of backgrounds and mood plates, then human finishing and the grade. No pure-AI image used as a signature character.
- **ElevenLabs Starter ($6 a month)** to audition host voices for Vesper; pre-render authored host lines.
- **Rive Cadet ($9 a month)** only if an animated element is commissioned.
- **Gets you:** a recognisable look with real faces and a host voice. This is the first tier where "AI slop" should stop being the first reaction, if the writing is also fixed.

### Tier 2: Serious (rough range $3,000 to $15,000 for case 1a only; inferred, needs quotes)

- Everything in Tier 1, plus:
- An **illustrator on a short retainer** for a style bible, full cast (all suspects, 3 to 5 expressions each), 4 to 6 backgrounds and key art, delivered as layered files so Rive or Spine can rig them.
- A **sound designer or composer** for a theme, three to five stingers and an ambience bed, with a work-for-hire contract.
- A **voice actor** for Vesper's authored lines, or a licensed ElevenLabs voice directed by a human.
- Rive or Spine rigged animation for Vesper and a few suspects, plus a Theatre.js-style timing tool if the founder wants to tune it himself.
- **Gets you:** something that can stand next to a polished commercial party game on the art axis. Most expensive and slowest; only worthwhile once fun is proven (AW-390 pacing and story fixes first).

### What I would sequence (inferred)

1. Fix pacing, story visibility and writing first. No amount of art saves a boring round.
2. Build one staged sequence (cold open) at Tier 0 and watch it on the real TV with the founder.
3. If it works but looks plain, buy the Tier 1 style test.
4. Commit to Tier 2 only after a second playtest shows the room has fun.

## 7. Decisions the founder must make

1. **Staging runtime:** CSS only, or approve one new dependency (recommend GSAP, free) for sequencing. Alternative: Motion.
2. **Art path:** stay type-and-silhouette (Tier 0), or fund a style test with a freelancer (Tier 1). I recommend asking for one quote before deciding.
3. **AI image use:** allowed only for backgrounds and mood plates with human finishing, or not at all? Recommendation: backgrounds only, never signature characters, given the copyright position in section 5.1.
4. **Vesper's voice:** text-first, a licensed stock voice, a contracted human voice actor, or a mix. Needs listening tests and a spend limit.
5. **Music:** CC0 and library beds now, or a composer later. Recommendation: library now, composer only for the final signature theme.
6. **Licence rule:** approve "CC0 and CC-BY only, with attribution tracked in the asset record, no NC, SA or GPL" as the written asset policy. I recommend yes.
7. **A credits screen** for CC-BY items (game-icons.net needs it). Yes or no?
8. **Game engine for the TV:** confirm "web for case 1a, revisit later".
9. **Budget cap:** a monthly and one-off limit, so agents know when to stop and ask. The existing rule is up to $50 a month when a free tool falls short (D-114); Tier 1 fits inside it, Tier 2 does not.
10. **Taste check:** who decides the final style? Recommendation: the founder picks from three small contact sheets, not from a spec.

## 8. What I could not check

- Licences marked memory: Google Fonts (OFL), Motion (MIT), Lottie player, PixiJS, Phaser, Theatre.js, itch.io per-pack terms, Flux and Stable Diffusion model terms.
- Official Spine pricing (sources disagree), Adobe Firefly plan prices, sound designer and composer rates, voice actor rates.
- Whether Epidemic Sound or Artlist plans cover use inside a shipped game.
- Whether Godot web builds run on the founder's TV browser or cast path. This needs a 30 minute test, not more reading.
- The setting and look of case 1a (I did not open case files, per the rules), so the noir fit scores are general to the art direction, not tuned to the case.

## 9. Sources

- Kenney: https://kenney.nl/support
- Quaternius FAQ: https://quaternius.com/faq.html
- Poly Haven licence: https://polyhaven.com/license
- OpenGameArt FAQ: https://opengameart.org/content/faq
- game-icons.net: https://game-icons.net/about.html
- Freesound FAQ: https://freesound.org/help/faq/
- Sonniss GDC audio: https://sonniss.com/gameaudiogdc
- LottieFiles licence: https://lottiefiles.com/page/license
- Mixamo (Adobe community FAQ): https://community.adobe.com/t5/mixamo-discussions/mixamo-faq-licensing-royalties-ownership-eula-and-tos/td-p/13234775
- GSAP licence: https://gsap.com/community/standard-license/
- Rive pricing: https://rive.app/pricing
- Spine purchase: https://esotericsoftware.com/spine-purchase
- Godot web export docs: https://docs.godotengine.org/en/stable/tutorials/export/exporting_for_web.html
- ElevenLabs pricing: https://elevenlabs.io/pricing
- Midjourney plans: https://docs.midjourney.com/docs/plans
- Adobe Firefly product description: https://helpx.adobe.com/legal/product-descriptions/adobe-firefly.html
- US Copyright Office AI report, summaries: https://skadden.com/insights/publications/2025/02/copyright-office-publishes-report and https://www.jonesday.com/en/insights/2025/02/copyrightability-of-ai-outputs-us-copyright-office-analyzes-human-authorship-requirement
- Suno and Warner: https://www.musicbusinessworldwide.com/warner-music-group-settles-with-suno/
- Epidemic Sound plans: https://epidemicsound.com/our-plans
- Illustration rates: https://fueler.io/blog/freelance-illustration-rates-character-vs-commercial
