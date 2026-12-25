// Reads GET /v1/sessions/{id}/room (AW-331): the engine's public answer to
// "where is the game". It needs no sign-in, so the TV can read it, and it
// carries the round's title, the phase and its entry number, the clock, the
// lines and each seated player's ready flag. The screens show this; they never
// work it out.

import { ApiError } from "./lobby";

export interface RoundPlayer {
  // Used to tell which seat is this phone's. It is never shown.
  participantId: string;
  name: string | null;
  ready: boolean;
  locked?: boolean;
  // Whether this player has answered the survey. Never what they said.
  answeredSurvey?: boolean;
  isHost?: boolean;
  budget?: number | null;
  wins?: number | null;
}

// The rules step shown before a timed phase starts. A mini-game names its
// package, whose own rules card the screens show.
export interface RoundBriefing {
  gameId: string | null;
  definitionVersion: string | null;
  tieBreakAttempt?: number | null;
}

// The public part of the result: who solved it, who won and by which rule.
export interface RoundResult {
  decided_by: string;
  winner_deferred?: boolean;
  winners: Array<{
    participant_id: string;
    proof: { label: string; concept_id?: string } | null;
  }>;
  players: Array<{
    participant_id: string;
    solved: boolean;
    correct_count?: number | null;
  }>;
  // Nobody named the culprit: nothing says which answer was right.
  solution_sealed?: boolean;
  // How many cards a report has; missing on an old saved result.
  report_size?: number | null;
  // With nobody solving it, the most cards right still wins.
  closest_wins?: boolean;
}

// The shared site plan while the room is sleuthing. Public: it names the
// places, who found something at each, and what players chose to show
// (an object's name and the key of its drawing, never its text).
export interface PlanObject {
  label: string;
  // A few words the TV prints in place of the long label; null when the case
  // gives none.
  name: string | null;
  drawing: string | null;
}

export interface PlanPlace {
  subjectId: string;
  // The number the place's pin wears, the same on every phone and the TV.
  number: number;
  kind: string;
  label: string;
  name: string | null;
  x: number;
  y: number;
  // Participant IDs who found something here, in order.
  visitors: string[];
  // Somebody has searched here in this game, this round or an earlier one.
  searched?: boolean;
}

// The place on the map a player searched last. Says they went there, never what
// they found. A visit to anything off the map is not here. `seq` goes up by one
// with each move.
export interface PlanWhereabouts {
  seq: number;
  participantId: string;
  subjectId: string;
}

// One find a player chose to show the room, kept for the whole game. The
// number is the pin of the place it was found at on this round's plan; null
// when that place is not on it (a person, a brief, an earlier round's place).
export interface PlanCard {
  seq: number;
  participantId: string;
  subjectId: string;
  subjectLabel: string;
  subjectName: string | null;
  number: number | null;
  found: PlanObject[];
}

// A subject reacted to a finding a player showed. Public: who, and which
// subject. Never what was asked, shown or said.
export interface PlanSquirm {
  seq: number;
  participantId: string;
  subjectId: string;
  subjectLabel: string;
  subjectName: string | null;
}

export interface RoundState {
  sessionStatus: string;
  // The round's title, written by the case author (the beat's name).
  beatName: string | null;
  phase: string | null;
  // The number of this visit to the phase; ready names it so a stale tap
  // changes nothing.
  phaseEntry: number | null;
  status: "running" | "paused" | "ended" | null;
  secondsLeft: number | null;
  readyCount: number;
  playerCount: number;
  players: RoundPlayer[];
  lines: Array<Record<string, unknown>>;
  // A code for something the room should be told, such as a stuck mini-game.
  notice?: string | null;
  // Set while the rules are on screen and the timer has not started.
  briefing?: RoundBriefing | null;
  // True when only the host moves this phase on.
  hostPaced?: boolean;
  // On a host-paced step, the page of its words the host has turned to, from 0.
  hostPage?: number;
  // The participants the game is waiting for, in seat order. Empty when it
  // waits for nobody in particular.
  waitingFor?: string[];
  eligibleToPlay?: string[];
  nextGame?: { gameId: string; prize: number } | null;
  // The shared site plan; null or absent outside a sleuthing phase and Last
  // Call. In Last Call it holds only the places and where everyone ended up.
  plan?: {
    places: PlanPlace[];
    cards: PlanCard[];
    squirms?: PlanSquirm[];
    activity?: Array<{ seq: number; kind: string }>;
    inactive?: boolean;
    visitRevision?: number;
    whereabouts?: PlanWhereabouts[];
  } | null;
  closing?: {
    reveal?: {
      players: Array<{
        participant_id: string;
        answer: { value?: string; label: string } | null;
      }>;
    } | null;
    result?: RoundResult | null;
    // In the engine's order.
    recap?: {
      awards?: Array<{
        kind:
          | "investigations_used"
          | "subjects_looked_into"
          | "investigations_left";
        participants: string[];
      }>;
      lines: Array<{
        participant_id: string;
        text: string;
        hints?: Record<string, unknown>;
      }>;
    } | null;
  } | null;
}

