---
id: developerapi.architecture.09-developer-api
namespace: developer-api
title: Developer API and Authoring Experience
owner: Nico Janssen
status: active
review_by: "2027-02-01"
sensitivity: internal
source: authored
tags: []
supersedes: []
---

> Source: Project knowledge artifact 07-Technical-Architecture-v1.3
> Last synced: 2026-05-21
> This file is the canonical source. Edit it here through a pull request; the Notion export it was first synced from is historical.

# Developer API and Authoring Experience

## 9.1 Stack Positioning

Arcwright is Layer 2 narrative runtime middleware. Developers building on Arcwright receive two things: structured infrastructure they do not have to build (knowledge graph, arc execution, model routing, content safety, session state) and a surface-agnostic event stream they wire to whatever delivery layer they choose.

What developers bring:

- An arc definition (the human-authored structure: characters, beats, constraints, generative configuration)
- A delivery layer (the client code that renders events on their chosen surfaces)
- A content vision (the genre, tone, and experience they are building)

What developers do not need to build:

- Knowledge state enforcement across multiple characters
- AI model routing and cost management
- Session persistence and resume
- Content safety pipeline
- Pacing and dramatic timing logic
- Per-character behavior modeling

At MVP the platform is not open to external developers. The API is designed for external access from day one; Nightcap uses it internally as its first consumer. The documentation, arc definition format, and SDK surface must be legible to an external developer even if no external developer reads them at MVP.

## 9.2 REST API Endpoint Catalog

Base path: `/v1/`. All endpoints require auth (API key for developer calls; session JWT for game client calls).

### Session Management

| Method | Path | Auth | Description |
| --- | --- | --- | --- |
| POST | `/v1/sessions` | API key | Create session from arc definition. Returns `session_id`, join URL, host token. |
| POST | `/v1/sessions/{id}/start` | Host JWT | Start the session arc. Triggers `introduction` beat. |
| GET | `/v1/sessions/{id}` | API key / Host JWT | Session state: status, current beat, player count, cost consumed. |
| POST | `/v1/sessions/{id}/pause` | Host JWT | Pause arc; snapshot state. |
| POST | `/v1/sessions/{id}/resume` | Host JWT | Resume from nearest beat snapshot. |
| POST | `/v1/sessions/{id}/end` | Host JWT | End session; emit final state record. |
| GET | `/v1/sessions/{id}/join` | None (public) | Validate join token; return player JWT and character assignment. |
| POST | `/v1/sessions/{id}/superseded-by` | API key | Close a session that a newly created one has replaced. Body: `{"session_id": "<new session>", "allow_running": false}`. `allow_running` defaults to false. Returns 204, or 409 if the old game is running without explicit confirmation. |
| POST | `/v1/sessions/{id}/retry/host-token` | Host JWT of `{id}` | Returns `{"session_id", "host_token"}` for the session Try again made from `{id}`, and for no other (D-226). 403 for any other role or session, 404 if Try again was never used. |

#### The host's sign-in after Try again

Try again (D-220) makes a new session from the host's phone, so a launcher that signed in to the old session holds nothing for the new one. It sends its old host sign-in to `retry/host-token` and gets a host token for that session's own retry successor. After several retries it asks one step at a time. There is deliberately no API-key route: the key alone never gives host control of an existing session.

#### A session replaced by a new one

When a host makes a new room, the launcher calls `superseded-by` for the old one. The old session moves to `abandoned` and a `session_superseded` event records the new session. If the old session had started, `session_completed` is logged with `completion_type: "abandoned"`; a room that never started logs no completion. `GET /v1/sessions/{id}/lobby` for the old session then carries `successor_join_code`: the new room's join code, followed through any later replacements, or null once the newest room is over. Nothing else about the new session is returned. Phones in the old room see that the room has closed and the new code, with a Join link.

A session that is already completed or abandoned is left as it is. Both sessions must have been created with the API key (a session owned by a signed-in host answers 404), must share an arc, and the new one must not have started (otherwise 409).

### Character Management

