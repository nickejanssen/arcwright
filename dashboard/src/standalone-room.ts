import type {
  MiniGameDefinition,
  MiniGameRenderer,
  SurfaceLifecycle,
} from "./mini-game-kit/index";
import type {
  MiniGameState,
  MiniGameSubmissionResult,
} from "./mini-game-kit/wire-types";

interface Seat {
  token: string;
  character_id: string;
  participant_id: string;
}

interface Room {
  players: string[];
  revision?: number;
  canStart?: boolean;
  game: (MiniGameState & { stalled?: boolean }) | null;
  definition: MiniGameDefinition | null;
}

class RoomError extends Error {
  constructor(
    readonly status: number,
    message: string,
  ) {
    super(message);
  }
}

export function mountRoom(
  root: HTMLElement,
  renderer: MiniGameRenderer,
  fetcher = fetch,
): () => void {
  const seatKey = `${renderer.gameId}-seat`;
  const doc = root.ownerDocument;
  const view = doc.defaultView!;
  const hostKey = seatKey + "-host";
  const fragment = new URLSearchParams(view.location.hash.slice(1));
  const hostFromLink = fragment.get("host");
  if (hostFromLink) {
    view.sessionStorage.setItem(hostKey, hostFromLink);
    fragment.delete("host");
    const remaining = fragment.toString();
    view.history.replaceState(
      null,
      "",
      view.location.pathname +
        view.location.search +
        (remaining ? "#" + remaining : ""),
    );
  }
  const hostToken = view.sessionStorage.getItem(hostKey);
  const revision = Number(
    doc.querySelector<HTMLMetaElement>('meta[name="room-revision"]')?.content,
  );
  const form = root.querySelector<HTMLFormElement>("form")!;
  const input = root.querySelector<HTMLInputElement>("#name")!;
  const code = root.querySelector<HTMLInputElement>("#room-code");
  const codeField = root.querySelector<HTMLElement>("#room-code-field");
  const enforceCode =
    doc.querySelector<HTMLMetaElement>('meta[name="room-access"]')?.content ===
    "code";
  if (codeField && code) {
    codeField.hidden = !enforceCode || Boolean(hostFromLink);
    code.required = enforceCode && !hostToken;
  }
  const joinButton = form.querySelector<HTMLButtonElement>(
    'button[type="submit"]',
  )!;
  const setup = root.querySelector<HTMLElement>("#room-setup")!;
  const lobby = root.querySelector<HTMLElement>("#lobby")!;
  const lobbyAction = root.querySelector<HTMLElement>("#lobby-action");
  const players = root.querySelector<HTMLUListElement>("#players")!;
  const stage = root.querySelector<HTMLElement>("#game")!;
  const start = root.querySelector<HTMLButtonElement>("#start")!;
  const message = root.querySelector<HTMLElement>("#message")!;
  const stored = view.sessionStorage.getItem(seatKey);
  let seat: Seat | null = stored ? JSON.parse(stored) : null;
  let active: MiniGameState | null = null;
  let lifecycle: SurfaceLifecycle | null = null;
  let lastGame = "";
  let lastPlayers = "";
  let stopped = false;
  let pending = false;
  let poll: number | undefined;

  async function request<T>(path: string, body?: object): Promise<T> {
    const headers = new Headers();
    if (seat) headers.set("Authorization", `Bearer ${seat.token}`);
    if (hostToken) headers.set("X-Room-Host", hostToken);
    if (body) headers.set("Content-Type", "application/json");
    const response = await fetcher(path, {
      method: body ? "POST" : "GET",
      headers,
      body: body ? JSON.stringify(body) : undefined,
      cache: "no-store",
    });
    if (!response.ok) {
      const error = await response.json().catch(() => ({}));
      throw new RoomError(
        response.status,
        typeof error.detail === "string" ? error.detail : "Try again.",
      );
    }
    return response.json();
  }

  function renderResult(
    standing: string[][],
    names: Record<string, string>,
  ): void {
    const title = doc.createElement("h3");
    title.textContent = "Final standing";
    const label = (tier: string[]) =>
      tier.map((id) => names[id] ?? "Player").join(", ");
    const winner = doc.createElement("p");
    const first = standing[0] ?? [];
    if (first.length) {
      winner.textContent = `${first.length === 1 ? "Winner" : "Winners"}: ${label(first)}`;
    }
    const ranking = doc.createElement("ol");
    for (const tier of standing) {
      const item = doc.createElement("li");
      item.textContent = label(tier);
      ranking.append(item);
    }
    stage.replaceChildren(title, winner, ranking);
  }

  function render(room: Room): void {
    form.hidden = true;
    lobby.hidden = room.game !== null;
    stage.hidden = room.game === null;
    start.hidden =
      room.canStart === false ||
      (room.game !== null && !room.game.resultHold && !room.game.stalled);
    if (lobbyAction) {
      lobbyAction.textContent =
        room.canStart === false
          ? "Waiting for the host to start."
          : "Press Start when everyone is seated.";
    }
    start.textContent = room.game ? "Play again" : "Start";
    const names = JSON.stringify(room.players);
    if (names !== lastPlayers) {
      players.replaceChildren(
        ...room.players.map((name) => {
          const item = doc.createElement("li");
          item.textContent = name;
          return item;
        }),
      );
      lastPlayers = names;
    }
    const game = room.game;
    if (!game || !seat || !room.definition) return;
    const signature = JSON.stringify(game);
    if (game.stalled) {
      lifecycle?.unmount();
      lifecycle = null;
      stage.replaceChildren(
        Object.assign(doc.createElement("p"), {
          textContent: "That game got stuck, so we're moving on.",
        }),
      );
    } else if (game.resultHold) {
      lifecycle?.unmount();
      lifecycle = null;
      if (signature !== lastGame) {
        renderResult(game.resultHold.standing, game.playerNames ?? {});
      }
    } else if (!lifecycle || active?.runId !== game.runId) {
      lifecycle?.unmount();
      lifecycle = renderer.mount(stage, {
        surface: "phone",
        sessionId: "standalone",
        participantId: seat.participant_id,
        characterId: seat.character_id,
        definition: room.definition,
        state: game,
        submit: (payload, submissionId) =>
          request<MiniGameSubmissionResult>("/api/answer", {
            run_id: game.runId,
            submission_id: submissionId,
            payload,
          }),
        onEvent: () => () => {},
        reportPerf: () => {},
      });
    } else if (signature !== lastGame) {
      lifecycle.update(game);
    }
    active = game;
    lastGame = signature;
  }

  async function refresh(job: () => Promise<Room>): Promise<void> {
    if (stopped || pending) return;
    pending = true;
    try {
      const room = await job();
      if (stopped) return;
      if (
        Number.isFinite(revision) &&
        room.revision !== undefined &&
        revision !== room.revision
      ) {
        view.location.reload();
        return;
      }
      render(room);
      message.textContent = "";
    } catch (error) {
      if (stopped) return;
      if (
        !seat &&
        error instanceof RoomError &&
        error.status === 403 &&
        enforceCode &&
        codeField &&
        code
      ) {
        codeField.hidden = false;
        code.required = true;
      }
      if (error instanceof RoomError && error.status === 401) {
        seat = null;
        view.sessionStorage.removeItem(seatKey);
        lifecycle?.unmount();
        lifecycle = null;
        active = null;
        form.hidden = false;
        lobby.hidden = stage.hidden = start.hidden = true;
      }
      message.textContent =
        error instanceof RoomError
          ? error.message
          : seat
            ? "Waiting for the room to reconnect. Check that PowerShell is still running."
            : "Can't reach the room. Check that PowerShell is still running, then try Join again.";
    } finally {
      pending = false;
    }
  }

  const read = () => request<Room>("/api/room");

  function join(event: Event) {
    event.preventDefault();
    if (stopped || pending) return;
    joinButton.disabled = true;
    joinButton.textContent = "Joining…";
    void refresh(async () => {
      seat = await request<Seat>("/api/join", {
        name: input.value,
        ...(enforceCode ? { code: code?.value ?? "" } : {}),
      });
      view.sessionStorage.setItem(seatKey, JSON.stringify(seat));
      form.hidden = true;
      return read();
    }).finally(() => {
      joinButton.disabled = false;
      joinButton.textContent = "Join";
    });
  }

  function begin() {
    void refresh(() =>
      request<Room>("/api/start", { previous_run: active?.runId ?? null }),
    );
  }

  async function pollRoom() {
    if (seat) await refresh(read);
    if (!stopped) poll = view.setTimeout(() => void pollRoom(), 450);
  }

  form.addEventListener("submit", join);
  start.addEventListener("click", begin);
  setup.hidden = true;
  form.hidden = seat !== null;
  void pollRoom();
  return () => {
    stopped = true;
    view.clearTimeout(poll);
    form.removeEventListener("submit", join);
    start.removeEventListener("click", begin);
    lifecycle?.unmount();
  };
}
