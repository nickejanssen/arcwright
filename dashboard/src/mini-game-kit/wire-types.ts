// Wire types the mini-game kit and loader share with the engine's API.
// Copied from nightcap-web/src/types.ts (AW-329). The kit's MiniGameState is
// deliberately not the SDK's: it carries runtimeState and presentation, which
// package renderers read.
export type AudienceTarget =
  | "all"
  | "host_only"
  | "specific_player"
  | "shared_display";

export type EventCategory =
  | "narrative"
  | "character_dialogue"
  | "private_delivery"
  | "acknowledgement"
  | "state_transition"
  | "input_request"
  | "system";

export interface PresentationHints {
  emotion: string | null;
  urgency: string | null;
  voice_hint: string | null;
  animation_hint: string | null;
  lighting_hint: string | null;
  pause_before_ms: number;
  scene_id?: string | null;
  scene_data?: Record<string, unknown> | null;
  duration_ms?: number | null;
}

export interface ContentEvent {
  event_id: string;
  session_id: string;
  timestamp: string;
  category: EventCategory;
  event_type: string;
  actor_id: string | null;
  target_audience: AudienceTarget;
  target_player_id: string | null;
  payload: Record<string, unknown>;
  presentation_hints: PresentationHints;
  sequence_number: number;
}

export interface PlayerInput {
  kind: "action" | "dialogue";
  content: string;
}

export interface CharacterDetail {
  session_id: string;
  character_id: string;
  participant_id: string;
  surface_type: SurfaceType;
  is_ai_controlled: boolean;
}

export type SurfaceType = "phone" | "shared_display" | "host";

export type MiniGameStatus =
  | "pending"
  | "active"
  | "paused"
  | "completed"
  | "timed_out"
  | "cancelled";

export interface MiniGameSubmissionResult {
  submissionId: string;
  isAccepted: boolean;
  rejectionReason?: string;
}

export interface MiniGameState {
  runId: string;
  gameId: string;
  definitionVersion?: string;
  status: MiniGameStatus;
  deadlineAt: string | null;
  clock?: { serverMs: number; localMs: number };
  runtimeState?: Record<string, unknown>;
  presentation?: Record<string, unknown>;
  phaseState?: Record<string, unknown>;
  playerNames?: Record<string, string>;
  // Each player's participant id, by their character id.
  participantIds?: Record<string, string>;
  resultHold?: {
    phaseEntry: number;
    standing: string[][];
    rewards?: Array<{ participant_id: string; amount: number }>;
    // One tap time, or one per pin with null for a pin missed.
    landingMarks?: Record<string, number | (number | null)[]>;
    claimCounts?: Record<string, number>;
    myReady?: boolean;
    readyCount?: number;
    playerCount?: number;
    paused?: boolean;
    secondsLeft?: number | null;
  };
  mySubmissions: MiniGameSubmissionResult[];
}

export type MiniGamePayload = Record<string, unknown>;