| Method | Path | Auth | Description |
| --- | --- | --- | --- |
| GET | `/v1/sessions/{id}/characters` | Host JWT | All characters in session with current behavior state (no private knowledge state). |
| GET | `/v1/sessions/{id}/characters/{char_id}` | Player JWT | Character detail for the requesting player's character only. |
| POST | `/v1/sessions/{id}/characters/{char_id}/input` | Player JWT | Submit player action or dialogue as the named character. |

### Knowledge State Management

| Method | Path | Auth | Description |
| --- | --- | --- | --- |
| POST | `/v1/sessions/{id}/knowledge` | Host JWT / Arc engine (internal) | Assert a fact into a character's knowledge state. |
| DELETE | `/v1/sessions/{id}/knowledge/{fact_id}` | Arc engine (internal) | Revoke a fact (deception, forgetting). |
| GET | `/v1/sessions/{id}/knowledge/{char_id}` | Arc engine (internal) | Query a character's current knowledge state. Not exposed to player clients. |

### Content Event Stream

| Method | Path | Auth | Description |
| --- | --- | --- | --- |
| GET | `/v1/sessions/{id}/events` | Player JWT / Host JWT | SSE stream. Delivers `ContentEvent` objects filtered by the requesting client's `target_audience`. Phone clients receive `all`  • `specific_player` events for their player_id. Host receives `all`  • `host_only`. Shared display receives `all`  • `shared_display`. |

### Usage and Developer Tools

| Method | Path | Auth | Description |
| --- | --- | --- | --- |
| GET | `/v1/usage` | API key | AI credit consumption by session, by arc, by time window. |
| POST | `/v1/arcs/validate` | API key | Validate an arc definition JSON against the schema. Returns errors and warnings. |

## 9.3 Arc Definition Format

Arc definitions are JSON files. Nightcap's current registered arc is the canonical reference. Every field name here must match the `ArcDefinition` Pydantic schema in `engine/arc/models.py`. The Couch Race v1 launch target supports 2 through 8 human players and uses six authored beats under the `docs/prd/03-scope.md` amendment. Beat count remains arc-level: other experiences may use a different fixed structure or an emergent one, and the platform does not assume a fixed count. The JSON below illustrates the schema shape and must not override a current registered arc or later canonical product amendment.

**Top-level structure:**

