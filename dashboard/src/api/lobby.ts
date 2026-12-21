const BASE = "/v1";

export interface LobbyPlayer {
  participant_id: string;
  character_id: string;
  display_name: string | null;
  title?: string | null;
}

export interface LobbyState {
  session_id: string;
  join_code: string | null;
  status: string;
  current_beat_id: string;
  is_terminal: boolean;
  min_players: number;
  player_count: number;
  has_alternate_opening?: boolean;
  players: LobbyPlayer[];
  tonight?: Array<{ game: string; prize: number }>;
  // In a room that a new one replaced, the new room's code.
  successor_join_code?: string | null;
  retry_session_id?: string | null;
}

export interface LobbyJoinResult {
  participant_id: string;
  session_id: string;
  display_name: string;
  character_id: string;
  player_token: string;
  join_token?: string;
}

// An answer from the engine with a status the screens can act on.
export class ApiError extends Error {
  readonly status: number;
  constructor(message: string, status: number) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}

// Why a join was refused. The words for each live in shell/copy.ts.
export type JoinFailure =
  | "bad_code"
  | "started"
  | "room_full"
  | "name_refused"
  | "name_too_long"
  | "name_taken"
  | "failed";

export class JoinError extends Error {
  readonly failure: JoinFailure;
  // With "name_taken", a free name the engine offers, or null.
  readonly suggestion: string | null;
  constructor(
    failure: JoinFailure,
    status: number,
    suggestion: string | null = null,
  ) {
    super(`Join failed: ${status}`);
    this.name = "JoinError";
    this.failure = failure;
    this.suggestion = suggestion;
  }
}

export async function fetchLobbyState(
  sessionId: string,
  fetcher: typeof fetch = fetch,
): Promise<LobbyState> {
  const res = await fetcher(`${BASE}/sessions/${sessionId}/lobby`);
  if (!res.ok) {
    throw new ApiError(`Lobby fetch failed: ${res.status}`, res.status);
  }
  return res.json() as Promise<LobbyState>;
}

export async function joinLobby(
  name: string,
  joinCode: string,
  fetcher: typeof fetch = fetch,
  joinAttemptKey?: string,
): Promise<LobbyJoinResult> {
  const res = await fetcher(`${BASE}/lobby-join`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      name,
      join_code: joinCode.toUpperCase(),
      join_attempt_key: joinAttemptKey,
    }),
  });
  if (res.status === 404) throw new JoinError("bad_code", 404);
  if (res.status === 409) {
    const body = await res.json().catch(() => null);
    if (body?.detail?.code === "name_taken") {
      const suggestion: unknown = body.detail.suggestion;
      throw new JoinError(
        "name_taken",
        409,
        typeof suggestion === "string" && suggestion ? suggestion : null,
      );
    }
    throw new JoinError(
      body?.detail?.code === "room_full" ? "room_full" : "started",
      409,
    );
  }
  if (res.status === 422) {
    // The engine's check on typed names (AW-399).
    const body = await res.json().catch(() => null);
    const code = String(body?.detail?.code ?? "");
    if (code.startsWith("name_")) {
      throw new JoinError(
        code === "name_too_long" ? "name_too_long" : "name_refused",
        422,
      );
    }
  }
  if (!res.ok) throw new JoinError("failed", res.status);
  return res.json() as Promise<LobbyJoinResult>;
}

export interface RetryState {
  available: boolean;
  session_id: string | null;
  join_code: string | null;
}

export async function readRetry(
  sessionId: string,
  token: string,
): Promise<RetryState> {
  const res = await fetch(`${BASE}/sessions/${sessionId}/me/retry`, {
    headers: { Authorization: `Bearer ${token}` },
  });
  if (!res.ok) throw new ApiError("Retry unavailable", res.status);
  return res.json();
}

export interface RetryStarted extends RetryState {
  claim: LobbyJoinResult | null;
}

export function getOrCreateAttemptKey(storageKey: string): string {
  let key = window.sessionStorage.getItem(storageKey);
  if (!key) {
    key = Array.from(
      window.crypto.getRandomValues(new Uint8Array(32)),
      (byte) => byte.toString(16).padStart(2, "0"),
    ).join("");
    window.sessionStorage.setItem(storageKey, key);
  }
  return key;
}

export async function startRetry(
  sessionId: string,
  token: string,
  oldJoinToken: string,
  joinAttemptKey: string,
): Promise<RetryStarted> {
  const res = await fetch(`${BASE}/sessions/${sessionId}/host/retry`, {
    method: "POST",
    headers: {
      Authorization: `Bearer ${token}`,
      "Content-Type": "application/json",
    },
    body: JSON.stringify({
      join_token: oldJoinToken,
      join_attempt_key: joinAttemptKey,
    }),
  });
  if (!res.ok) throw new ApiError("Retry failed", res.status);
  return res.json();
}

export async function claimRetry(
  sessionId: string,
  joinToken: string,
  joinAttemptKey: string,
): Promise<LobbyJoinResult> {
  const res = await fetch(`${BASE}/sessions/${sessionId}/me/claim-seat`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      join_token: joinToken,
      join_attempt_key: joinAttemptKey,
    }),
  });
  if (!res.ok) throw new ApiError("Claim failed", res.status);
  return res.json();
}
