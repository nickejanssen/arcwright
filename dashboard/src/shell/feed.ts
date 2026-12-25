// Keeps a screen current. It reads the lobby and round routes when asked, when
// the event stream signals, and on a steady poll, so a stream that is down or a
// restarted engine never leaves a screen stale. It decides nothing.

import type { EventSignal } from "../api/events";
import { ApiError } from "../api/lobby";
import type { LobbyState } from "../api/lobby";
import type { RoundState } from "../api/round";

export interface FeedState {
  lobby: LobbyState | null;
  round: RoundState | null;
  // The engine could not be reached (it may be starting again).
  unreachable: boolean;
  // The engine answered that this game does not exist.
  gone: boolean;
  // The game has not been readable yet, and it is too soon to call it gone.
  opening?: boolean;
}

// How long a game that has never answered may answer "not found" before it is
// taken to be gone.
const OPENING_MS = 10_000;

export const INITIAL_FEED: FeedState = {
  lobby: null,
  round: null,
  unreachable: false,
  gone: false,
};

export interface FeedDeps {
  fetchLobby(): Promise<LobbyState>;
  fetchRound(): Promise<RoundState | null>;
  subscribe(onSignal: (signal: EventSignal) => void): () => void;
  // Runs `tick` on a steady beat and returns a function that stops it.
  every(tick: () => void): () => void;
  onState(state: FeedState): void;
  // The clock, in milliseconds. Tests pass their own.
  now?: () => number;
}

export function startFeed(deps: FeedDeps): () => void {
  let stopped = false;
  let reading = false;
  let again = false;
  let state = INITIAL_FEED;
  const now = deps.now ?? Date.now;
  const startedAt = now();

  function publish(next: FeedState): void {
    state = next;
    if (!stopped) deps.onState(state);
  }

  async function read(): Promise<void> {
    // One read at a time; a signal that arrives mid-read asks for one more.
    if (reading) {
      again = true;
      return;
    }
    reading = true;
    try {
      do {
        again = false;
        try {
          const lobby = await deps.fetchLobby();
          try {
            const round = await deps.fetchRound();
            publish({ lobby, round, unreachable: false, gone: false });
          } catch {
            // A failed read is not "no round": the last one stays on screen.
            publish({
              lobby,
              round: state.round,
              unreachable: true,
              gone: false,
            });
          }
        } catch (error) {
          const missing = error instanceof ApiError && error.status === 404;
          const opening =
            missing && state.lobby === null && now() - startedAt < OPENING_MS;
          publish({
            ...state,
            unreachable: !missing,
            gone: missing && !opening,
            opening,
          });
        }
      } while (again && !stopped);
    } finally {
      reading = false;
    }
  }

  void read();
  const stopSignals = deps.subscribe(() => void read());
  const stopBeat = deps.every(() => void read());
  return () => {
    stopped = true;
    stopSignals();
    stopBeat();
  };
}