```json
{
  "arc_id": "nightcap-v1",
  "name": "Nightcap",
  "min_players": 2,
  "max_players": 8,
  "character_mode": "generated",
  "aesthetic_config": {
    "selection_model": {
      "era": {"type": "host_select", "allow_random": true},
      "occasion": {"type": "host_select", "allow_random": true}
    },
    "asset_generation": {
      "background_art": "pre_produced_per_theme",
      "music_palette": "pre_produced_per_theme",
      "animations": "pre_produced_per_theme",
      "ui_chrome": "pre_produced_per_theme",
      "character_portraits": "generated_at_session_start",
      "setting_name": "generative_runtime",
      "character_identities": "generative_runtime",
      "narrator_dialogue": "generative_runtime"
    },
    "ab_test_planned": "pre_produced_vs_runtime_generated"
  },
  "victim_config": {
    "eligibility_mode": "player_count_governed",
    "player_count_threshold": 4,
    "designation_trigger": "killer_revelation",
    "victim_role_pool": ["witness", "specter", "informant", "conspirator"],
    "conspirator_conditional": true,
    "conspirator_default_complicity": "accidental"
  },
  "kill_config": {
    "base_kills": 1,
    "additional_kills_available": true,
    "additional_kill_slot_config": "6_slot_only",
    "proportionality_check": true,
    "dynamic_expansion_triggers": ["killer_survived_accusation", "investigation_accelerating"]
  },
  "murder_timing_range": [1, 3],
  "session_duration_range": [30, 75],
  "revelation_step_range": [2, 4],
  "setting_constraint": "social_gathering",
  "arc_structure": "story_circle",
  "play_mode": "imposter",
  "tone_config": {
    "brand_envelope": {
      "irreverence": [0.5, 1.0],
      "suspense": [0.4, 0.9],
      "dark_comedy": [0.4, 0.85],
      "wit_density": [0.6, 1.0],
      "chaos_tolerance": [0.3, 0.8]
    },
    "scenario_defaults": {
      "irreverence": 0.7,
      "suspense": 0.65,
      "dark_comedy": 0.65,
      "wit_density": 0.75,
      "chaos_tolerance": 0.55
    },
    "voice_directive": "Wit-first ensemble mystery. The mystery and stakes are real. Characters are fully realized eccentrics with genuine agendas. Humor is structural and character-driven. The experience is irreverent, smart, suspenseful, mildly unhinged. Does not take itself too seriously but always takes the story seriously. Reference: Guy Ritchie Sherlock Holmes, Wes Anderson, Glass Onion, The Amazing Digital Circus, Rick and Morty, The League."
  },
  "narrator": {
    "type": "host_persona",
    "surface": "shared_display",
    "persona_mode": "aesthetic_linked",
    "behavior_triggers": ["beat_transition", "clue_release", "tension_threshold", "player_inaction"],
    "omniscient": true,
    "player_addressable": true
  },
  "quality_tier_default": "standard",
  "characters": [...],
  "beats": [...],
  "beat_graph": {
    "arrival": ["body"],
    "body": ["opening_move"],
    "opening_move": ["dig"],
    "dig": ["thread"],
    "thread": ["reckoning"],
    "reckoning": ["close"],
    "close": ["truth"],
    "truth": []
  },
  "generative_elements": {
    "killer_assignment": true,
    "character_generation": true,
    "character_personality_augmentation": true,
    "aesthetic_generation": true,
    "clue_content": true,
    "plot_twist": true,
    "narrator_dialogue": true
  },
  "content_rails": {
    "prohibited_categories": ["csam", "graphic_violence", "real_person_targeting"],
    "thematic_warnings": ["murder_mystery", "deception", "dark_motives"],
    "age_floor": 18
  },
  "pacing_config": {
    "stall_threshold": 0.25,
    "misdirection_threshold": 0.80,
    "premium_threshold": 0.85,
    "w_time": 0.3,
    "w_action": 0.3,
    "w_suspicion": 0.2,
    "w_coverage": 0.2
  },
  "knowledge_rules": {
    "killer_knows_they_did_it": true,
    "narrator_omniscient": true,
    "clues_private_until_shared": true
  }
}
```

**Arc validation tool (`POST /v1/arcs/validate`)** must catch at MVP:

- Required fields missing
- `beat_graph` references a beat_id not defined in `beats`
- `generative_elements` references an element not in the allowed set
- `min_players` greater than `max_players`
- Pacing weight sum (`w_time + w_action + w_suspicion + w_coverage`) not equal to 1.0
- `character_mode: authored` with no characters defined in `characters` array
- `narrator.behavior_triggers` references a trigger type not in the allowed set
- `play_mode: imposter` with `min_players` less than 4 for Nightcap v1 (two- and three-player imposter support requires v1.1 interrogatable AI participants)

## 9.4 TypeScript Web SDK

The SDK ships at MVP for game client use (phone browsers and shared display). It wraps the REST and SSE endpoints in typed functions. It does not contain any arc logic.

**Core surface:**

```tsx
// arcwright-sdk/src/index.ts
export class ArcwrightClient {
  constructor(sessionId: string, joinToken: string, baseUrl: string) {}

  // Connect to SSE event stream; callback fires on each ContentEvent
  onEvent(callback: (event: ContentEvent) => void): () => void {}

  // Submit player action or dialogue
  async submitInput(characterId: string, input: PlayerInput): Promise<void> {}

  // Get current character state for the authenticated player
  async getMyCharacter(): Promise<CharacterDetail> {}

  // Disconnect and clean up SSE connection
  disconnect(): void {}
}

// Types are generated from the engine Pydantic schemas via a build step
export type { ContentEvent, PlayerInput, CharacterDetail, PresentationHints }
```

