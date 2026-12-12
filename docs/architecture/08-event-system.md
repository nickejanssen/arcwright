---
id: sessionruntime.architecture.08-event-system
namespace: session-runtime
title: Multi-Surface Event System
owner: Nico Janssen
status: active
review_by: "2026-12-12"
sensitivity: internal
source: authored
tags: []
supersedes: []
---

> Source: Project knowledge artifact 07-Technical-Architecture-v1.3
> Last synced: 2026-05-21
> This file is the canonical source. Edit it here through a pull request; the Notion export it was first synced from is historical.

# Multi-Surface Event System

## 8.1 What the Event System Is

The event system is the delivery layer between the engine and every screen in the room. When the arc engine decides that a clue should go to one specific player, that decision produces a `ContentEvent`. The event system takes that event and delivers it to exactly the right place: the phone belonging to that player, and nowhere else. The shared TV display gets a different event at the same moment: the narrator acknowledging that a clue has been shared, without revealing its contents.

The engine never knows what a TV or phone is. It only knows audience targets: `all`, `specific_player`, `host_only`, `shared_display`. The event system resolves those targets to live connections. This separation is what makes the platform surface-agnostic: the same engine that runs Nightcap on a phone and a TV could run a future arc on voice interfaces, smartwatches, or surfaces that do not exist yet, with no engine changes.

## 8.2 ContentEvent Schema

Defined in `engine/events/models.py`. Referenced in S15 with the core fields. Full schema:

```python
class EventCategory(str, Enum):
    NARRATIVE          = "narrative"           # narrator lines, environmental description
    CHARACTER_DIALOGUE = "character_dialogue"  # in-character speech, AI or human
    PRIVATE_DELIVERY   = "private_delivery"    # clue, item, fact delivered to one player
    ACKNOWLEDGEMENT    = "acknowledgement"     # public-safe receipt of a private event
    STATE_TRANSITION   = "state_transition"    # beat changes, phase changes, reveals
    INPUT_REQUEST      = "input_request"       # prompt to player or host for input
    SYSTEM             = "system"              # session lifecycle, errors, replay markers

class ContentEvent(BaseModel):
    event_id:          UUID
    session_id:        UUID
    timestamp:         datetime
    category:          EventCategory       # closed platform vocabulary; owned by Arcwright
    event_type:        str                 # open game-defined vocabulary; owned by the arc/game
    actor_id:          UUID | None         # character who produced this event; None for system events
    target_audience:   AudienceTarget      # all | host_only | specific_player | shared_display
    target_player_id:  UUID | None         # set only when target_audience = specific_player
    payload:           dict                # event-type-specific structured content
    presentation_hints: PresentationHints
    sequence_number:   int                 # monotonically increasing per session; enables client-side ordering

class PresentationHints(BaseModel):
    emotion:          str | None   # "tense" | "warm" | "suspicious" | "playful" | "solemn"
    urgency:          str | None   # "low" | "medium" | "high"
    voice_hint:       str | None   # character voice descriptor for TTS or actor direction
    animation_hint:   str | None   # display layer hint; engine-agnostic string
    lighting_hint:    str | None   # display layer hint; engine-agnostic string
    pause_before_ms:  int          # optional pre-event pause for dramatic timing; default 0
    scene_id:         str | None   # names how a surface may stage one step of a sequence; engine-agnostic
    scene_data:       dict | None  # what that staging shows; opaque to the engine
    duration_ms:      int | None   # how long a staged line holds the screen; set by the engine for timed staged lines
```

`category` and `event_type` together replace the single `event_type: ContentEventType` field used in earlier drafts. The split is committed in ADR-0008: `EventCategory` is the closed platform vocabulary the engine uses for routing, safety, and cross-game telemetry; `event_type` is the open game-defined string that arcs and games own. Nightcap may emit `event_type="clue_delivery"` under `category=PRIVATE_DELIVERY`; Monster RPG may emit `event_type="monster_spawn"` under `category=STATE_TRANSITION`; a third-party arc chooses its own strings.

`sequence_number` is new relative to the S15 definition: it is a monotonically increasing integer per session, assigned at event emission. SSE clients use this to detect missed events and request a replay window. This prevents gaps in the experience if a client reconnects.

