// Browser-side glue: fetch state, open SSE direct to Arcwright, mount the
// right renderer, handle reconnect, report perf. The Worker is not in the
// data path; the player token scopes Arcwright's stream and submission
// endpoints for this participant.

import type {
  ContentEvent,
  MiniGamePayload,
  MiniGameState,
  MiniGameSubmissionResult,
} from "../mini-game-kit/wire-types.js";
import type {
  MiniGameContext,
  MiniGameDefinition,
  MiniGameRenderer,
  Surface,
  SurfaceLifecycle,
} from "../mini-game-kit/index.js";
import { withAudienceGuard } from "../mini-game-kit/index.js";
import {
  createPerfReporter,
  type PerfTransport,
} from "../mini-game-kit/perf.js";
import {
  StageStates,
  buildActiveStageState,
  type StageState,
} from "./stage.js";
import type { RendererRegistry } from "./registry.js";

export interface RetryPolicy {
  maxRetries?: number;
  initialDelayMs?: number;
  // How long the stream may say nothing before the stage reads for itself.
  quietStreamMs?: number;
  // How long a finished game stays up while its result is awaited.
  resultWaitMs?: number;
}

export interface StageBootOptions {
  registry: RendererRegistry;
  baseUrl: string;
  sessionId: string;
  /**
   * The player's sign-in. Left out on the shared display (AW-330, spec 0095
   * decision 6): the TV holds no sign-in, so it reads the public display route
   * and the public event stream and sends no Authorization header.
   */
  token?: string;
  surface: Surface;
  participantId: string;
  characterId: string;
  loadDefinition(gameId: string, version: string): Promise<MiniGameDefinition>;
  view?: Window | null;
  fetcher?: typeof fetch;
  now?: () => number;
  perfTransport?: PerfTransport;
  /**
   * Aborting stops the boot: a boot still waiting for its first reply never
   * mounts, and a running one unmounts. Added in the dashboard copy (AW-329)
   * so a React effect cleanup can cancel a pending boot.
   */
  signal?: AbortSignal;
  retry?: RetryPolicy;
}

export interface StageController {
  refresh(): Promise<void>;
  unmount(): void;
}

interface StreamState {
  cancelled: boolean;
  lastSequence: number;
  reader: ReadableStreamDefaultReader<Uint8Array> | null;
}

interface ActiveMount {
  gameId: string;
  runId: string;
  lifecycle: SurfaceLifecycle;
  unsubscribeEvents: () => void;
}

const STAGE_STATE_ATTR = "data-mini-game-state";
// Present while the newest completed read of the game failed. The state
// attribute keeps saying what is drawn; this says whether it is current.
export const READ_FAILED_ATTR = "data-mini-game-read-failed";
const READ_FAILED = Symbol("read-failed");
const READ_UNAUTHORIZED = Symbol("read-unauthorized");
type ReadResult =
  | MiniGameState
  | null
  | typeof READ_FAILED
  | typeof READ_UNAUTHORIZED;
const DEFAULT_RECONNECT_MAX_RETRIES = 3;
const DEFAULT_RECONNECT_INITIAL_DELAY_MS = 250;
const BROKEN_STREAM_RETRY_MS = 1000;
const DEFAULT_QUIET_STREAM_MS = 5000;
const MAX_READ_RETRY_MS = 10_000;
// How long a finished game waits for its result, and how often it asks. Seen
// taking 3.3 seconds in a live game on 24 December 2026.
const RESULT_WAIT_MS = 8_000;
const RESULT_POLL_MS = 500;

// State-transition event types that drive a stage refresh.
const STATE_TRANSITION_EVENT_TYPES = new Set([
  "ballot_updated",
  "mini_game_started",
  "mini_game_completed",
  "mini_game_timed_out",
  "mini_game_cancelled",
  "mini_game_paused",
  "mini_game_resumed",
  "mini_game_result_hold",
  "mini_game_result_ready_changed",
  "mini_game_precision_press",
  "mini_game_claim",
  "mini_game_miss",
  "phase_changed",
]);

