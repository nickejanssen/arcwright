---
id: engineeringpractice.conventions.approved-tools
namespace: engineering-practice
title: Approved Tools and Platforms
owner: Nico Janssen
status: active
review_by: "2027-01-12"
sensitivity: internal
source: authored
tags: [tools, usage, elevenlabs, gemini, codex, claude]
supersedes: []
---

# Approved Tools and Platforms

Version 1.0. Status: active. Last updated: 2026-12-12. Canonical path: `docs/conventions/approved-tools.md`.

This file lists every tool and platform in use for Arcwright and Nightcap work. It applies to every AI agent, whether Claude Code, Codex or Copilot, and to every child session. For each tool it gives the approval status, when to use it, how to reach it, what it is best and worst at, and what to watch.

Read it before you pick a tool for a job, and before you brief a builder. When a tool is added, removed or its plan changes, update this file in the same pull request and cite the decision.

## Rules that apply to every tool

1. **Never waste usage (D-196).** The founder's words: "We never waste usage and always maximize the value we get out of usage for all platforms and tools." This applies to Claude and Codex limits, ElevenLabs credits, Gemini, Firecrawl credits, GitHub CI minutes and his own time.
2. **Use the best tool for the problem.** Choose the cheapest one that meets the bar. When a tool he already has would do a job faster or better than building it, say so (D-114, ADR 0026).
3. **Generate in this order:**
   - lock the script and direction;
   - make one or two samples;
   - get his yes in his own words, on the task's issue;
   - make the full set in one batch.

   Never regenerate blindly. Note the credits each batch used on the issue.
4. **Assets are made ahead of play.** No image, voice or sound service is called while a game is running. A live call from product code would go through `config/routing_table.json` and `engine/routing/router.py`, and would need a design review (AGENTS.md principles 6 and 8).
5. **Keys stay out of sight.** Keys live only in the main checkout's git-ignored `.env` or the operating system's credential store. Never print, copy, paste or commit a key. Never ask the founder for one.
6. **New tools, paid plans, product dependencies and spending need his yes** (AGENTS.md hard rules). A tool being listed here does not approve spending beyond the plan he already pays for.
7. **Spoilers (D-153).** No case solution, suspect name or clue wording goes to GitHub. Scripts that would give a case away stay local and git-ignored. They may be sent to a generation service only to make that case's assets.
8. **Licences.** Before an asset ships, check that his plan allows commercial use. Keep Vesper's signature character art human-owned, because pure AI output may not be protected by copyright. Clone or re-voice a voice only with that person's written consent, and never imitate a real actor or public figure. Background: `docs/design/fun-redesign/production-stack-and-assets.md`.

## Summary

| Tool | Status | Use it for | Do not use it for |
| --- | --- | --- | --- |
| Claude Code (Opus, Sonnet) | Approved | Orchestrating, planning, building, reviewing | Work a cheaper model or a script does as well |
| Codex | Approved | Orchestrating or building when Claude is out of usage; independent review | Two AIs editing the same files |
| GitHub and GitHub Actions | Approved | Issues, PRs, required checks, heavy test runs | Polling CI in a loop |
| ElevenLabs | Approved (D-195, D-196); connected for Claude Code | Voice, voice acting cleanup and re-voicing, sound effects, music, timing; also image and video generation and editing | Live calls during play; Vesper's signature art |
| Gemini | Approved (D-195); the app is not connected, but its image models are reachable through ElevenLabs | Images: map art, tutorial frames, backgrounds, mood | Vesper's signature character art; final voice |
| Kokoro | Option in the tech stack (2.11), not installed | Free placeholder voice lines | Vesper's final voice |
| Firecrawl, Notion, Google Drive, Hugging Face, GameGene connectors | Connected to the founder's Claude account; no project decision recorded | Research and reading | Writing or spending without asking |

## Claude Code

- **Status:** approved; it is the main orchestrator. Opus plans and judges, and Sonnet builds and reviews at normal effort.
- **When:** orchestrating, planning, building one approved task per session, and independent review.
- **How:** in the Claude desktop app. Child sessions have Remote Control on. Use the `/implement`, `/review-pr` and `/scribe` skills and the SME agents, which give leads, not findings.
- **Best for:** long, careful plans; following repo rules; using the browser pane, the connectors and the terminal panel.
- **Worst for:** large mechanical jobs that a script would do cheaply, and long sessions that rediscover context.
- **Watch:** the weekly usage limit. Check the meter when dispatching work and when a build or review hands back. Keep a Codex-ready handoff on the task issue.

