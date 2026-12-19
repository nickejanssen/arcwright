// The Start menu's actions. Each one is a single call to an existing engine
// route; the engine decides whether it is allowed and what follows. Nothing
// here knows a game rule.

import { ApiError } from "./lobby";

export interface Controls {
  start(alternateOpening?: boolean): Promise<void>;
  pause(): Promise<void>;
  resume(): Promise<void>;
  // With the phase entry the host saw, a late or repeated tap does nothing
  // once the game has moved past it.
  moveOn(phaseEntry?: number): Promise<void>;
  // Turns a host-paced step's page; names the visit and page the host saw.
  nextPage(phaseEntry: number, fromPage: number): Promise<void>;
  end(): Promise<void>;
  resolveMiniGame(): Promise<void>;
  cancelMiniGame(): Promise<void>;
}

export function createControls(
  sessionId: string,
  getToken: () => Promise<string>,
  fetcher: typeof fetch = fetch,
): Controls {
  const base = `/v1/sessions/${encodeURIComponent(sessionId)}`;

  async function post(path: string, body?: unknown): Promise<Response> {
    const token = await getToken();
    const res = await fetcher(`${base}${path}`, {
      method: "POST",
      headers: {
        Authorization: `Bearer ${token}`,
        ...(body === undefined ? {} : { "Content-Type": "application/json" }),
      },
      ...(body === undefined ? {} : { body: JSON.stringify(body) }),
    });
    if (!res.ok)
      throw new ApiError(`Request failed: ${res.status}`, res.status);
    return res;
  }

  // The running mini-game's run is public on the display route.
  async function activeRunId(): Promise<string> {
    const res = await fetcher(`${base}/mini-games/active/display`);
    if (!res.ok) throw new ApiError("No mini-game is running.", res.status);
    return ((await res.json()) as { run_id: string }).run_id;
  }

  async function hostCommand(command: "resolve" | "cancel"): Promise<void> {
    const runId = await activeRunId();
    await post(`/mini-games/${encodeURIComponent(runId)}/host-commands`, {
      command,
    });
  }

  return {
    start: async (alternateOpening) =>
      void (await post(
        "/start",
        alternateOpening ? { alternate_opening: true } : undefined,
      )),
    pause: async () => void (await post("/pause")),
    resume: async () => void (await post("/resume")),
    moveOn: async (phaseEntry) =>
      void (await post(
        "/round/move-on",
        typeof phaseEntry === "number"
          ? { phase_entry: phaseEntry }
          : undefined,
      )),
    nextPage: async (phaseEntry, fromPage) =>
      void (await post("/round/next-page", {
        phase_entry: phaseEntry,
        from_page: fromPage,
      })),
    end: async () => void (await post("/end")),
    resolveMiniGame: () => hostCommand("resolve"),
    cancelMiniGame: () => hostCommand("cancel"),
  };
}
