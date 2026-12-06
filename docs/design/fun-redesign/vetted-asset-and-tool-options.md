---
id: engineeringpractice.design.fun-redesign.vetted-asset-and-tool-options
namespace: engineering-practice
title: "Vetted Asset and Tool Options for Case 1a (AW-390 Research, Part 2)"
owner: Nico Janssen
status: draft
review_by: "2027-02-28"
sensitivity: internal
source: authored
x-scope-evidence: none
tags: []
supersedes: []
---

# Vetted Asset and Tool Options for Case 1a (AW-390 Research, Part 2)

> **Research input (1 Dec 2026).** Art path is a trial per D-176; spending is deferred per D-174. Licences were checked on 1 Dec 2026; re-verify before buying anything.

> Version: v0.1 (research input for a discussion, not a decision)
> Written: 2026-12-01
> Canonical path: `docs/design/fun-redesign/vetted-asset-and-tool-options.md`
> Task: AW-390 (issue #570). Companion to [`production-stack-and-assets.md`](production-stack-and-assets.md), which this file deepens and corrects.
> Nothing here is approved. No account was created, nothing was installed, downloaded or bought. Every new dependency, spend, account and secret needs the founder's explicit approval (AGENTS.md hard rules; D-114 budget of free first, $50 a month ceiling).

## Labels used

- **Verified (checked 2026-12-01):** I read the vendor's own licence, pricing or product page today, through a web fetch. The URL is given next to the claim.
- **Secondary:** read today, but on a third-party page or a search summary, not the owner's page. Treat as a lead.
- **Inferred:** my reasoning from verified facts.
- **Unverified:** from memory, or the page would not load. Says why.
- **Could not verify:** I tried and failed. Says why.

A licence is the one in force on the day a file is downloaded. Every file taken from this list must go into the toolkit's asset record (spec 0097, ADR 0029) with source URL, licence name, author, download date, and a saved copy of the licence page. Prices are US dollars.

This is information, not legal advice.

## 1. The short answer

1. **The best-fitting, safest path for case 1a is still cheap**: self-hosted open fonts (OFL), a few CC0 or "free for commercial use, no AI" packs for backgrounds and textures, the Sonniss GDC bundles and Freesound CC0 for sound, Kevin MacLeod noir jazz under CC BY 4.0 with a credits screen, and CSS plus one small sequencing library for staging. Verified licences below.
2. **Characters are the gap.** No free pack found today gives eight consistent, painted, period suspects in one style. The art direction already plans for this: silhouettes on the TV cast rail, portraits optional (art direction section 5.5). A paid style test with one illustrator is the realistic way to get faces. Inferred.
3. **Voice has a standing rule against it in v1.** The host bible says Vesper "Never fires as text-to-speech in v1" and her future voice is "a real actor" (`docs/design/the-host.md` sections 7 and 9). D-090 makes the interrogation squirm a hard audiovisual quality gate and rules out "AI-slop TTS" there. Any voice option below therefore needs a founder decision that changes or confirms that rule. Section 4.
4. **A game engine for the TV is not worth it for case 1a.** The evidence is in section 7: TV browsers are Chromium 85 to 132 for 2022 to 2026 sets, which run plain web screens well; Godot web needs WebGL 2 and WebAssembly and ships 20 to 40 MB builds; nothing I found shows Godot or Unity web builds tested on Samsung or LG TV browsers.
5. **Three red flags found today** that the first research pass missed: Artlist does not cover games without an Enterprise plan; XTTS-v2 (Coqui) is non-commercial for model and output; FLUX.1 [dev] weights are non-commercial (its outputs are not). Several attractive itch.io packs are AI-made or limited to "visual novels only".

## 2. Which mood boards apply to case 1a

I did not open `nightcap/cases/` (rule). What the allowed docs say:

| Source | What it says | Meaning for assets |
| --- | --- | --- |
| `docs/design/session-1-variants/1a-agency-race.md` | 1a is "a dysfunctional private detective agency" racing to name the culprit; Battle of Wits quiz rounds, Search and Find with "one drawn scene", a final race into Last Call | Needs: agency framing look, a quiz and scoreboard stage, one illustrated search scene, a countdown, the reveal |
| `docs/roadmap/tasks/AW-319-*` | Agency framing is a wrapper on any setting; tone "comedic, but can still have depth" | The agency look must sit on top of the case's own wrapper, not replace it |
| `docs/design/nightcap-art-direction.md` section 2 | High Society launch skin is **Séance 1928**; Sci-Fi launch skin is **Orbital Gala 2087** | One of these two is the launch skin for any case |
| `docs/design/moodboards/seance-1928.md` | Gold on black, candlelight, Fraunces narrator face, oval brass cameo portraits, telegram and place-card phone cards, "settle, don't snap" motion | **Primary board for this research (inferred).** It is the only launch skin with a noir, period, warm-light look, which matches "noir" in the brief and the detective-agency framing |
| `docs/design/moodboards/neon-noir.md` | Rain, one warm light in a cold frame, ID-scan cast rail, Space Grotesk, jazz-noir bar references | **Secondary board.** Its rain, booth and jazz references serve any noir agency scene |
| Other ten boards | Manor Gothic, Riviera 1962, Big Top 1899, The Estate, Boardroom Severance, Influencer Retreat, Y2K Launch, Orbital Gala 2087, Colony Post, Sim Reunion | Not used for case 1a picks here |

**Open question for the founder (Q1, section 11):** confirm case 1's wrapper. If case 1 is Orbital Gala 2087, the art and font picks below change; motion, voice, sound engine and licence rules do not.

How the founder's fourteen inspirations (`docs/product/2026-11-15-reset-audit.md` section 3, AW-315) bear on assets. Only the ones that touch presentation are listed; the links are my inference:

| Inspiration | Lesson for assets and tools |
| --- | --- |
| Jackbox | Party energy comes from sound, a strong host voice and snappy timing more than from detailed art. Sound and staging options rank high below. Use as a bar to beat, never copy (AW-390 rule) |
| Mario Party | Big audible and visual swings at round ends: stings, a scoreboard reveal. Serves M4 and M7 |
| Dungeon Crawler Carl | The system as a showrunner with a voice: supports a voiced host, but the host bible's text-only v1 rule stands until the founder changes it (section 5) |
| It Takes Two, Split Fiction, Unravel 2 | One mechanic per scene, each with its own look: argues for a distinct look for Search and Find (M5) rather than a reused backdrop |
| Murdle | Clean type and diagram-like clarity carry a deduction game on little art: supports the type-led fallback |

Case 1a moments this file maps options to (from `1a-agency-race.md` and art direction section 3):

| Moment | Code name | What it needs |
| --- | --- | --- |
| M1 Join and lobby | `seq-join` | Room code card, title type, ambient bed |
| M2 Agency intro (the client, the rivalry) | cold open start | Host line staging, an office or street backdrop, a sting |
| M3 Body found | `seq-body` | Snap to dark, 2-second silence, single line, a hit sound |
| M4 Battle of Wits rounds | mini-game | Quiz stage, timer sound, correct and wrong stings, scoreboard |
| M5 Search and Find | mini-game | One drawn, detailed scene |
| M6 Suspect on stage | `seq-spotlight` | Cast rail silhouettes or portraits, light change |
| M7 Final race into Last Call | race plus countdown | Tension music, ticking, lock-in sound |
| M8 The Truth and recap | `seq-truth` | Cameo frames, the held final line, a closing theme |

## 3. Art

### 3.1 Characters and suspect portraits: free packs

None of these is a full answer; the best are a start for a style test or for a few named roles. "No AI" means the page carries itch.io's "No generative AI was used" tag.

| Pack (preview page) | What you get | Licence and duties (verified 2026-12-01 on the page) | Red flags | Mood board, moment |
| --- | --- | --- | --- | --- |
| [Noir Men Portraits, Free 2D Pack](https://gleolite.itch.io/noir-men-portraits-free-2d-pack) by gleolite | 9 male portraits, 1024 px PNG, transparent, consistent framing; some with bat, gun or cigarette | Free for personal and commercial use; credit appreciated ("Art by gleolite"); no resale or redistribution of raw files; No AI | Men only; cannot build a full cast; style not described on page | Neon Noir, Séance 1928 (painted read), M6 |
| [2D Noir Game Characters (4K, Layered PSD)](https://heyael.itch.io/2d-noir-game-characters-4k-layered-psd) by heyael (formerly devsdaddy) | 26+ stylised characters (soldiers, policemen, named heroes), layered 4K PSD, 77 MB | "Can be used absolutely free of charge without attribution"; tagged Royalty Free; No AI | Page does not say "commercial" in words and does not address redistribution: ask the author in writing before use. Cast is soldiers and police, not 1920s society | Neon Noir, M6 (extras only) |
| [Noir Chronicles, 2D vector detective novel pack](https://dumivid.itch.io/noir-chronicles-2d-vector-detective-novel-pack) by dumivid | Vector visual-novel pack, cartoon and dark-humour tags; free sample plus $0.66 and $1.94 tiers | **CC0 1.0**; author comment confirms commercial use for all tiers; No AI | Cartoon and colourful style may clash with "faces read painted" (Séance 1928 section 3) | Agency comedy tone, M2, M6 |
| [art pack: quill noir](https://damdan.itch.io/art-pack-quill-noir) by dan qui dam | Black ink noir character illustrations | **CC BY-NC 4.0** | **Not usable: non-commercial.** Listed so nobody picks it by mistake | |
| [Detective Portraits, Pixel Art Pack](https://gamespritehub.itch.io/detective-portraits-pixel-art-pack) by GameSpriteHub | 3 pixel portraits | Secondary (search snippet): royalty free, commercial allowed, no credit | Pixel art; does not fit "cinema first". Not fetched in full | Not a fit |

Inferred: free packs serve as **placeholders and extras**, not as the suspect cast. The cast rail can launch on silhouettes as the art direction already commits (section 5.5 point 4).

### 3.2 Characters and suspect portraits: the paid style-test path

Recommended shape (inferred, from art direction section 5.5 and the PR #577 file): pay one illustrator for one **style test**: Vesper's silhouette, one suspect portrait in an oval cameo with two expressions, and one key-art frame. Contract must give a full copyright assignment, the right to modify, layered files, and a statement that no generative AI was used.

| Who (public portfolio) | Why they fit | How to contact | Rates | Status |
| --- | --- | --- | --- | --- |
| **Katherine Taylor**, [1920's Art Deco style character design](https://www.artstation.com/artwork/XJ2Wza) on ArtStation | A published 1920s Art Deco character study; the page is marked NoAI | ArtStation profile message | Not published | Verified the page exists and its title (2026-12-01). Freelance availability not shown |
| **Helmi-Maria Sahi**, [Noir, Art Deco inspired, Game UI](https://helmi-maria.artstation.com/projects/y44Qm9) | Shipped UI for a small indie noir, Art Deco game; describes herself as character designer, concept artist and illustrator (search summary) | ArtStation profile | Not published | Verified the project page; role and availability secondary |
| **Mark Thomas**, represented by [Central Illustration Agency](https://centralillustration.com/news/mark-thomas) | Traditional "pastiche" painter of 1920s to 1960s styles; names pulp, detective and film noir as a favourite | Through the agency's contact page | Not published; agency work is typically the top of the market (inferred) | Verified (agency interview page) |
| **Francesco Francavilla** | Known for neo-pulp noir comics art with strong shadow and contrast | His own site, francescofrancavilla.com | Not published | **Could not verify**: his site failed a certificate check today. Style claims are secondary (Wikipedia, retailers). High-profile; likely above a $50 a month budget (inferred) |
| **RocketBrush Studio** (game art outsourcing) | Studio route: one contract, many artists, can scale to a full cast | hello@rocketbrush.com or the site form | Published market guide (August 2025): stylised 2D character $300 to $900 freelance, $1,000 to $2,500+ studio; hourly $30 to $100+ in North America, $15 to $60 in Eastern Europe ([guide](https://rocketbrush.com/blog/2d-character-art-prices-and-tips-to-cut-costs), verified) | Noir fit of its portfolio **not checked** |

Reference prices for planning (all secondary): Pixune's guide puts expression sheets at $100 to $1,000 and stylised 2D character design at $500 to $1,000 ([Pixune](https://pixune.com/blog/how-much-does-a-character-design-cost/), says these are market ranges, not its own rates). One itch.io artist post lists headshot $35, bust $55, full body $120 ([post](https://itch.io/post/13654134), closed thread). Inferred: a style test of one portrait with two expressions plus one silhouette lands roughly $150 to $1,000 depending on who; above D-114's monthly ceiling at the top end, so it needs a one-off spend decision.

### 3.3 Backgrounds and locations

| Pack | What | Licence (verified 2026-12-01) | Red flags | Board, moment |
| --- | --- | --- | --- | --- |
| [Art Deco + Noir 1930s Backgrounds](https://kaftkas-office-printer.itch.io/art-deco-backgrounds) by Franz Kafka's Office Printer | 5 scenes (theatre backstage, theatre gallery, street, **office**, court room), colour and black-and-white, 4096 x 3072 | "Free to use or modify in personal or commercial projects"; credit requested; No AI | **Source of images unclear.** A devlog is titled "Upscaling Found Images". If the originals are someone else's photos or film stills, the licence is not the author's to give. Do not use until the author confirms the originals are public domain | Séance 1928, Neon Noir. M2 (office), M5 candidate |
| [Night City Streets and Interiors Free Asset Pack](https://nyarlathotep198.itch.io/night-city-streets-and-interiors-free-asset-pack) by nyarlathotep198 | 40 digital paintings of a city at night (streets, alleys, bar, diner), 1920 x 1080, some animated | Commercial and non-commercial use and editing allowed; only resale prohibited; No AI | Tagged "Anime"; modern city, not 1920s | Neon Noir. M2, M4 backdrop |
| [Rainy Cobblestone City Pack](https://rachelchen.itch.io/rainy-cobblestone-city-pack-6-visual-novel-backgrounds) by rachelchen | 6 rainy street backgrounds | Commercial use only "in your visual novels"; other uses per author's terms | **Made "with the help of an AI-software"**; use limited to visual novels. Avoid | |
| [Poly Haven](https://polyhaven.com/license) HDRIs and textures | Photographic lighting and surfaces | **CC0**, no credit needed; the site bans scraping without permission | Photoreal; needs grading to sit in a painted look | Grade layers for any board |

Inferred: no free pack gives a 1920s detective-agency office in a painted style that matches Séance 1928. For M5 (Search and Find, one drawn scene) the founder will either commission one scene or accept a generated plate with human finishing (section 6).

### 3.4 UI kits

| Kit | What | Licence (verified 2026-12-01) | Red flags | Board |
| --- | --- | --- | --- | --- |
| [NEI's Art Deco UI Kit](https://newenglandinteractive.itch.io/neis-art-deco-ui-kit) by New England Interactive | Art Deco UI elements, 4.5 MB zip, pay what you want | "Completely free to use however you wish"; tagged Royalty Free; No AI | Contents and resolution not listed; check pixel versus vector before relying on it | Séance 1928 frames, buttons. M1, M4 |
| [Marble and Gold UI Kit](https://iuliana-u.itch.io/marble-and-gold-ui-kit) by Iuliana | 136 PNGs at 1920 x 1080: windows, frames, buttons, sliders; $7 minimum | **No licence stated on the page**; No AI | Ask the author for written terms before buying. Uses commercial fonts (Bellevue, Munchausen NF) that are not part of the kit | Séance 1928. M1, M4 |
| [Kenney UI Pack](https://kenney.nl/assets/ui-pack) | 430 generic UI pieces, updated June 2024 | **CC0** | Bright, generic "asset pack" look; art direction says retire SaaS look | Prototyping only |

Inferred: the art direction asks for card framings (place-card, telegram, calling card, oval cameo) authored as SVG (Séance 1928 section 11). Those are simple shapes Claude or Codex can draw in code, which avoids licence risk entirely. Buying a UI kit is optional.

### 3.5 Icons

| Set | Licence (verified 2026-12-01) | Duty | Fit |
| --- | --- | --- | --- |
| [game-icons.net](https://game-icons.net/about.html), about 4,180 single-colour SVG icons (magnifier, dagger, key, mask, revolver) | **CC BY 3.0** | Credit required, the site's form: "Icons made by {author}. Available on https://game-icons.net" | High: recolours to `--theme-glow` or `--accuse`; serves evidence chips and Battle of Wits categories (M4, M6) |
| [Kenney](https://kenney.nl/assets/ui-pack) icon sets | CC0 | None | Generic; prototyping |

### 3.6 Fonts: three pairings

All checked against the Google Fonts repository metadata today (`github.com/google/fonts`, `METADATA.pb` for each family). OFL means SIL Open Font Licence: free for commercial use, embedding and self-hosting; the font may not be sold on its own; a modified version must change its name. Apache 2.0 is also permissive. Art direction rule: fonts are **self-hosted**, never loaded from Google's servers; UI face is Inter; one display face per skin.

| Pairing | Display (narrator, Vesper) | Secondary (sparingly) | UI | Licences | Fits |
| --- | --- | --- | --- | --- | --- |
| **A. Séance as written** | **Fraunces** (Undercase Type, Phaedra Charles, Flavia Zimbardi) | **Poiret One** (Denis Masharov) or **Limelight** (Nicole Fally, Sorkin Type), deco, beat titles only | **Inter** (Rasmus Andersson) | All OFL | Séance 1928 section 5 names Fraunces and an "OFL deco face (Poiret-adjacent)". Lowest-risk choice because the board already chose it |
| **B. Agency case file** | **Bodoni Moda** (Owen Earl) | **Special Elite** (Astigmatic, typewriter) for case-file stamps, agency memos and phone dossier headers only | **Inter** | OFL; Special Elite is **Apache 2.0** | Detective-agency paperwork for M2 and the phone; high-contrast Didone reads "1920s money". Special Elite must never carry body text (TV 28 px floor, legibility) |
| **C. Chicago noir signage** | **Big Shoulders Display** (Patric King; a condensed face inspired by Chicago signage, memory) | **Courier Prime** (Alan Dague-Greene) for timers, exhibit labels | **Inter** | All OFL | Neon Noir and a Prohibition-city agency; condensed type is strong on the scoreboard and countdown (M4, M7) |

Also verified OFL today and useful as alternates: Space Grotesk (Neon Noir's named face), Playfair Display, Cormorant Garamond, Libre Baskerville, DM Serif Display, IBM Plex Mono, Josefin Sans. One free itch.io face found in the noir tag, [Depres Font](https://ggbot.itch.io/depres-font), says OFL in its title (not opened).

### 3.7 Textures and grain

| Option | Licence (verified 2026-12-01) | Use |
| --- | --- | --- |
| **Procedural grain in code** (SVG `feTurbulence` noise, CSS blend, vignette) | None needed: written by us | Film grain, smoke gradient, candle flicker (Séance 1928 sections 6 and 7). Inferred best option: zero licence risk, tiny, tunable |
| [ambientCG](https://docs.ambientcg.com/license/) materials (paper, wood, marble, terrazzo, brick) | **CC0 1.0**, raw files may ship in a game, credit optional | Aged paper for phone cards, walnut and marble for frames |
| [Poly Haven](https://polyhaven.com/license) textures | **CC0** | Same |
| Free film-grain video overlays (HolyGrain and others) | **Could not verify**: only a PremiumBeat blog summary found | Avoid; procedural grain does the job |

## 4. Motion and staging

Current state: `dashboard/package.json` has React 18.3, Vite 5.4, TypeScript 5.6 and no motion library (verified by reading the file). Any library below is a new dependency and needs founder approval (AGENTS.md hard rule).

Smart-TV evidence used in the table (verified 2026-12-01):

- **LG webOS** ([web engine table](https://webostv.developer.lge.com/develop/specifications/web-api-and-web-engine)): 2020 Chromium 68, 2021 Chromium 79, 2022 Chromium 87, 2023 Chromium 94, 2024 Chromium 108, 2025 Chromium 120, 2026 Chromium 132.
- **Samsung Tizen** ([web engine specifications](https://developer.samsung.com/smarttv/develop/specifications/web-engine-specifications.html)): 2018 M56, 2019 M63, 2020 M69, 2021 M76, 2022 M85, 2023 M94, 2024 M108, 2025 M120, 2026 M130. WebGL is listed as supported; WebGL 2 and WebAssembly support are not stated per year.
- **Web Animations API** ([caniuse](https://caniuse.com/web-animation)): full support from Chrome 84; partial from 36. So 2022 and newer TVs have full support; 2020 and 2021 sets partial.

Inferred: the TV may also be a laptop tab cast to a TV, which is a normal desktop Chrome. Either way, plain DOM, CSS and SVG are the safest; WebAssembly and WebGL 2 add risk on 2018 to 2021 sets.

### 4.1 Runtimes compared

| Tool | Licence (verified) | Cost | Size (verified) | TV risk (inferred from evidence above) | Authoring tool and cost | Can the founder edit it himself? |
| --- | --- | --- | --- | --- | --- | --- |
| **Plain CSS and Web Animations API** | Browser feature | Free | 0 KB | Lowest. Full WAAPI on 2022+ TVs; CSS transitions much older | Code | Only through a data file of timings (inferred design: the "staging recipe" in PR #577 section 4.3) |
| **GSAP 3.15.1** ([licence](https://gsap.com/community/standard-license/)) | Webflow "Standard no-charge" licence: free for commercial use including former paid plugins; banned only inside visual animation builders that compete with Webflow; Webflow may terminate for non-compliance and may change terms for future versions (older versions keep old terms) | Free | 26.8 kB gzip core ([bundlephobia](https://bundlephobia.com/package/gsap)) | Low: plain JavaScript on DOM and SVG (inferred) | Code; GSDevTools for scrubbing (memory, unverified) | Same as CSS: through a timing data file |
| **Motion 14.14** (motion.dev) ([licence](https://github.com/motiondivision/motion/blob/main/LICENSE.md)) | **MIT**, Motion B.V. | Free | 62.8 kB gzip whole package ([bundlephobia](https://bundlephobia.com/package/motion)); tree-shaking makes real use smaller (unverified) | Low; builds on WAAPI where it can (memory) | Code | Same |
| **Lottie: lottie-web 5.13** ([licence](https://github.com/airbnb/lottie-web/blob/master/LICENSE.md)) | **MIT** | Free | 75 kB gzip, no ES modules ([bundlephobia](https://bundlephobia.com/package/lottie-web)); last release May 2025 (npm) | Low to medium: SVG or canvas | Adobe After Effects plus Bodymovin (paid AE, memory) or LottieFiles Creator ([pricing](https://lottiefiles.com/pricing): Individual $9.99 a month on a sale, list $19.99) | Partly: can swap and recolour files in LottieFiles' editor (inferred) |
| **Lottie: dotlottie-web 0.83** ([repo](https://github.com/LottieFiles/dotlottie-web)) | **MIT** | Free | npm unpacked 7.3 MB; WASM renderer (ThorVG); gzip size not stated | Medium: needs WebAssembly; stated minimum Chrome 57, so Tizen 2018 (M56) fails (inferred) | Same | Same |
| **Rive** ([pricing](https://rive.app/pricing), [sizes](https://rive.app/docs/runtimes/runtime-sizes)) | Runtimes **MIT**, no royalties | Editor free, but free exports show a Rive splash screen; Cadet $9 a seat a month removes it | WASM brotli: canvas-lite 222 KB, canvas 567 KB, webgl2 648 KB | Medium: WebAssembly; canvas-lite drops text, layout, audio | Rive editor (browser), free or $9 | **Yes**: the Rive editor is a visual tool with timelines and state machines; a non-coder can tune timing and swap art (inferred from product type) |
| **PixiJS 8.23** ([repo](https://github.com/pixijs/pixijs)) | **MIT** | Free | 275.8 kB gzip full bundle ([bundlephobia](https://bundlephobia.com/package/pixi.js)) | Medium to high: WebGL or WebGPU renderer; WebGL 1 fallback not confirmed today | Code | No |
| **Spine** ([purchase](https://esotericsoftware.com/spine-purchase)) | Spine Runtimes licence: runtimes may be integrated only by an editor licence holder; existing products may keep shipping after expiry | Essential $69 (list $99), Professional $379 (list $449); companies over $500,000 revenue, **or funded by investment**, need Enterprise ($2,499 plus $379 a user a year) | Runtime for PixiJS 8, plus PixiJS | Same as PixiJS | Spine editor, paid | Yes for an animator; needs rigging skill |
| **Theatre.js 0.7.2** ([repo](https://github.com/theatre-js/theatre)) | Core **Apache 2.0** (ships); Studio editor **AGPL 3.0** (development only, not shipped) | Free | Core unpacked 903 KB (npm) | Low to medium | Theatre Studio (in-browser timeline) | **Yes in principle**: a visual timeline over the real page. **But** last npm release May 2024, and the repo says development moved to a private repo. Stale; adopt only with that risk accepted |
| **Phaser 4.2** ([repo](https://github.com/phaserjs/phaser)) | **MIT** | Free | About 345 KB gzip | Medium | Code | No |

### 4.2 Ready-made animation sources

| Source | Licence (verified 2026-12-01) | Red flags | Named items |
| --- | --- | --- | --- |
| **LottieFiles free animations** ([licence](https://lottiefiles.com/page/license)) | "Lottie Simple License": commercial use allowed; attribution encouraged not required; modifications and redistribution keep the same terms; may not scrape files to build a competing service; silent on AI training | Most files are bright UI motion; check the licence line on each file page | [Free rain animation](https://lottiefiles.com/free-animation/rain-PLmHJlHAza) by shrutimishra, Lottie Simple License, 87 KB dotLottie (verified). Category pages exist for [noir](https://lottiefiles.com/free-animations/noir) and [grain](https://lottiefiles.com/free-animations/grain) (7 files each, not reviewed one by one) |
| **Rive Community and Marketplace** ([overview](https://rive.app/docs/community/marketplace-overview)) | All shared files are **CC BY** (links CC BY 4.0) | **Attribution required** for every file used; credits screen needed | No noir file found today; files are mostly UI and examples (inferred from search) |

Inferred: for M3 (body found) and M8 (the Truth), the art direction's own vocabulary (snap to dark, held silence, light sweep, cameo frame re-lighting) is mostly light, opacity and timing. CSS or GSAP covers it without any ready-made animation file.

## 5. Voice for the host and narrator

**First, the standing rules.** The host bible (`docs/design/the-host.md` section 7) says Vesper never fires as text-to-speech in v1, and section 9 says her future voice is "a real actor". D-090 makes the interrogation catch and squirm a hard quality gate and calls out AI-slop TTS as failing it. D-070 promotes audio staging to directional scope. So: any TTS for Vesper changes a recorded design rule and needs a founder decision; narrator stings, room tone and non-Vesper lines are less constrained.

**Architecture rule.** Any voice generated **during a session** is a model call and must route through `config/routing_table.json` and `engine/routing/router.py` (AGENTS.md principle 8); no provider or model name may appear elsewhere in product code. **Pre-rendered lines** made once, ahead of play, are just audio files: they go in the asset record like any other asset, with the tool and voice used. Architecture 2.11 already recommends pre-rendering ("render the written lines to audio files once, ahead of play").

### 5.1 Hosted text-to-speech

| Service | Price (verified 2026-12-01) | Commercial terms (verified) | Named voices to audition | Notes |
| --- | --- | --- | --- | --- |
| **ElevenLabs** ([pricing](https://elevenlabs.io/pricing), [terms](https://elevenlabs.io/terms-of-use)) | Free 10k credits a month; Starter $6 (30k); Creator $22 (121k); Pro $99 (600k) | Free plan is **non-commercial only** (section 1(c)(i)); paid plans commercial; user keeps rights in output; ElevenLabs may train on your content unless you opt out in settings; Voice Library voices are under a separate addendum (not read) | Use Voice Design to make an original voice; no specific library voice vetted today | Expressive; strongest candidate for a directed performance (memory of quality, unverified today) |
| **OpenAI** ([pricing](https://developers.openai.com/api/docs/pricing), [TTS guide](https://developers.openai.com/api/docs/guides/text-to-speech)) | tts-1 $15 and tts-1-hd $30 per 1M characters; gpt-4o-mini-tts $0.60 per 1M text tokens in, $12 per 1M audio tokens out | Usage policies require "a clear disclosure to end users" that the voice is AI-generated (TTS guide) | **marin** and **cedar** (the guide recommends them for best quality); gpt-4o-mini-tts accepts tone and emotion instructions | Disclosure duty means a line in credits or on screen |
| **Google Cloud TTS** ([pricing](https://cloud.google.com/text-to-speech/pricing)) | Standard and WaveNet $4 per 1M characters (4M free a month); Neural2 $16 (1M free); Chirp 3 HD $30 (1M free); Studio $160; Gemini TTS models billed per token, preview prices rise on 1 January 2027 | Standard Google Cloud terms (not read today) | Chirp 3 HD voices (names not checked) | Large free tier; cheapest to audition |
| **Azure Speech** ([pricing](https://azure.microsoft.com/en-us/pricing/details/cognitive-services/speech-services/)) | Neural voices $15 per 1M characters; 0.5M free a month; HD prices not shown on the page | Not read today | Not checked | Custom Neural Voice exists for a contracted actor's voice (gated, memory) |
| **Cartesia** ([pricing](https://cartesia.ai/pricing)) | Free 20k credits (about 20k characters); Pro $5 a month (100k) with "Commercial use license"; Startup $49 | Free plan lists no commercial licence | Not checked | Built for low latency (live use) |

### 5.2 Open models (run on the founder's PC, no per-use cost)

| Model | Licence (verified 2026-12-01) | Commercial? | Named voices | Red flags |
| --- | --- | --- | --- | --- |
| **Kokoro-82M v1.0** ([model card](https://huggingface.co/hexgrad/Kokoro-82M), [voices](https://huggingface.co/hexgrad/Kokoro-82M/blob/main/VOICES.md)) | **Apache 2.0** weights; authors welcome commercial deployment; trained on permissive and public-domain audio plus some synthetic audio from closed providers | Yes | Highest graded: **af_heart** (A), **af_bella** (A minus); British **bf_emma** (B minus); best male voices only C plus | Limited emotional range (inferred from grades and model size); beware look-alike "kokoro" websites the card warns about |
| **Piper** ([old repo](https://github.com/rhasspy/piper), [new repo](https://github.com/OHF-Voice/piper1-gpl)) | Old repo MIT, **archived 6 October 2025**; development moved to piper1-gpl, which is **GPL 3.0**; each voice has its own licence (docs not read) | Code: GPL only matters if we ship Piper itself; voices: per voice, could not verify today | Not checked | **GPL** and per-voice licences; robotic for a character host (memory) |
| **XTTS-v2** (Coqui) ([licence](https://huggingface.co/coqui/XTTS-v2/raw/main/LICENSE.txt)) | Coqui Public Model License: "allows only non-commercial use of a machine learning model and its outputs" | **No** | | **Red flag.** Coqui has shut down (secondary); no route to a commercial licence |
| **Chatterbox** (Resemble AI) ([repo](https://github.com/resemble-ai/chatterbox)) | Code MIT; repo now an unmaintained archive; weights licence not stated on the page; every output carries an inaudible Perth watermark | **Could not verify** for weights | | Retired; points users to Resemble's paid service |

### 5.3 Recorded human voice

| Route | What I found | Status |
| --- | --- | --- |
| **Voices.com** ([client pricing](https://www.voices.com/client/pricing)) | Clients set their own budget on a job post; full payment held in escrow ("SurePay") until delivery. No platform fee or rate shown | Verified (escrow only) |
| **Voice123** | Pricing page returned "page not found"; posting a project is free (search result) | Could not verify |
| **GVAA Rate Guide** (the reference non-union rate card) | Gated behind a name and email form | Could not verify (did not sign up) |
| Typical non-union game rates | $200 to $350 an hour, 2 to 4 hour minimum, full buyout (Voicecrafters, undated); "$250 an hour, 2-hour minimum" quoted as an indie baseline | Secondary |
| Friends' recorded voices (AW-320) | Founder idea; no cloning; first to cut | Recorded in HANDOVER, 16 November |

Inferred cost: the host's 468 written lines (architecture 2.11.7) at maybe 2 to 4 studio hours is roughly $500 to $1,400 at the secondary rates above, a one-off spend above D-114's monthly ceiling. Must include a written licence for game use, the right to edit, and a **no AI training or cloning** clause both ways.

## 6. Music and sound

### 6.1 Libraries and their terms for a commercial game

| Library | Terms (checked 2026-12-01) | Game use? | Red flags |
| --- | --- | --- | --- |
| **Sonniss GDC bundles** ([page](https://sonniss.com/gameaudiogdc)) | Royalty-free, commercial, no attribution, unlimited projects; for "media production (games, film, TV, interactive)"; no resale or redistribution as sound effects; **AI/ML training strictly prohibited**. Bundles 2015 to 2024 (about 207 GB); no 2025 bundle; 2026 on its own page. No account required | Yes, verified | Huge downloads; sort locally; never publish raw files in a public pack |
| **Freesound** ([FAQ](https://freesound.org/help/faq/)) | Per file: CC0 (no credit), CC BY (credit: title, user, link, licence), CC BY-NC (no money use); old Sampling+ treated like NC | Yes for CC0 and CC BY | **CC BY-NC and Sampling+ are traps.** Use the CC0 filter |
| **Pixabay** ([licence summary](https://pixabay.com/service/license-summary/)) | Free, no attribution, modify allowed; no standalone redistribution; full Terms are binding | Not mentioned on the summary | Unverified risk from memory: Content ID claims on Pixabay music have been reported; check each track's page |
| **Uppbeat** ([Solo Professional licence](https://uppbeat.io/uppbeat-solo-professional-license), [pricing](https://uppbeat.io/pricing)) | Permitted media include "online games or applications" (clause 2.1.4); content may be used in **a single piece** of permitted material; uses published during the term survive cancellation; **no AI training**. Plans $6.99 to $34.99 a month; free plan 3 downloads for "your own channels" | Yes on paid licence (verified clause) | One licence per project; free plan unsuitable |
| **Epidemic Sound** ([plans](https://www.epidemicsound.com/our-plans/), [game development](https://www.epidemicsound.com/game-development/)) | Plans $9.99 to $39.99 a month (yearly billing), Business $30, Enterprise custom. The plans page says games generally; the game page says API music is cleared for commercial game releases "on a paid Scale or Enterprise plan" | Only on Scale or Enterprise (verified wording) | Standard creator plans are not shown to cover a shipped game. Get it in writing |
| **Artlist** ([help article](https://artlist.freshdesk.com/support/solutions/articles/43000659339-what-license-do-i-need-to-use-artlist-assets-in-my-game-)) | "If you are creating a game, then you need an Enterprise plan" | **No**, not on standard plans | **Red flag** for our use |
| **Incompetech / Kevin MacLeod** ([licences](https://incompetech.com/music/royalty-free/licenses/)) | Free under Creative Commons with credit; paid Standard Licence removes credit (price not shown); track pages give CC BY 4.0 attribution code | Yes with credit | Very widely used, so recognisable (inferred) |
| **Kenney Interface Sounds** ([page](https://kenney.nl/assets/interface-sounds)) | 100 UI sounds, **CC0** | Yes | Generic clicks; fine for phones |

### 6.2 Named tracks and packs that fit the noir mood

| # | Item | Licence and duty (verified 2026-12-01) | Board, moment |
| --- | --- | --- | --- |
| 1 | **"Night on the Docks"** (Sax, Trumpet and Piano versions), Kevin MacLeod; 2:54; "Think 1950's detective film" | CC BY 4.0, credit (catalogue read from incompetech's own `pieces.json`; licence wording read on a sibling track page) | Séance 1928, Neon Noir. M1 lobby bed, M8 recap |
| 2 | **"Bass Walker"**, Kevin MacLeod; 2:42; dark, mysterious walking bass, "Noir!" | Same | M6 suspect stage, M2 under the agency intro |
| 3 | **"Dances and Dames"**, Kevin MacLeod; 2:27; "film noir-like", album *Noire (Film Scoring Moods)* ([track page](https://incompetech.com/music/royalty-free/index.html?isrc=USUAN1100595&Search=Search)) | CC BY 4.0, credit (verified on the track page) | M4 Battle of Wits, M7 final race |
| 4 | **"Fast Talkin"**, Kevin MacLeod; 0:59; "Private detective from the 1940's" | Same as 1 | M4 round sting or loop |
| 5 | **"Spy Glass"**, Kevin MacLeod; 3:47; cool, timeless, grooving | Same as 1 | M5 Search and Find bed |
| 6 | [detective/noir/mystery/dark synth music pack](https://1144ghost.itch.io/detectivenoirdark-synth-music-pack) by 1144ghost, 5 tracks | Commercial use allowed; **credit "1144ghost on itch.io"**; No AI; redistribution not addressed | Neon Noir. M7 race tension |
| 7 | [Music_Themes: Dark_Mysteries](https://omzombie.itch.io/music-themes-dark-mysteries) by omzombie, 5 WAVs | No formal licence; author comment allows commercial use, asks no redistribution of raw files; No AI | Ask for written terms first. M3, M8 |
| 8 | [Rainy City Ambience SFX Pack](https://bobkingg.itch.io/rainy-city-ambience-sfx-pack) by bobkingg, 12 loops (rain beds, café window rain, neon buzz, wet footsteps, thunder) | **CC0** | Carries an "AI Assisted" disclosure (unclear which part). Neon Noir. M2, M6 |
| 9 | Freesound CC0 searches: [rain window, CC0 only](https://freesound.org/search/?q=rain+window&f=license%3A%22Creative+Commons+0%22) (670 results, e.g. "Rain_Hitting_Window_9" by SignatureSoundsOrg) and [typewriter, CC0 only](https://freesound.org/search/?q=typewriter&f=license%3A%22Creative+Commons+0%22) (280 results, e.g. "Typewriter snippet 01 stereo [loop]" by cabled_mess) | CC0 per filter; confirm on each file page | Agency office (M2), case-file stamps on phones |
| 10 | Pixabay: ["Noir Jazz Detective Midnight Mystery"](https://pixabay.com/music/crime-scene-noir-jazz-detective-midnight-mystery-587403/) by alex-morgan (2:23) and ["Gritty Noir (ASMR Noir Jazz)"](https://pixabay.com/music/crime-scene-gritty-noir-asmr-noir-jazz-520243/) by KonstantinPazuzuStudio (3:23) | Pixabay Content Licence (summary verified); not labelled AI on the search page | Check each page for AI labels and Content ID notes. M1, M8 |

Skipped: [MONOTONE](https://void1gaming.itch.io/monotone) by VOiD1 Gaming (No AI, good fit, but the licence is only inside a PDF in the download; not downloaded).

## 7. AI image generation (backgrounds and concept work only)

**Copyright position (verified 2026-12-01, primary source).** The US Copyright Office's [Copyright and AI, Part 2: Copyrightability](https://www.copyright.gov/ai/Copyright-and-Artificial-Intelligence-Part-2-Copyrightability-Report.pdf) (January 2025) concludes that copyright does not cover purely AI-generated material, that "prompts do not alone provide sufficient control" (executive summary), and that a human's perceptible expression, creative selection and arrangement, or creative modification of outputs can be protected. Meaning (inferred): AI images are a weak base for anything brand-defining (Vesper, the cast); acceptable for mood plates and backgrounds a human then finishes. Art direction section 5.5 already allows AI portraits only as private phone "file photos" behind a wrapper filter.

| Tool | Price (verified 2026-12-01) | Commercial terms and ownership (verified) | Indemnity | Style consistency | Red flags |
| --- | --- | --- | --- | --- | --- |
| **Midjourney** ([plans](https://docs.midjourney.com/hc/en-us/articles/27870484040333-Comparing-Midjourney-Plans), [terms, effective 27 May 2026](https://docs.midjourney.com/hc/en-us/articles/32083055291277-Terms-of-Service)) | Basic $10, Standard $30, Pro $60, Mega $120 a month (20% off yearly) | You own assets "to the fullest extent possible under applicable law"; companies over $1M revenue need Pro or Mega; images are **public and remixable by default** unless Stealth (Pro and Mega only) | **None for users; users indemnify Midjourney** | Style and character references exist (memory, not checked today) | Public by default would publish unreleased case art; no API |
| **Adobe Firefly** ([plans](https://www.adobe.com/products/firefly/plans.html)) | Standard $9.99 (2,000 credits); Pro $19.99 (4,000); Pro Plus $49.99 (10,000); promo prices end 6 December | Firefly-model outputs usable commercially; trained on licensed and public-domain content; partner models are your responsibility | **Only "eligible enterprise customers"** for select outputs | Style reference (memory) | Cleaner, less cinematic look (memory) |
| **Recraft** ([pricing](https://www.recraft.ai/pricing)) | Basic $10 (1,000 credits), Pro $16 (2,000), $6 and $9.60 yearly | **Free-plan images are owned by Recraft**, public, not for commercial use; paid: full ownership, private | Not stated | Custom styles; vector output via API | Free plan unusable for game art |
| **Scenario** ([pricing](https://www.scenario.com/pricing)) | Starter $15 (1,500 credits), Pro $45, Max $75 | Paid plans: full commercial licence, you own outputs; free plan personal and evaluation only | Not stated | **Custom model training from Pro ($45)**: built for game-asset consistency | Pro is near the $50 ceiling alone |
| **Leonardo** ([pricing](https://leonardo.ai/pricing/)) | Essential $12, Premium $30, Ultimate $60 a month | Paid: you keep ownership and can use commercially; **free: images public and Leonardo holds rights**, you get a non-exclusive licence | Not stated | Personal model training from Essential (10 a month) | Free plan public |
| **FLUX** (Black Forest Labs) ([dev licence](https://huggingface.co/black-forest-labs/FLUX.1-dev/blob/main/LICENSE.md), [schnell](https://huggingface.co/black-forest-labs/FLUX.1-schnell), [API pricing](https://bfl.ai/pricing)) | API: FLUX.2 [pro] $0.03 first megapixel; Kontext [pro] $0.04 an image; self-host licences by tier, prices not shown | **FLUX.1 [dev] model is non-commercial**, though its outputs may be used commercially (not to train competing models); **FLUX.1 [schnell] is Apache 2.0** | None stated | Kontext editing keeps a subject across edits (memory) | Running [dev] in a commercial product needs a paid licence |

Inferred: every option here is a spend and an account, so each needs founder approval; none is needed for case 1a if M5's one drawn scene is commissioned.

## 8. Should the TV surface be a game engine?

| Engine | Evidence (checked 2026-12-01) | Verdict for case 1a (inferred) |
| --- | --- | --- |
| **Godot 4 web export** ([docs](https://docs.godotengine.org/en/stable/tutorials/export/exporting_for_web.html)) | Needs WebAssembly and WebGL 2; only the Compatibility renderer; no WebGPU; C# projects cannot export to web; default audio mode lacks effects such as reverb; background tabs pause. Build size: a tiny test project 42 MB uncompressed, 8.7 MB zipped by default, 2.7 MB with a custom build and Brotli ([write-up](https://popcar.bearblog.dev/how-to-minify-godots-build-size/), secondary). **No evidence found** of Godot web on Tizen or webOS TV browsers | No. Text, layout, accessibility and the SDK link all become custom work in a canvas |
| **Unity Web** ([pricing update](https://unity.com/products/pricing-updates), [browser compatibility](https://docs.unity3d.com/Manual/webgl-browsercompatibility.html)) | Personal free up to $200,000 revenue and funding; runtime fee cancelled; splash optional in Unity 6. Supported mobile browsers: iOS Safari 15+, Chrome 58+ on Android (search summary of Unity 6 docs). No TV browser listed | No. Same canvas problem, plus a C# toolchain the repo does not use |
| **Phaser 4** | MIT, about 345 KB gzip, WebGL and Canvas | Not for the stage; possible for a single mini-game later |
| **Web screens (current)** | React, CSS, SVG; TVs from 2022 run Chromium 85 or newer | **Yes.** Matches the art direction's "no browser-only assumption that would block a future native compile" only if staging is data-driven (the recipe idea), so a native client could replay the same recipes later |

## 9. Scorecard

Scores 1 (poor) to 5 (best). "Lock-in" 5 means easy to leave. "Founder-editable" 5 means the founder can change it without a coder. All scores are **inferred** from the verified facts above.

| Category | Option | Licence safety | Mood fit (Séance 1928 / Neon Noir) | Cost | Effort | Lock-in | Founder-editable |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Portraits | Free packs (gleolite, Noir Chronicles) | 4 | 2 | 5 | 4 | 5 | 3 |
| Portraits | Paid style test, one illustrator | 5 (with assignment) | 5 | 2 | 3 | 5 | 2 |
| Portraits | Silhouettes drawn in SVG | 5 | 4 | 5 | 4 | 5 | 3 |
| Backgrounds | Night City Streets pack | 4 | 3 | 5 | 4 | 5 | 3 |
| Backgrounds | Art Deco + Noir 1930s pack | 2 (source unclear) | 5 | 5 | 4 | 5 | 3 |
| Backgrounds | AI plates plus human finish | 3 | 4 | 3 | 3 | 4 | 4 |
| UI kit | SVG card framings in code | 5 | 5 | 5 | 3 | 5 | 2 |
| UI kit | NEI Art Deco UI Kit | 4 | 4 | 5 | 4 | 5 | 3 |
| Icons | game-icons.net | 4 (credit) | 4 | 5 | 5 | 5 | 3 |
| Fonts | Pairing A (Fraunces, Poiret One, Inter) | 5 | 5 | 5 | 5 | 5 | 4 |
| Fonts | Pairing B (Bodoni Moda, Special Elite, Inter) | 5 | 4 | 5 | 5 | 5 | 4 |
| Textures | Procedural grain plus ambientCG | 5 | 5 | 5 | 4 | 5 | 2 |
| Motion | CSS and Web Animations | 5 | 4 | 5 | 3 | 5 | 2 |
| Motion | GSAP | 4 (revocable vendor licence) | 5 | 5 | 4 | 3 | 2 |
| Motion | Motion (motion.dev) | 5 | 4 | 5 | 4 | 4 | 2 |
| Motion | Rive | 5 | 4 | 4 | 2 | 2 | 5 |
| Motion | Theatre.js | 4 | 4 | 5 | 3 | 3 | 4 (but stale) |
| Ready animation | LottieFiles free files | 4 | 2 | 5 | 4 | 4 | 3 |
| Voice | Text only (current rule) | 5 | 3 | 5 | 5 | 5 | 5 |
| Voice | Kokoro pre-rendered | 5 | 2 | 5 | 3 | 5 | 3 |
| Voice | ElevenLabs Starter pre-rendered | 4 | 4 | 4 | 4 | 4 | 4 |
| Voice | Contracted human actor | 5 (with contract) | 5 | 2 | 3 | 5 | 3 |
| Music | Kevin MacLeod noir tracks | 4 (credit) | 4 | 5 | 5 | 5 | 4 |
| Music | Uppbeat paid | 4 | 3 | 4 | 4 | 3 | 4 |
| SFX | Sonniss GDC plus Freesound CC0 | 5 | 5 | 5 | 3 | 5 | 4 |
| AI image | Scenario Pro | 4 | 3 | 3 | 3 | 3 | 4 |
| AI image | Midjourney Standard | 3 (public by default, no indemnity) | 5 | 4 | 4 | 4 | 5 |
| TV engine | Stay on web screens | 5 | 5 | 5 | 5 | 5 | 2 |

## 10. Shortlist: top two per category, each with a 30-minute try-out

No try-out below needs an account, a purchase or an install unless stated; the ones that do are marked and need the founder's approval first.

| Category | Pick 1 | Pick 2 | 30-minute try-out for the founder |
| --- | --- | --- | --- |
| Portraits | Silhouettes in SVG for the TV cast rail (art direction commitment) | One paid style test (Katherine Taylor or Helmi-Maria Sahi first, by portfolio fit) | Open both ArtStation pages and the [gleolite pack](https://gleolite.itch.io/noir-men-portraits-free-2d-pack) side by side; note which faces could sit in an oval brass cameo on black. No contact yet |
| Backgrounds | [Night City Streets and Interiors](https://nyarlathotep198.itch.io/night-city-streets-and-interiors-free-asset-pack) (clear licence, No AI) | [Art Deco + Noir 1930s](https://kaftkas-office-printer.itch.io/art-deco-backgrounds) **only if** the author confirms public-domain sources | View both preview pages full screen on the TV from 3 metres; ask: does this read "crime film before party game"? |
| UI frames | SVG card framings in code (place-card, telegram, calling card, cameo) | [NEI's Art Deco UI Kit](https://newenglandinteractive.itch.io/neis-art-deco-ui-kit) | Look at the NEI preview; pick two shapes you would want on the phone dossier |
| Icons | game-icons.net with a credits screen | Kenney CC0 icons | Browse game-icons.net for 10 minutes; list 8 icons for Battle of Wits categories and evidence |
| Fonts | Pairing A (Fraunces, Poiret One, Inter) | Pairing B (Bodoni Moda, Special Elite, Inter) | On fonts.google.com type one Vesper line ("It was the second glass. Of course it was.") in each display face at 72 px; view on the TV |
| Textures | Procedural grain and vignette in code | ambientCG paper and wood | Ask a session for a 20-line HTML grain demo and view it on the TV (no dependency) |
| Motion | CSS and Web Animations first | GSAP for sequencing (or Motion, pick one) | Watch the two preview demo pages ([gsap.com](https://gsap.com), [motion.dev](https://motion.dev)) on the TV browser itself; note any stutter |
| Founder-tunable motion | Rive editor (free, splash on exports) | Theatre.js (stale risk) | **Needs a free Rive account, ask first:** open one community file in the Rive editor and drag a keyframe; judge whether you would tune timing this way |
| Ready animation | LottieFiles [free rain](https://lottiefiles.com/free-animation/rain-PLmHJlHAza) | Rive community (CC BY) | Play the rain preview over a dark background; does it read noir or cartoon? |
| Voice | Text only, staged with timing (current rule) | Audition pre-rendered voices: OpenAI **marin** or **cedar**, Kokoro **af_heart** or **bf_emma**, ElevenLabs Voice Design | Listen to public demo clips only (no account): Kokoro samples on its model card; judge against the reference triad (Caine, Tennant's Doctor, Jackman) |
| Human voice | Contracted actor via an escrow marketplace | Friends' recorded voices (AW-320) | Read three Vesper lines aloud into a phone; listen back on the TV speakers. This tells you whether voice adds or distracts |
| Music | Kevin MacLeod: Night on the Docks, Bass Walker, Dances and Dames | 1144ghost noir synth pack | Play "Night on the Docks - Sax" under the lobby screen and "Dances and Dames" under a Battle of Wits round; decide jazz versus synth |
| SFX | Sonniss GDC bundles | Freesound CC0 searches | Listen to five CC0 "rain window" previews on Freesound; pick one for the agency office |
| AI image | None for case 1a (commission M5's scene) | Scenario Pro if a consistent background set is wanted later | Read Midjourney's public-by-default line and Scenario's ownership line above; decide whether AI plates are in or out |
| TV engine | Stay on web | Revisit after the second playtest | None needed |

## 11. Open questions for the founder

Not decided here. Each needs the founder's own answer.

1. **Case 1 wrapper:** is case 1 on Séance 1928, Orbital Gala 2087, or a dedicated agency-office look? The art and font picks assume Séance 1928 with Neon Noir references.
2. **Vesper's voice rule:** keep "text only in v1" (host bible section 7), or open a test of pre-rendered voice? If opened, which route first: hosted TTS, open model, or a human actor?
3. **Credits screen:** approve one, so CC BY items (game-icons.net, Kevin MacLeod, Rive community files, 1144ghost) can be used?
4. **Licence policy:** confirm "CC0, CC BY and named 'free for commercial use' terms only; no NC, SA, GPL, 'visual novels only', or AI-made packs; unclear sources need written confirmation".
5. **AI-made assets:** are packs that disclose AI assistance (for example the bobkingg rain pack) acceptable for sound or background, or excluded like AI portraits?
6. **Style test:** fund one illustrator test (one-off, likely $150 to $1,000)? If yes, which two portfolios to approach first?
7. **Search and Find scene (M5):** commission it, generate it with human finishing, or adapt a pack background?
8. **Staging dependency:** CSS only for now, or approve one library (GSAP or Motion)?
9. **Founder-tunable motion:** do you want to tune timing yourself in a visual editor (Rive or Theatre.js), or review timing changes made by a session?
10. **AI image accounts:** allow any (Midjourney is public by default and offers no indemnity; Scenario and Leonardo paid plans give ownership)? Or keep AI images out of case 1a entirely?
11. **Music direction:** 1950s noir jazz (Kevin MacLeod) or dark synth (1144ghost), or one per wrapper?
12. **Budget:** a one-off cap for the style test and any voice session, separate from D-114's $50 monthly ceiling?

## 12. What I could not check

- Licence inside the MONOTONE PDF; Marble and Gold UI Kit terms; heyael pack redistribution terms; Iuliana and omzombie written terms.
- The source images behind the Art Deco + Noir 1930s backgrounds.
- Piper per-voice licences and the piper1-gpl commercial-use document; Chatterbox weights licence.
- GVAA 2026 rates (gated), Voice123 pricing (page missing), SAG-AFTRA tiered rates (PDF did not parse).
- Francesco Francavilla's site (certificate error); freelance availability of all named illustrators; RocketBrush's noir portfolio.
- Azure HD voice prices (not shown); Google and Azure service terms.
- Whether PixiJS 8 falls back to WebGL 1; real behaviour of any runtime on the founder's actual TV. A 10-minute test on the TV beats more reading.
- Pixabay Content ID behaviour for specific tracks.

## 13. Sources (all fetched 2026-12-01 unless marked)

Art: [gleolite](https://gleolite.itch.io/noir-men-portraits-free-2d-pack), [heyael](https://heyael.itch.io/2d-noir-game-characters-4k-layered-psd), [Noir Chronicles](https://dumivid.itch.io/noir-chronicles-2d-vector-detective-novel-pack), [quill noir](https://damdan.itch.io/art-pack-quill-noir), [Art Deco + Noir 1930s](https://kaftkas-office-printer.itch.io/art-deco-backgrounds), [Night City Streets](https://nyarlathotep198.itch.io/night-city-streets-and-interiors-free-asset-pack), [Rainy Cobblestone](https://rachelchen.itch.io/rainy-cobblestone-city-pack-6-visual-novel-backgrounds), [itch.io noir free tag](https://itch.io/game-assets/free/tag-noir), [NEI Art Deco UI](https://newenglandinteractive.itch.io/neis-art-deco-ui-kit), [Marble and Gold UI](https://iuliana-u.itch.io/marble-and-gold-ui-kit), [Kenney UI Pack](https://kenney.nl/assets/ui-pack), [game-icons.net](https://game-icons.net/about.html), [Poly Haven](https://polyhaven.com/license), [ambientCG](https://docs.ambientcg.com/license/), Google Fonts metadata (`raw.githubusercontent.com/google/fonts/main/{ofl,apache}/<family>/METADATA.pb`), [Katherine Taylor](https://www.artstation.com/artwork/XJ2Wza), [Helmi-Maria Sahi](https://helmi-maria.artstation.com/projects/y44Qm9), [Mark Thomas at CIA](https://centralillustration.com/news/mark-thomas), [RocketBrush](https://rocketbrush.com/blog/2d-character-art-prices-and-tips-to-cut-costs), [Pixune](https://pixune.com/blog/how-much-does-a-character-design-cost/).

Motion: [GSAP licence](https://gsap.com/community/standard-license/), [Motion licence](https://github.com/motiondivision/motion/blob/main/LICENSE.md), [lottie-web](https://github.com/airbnb/lottie-web/blob/master/LICENSE.md), [dotlottie-web](https://github.com/LottieFiles/dotlottie-web), [Lottie Simple License](https://lottiefiles.com/page/license), [LottieFiles pricing](https://lottiefiles.com/pricing), [Rive pricing](https://rive.app/pricing), [Rive runtime sizes](https://rive.app/docs/runtimes/runtime-sizes), [Rive marketplace](https://rive.app/docs/community/marketplace-overview), [PixiJS](https://github.com/pixijs/pixijs), [Theatre.js](https://github.com/theatre-js/theatre), [Spine](https://esotericsoftware.com/spine-purchase), [Phaser](https://github.com/phaserjs/phaser), bundle sizes from [bundlephobia](https://bundlephobia.com), npm registry versions and licences, [webOS engines](https://webostv.developer.lge.com/develop/specifications/web-api-and-web-engine), [Tizen engines](https://developer.samsung.com/smarttv/develop/specifications/web-engine-specifications.html), [caniuse Web Animations](https://caniuse.com/web-animation).

Voice: [ElevenLabs pricing](https://elevenlabs.io/pricing) and [terms](https://elevenlabs.io/terms-of-use), [OpenAI pricing](https://developers.openai.com/api/docs/pricing) and [TTS guide](https://developers.openai.com/api/docs/guides/text-to-speech), [Google TTS pricing](https://cloud.google.com/text-to-speech/pricing), [Azure Speech pricing](https://azure.microsoft.com/en-us/pricing/details/cognitive-services/speech-services/), [Cartesia](https://cartesia.ai/pricing), [Kokoro](https://huggingface.co/hexgrad/Kokoro-82M), [Piper](https://github.com/rhasspy/piper), [piper1-gpl](https://github.com/OHF-Voice/piper1-gpl), [XTTS-v2 licence](https://huggingface.co/coqui/XTTS-v2/raw/main/LICENSE.txt), [Chatterbox](https://github.com/resemble-ai/chatterbox), [Voices.com](https://www.voices.com/client/pricing).

Music and sound: [Sonniss](https://sonniss.com/gameaudiogdc), [Freesound FAQ](https://freesound.org/help/faq/), [Pixabay licence](https://pixabay.com/service/license-summary/), [Uppbeat licence](https://uppbeat.io/uppbeat-solo-professional-license), [Epidemic plans](https://www.epidemicsound.com/our-plans/) and [game page](https://www.epidemicsound.com/game-development/), [Artlist games article](https://artlist.freshdesk.com/support/solutions/articles/43000659339-what-license-do-i-need-to-use-artlist-assets-in-my-game-), [Incompetech licences](https://incompetech.com/music/royalty-free/licenses/) and catalogue (`incompetech.com/music/royalty-free/pieces.json`), [1144ghost](https://1144ghost.itch.io/detectivenoirdark-synth-music-pack), [omzombie](https://omzombie.itch.io/music-themes-dark-mysteries), [MONOTONE](https://void1gaming.itch.io/monotone), [bobkingg](https://bobkingg.itch.io/rainy-city-ambience-sfx-pack), [Kenney Interface Sounds](https://kenney.nl/assets/interface-sounds).

AI images and law: [Midjourney plans](https://docs.midjourney.com/hc/en-us/articles/27870484040333-Comparing-Midjourney-Plans), [Midjourney terms](https://docs.midjourney.com/hc/en-us/articles/32083055291277-Terms-of-Service), [Firefly plans](https://www.adobe.com/products/firefly/plans.html), [Recraft](https://www.recraft.ai/pricing), [Scenario](https://www.scenario.com/pricing), [Leonardo](https://leonardo.ai/pricing/), [FLUX.1 dev licence](https://huggingface.co/black-forest-labs/FLUX.1-dev/blob/main/LICENSE.md), [FLUX.1 schnell](https://huggingface.co/black-forest-labs/FLUX.1-schnell), [BFL pricing](https://bfl.ai/pricing), [US Copyright Office AI hub](https://www.copyright.gov/ai/) and [Part 2 report](https://www.copyright.gov/ai/Copyright-and-Artificial-Intelligence-Part-2-Copyrightability-Report.pdf).

Engines: [Godot web export](https://docs.godotengine.org/en/stable/tutorials/export/exporting_for_web.html), [Godot size write-up](https://popcar.bearblog.dev/how-to-minify-godots-build-size/) (secondary), [Unity pricing update](https://unity.com/products/pricing-updates), [Unity browser compatibility](https://docs.unity3d.com/Manual/webgl-browsercompatibility.html) (search summary).

Repo: `docs/design/nightcap-art-direction.md`, `docs/design/moodboards/seance-1928.md`, `docs/design/moodboards/neon-noir.md`, `docs/design/the-host.md`, `docs/design/session-1-variants/1a-agency-race.md` and `README.md`, `docs/roadmap/tasks/AW-390-*`, `AW-319-*`, `AW-315-*`, `docs/product/2026-11-15-reset-audit.md` section 3, `docs/product/decisions-log.csv` (D-070, D-090, D-114), `docs/architecture/02-technology-stack.md` section 2.11, `dashboard/package.json`.