`pause_before_ms` in `PresentationHints` is a creative addition: the engine can signal that a beat should breathe before the next event lands. A reveal moment might have `pause_before_ms = 2000`. The display layer honors this; it is a hint, not a guarantee.

## 8.3 Event Bus Architecture

**Implemented by:** `engine/events/bus.py::SessionEventBus`.

At MVP, the event bus is an in-memory asyncio queue per session, held in the engine worker process. The API service subscribes to the bus via an internal async channel when a client connects via SSE.

```
Arc execution engine
        |
        v
  Session event bus       <- asyncio.Queue per session; in-memory at MVP
        |
        v
  SSE Fan-out Router      <- reads bus, filters by target_audience, delivers to connections
     /    |    \
   SSE   SSE   SSE
  Phone  Phone  TV
```

For Horizon 2 with multiple engine worker instances, the in-memory bus does not survive process boundaries. The upgrade path: replace the asyncio queue with a lightweight pub/sub layer (Redis Pub/Sub or Cloud Pub/Sub). The fan-out router code does not change; only the bus implementation changes. This is the transport adapter pattern committed in Decision 10.

## 8.4 Target Audience Filtering

**Implemented by:** `engine/events/fanout.py::SessionConnectionRegistry.route`.

The fan-out router maintains a connection registry per session:

```python
class SessionConnectionRegistry:
    connections: dict[UUID, list[SSEConnection]]  # participant_id -> connections
    display_connections: list[SSEConnection]       # shared display connections
    host_connections: list[SSEConnection]          # host connections

    def route(self, event: ContentEvent) -> list[SSEConnection]:
        match event.target_audience:
            case AudienceTarget.ALL:
                return self.all_player_connections() + self.display_connections
            case AudienceTarget.SPECIFIC_PLAYER:
                return self.connections.get(event.target_player_id, [])
            case AudienceTarget.HOST_ONLY:
                return self.host_connections
            case AudienceTarget.SHARED_DISPLAY:
                return self.display_connections
```

Privacy enforcement is structural. There is no code path through which a `specific_player` event reaches the wrong participant. The registry resolves targets to connections; the connections know only their own player ID.

## 8.5 Nightcap Two-Surface Example

Nightcap deploys on two surfaces simultaneously: the shared display (a TV or laptop in the room running the host interface) and each player's phone browser.

When the arc engine distributes a clue to Player 3:

| event_type | category | target_audience | Delivered to | Content |
| --- | --- | --- | --- | --- |
| `clue_delivery` | `PRIVATE_DELIVERY` | `specific_player` (Player 3) | Player 3's phone only | Full clue text, character association, presentation hints |
| `clue_acknowledged` | `ACKNOWLEDGEMENT` | `shared_display` | TV | "A clue has been passed to [Character Name]" — no content |
| `clue_acknowledged` | `ACKNOWLEDGEMENT` | `host_only` | Host interface | Which clue, which player, timestamp |

Player 3 receives their clue privately. Everyone in the room sees that something happened. The host sees what it was. The engine emits three events; the routing layer handles the rest.

## 8.6 SSE Implementation

**Implemented by:** `engine/events/fanout.py::run_fanout`, `engine/events/fanout.py::SSEConnection`.

FastAPI's `EventSourceResponse` (from the `sse-starlette` library) handles the SSE stream per client. Each connection:

- Authenticates via player JWT on connection
- Registers with the session connection registry
- Receives a replay of the last N events on reconnect (using `sequence_number` to identify the gap)
- Deregisters on disconnect; the arc continues for other participants

Event format on the wire:

```
data: {"event_id": "...", "category": "private_delivery", "event_type": "clue_delivery", "sequence_number": 42, "payload": {...}, "presentation_hints": {...}}

```

The TypeScript SDK wraps the browser's native `EventSource` API, parses the JSON, and calls the registered `onEvent` callback. The SDK consumer (Nightcap's phone client) only sees `ContentEvent` objects; it never touches SSE directly.

## 8.7 What the Event System Does Not Do

- Does not render anything. Rendering is the game client's responsibility.
- Does not store events. Storage is the `events` telemetry table's responsibility.
- Does not make generation decisions. That is the arc execution engine's responsibility.
- Does not know what a TV, phone, or browser is. It knows participant IDs and connection objects.