interface RoomWire {
  session_status: string;
  round_title?: string | null;
  phase?: string | null;
  phase_entry?: number | null;
  seconds_left?: number | null;
  paused?: boolean;
  over?: boolean;
  ready_count?: number;
  player_count?: number;
  players?: Array<{
    participant_id: string;
    display_name?: string | null;
    ready?: boolean;
    locked?: boolean;
    answered_survey?: boolean;
    is_host?: boolean;
    budget?: number | null;
    wins?: number | null;
  }>;
  briefing?: {
    game_id?: string | null;
    definition_version?: string | null;
    tie_break_attempt?: number | null;
  } | null;
  host_paced?: boolean;
  host_page?: number;
  waiting_for?: string[];
  eligible_to_play?: string[];
  next_game?: { game_id: string; prize: number } | null;
  plan?: {
    places: Array<{
      subject_id: string;
      number: number;
      kind: string;
      label: string;
      name?: string | null;
      x: number;
      y: number;
      visitors: string[];
      searched?: boolean;
    }>;
    cards: Array<{
      seq: number;
      participant_id: string;
      subject_id: string;
      subject_label: string;
      subject_name?: string | null;
      number?: number | null;
      found: Array<{
        label: string;
        name?: string | null;
        drawing?: string | null;
      }>;
    }>;
    squirms?: Array<{
      seq: number;
      participant_id: string;
      subject_id: string;
      subject_label: string;
      subject_name?: string | null;
    }>;
    activity?: Array<{ seq: number; kind: string }>;
    inactive?: boolean;
    visit_revision?: number;
    whereabouts?: Array<{
      seq: number;
      participant_id: string;
      subject_id: string;
    }>;
  } | null;
  lines?: Array<Record<string, unknown>>;
  closing?: RoundState["closing"];
  notice?: string | null;
}

// The room view says whether the game is over or paused; the screens' table
// reads one status word, so the flags become it here.
function statusOf(wire: RoomWire): RoundState["status"] {
  if (wire.over) return "ended";
  if (wire.paused) return "paused";
  return wire.phase ? "running" : null;
}

// An unknown game is "no round", not an error: the lobby read reports it.
export async function fetchRound(
  sessionId: string,
  fetcher: typeof fetch = fetch,
): Promise<RoundState | null> {
  const res = await fetcher(`/v1/sessions/${sessionId}/room`);
  if (res.status === 404) return null;
  if (!res.ok) throw new ApiError("room read failed", res.status);
  const wire = (await res.json()) as RoomWire;
  return {
    sessionStatus: wire.session_status,
    beatName: wire.round_title ?? null,
    phase: wire.phase ?? null,
    phaseEntry: wire.phase_entry ?? null,
    status: statusOf(wire),
    secondsLeft: wire.seconds_left ?? null,
    readyCount: wire.ready_count ?? 0,
    playerCount: wire.player_count ?? 0,
    players: (wire.players ?? []).map((p) => ({
      participantId: p.participant_id,
      name: p.display_name ?? null,
      ready: Boolean(p.ready),
      locked: Boolean(p.locked),
      answeredSurvey: Boolean(p.answered_survey),
      isHost: Boolean(p.is_host),
      budget: p.budget ?? null,
      wins: p.wins ?? null,
    })),
    briefing: wire.briefing
      ? {
          gameId: wire.briefing.game_id ?? null,
          definitionVersion: wire.briefing.definition_version ?? null,
          ...(wire.briefing.tie_break_attempt == null
            ? {}
            : { tieBreakAttempt: wire.briefing.tie_break_attempt }),
        }
      : null,
    hostPaced: Boolean(wire.host_paced),
    hostPage: wire.host_page ?? 0,
    waitingFor: wire.waiting_for ?? [],
    eligibleToPlay: wire.eligible_to_play ?? [],
    nextGame: wire.next_game
      ? { gameId: wire.next_game.game_id, prize: wire.next_game.prize }
      : null,
    plan: wire.plan
      ? {
          activity: wire.plan.activity ?? [],
          inactive: wire.plan.inactive ?? false,
          visitRevision: wire.plan.visit_revision,
          whereabouts: (wire.plan.whereabouts ?? []).map((w) => ({
            seq: w.seq,
            participantId: w.participant_id,
            subjectId: w.subject_id,
          })),
          places: wire.plan.places.map((p) => ({
            subjectId: p.subject_id,
            number: p.number,
            kind: p.kind,
            label: p.label,
            name: p.name ?? null,
            x: p.x,
            y: p.y,
            visitors: p.visitors,
            searched: p.searched ?? false,
          })),
          cards: wire.plan.cards.map((c) => ({
            seq: c.seq,
            participantId: c.participant_id,
            subjectId: c.subject_id,
            subjectLabel: c.subject_label,
            subjectName: c.subject_name ?? null,
            number: c.number ?? null,
            found: c.found.map((f) => ({
              label: f.label,
              name: f.name ?? null,
              drawing: f.drawing ?? null,
            })),
          })),
          squirms: (wire.plan.squirms ?? []).map((q) => ({
            seq: q.seq,
            participantId: q.participant_id,
            subjectId: q.subject_id,
            subjectLabel: q.subject_label,
            subjectName: q.subject_name ?? null,
          })),
        }
      : null,
    lines: wire.lines ?? [],
    closing: wire.closing ?? null,
    notice: wire.notice ?? null,
  };
}