The SDK has no knowledge of surface types, arc structure, or game rules. It is a typed HTTP/SSE client. Nightcap's phone client and shared display client import this SDK and handle rendering independently.

## 9.5 Dashboard at MVP

The dashboard serves three functions at MVP: arc validation, session monitoring, and usage management. It is not a no-code arc builder. It assumes developers who can read JSON and understand arc concepts.

| Function | What it provides | What it does not provide |
| --- | --- | --- |
| Arc authoring | JSON editor with live schema validation and error highlighting | Visual drag-and-drop beat graph builder (deferred post-MVP) |
| Session monitoring | Live view: current beat, player count, `dramatic_tension_score`, AI credit consumption, knowledge state event count | Full dialogue transcript or private player information |
| Usage management | Credit consumption by session, by arc, by day; cost per session at current routing table | Billing and payment (out of scope at MVP) |

## 9.6 Documentation Requirements at MVP

Three documents ship with the API, sufficient for a technical co-founder to read the architecture without asking the founder to explain decisions:

1. **Getting started guide.** Session creation to first event stream in under 20 minutes. Uses Nightcap as the example arc.
2. **Arc definition reference.** Every field in `ArcDefinition` and its sub-schemas, with type, required/optional, and a one-sentence description.
3. **Nightcap arc schema.** The complete `nightcap/arc.json` published as the canonical reference implementation. Every structural decision in this arc is annotated with why it was made that way.

These documents are not sufficient for a public API launch. A full developer documentation investment is required before the H2 external developer beta (scope debt, PRD Section 9).

## 9.7 Mini-game Developer Workflow and Transport

### How the dashboard polls a running or finished mini-game

The stage loader (`dashboard/src/mini-games/client.ts`) reads
`GET .../mini-games/active` (`/active/display` on the shared display), and asks
`GET .../mini-games/result/display` only when that answers 404. While a result
is held, its 2-second poll reads `result/display` alone; it asks for the active
game again only when the result answers 404 or a stream event arrives. When
both answer 404 the loader stops polling until the stream announces a new run.

Mini-game onboarding extends the existing `arcwright-minigame` skill and
`docs/skills/arcwright-minigame/scripts/minigame_tool.py`. The canonical flow
is `import -> analyze -> confirm -> adapt -> place -> simulate -> local
playtest -> production evidence -> promote`. The default path is destination
first and managed browser hosting; reusable-first and externally hosted browser
paths use the same resources. Pydantic models remain schema authority, and
existing package loaders, fixtures, renderer kit, and validators remain the
implementation foundation.

The authoring API exposes imports, reusable packages, destination adaptations,
generation permissions, participation variants, placement-policy simulation,
local labs, readiness reports, rehearsals, promotion, and rollback. Studio,
CLI, SDK, and the canonical skill call the same endpoints and produce the same
versioned artifacts. A future no-code editor is a client of this API, not a
separate backend.

The generic invocation response exposes run, exact package and adaptation
versions, negotiated profiles, status, revision, deadline, authorized runtime
state, surface-neutral presentation, and the caller's submissions. The SDK
maps that transport without mechanic-specific validation or arc logic.
Preview-only results cannot reach production consequences. Managed browser
production uses an exact input transcript and approved deterministic reducer.
External production results require an auth-derived backend principal and
matching authority proof. Presentation metadata never grants authority.

The first-time Playtest-ready target is 10 to 15 minutes, 20 minutes maximum.
The returning target is 5 to 10 minutes, 15 minutes maximum. Playtest-ready
includes one-click local hosting, simulated players, multi-surface preview,
real-device QR join, fixtures, replay, reset, reconnect, and fallback.
Production-ready adds a visual gate map, scenario matrix, version comparison,
evidence recordings, staged rehearsal, and separate automated and human status.

Public marketplace, arbitrary plugin loading, engine-specific SDKs, partner
credentials, billing, and commercial access remain deferred under ADR 0018.

Contract: `docs/specs/0080-mini-game-onboarding-preview-and-certification.md`.

