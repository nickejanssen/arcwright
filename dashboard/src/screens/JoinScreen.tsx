// The join page (spec 0095 screen 2). Opening a join link first looks for a
// seat this phone already holds, so a closed tab or a second tap on the link
// never makes a second player.

import type { FormEvent } from "react";
import { useEffect, useRef, useState } from "react";
import { exchangePlayerToken } from "../api/auth";
import type { FirebaseAuthSession } from "../api/auth";
import { ApiError, JoinError, fetchLobbyState, joinLobby } from "../api/lobby";
import type { LobbyJoinResult, LobbyState } from "../api/lobby";
import { seatStore } from "../api/seatStore";
import type { SeatStore, StoredSeat } from "../api/seatStore";
import { copy } from "../shell/copy";

export interface JoinDeps {
  store: SeatStore;
  fetchLobby: (sessionId: string) => Promise<LobbyState>;
  join: (
    name: string,
    code: string,
    attemptKey: string,
  ) => Promise<LobbyJoinResult>;
  exchange: (customToken: string) => Promise<FirebaseAuthSession>;
  navigate: (path: "/play", gameId: string) => void;
}

const DEFAULT_DEPS: Omit<JoinDeps, "navigate"> = {
  store: seatStore,
  fetchLobby: (id) => fetchLobbyState(id),
  join: (name, code, attemptKey) => joinLobby(name, code, fetch, attemptKey),
  exchange: exchangePlayerToken,
};

// The engine's cap on a typed name; it is the engine that refuses.
const NAME_MAX_LENGTH = 16;

interface Props {
  code?: string;
  deps: Partial<JoinDeps> & Pick<JoinDeps, "navigate">;
}

function isFinished(status: string): boolean {
  return status === "completed" || status === "abandoned";
}

function failureText(error: unknown): string {
  if (error instanceof JoinError) {
    if (error.failure === "bad_code") return copy.join.errors.badCode;
    if (error.failure === "started") return copy.join.errors.started;
    if (error.failure === "room_full") return copy.join.errors.roomFull;
    if (error.failure === "name_refused") return copy.join.errors.nameRefused;
    if (error.failure === "name_too_long") return copy.join.errors.nameTooLong;
  }
  return copy.join.errors.failed;
}