## Codex

- **Status:** approved as the fallback orchestrator, and as a builder or reviewer that did not write the code under review.
- **When:** when Claude is out of usage, or when an independent "other AI" review is needed.
- **How:** in the Codex app, in worktree mode. Name equivalents are in `docs/roadmap/operations/orchestrator-handoff.md`, "If Claude is out of usage". Codex reads `AGENTS.md`, which points here.
- **Using ElevenLabs from Codex:**
  - The ElevenLabs CLI works from any folder on the founder's PC. It reads the credential stored in Windows Credential Manager, or `--env-path` pointing at the main checkout's `.env`.
  - **Install before first use.** Codex does not have the ElevenLabs plugin yet. The first time a Codex task needs it, Codex installs it itself, from the "Codex" section of the guide at https://github.com/elevenlabs/plugin/blob/main/INSTALL.md:
    1. `codex plugin marketplace add elevenlabs/plugin`
    2. `codex plugin add elevenlabs@elevenlabs`
    3. `codex mcp login elevenlabs`

    The founder approves the sign-in in his own browser.
  - **Other approved tools.** The same applies to any other approved tool that is not connected yet, such as Gemini once he has said how to reach it. Install or connect it from the vendor's official guide first, then update this file to say it is connected.
- **Best for:** independent review, and carrying on when Claude's limit is reached.
- **Worst for:** work that depends on Claude-only tools such as the browser pane, Claude connectors or Remote Control.
- **Watch:** never run two AIs on one task or the same files.

## GitHub and GitHub Actions

- **Status:** approved. GitHub is the source of truth for task status (D-109).
- **When:** every task (an issue and a PR), every required check, and every heavy test run.
- **How:** use the `gh` CLI. The merge rule is D-157, set out in `docs/roadmap/operations/orchestrator-handoff.md`.
- **Best for:** running heavy suites off the founder's PC.
- **Worst for:** quick local feedback on a single file.
- **Watch:** CI minutes. Do not push to re-run checks without a fix, and do not poll in loops. Every wait has a timeout.

## ElevenLabs

- **Status:** approved (D-195, D-196). It was connected for Claude Code on 12 December 2026.
- **How to reach it:**
  - **MCP server (Claude Code).** The ElevenLabs plugin is installed for the founder's user. Its server is `plugin:elevenlabs:elevenlabs`, the hosted ElevenLabs MCP, signed in with his account. It also brings the ElevenLabs skills. Check it with `claude mcp list`.
  - **CLI (any agent).** Run `npx -y @elevenlabs/cli@latest <resource> <method>`. Every ElevenLabs API endpoint is a subcommand. The key is `ELEVENLABS_API_KEY` in the main checkout's git-ignored `.env`. Check it with `npx -y @elevenlabs/cli@latest onboard check --env-path <main checkout>/.env`, which shows only the last four characters. Never open or print the `.env` file.
  - **No product SDK.** None is installed. The onboarding tool suggests adding one, but that is a new dependency and needs his yes. Assets are rendered ahead of play, so the product does not need it.
- **The final target is human voice acting, improved by AI (D-196).** The founder said: "I also want to do voice acting and have it improved by AI wherever possible for the final product." AI voices are placeholders and drafts until he or his actors record.
- **Which feature for which job:**

| Job | Feature | Notes |
| --- | --- | --- |
| Clean a home recording | Voice isolator | Always the first step for recorded acting |
| Turn his acting into a character's voice, keeping the timing and emotion | Voice changer (speech to speech) | The main tool for the final product |
| Placeholder or draft lines before anyone records | Text to speech | Version 3 models allow emotion tags; listen before using a batch |
| Design a new character voice from a description | Voice design | Needs his yes on each character voice |
| Stings, room tones, mini-game feedback | Sound effects | Short clips; make variations in one batch |
| Tension beds and themes | Music | Check commercial terms for music specifically |
| Keep on-screen text and animation in time with speech | Forced alignment | Gives word timings for each audio file |
| Say names the same way every time | Pronunciation dictionaries | One dictionary per case |
| Transcribe playtest recordings | Speech to text | Only with the players' consent |
| Images: map art, tutorial frames, backgrounds, mood boards | Image generation and image editing (MCP `creative_generate_image`, `creative_edit_image`) | A second option next to Gemini; it runs inside the agent, so no hand-off to the founder is needed |
| Short animated clips: tutorial beats, story stings, trailers | Video generation (MCP `creative_generate_video`) | The most expensive feature; ask him before every long video |
| Voice, image and video that build on each other (for example a clip with a voiceover) | Flows (MCP `creative_create_flow`, then pass its `flow_id` to every call) | Keeps the pieces on one canvas he can open and edit |