function setStageState(stage: HTMLElement, state: StageState): void {
  stage.setAttribute(STAGE_STATE_ATTR, state);
}

function performanceNow(view: Window | null): number {
  const perf = view?.performance;
  if (perf && typeof perf.now === "function") return perf.now();
  return Date.now();
}

function toSubmissionResult(
  submissionId: string,
  isAccepted: boolean,
  rejectionReason?: string | null,
): MiniGameSubmissionResult {
  if (rejectionReason !== null && rejectionReason !== undefined) {
    return { submissionId, isAccepted, rejectionReason };
  }
  return { submissionId, isAccepted };
}

function generateSubmissionId(
  state: MiniGameState,
  stream: StreamState,
  view: Window | null,
): string {
  const cryptoGlobal = (
    globalThis as { crypto?: { randomUUID?: () => string } }
  ).crypto;
  if (cryptoGlobal?.randomUUID) return cryptoGlobal.randomUUID();
  return `${state.runId}-${stream.lastSequence}-${performanceNow(view)}`;
}

export async function bootMiniGameStage(
  stage: HTMLElement,
  opts: StageBootOptions,
): Promise<StageController> {
  const view = opts.view ?? (typeof window !== "undefined" ? window : null);
  const doFetch = opts.fetcher ?? fetch;
  const baseUrl = opts.baseUrl.replace(/\/$/, "");
  const maxRetries = opts.retry?.maxRetries ?? DEFAULT_RECONNECT_MAX_RETRIES;
  const initialDelayMs =
    opts.retry?.initialDelayMs ?? DEFAULT_RECONNECT_INITIAL_DELAY_MS;
  const quietStreamMs = opts.retry?.quietStreamMs ?? DEFAULT_QUIET_STREAM_MS;
  const resultWaitMs = opts.retry?.resultWaitMs ?? RESULT_WAIT_MS;
  const stream: StreamState = {
    cancelled: false,
    lastSequence: 0,
    reader: null,
  };
  const eventListeners: Array<(event: ContentEvent) => void> = [];
  let active: ActiveMount | null = null;
  // Monotonic sequence used to invalidate stale in-flight refresh() calls.
  // Each refresh() captures its sequence at the start; after every await it
  // checks that no newer refresh has begun. This prevents double-mount on
  // concurrent state_transition events and on the boot/streamLoop overlap.
  let refreshSequence = 0;
  let playerNames: Record<string, string> = {};
  let participantIds: Record<string, string> = {};
  let lastState: MiniGameState | null = null;
  let namesLoading = false;
  let namesRetry: ReturnType<typeof setTimeout> | undefined;
  let namesAbort: AbortController | undefined;
  let resultPoll: ReturnType<typeof setTimeout> | undefined;
  // When the stream last brought an event, and whether a game was ever read.
  let lastEventAt = 0;
  let sawGame = false;
  let endedAt: number | undefined;
  let lastSeen = "";
  let unauthorizedReads = 0;
  let streamRunning = false;
  // Both reads answered 404: no run is live and no result is held. Nothing to
  // poll for until the live stream announces a new run.
  let confirmedDone = false;
  const isStale = (seq: number): boolean =>
    seq !== refreshSequence || opts.signal?.aborted === true;

  const perfReporterFor = (gameId: string) =>
    createPerfReporter({
      baseUrl,
      sessionId: opts.sessionId,
      token: opts.token ?? "",
      surface: opts.surface,
      gameId,
      participantId: opts.participantId,
      view,
      ...(opts.perfTransport ? { transport: opts.perfTransport } : {}),
    });

  // Iterating over a snapshot (slice) keeps event handlers that unsubscribe
  // mid-dispatch (via refresh → unmountActive → unsubscribeEvents) from
  // skipping their siblings in the original array.
  const dispatchEvent = (event: ContentEvent): void => {
    stream.lastSequence = Math.max(stream.lastSequence, event.sequence_number);
    for (const listener of eventListeners.slice()) {
      try {
        listener(event);
      } catch {
        // Renderer errors must not break the stream loop. Silently drop.
      }
    }
  };

  const guardedListener = (
    handler: (event: ContentEvent) => void,
  ): ((event: ContentEvent) => void) =>
    withAudienceGuard(
      { surface: opts.surface, participantId: opts.participantId },
      handler,
    );

  const subscribe = (handler: (event: ContentEvent) => void): (() => void) => {
    const guarded = guardedListener(handler);
    eventListeners.push(guarded);
    return () => {
      const idx = eventListeners.indexOf(guarded);
      if (idx >= 0) eventListeners.splice(idx, 1);
    };
  };

  // No token means no header at all, and the public display route.
  const authHeaders = (): Record<string, string> =>
    opts.token ? { Authorization: `Bearer ${opts.token}` } : {};

  const loadNames = async (runId: string): Promise<void> => {
    if (namesLoading) return;
    namesLoading = true;
    let succeeded = false;
    const controller = new AbortController();
    namesAbort = controller;
    let timeout: ReturnType<typeof setTimeout> | undefined;
    try {
      const lobby = await Promise.race([
        doFetch(
          `${baseUrl}/v1/sessions/${encodeURIComponent(opts.sessionId)}/lobby`,
          { signal: controller.signal },
        ),
        new Promise<Response>((_, reject) => {
          timeout = setTimeout(() => {
            controller.abort();
            reject(new Error("name lookup timed out"));
          }, 5000);
        }),
      ]);
      if (!lobby.ok) return;
      const body = (await lobby.json()) as {
        players?: Array<{
          character_id?: unknown;
          participant_id?: unknown;
          display_name?: unknown;
        }>;
      };
      const names: Record<string, string> = {};
      const seats: Record<string, string> = {};
      for (const player of body.players ?? []) {
        if (
          typeof player.character_id === "string" &&
          typeof player.participant_id === "string"
        )
          seats[player.character_id] = player.participant_id;
        if (
          typeof player.display_name !== "string" ||
          !player.display_name.trim()
        )
          continue;
        if (typeof player.character_id === "string")
          names[player.character_id] = player.display_name;
        if (typeof player.participant_id === "string")
          names[player.participant_id] = player.display_name;
      }
      if (
        stream.cancelled ||
        opts.signal?.aborted ||
        lastState?.runId !== runId
      )
        return;
      playerNames = names;
      participantIds = seats;
      succeeded = true;
      if (lastState && active && active.runId === lastState.runId) {
        lastState = { ...lastState, playerNames, participantIds };
        active.lifecycle.update(lastState);
      }
    } catch {
      // A later refresh retries the public names lookup.
    } finally {
      if (timeout !== undefined) clearTimeout(timeout);
      namesLoading = false;
      namesAbort = undefined;
      if (lastState && lastState.runId !== runId && !stream.cancelled) {
        void loadNames(lastState.runId);
      } else if (!succeeded && !stream.cancelled && !opts.signal?.aborted) {
        namesRetry = setTimeout(() => {
          namesRetry = undefined;
          if (lastState) void loadNames(lastState.runId);
        }, 2000);
      }
    }
  };

  const fetchResultState = async (): Promise<ReadResult> => {
    try {
      const result = await doFetch(
        `${baseUrl}/v1/sessions/${encodeURIComponent(opts.sessionId)}/mini-games/result/display`,
      );
      if (result.status === 404) return null;
      if (result.status === 401 && opts.surface === "phone")
        return READ_UNAUTHORIZED;
      if (!result.ok) return READ_FAILED;
      const data = (await result.json()) as {
        run_id: string;
        game_id: string;
        definition_version: string;
        phase_entry: number;
        deadline_at: string | null;
        standing: string[][];
        rewards?: Array<{ participant_id: string; amount: number }>;
        landing_marks?: Record<string, number | (number | null)[]>;
        claim_counts?: Record<string, number>;
      };
      let myReady = false;
      let readyCount: number | undefined;
      let playerCount: number | undefined;
      let paused = false;
      let secondsLeft: number | null = null;
      {
        const roomController = new AbortController();
        let roomTimeout: ReturnType<typeof setTimeout> | undefined;
        try {
          const room = await Promise.race([
            doFetch(
              `${baseUrl}/v1/sessions/${encodeURIComponent(opts.sessionId)}/room`,
              { signal: roomController.signal },
            ),
            new Promise<Response>((_, reject) => {
              roomTimeout = setTimeout(() => {
                roomController.abort();
                reject(new Error("room lookup timed out"));
              }, 1000);
            }),
          ]);
          if (room.ok) {
            const body = (await room.json()) as {
              phase_entry?: number;
              players?: Array<{ participant_id: string; ready: boolean }>;
              ready_count?: number;
              player_count?: number;
              paused?: boolean;
              seconds_left?: number | null;
            };
            if (body.phase_entry !== data.phase_entry) return null;
            myReady =
              body.phase_entry === data.phase_entry &&
              body.players?.some(
                (p) => p.participant_id === opts.participantId && p.ready,
              ) === true;
            readyCount = body.ready_count;
            playerCount = body.player_count;
            paused = body.paused === true;
            secondsLeft = body.seconds_left ?? null;
          }
        } catch {
          // The ready action remains idempotent when the room read fails.
        } finally {
          if (roomTimeout !== undefined) clearTimeout(roomTimeout);
        }
      }
      return {
        runId: data.run_id,
        gameId: data.game_id,
        definitionVersion: data.definition_version,
        status: "completed",
        deadlineAt: data.deadline_at,
        resultHold: {
          phaseEntry: data.phase_entry,
          standing: data.standing,
          rewards: data.rewards,
          landingMarks: data.landing_marks,
          claimCounts: data.claim_counts,
          myReady,
          readyCount,
          playerCount,
          paused,
          secondsLeft,
        },
        playerNames,
        mySubmissions: [],
      };
    } catch {
      return READ_FAILED;
    }
  };

  const fetchActiveState = async (): Promise<ReadResult> => {
    const url = `${baseUrl}/v1/sessions/${encodeURIComponent(opts.sessionId)}/mini-games/active${opts.token ? "" : "/display"}`;
    let res: Response;
    try {
      res = await doFetch(url, { headers: authHeaders() });
    } catch {
      return READ_FAILED;
    }
    if (res.status === 404) return fetchResultState();
    if (res.status === 401 && opts.surface === "phone")
      return READ_UNAUTHORIZED;
    if (!res.ok) return READ_FAILED;
    let body: unknown;
    try {
      body = await res.json();
    } catch {
      return READ_FAILED;
    }
    const data = body as {
      run_id: string;
      game_id: string;
      definition_version?: string | null;
      status: MiniGameState["status"];
      deadline_at: string | null;
      runtime_state?: Record<string, unknown> | null;
      presentation?: Record<string, unknown> | null;
      phase_state?: Record<string, unknown> | null;
      my_submissions: Array<{
        submission_id: string;
        is_accepted: boolean;
        rejection_reason?: string | null;
      }>;
    };
    const localMs = performanceNow(view);
    const serverTime = res.headers.get("X-Arcwright-Server-Time");
    const sample = serverTime ? Date.parse(serverTime) : NaN;
    return {
      runId: data.run_id,
      gameId: data.game_id,
      ...(data.definition_version
        ? { definitionVersion: data.definition_version }
        : {}),
      status: data.status,
      deadlineAt: data.deadline_at,
      ...(Number.isFinite(sample)
        ? {
            clock: {
              serverMs: sample,
              localMs,
            },
          }
        : {}),
      ...(data.runtime_state ? { runtimeState: data.runtime_state } : {}),
      ...(data.presentation ? { presentation: data.presentation } : {}),
      ...(data.phase_state ? { phaseState: data.phase_state } : {}),
      ...(opts.surface === "shared_display" ? { playerNames } : {}),
      mySubmissions: data.my_submissions.map((s) =>
        toSubmissionResult(s.submission_id, s.is_accepted, s.rejection_reason),
      ),
    };
  };

  const submitAction = async (
    runId: string,
    submissionId: string,
    payload: MiniGamePayload,
  ): Promise<MiniGameSubmissionResult> => {
    if (!opts.token) throw new Error("submission needs a sign-in");
    const url = `${baseUrl}/v1/sessions/${encodeURIComponent(opts.sessionId)}/mini-games/${encodeURIComponent(runId)}/submissions`;
    const res = await doFetch(url, {
      method: "POST",
      headers: {
        Authorization: `Bearer ${opts.token}`,
        "Content-Type": "application/json",
      },
      body: JSON.stringify({ submission_id: submissionId, payload }),
    });
    if (!res.ok) {
      throw new Error(`submission failed: ${res.status} ${res.statusText}`);
    }
    const data = (await res.json()) as {
      submission_id: string;
      is_accepted: boolean;
      rejection_reason?: string | null;
    };
    return toSubmissionResult(
      data.submission_id,
      data.is_accepted,
      data.rejection_reason,
    );
  };

  const buildContext = (
    state: MiniGameState,
    definition: MiniGameDefinition,
    perf: ReturnType<typeof createPerfReporter>,
  ): MiniGameContext => ({
    surface: opts.surface,
    sessionId: opts.sessionId,
    participantId: opts.participantId,
    characterId: opts.characterId,
    state,
    definition,
    ...(opts.token
      ? {
          markReady: async (phaseEntry: number) => {
            const res = await doFetch(
              `${baseUrl}/v1/sessions/${encodeURIComponent(opts.sessionId)}/me/ready`,
              {
                method: "POST",
                headers: {
                  ...authHeaders(),
                  "Content-Type": "application/json",
                },
                body: JSON.stringify({ phase_entry: phaseEntry }),
              },
            );
            if (!res.ok) throw new Error(`ready failed: ${res.status}`);
          },
        }
      : {}),
    submit: async (payload, submissionId) => {
      const id = submissionId ?? generateSubmissionId(state, stream, view);
      if (definition.mechanic_type !== "lock-race")
        return submitAction(state.runId, id, payload);
      // The engine starts the needle again after every tap, so a phone that
      // does not look again aims at one nobody is judging (AW-457).
      try {
        const result = await submitAction(state.runId, id, payload);
        void readMyTap(state.runId, result.submissionId);
        return result;
      } catch (error) {
        // Refused: the phone was behind.
        void refreshFromStream();
        throw error;
      }
    },
    onEvent: subscribe,
    reportPerf: (name, value) => perf.report(name, value),
  });

  const unmountActive = (): void => {
    if (!active) return;
    try {
      active.lifecycle.unmount();
    } catch {
      // ignore
    }
    active.unsubscribeEvents();
    active = null;
  };

  // mountRenderer is sequence-aware: if a newer refresh begins while we are
  // awaiting loadDefinition, this mount aborts before subscribing or setting
  // active. Otherwise two concurrent state_transition events could both pass
  // their refresh()-level sequence check (since active is still null) and
  // both subscribe, leaking the first listener when the second overwrites
  // `active`.
  const mountRenderer = async (
    state: MiniGameState,
    mySeq: number,
  ): Promise<void> => {
    if (!opts.registry.has(state.gameId)) {
      setStageState(stage, StageStates.UnknownGame);
      return;
    }
    if (!state.definitionVersion) {
      setStageState(stage, StageStates.DefinitionError);
      return;
    }
    const renderer: MiniGameRenderer = opts.registry.get(state.gameId);
    let definition: MiniGameDefinition;
    try {
      definition = await opts.loadDefinition(
        state.gameId,
        state.definitionVersion,
      );
    } catch {
      if (isStale(mySeq)) return;
      setStageState(stage, StageStates.DefinitionError);
      return;
    }
    if (isStale(mySeq)) return;

    const perf = perfReporterFor(state.gameId);
    const startedAt = performanceNow(view);
    const handleEvent = (event: ContentEvent): void => {
      mountedLifecycle?.handleEvent(event);
    };
    const unsubscribe = subscribe(handleEvent);

    let mountedLifecycle: SurfaceLifecycle | null = null;
    const ctx = buildContext(state, definition, perf);
    // Flip the stage to its active state *before* renderer.mount so the
    // CSS idle placeholder cannot paint adjacent to the renderer's DOM
    // during a frame boundary between mount and the post-mount attribute
    // write.
    setStageState(stage, buildActiveStageState(state.gameId));
    try {
      mountedLifecycle = renderer.mount(stage, ctx);
    } catch {
      unsubscribe();
      // Wipe any partial DOM the renderer left behind before signaling
      // error so the error label is not interleaved with broken markup.
      stage.replaceChildren();
      setStageState(stage, StageStates.RenderError);
      return;
    }

    const mountElapsed = performanceNow(view) - startedAt;
    perf.report("mount_to_paint_ms", mountElapsed);

    active = {
      gameId: state.gameId,
      runId: state.runId,
      lifecycle: mountedLifecycle,
      unsubscribeEvents: unsubscribe,
    };
    if (lastState?.runId === state.runId) {
      lastState = { ...lastState, playerNames, participantIds };
      active.lifecycle.update(lastState);
    }
  };

  // A held result belongs to a game that is over, so its poll reads the
  // result route alone and asks for the active game again only once the
  // result is gone. Stream events always take the full read.
  const refresh = async (resultOnly = false, quiet = false): Promise<void> => {
    const mySeq = ++refreshSequence;
    // A poll still waiting must not overtake this read.
    if (resultPoll !== undefined) clearTimeout(resultPoll);
    resultPoll = undefined;
    let state: ReadResult = resultOnly ? await fetchResultState() : null;
    if (isStale(mySeq)) return;
    if (state === null) state = await fetchActiveState();
    if (isStale(mySeq)) return;
    if (state === READ_FAILED || state === READ_UNAUTHORIZED) {
      // Whatever is on screen stays there, and the same read is tried again.
      confirmedDone = false;
      unauthorizedReads =
        state === READ_UNAUTHORIZED ? unauthorizedReads + 1 : 0;
      stage.setAttribute(
        READ_FAILED_ATTR,
        unauthorizedReads > maxRetries ? "unauthorized" : "",
      );
      const retryMs = unauthorizedReads
        ? Math.min(MAX_READ_RETRY_MS, 1000 * 2 ** (unauthorizedReads - 1))
        : 1000;
      resultPoll = setTimeout(() => {
        void refresh(resultOnly);
      }, retryMs);
      return;
    }
    unauthorizedReads = 0;
    if (stage.hasAttribute(READ_FAILED_ATTR)) {
      stage.removeAttribute(READ_FAILED_ATTR);
      // The stream gives up after a few tries, so an outage may have ended it.
      if (!streamRunning) startStream();
    }
    // A game ends a moment before its result is out. Until then it stays as it
    // was, so the room never sees an empty screen where the winner should be.
    // The winner stays up the same way while the round moves on.
    if (!state && active && lastState) {
      const now = performanceNow(view);
      endedAt ??= now;
      if (now - endedAt < resultWaitMs) {
        resultPoll = setTimeout(() => {
          void refresh();
        }, RESULT_POLL_MS);
        return;
      }
    }
    endedAt = undefined;
    const seen = JSON.stringify({
      ...state,
      clock: undefined,
      playerNames: undefined,
    });
    // Drawing the same thing again would replay its animations.
    if (quiet && active && seen === lastSeen) {
      resultPoll = setTimeout(readIfQuiet, quietStreamMs);
      return;
    }
    lastSeen = seen;
    if (lastState?.runId !== state?.runId) {
      playerNames = {};
      participantIds = {};
      namesAbort?.abort();
    }
    lastState = state;
    confirmedDone = !state;
    if (!state) {
      unmountActive();
      setStageState(stage, StageStates.Idle);
      // Nothing to read again once a game has been and gone.
      if (!sawGame) resultPoll = setTimeout(readIfQuiet, quietStreamMs);
      return;
    }
    sawGame = true;
    if (!state.resultHold) {
      resultPoll = setTimeout(readIfQuiet, quietStreamMs);
    } else {
      stage.dispatchEvent(
        new CustomEvent("mini-game-result", {
          bubbles: true,
          detail: state.resultHold,
        }),
      );
      resultPoll = setTimeout(() => {
        void refresh(true);
      }, 2000);
    }
    state.playerNames = playerNames;
    state.participantIds = participantIds;
    void loadNames(state.runId);
    if (
      active &&
      active.runId === state.runId &&
      active.gameId === state.gameId
    ) {
      active.lifecycle.update(state);
      return;
    }
    unmountActive();
    if (isStale(mySeq)) return;
    await mountRenderer(state, mySeq);
  };

  // After an engine restart the stream can be open and say nothing. A stream
  // that is speaking already asks for its own reads, so this adds none.
  function readIfQuiet(): void {
    const quietFor = performanceNow(view) - lastEventAt;
    if (quietFor >= quietStreamMs) void refresh(false, true);
    else resultPoll = setTimeout(readIfQuiet, quietStreamMs - quietFor);
  }

  // The feed opens with every event since the evening began, and a Lock Race
  // tap is an event too. A read for each one held a player's own taps back for
  // 16 seconds (AW-457). So one read at a time, and one more after it if
  // anything came meanwhile. A read that never answers is not waited for.
  let streamRead: {
    since: number;
    again: boolean;
    overdue?: ReturnType<typeof setTimeout>;
  } | null = null;
  const refreshFromStream = async (): Promise<void> => {
    // An event or reconnect must not bypass the authorization backoff.
    if (unauthorizedReads || stream.cancelled) return;
    const open = streamRead;
    const openFor = open ? performanceNow(view) - open.since : 0;
    if (open && openFor < quietStreamMs) {
      open.again = true;
      // This may be the last event for a while, so the wait ends by itself.
      open.overdue ??= setTimeout(() => {
        if (streamRead !== open || stream.cancelled) return;
        streamRead = null;
        void refreshFromStream();
      }, quietStreamMs - openFor);
      return;
    }
    const mine: NonNullable<typeof streamRead> = { since: 0, again: false };
    streamRead = mine;
    try {
      do {
        mine.again = false;
        mine.since = performanceNow(view);
        await refresh();
        clearTimeout(mine.overdue);
        mine.overdue = undefined;
      } while (
        mine.again &&
        streamRead === mine &&
        !unauthorizedReads &&
        !stream.cancelled
      );
    } finally {
      if (streamRead === mine) streamRead = null;
    }
  };

  // The engine can answer a tap a moment before it is saved, so a read that
  // does not list the tap yet is made again.
  const readMyTap = async (runId: string, tapId: string): Promise<void> => {
    await refreshFromStream();
    for (const wait of [100, 200, 400, 800]) {
      await new Promise((done) => setTimeout(done, wait));
      if (lastState?.runId !== runId || lastState.resultHold) return;
      if (lastState.mySubmissions.some((tap) => tap.submissionId === tapId))
        return;
      await refreshFromStream();
    }
  };

  const maybeReactToStateTransition = (event: ContentEvent): void => {
    if (event.category !== "state_transition") return;
    // A phone reads after its own tap (see submit); only the TV shows
    // everybody's.
    if (event.event_type === "mini_game_lock_tap") {
      if (opts.surface === "shared_display") void refreshFromStream();
      return;
    }
    if (STATE_TRANSITION_EVENT_TYPES.has(event.event_type)) {
      void refreshFromStream();
    }
  };

  const streamLoop = async (): Promise<void> => {
    let retries = 0;
    while (!stream.cancelled) {
      const url = `${baseUrl}/v1/sessions/${encodeURIComponent(opts.sessionId)}/events?since=${stream.lastSequence}`;
      let res: Response;
      try {
        res = await doFetch(url, { headers: authHeaders() });
      } catch {
        if (++retries > maxRetries) return;
        await delay(initialDelayMs * 2 ** (retries - 1), view);
        continue;
      }
      if (!res.ok || !res.body) {
        if (++retries > maxRetries) return;
        await delay(initialDelayMs * 2 ** (retries - 1), view);
        continue;
      }
      retries = 0;
      if (!confirmedDone) await refreshFromStream();
      stream.reader = res.body.getReader();
      const decoder = new TextDecoder();
      let buf = "";
      let broke = false;
      try {
        while (!stream.cancelled) {
          const { done, value } = await stream.reader.read();
          if (done) break;
          buf += decoder.decode(value, { stream: true });
          buf = buf.replace(/\r\n/g, "\n").replace(/\r/g, "\n");
          const blocks = buf.split("\n\n");
          buf = blocks.pop() ?? "";
          for (const block of blocks) {
            for (const line of block.split("\n")) {
              if (!line.startsWith("data:")) continue;
              const json = line.slice(5).trim();
              if (!json) continue;
              try {
                const event = JSON.parse(json) as ContentEvent;
                lastEventAt = performanceNow(view);
                dispatchEvent(event);
                maybeReactToStateTransition(event);
              } catch {
                // malformed event; skip
              }
            }
          }
        }
      } catch {
        // The connection broke mid-read. The engine may still answer reads,
        // so this is not left to the read that follows a stream giving up.
        broke = true;
      } finally {
        stream.reader = null;
      }
      if (stream.cancelled) return;
      if (broke && confirmedDone) return;
      // Stream ended unexpectedly: wait, re-fetch state unless the run is
      // known to be over, then reconnect.
      await delay(broke ? BROKEN_STREAM_RETRY_MS : initialDelayMs, view);
      if (stream.cancelled) return;
      if (!confirmedDone) await refreshFromStream();
    }
  };

  const startStream = (): void => {
    streamRunning = true;
    void streamLoop().finally(() => {
      streamRunning = false;
      // Out of retries: a read finds out whether the engine is there, and
      // keeps asking if it is not.
      if (!stream.cancelled) void refreshFromStream();
    });
  };

  const controller: StageController = {
    refresh: () => refresh(),
    unmount: () => {
      stream.cancelled = true;
      if (namesRetry !== undefined) clearTimeout(namesRetry);
      if (resultPoll !== undefined) clearTimeout(resultPoll);
      namesAbort?.abort();
      refreshSequence++;
      lastState = null;
      if (stream.reader) {
        void stream.reader.cancel();
        stream.reader = null;
      }
      unmountActive();
      // Leave the stage in idle state so the CSS placeholder reappears and
      // the data attribute does not advertise a stale active run.
      stage.removeAttribute(READ_FAILED_ATTR);
      setStageState(stage, StageStates.Idle);
    },
  };

  if (opts.signal?.aborted) return controller;
  opts.signal?.addEventListener("abort", () => controller.unmount(), {
    once: true,
  });
  await refresh();
  if (opts.signal?.aborted) return controller;
  startStream();
  return controller;
}

function delay(ms: number, view: Window | null): Promise<void> {
  return new Promise((resolve) => {
    if (view && typeof view.setTimeout === "function") {
      view.setTimeout(resolve, ms);
    } else {
      setTimeout(resolve, ms);
    }
  });
}