export default function JoinScreen({ code: codeFromLink = "", deps }: Props) {
  const d: JoinDeps = { ...DEFAULT_DEPS, ...deps };
  const [name, setName] = useState("");
  const [code, setCode] = useState(codeFromLink.toUpperCase());
  const [error, setError] = useState<string | null>(() =>
    new URLSearchParams(window.location.search).has("retry")
      ? copy.retry.enterCode
      : null,
  );
  // A free name the engine offered in place of one that is taken.
  const [suggestion, setSuggestion] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [retrySeat, setRetrySeat] = useState<StoredSeat | null>(null);
  // A seat the engine already made but this browser would not keep. Trying
  // again saves this one; it never joins a second time.
  const unsavedSeat = useRef<Omit<StoredSeat, "savedAt"> | null>(null);
  // True while a stored seat is being checked, so the form does not flash.
  const [resuming, setResuming] = useState(
    () =>
      (codeFromLink
        ? d.store.findByCode(codeFromLink)
        : d.store.mostRecent()) !== null,
  );

  function resumeSeat(seat: StoredSeat) {
    d.store.touch(seat.gameId);
    try {
      d.navigate("/play", seat.gameId);
    } catch {
      setRetrySeat(seat);
    }
  }

  useEffect(() => {
    const seat = codeFromLink
      ? d.store.findByCode(codeFromLink)
      : d.store.mostRecent();
    if (!seat) return;
    let cancelled = false;
    d.fetchLobby(seat.gameId)
      .then((lobby) => {
        if (cancelled) return;
        if (isFinished(lobby.status)) {
          d.store.clear(seat.gameId);
          setResuming(false);
          return;
        }
        resumeSeat(seat);
      })
      .catch((e) => {
        if (cancelled) return;
        if (e instanceof ApiError && e.status === 404) {
          // The game is gone, so the seat is of no use.
          d.store.clear(seat.gameId);
          setResuming(false);
          return;
        }
        // The engine could not be reached; the phone page keeps trying.
        resumeSeat(seat);
      });
    return () => {
      cancelled = true;
    };
    // The deps object is rebuilt on every render; the link's code is what
    // decides which seat to look for.
  }, [codeFromLink]);

  function handleSubmit(e: FormEvent) {
    e.preventDefault();
    void joinAs(name);
  }

  async function joinAs(typed: string) {
    setSuggestion(null);
    if (!typed.trim()) {
      setError(copy.join.errors.noName);
      return;
    }
    const joinCode = code.trim().toUpperCase();
    if (!joinCode) {
      setError(copy.join.errors.noCode);
      return;
    }
    setLoading(true);
    setError(null);
    const pendingKey = `arcwright:pending-join:${joinCode}`;
    try {
      if (unsavedSeat.current?.joinCode !== joinCode) {
        let attemptKey = window.sessionStorage.getItem(pendingKey);
        if (!attemptKey) {
          const bytes = window.crypto.getRandomValues(new Uint8Array(32));
          attemptKey = Array.from(bytes, (byte) =>
            byte.toString(16).padStart(2, "0"),
          ).join("");
          window.sessionStorage.setItem(pendingKey, attemptKey);
        }
        const result = await d.join(typed.trim(), joinCode, attemptKey);
        const auth = await d.exchange(result.player_token);
        unsavedSeat.current = {
          gameId: result.session_id,
          joinCode,
          participantId: result.participant_id,
          characterId: result.character_id,
          displayName: result.display_name,
          joinToken: result.join_token,
          auth,
        };
      }
      if (!d.store.save(unsavedSeat.current)) {
        // Going on would bounce this phone back here with no seat.
        setError(copy.join.errors.cannotSave);
        setLoading(false);
        return;
      }
      d.navigate("/play", unsavedSeat.current.gameId);
      unsavedSeat.current = null;
      try {
        window.sessionStorage.removeItem(pendingKey);
      } catch {
        // The authenticated seat was already saved.
      }
    } catch (e) {
      if (e instanceof JoinError && e.failure === "name_taken") {
        setSuggestion(e.suggestion);
        setError(
          e.suggestion
            ? copy.join.nameTakenOffer(typed.trim(), e.suggestion)
            : copy.join.errors.nameTaken,
        );
      } else {
        setError(failureText(e));
      }
      setLoading(false);
    }
  }

  if (resuming) {
    return (
      <div className="sh-phone">
        <main className="sh-phone-body">
          {retrySeat ? (
            <>
              <p className="sh-error" role="alert">
                {copy.join.errors.cannotSave}
              </p>
              <button
                className="sh-button"
                type="button"
                onClick={() => resumeSeat(retrySeat)}
              >
                {copy.join.submit}
              </button>
            </>
          ) : (
            <p className="sh-line">{copy.join.resuming}</p>
          )}
        </main>
      </div>
    );
  }

  return (
    <div className="sh-phone">
      <header className="sh-phone-bar">
        <span className="sh-brand">{copy.brand}</span>
      </header>
      <main className="sh-phone-body">
        <form onSubmit={handleSubmit} className="sh-form">
          <label className="sh-label" htmlFor="name">
            {copy.join.nameLabel}
          </label>
          <input
            id="name"
            className="sh-input"
            type="text"
            value={name}
            onChange={(e) => {
              setName(e.target.value);
              setError(null);
              setSuggestion(null);
            }}
            maxLength={NAME_MAX_LENGTH}
            disabled={loading}
            autoComplete="given-name"
          />

          <label className="sh-label" htmlFor="code">
            {copy.join.codeLabel}
          </label>
          <input
            id="code"
            className="sh-input sh-input-code"
            type="text"
            value={code}
            onChange={(e) => setCode(e.target.value.toUpperCase())}
            maxLength={8}
            disabled={loading}
            autoCapitalize="characters"
          />

          {error && (
            <p role="alert" className="sh-error">
              {error}
            </p>
          )}

          {suggestion && (
            <button
              type="button"
              className="sh-button"
              disabled={loading}
              onClick={() => {
                setName(suggestion);
                void joinAs(suggestion);
              }}
            >
              {copy.join.joinAs(suggestion)}
            </button>
          )}

          <button type="submit" className="sh-button" disabled={loading}>
            {loading ? copy.join.joining : copy.join.submit}
          </button>
        </form>
      </main>
    </div>
  );
}