- **Image and video models.** ElevenLabs runs several image and video models, some of them from other companies. Before prompting an unfamiliar model, read its guide with `creative_get_model_guide`. Check that model's commercial terms before anything ships.
- **Spending rules from the MCP server itself:**
  - Every generation spends credits.
  - Never repeat a generation call to retry it; that starts and charges a second one.
  - Leave `generations_count` at its default.
  - Do not poll; the view shows progress.
  - Take a `voice_id` only from `creative_list_voices` or from the founder, never from memory.
- **Best for:** voice quality and range, re-voicing real performances, sound effects. Images and video when the agent should make them directly.
- **Worst for:** anything during a live game; Vesper's signature character art; many matching character expressions; a cloned voice without written consent.
- **Watch:**
  - Credits come out of his monthly plan.
  - Check the plan tier and the credits left before a batch, using the CLI's user and subscription commands, and note what the batch used on the issue.
  - The free plan has no commercial licence.
  - Save generated files in the repo's asset folders, named by case, character and line ID.
  - Spoiler lines stay local, under D-153.

## Gemini

- **Status:** approved (D-195). The Gemini app is not connected to any agent. Agents can still reach Google's Gemini image models through the connected ElevenLabs MCP server, checked 16 December 2026 with `creative_get_model_guide`:
  - `gemini-3-pro-image` (Nano Banana Pro): the best text rendering, and it keeps one character the same across many images;
  - `gemini-nano-banana-3`: precise edits of one object, recolouring to a hex code, and transparent backgrounds.

  Both take the founder's art-inbox images as style and character references through `creative_upload_flow_reference` or `creative_attach_reference_file`. So an agent can make art samples in his art direction itself (capability ladder, step 2, D-207). Price each batch with `estimate_only` first, show samples first, and get his yes before spending.
- **His Gemini drafts are the art direction (D-207).** The drafts in `C:\Users\nicke\OneDrive\Desktop\arcwright-art-inbox\`, including `minigames/MG-1.html` to `mg-4.html`, set the look: plum and gold panels, Cinzel titles, Cormorant Garamond for Vesper's voice, DM Sans for text people read, and the painted style. Use a draft in the game only where it meets the bar and fits a real need. A character sheet or a concept map is reference, never a game screen.
- **How to reach it:** today, the founder runs it himself in the Gemini app, using prompts the agent writes. The agent then reviews the results he saves into the repo. Connecting it to agents needs his yes first: either an API key in the git-ignored `.env`, or the Gemini CLI.
- **Best for:**
  - image generation and editing in the D-176 art direction;
  - map art (AW-410), tutorial animation frames (AW-408), backgrounds and mood boards;
  - editing an existing image to keep a style consistent;
  - a second opinion on a design.
- **Worst for:** Vesper's signature character art, which stays human-owned; many matching suspect expressions, where AI tools are weakest at keeping characters consistent; and anything during a live game.
- **Watch:**
  - Check that his plan's terms allow commercial use before an image ships.
  - Keep the prompt and the chosen output together, so the style can be repeated.
  - Video generation depends on his plan; check before you plan on it.

## Kokoro

- **Status:** an option in `docs/architecture/02-technology-stack.md` (2.11). It is not installed. Installing it on the founder's PC needs his yes.
- **Best for:** free, self-hosted placeholder lines.
- **Worst for:** a signature character voice. It is flatter than ElevenLabs and has no custom voice.

## Connectors on the founder's Claude account

Firecrawl (web search and scraping), Notion, Google Drive, Hugging Face, GameGene (game design research) and Google Calendar are connected to his Claude account. No project decision records their use, so treat them as available for reading and research only.

- Firecrawl uses credits; search once with a sharp query rather than many times.
- Do not write to Notion, Drive or Calendar, or start anything paid, without his yes.
- Codex cannot see these connectors.

## Changing this file

- Add a tool only with his yes, recorded in `docs/product/decisions-log.csv`.
- Record the plan tier, the date it was checked, and how agents reach the tool.
- When a tool stops being the best fit, say so with the evidence (D-127), and update this file and `HANDOVER.md` in the same pull request.
