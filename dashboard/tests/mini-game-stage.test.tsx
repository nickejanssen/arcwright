// AW-329: the React wrapper mounts a stage through the loader and cleans up
// when it leaves the page. Uses happy-dom for a DOM and react-dom's own client;
// no browser.

import assert from "node:assert/strict";
import test from "node:test";
import { Window as HappyWindow } from "happy-dom";

import { defineRenderer } from "../src/mini-game-kit/index.js";
import type { MiniGameDefinition } from "../src/mini-game-kit/index.js";
import { RendererRegistry } from "../src/mini-games/registry.js";

const happy = new HappyWindow();
const globals = globalThis as Record<string, unknown>;
for (const name of ["window", "document", "HTMLElement", "Node"]) {
  globals[name] = (happy as unknown as Record<string, unknown>)[name];
}
globals.IS_REACT_ACT_ENVIRONMENT = true;

const { act, createElement } = await import("react");
const { createRoot } = await import("react-dom/client");
const { MiniGameStage } = await import("../src/mini-games/MiniGameStage.js");
const { bootMiniGameStage } = await import("../src/mini-games/client.js");
const { default: RoundMiniGameStage } =
  await import("../src/screens/round/RoundMiniGameStage.js");

const definition = { game_id: "fixture-game" } as unknown as MiniGameDefinition;

function fakeServer(): typeof fetch {
  return (async (input: RequestInfo | URL): Promise<Response> => {
    const url = String(input);
    if (url.includes("/mini-games/active")) {
      return new Response(
        JSON.stringify({
          run_id: "run-1",
          game_id: "fixture-game",
          definition_version: "0.1.0",
          status: "active",
          deadline_at: null,
          my_submissions: [],
        }),
        { status: 200 },
      );
    }
    if (url.includes("/events?since=")) {
      // An open stream, as the real one is. One that ends at once makes the
      // loader reconnect in a tight loop that never lets a timer run.
      return new Response(new ReadableStream<Uint8Array>({ start() {} }), {
        status: 200,
      });
    }
    return new Response("not found", { status: 404 });
  }) as typeof fetch;
}

test("MiniGameStage mounts the registered renderer and unmounts it on leave", async () => {
  const registry = new RendererRegistry();
  registry.register(
    defineRenderer({
      gameId: "fixture-game",
      sharedDisplay: {
        mount(root) {
          root.setAttribute("data-fixture", "mounted");
          return {
            update() {},
            handleEvent() {},
            unmount() {
              root.removeAttribute("data-fixture");
            },
          };
        },
      },
    } as Parameters<typeof defineRenderer>[0]),
  );
  const host = happy.document.createElement("div");
  happy.document.body.appendChild(host);
  const root = createRoot(host as unknown as HTMLElement);

  await act(async () => {
    root.render(
      createElement(MiniGameStage, {
        surface: "shared_display",
        sessionId: "session-1",
        participantId: "p-1",
        characterId: "c-1",
        token: "token-x",
        baseUrl: "https://arcwright.test",
        registry,
        loadDefinition: async () => definition,
        fetcher: fakeServer(),
        perfTransport: "none",
      }),
    );
    await new Promise((done) => setTimeout(done, 50));
  });

  const stage = host.querySelector("[data-mini-game-stage]");
  assert.ok(stage, "a stage section is drawn");
  assert.equal(stage.getAttribute("data-surface"), "shared_display");
  assert.equal(
    stage.getAttribute("data-mini-game-state"),
    "active:fixture-game",
  );
  assert.equal(stage.getAttribute("data-fixture"), "mounted");

  await act(async () => {
    root.unmount();
  });
  assert.equal(host.querySelector("[data-mini-game-stage]"), null);
});

test("a stage cleaned up before its first reply arrives never mounts, and the next stage stays", async () => {
  const mounts: string[] = [];
  const registry = new RendererRegistry();
  registry.register(
    defineRenderer({
      gameId: "fixture-game",
      sharedDisplay: {
        mount(root, ctx) {
          mounts.push(ctx.participantId);
          root.setAttribute("data-fixture", "mounted");
          return {
            update() {},
            handleEvent() {},
            unmount() {
              root.removeAttribute("data-fixture");
            },
          };
        },
      },
    }),
  );
  // The first reply to "what is active" is held until the test releases it,
  // as on a slow network; later ones are immediate. This is what React's effect replay and a prop change
  // both produce: the first boot is cleaned up while it is still waiting.
  let activeCalls = 0;
  let releaseFirst: () => void = () => {};
  const firstReplyGate = new Promise<void>((done) => {
    releaseFirst = done;
  });
  const base = fakeServer();
  const slowFirst = (async (input: RequestInfo | URL, init?: RequestInit) => {
    if (String(input).includes("/mini-games/active")) {
      activeCalls += 1;
      if (activeCalls === 1) await firstReplyGate;
    }
    return base(input, init);
  }) as typeof fetch;
  const host = happy.document.createElement("div");
  happy.document.body.appendChild(host);
  const root = createRoot(host as unknown as HTMLElement);
  const props = {
    surface: "shared_display" as const,
    sessionId: "session-1",
    characterId: "c-1",
    token: "token-x",
    baseUrl: "https://arcwright.test",
    registry,
    loadDefinition: async () => definition,
    fetcher: slowFirst,
    perfTransport: "none" as const,
  };

  await act(async () => {
    root.render(
      createElement(MiniGameStage, { ...props, participantId: "first" }),
    );
  });
  await act(async () => {
    root.render(
      createElement(MiniGameStage, { ...props, participantId: "second" }),
    );
    await new Promise((done) => setTimeout(done, 50));
  });
  // Now the cleaned-up first boot gets its reply.
  releaseFirst();
  await act(async () => {
    await new Promise((done) => setTimeout(done, 50));
  });

  const stage = host.querySelector("[data-mini-game-stage]");
  assert.ok(stage);
  assert.equal(
    stage.getAttribute("data-mini-game-state"),
    "active:fixture-game",
  );
  assert.equal(stage.getAttribute("data-fixture"), "mounted");
  assert.deepEqual(
    mounts,
    ["second"],
    "only the live boot mounted the renderer",
  );

  await act(async () => {
    root.unmount();
  });
});

const fixtureRegistry = () => {
  const registry = new RendererRegistry();
  const view = {
    mount(root: HTMLElement) {
      root.setAttribute("data-fixture", "mounted");
      return {
        update() {},
        handleEvent() {},
        unmount() {
          root.removeAttribute("data-fixture");
        },
      };
    },
  };
  registry.register(
    defineRenderer({
      gameId: "fixture-game",
      sharedDisplay: view,
    } as Parameters<typeof defineRenderer>[0]),
  );
  return registry;
};

const activeGame = () =>
  new Response(
    JSON.stringify({
      run_id: "run-1",
      game_id: "fixture-game",
      definition_version: "0.1.0",
      status: "active",
      deadline_at: null,
      my_submissions: [],
    }),
    { status: 200 },
  );
const notFound = () => new Response("not found", { status: 404 });
const pause = (ms: number) => new Promise<void>((done) => setTimeout(done, ms));

// An event stream the test can speak on.
function openStream() {
  let sequence = 0;
  let controller: ReadableStreamDefaultController<Uint8Array> | null = null;
  return {
    response: () =>
      new Response(
        new ReadableStream<Uint8Array>({
          start(c) {
            controller = c;
          },
        }),
        { status: 200 },
      ),
    signal() {
      sequence += 1;
      controller?.enqueue(
        new TextEncoder().encode(
          `data: ${JSON.stringify({
            category: "state_transition",
            event_type: "phase_changed",
            sequence_number: sequence,
            audience: { kind: "all" },
          })}\n\n`,
        ),
      );
    },
  };
}

test("one failed read keeps the running game mounted and retries", async () => {
  const stream = openStream();
  let reads = 0;
  let failNext = false;
  const fetcher = (async (input: RequestInfo | URL) => {
    const url = String(input);
    if (url.includes("/events?since=")) return stream.response();
    if (!url.includes("/mini-games/active")) return notFound();
    reads += 1;
    if (failNext) {
      failNext = false;
      throw new TypeError("Failed to fetch");
    }
    return activeGame();
  }) as typeof fetch;
  const stage = happy.document.createElement(
    "section",
  ) as unknown as HTMLElement;
  const controller = await bootMiniGameStage(stage, {
    registry: fixtureRegistry(),
    baseUrl: "https://arcwright.test",
    sessionId: "s",
    surface: "shared_display",
    participantId: "display",
    characterId: "",
    loadDefinition: async () => definition,
    fetcher,
    perfTransport: "none",
  });
  try {
    await pause(50);
    failNext = true;
    const before = reads;
    stream.signal();
    await pause(200);
    assert.equal(reads, before + 1, "the read that fails was made");
    assert.equal(stage.getAttribute("data-fixture"), "mounted");
    assert.equal(
      stage.getAttribute("data-mini-game-state"),
      "active:fixture-game",
    );
    await pause(1100);
    assert.ok(reads >= before + 2, "it asked again without an event");
  } finally {
    controller.unmount();
  }
});

test("a stream that gave up while the engine was down is opened again once a read succeeds", async () => {
  let down = false;
  let streams = 0;
  let drop: () => void = () => {};
  const fetcher = (async (input: RequestInfo | URL) => {
    const url = String(input);
    if (down) throw new TypeError("Failed to fetch");
    if (url.includes("/events?since=")) {
      streams += 1;
      return new Response(
        new ReadableStream<Uint8Array>({
          start(c) {
            drop = () => c.close();
          },
        }),
        { status: 200 },
      );
    }
    if (url.includes("/mini-games/active")) return activeGame();
    return notFound();
  }) as typeof fetch;
  const stage = happy.document.createElement(
    "section",
  ) as unknown as HTMLElement;
  const controller = await bootMiniGameStage(stage, {
    registry: fixtureRegistry(),
    baseUrl: "https://arcwright.test",
    sessionId: "s",
    surface: "shared_display",
    participantId: "display",
    characterId: "",
    loadDefinition: async () => definition,
    fetcher,
    perfTransport: "none",
    retry: { initialDelayMs: 5, maxRetries: 1 },
  });
  try {
    await pause(50);
    assert.equal(streams, 1);
    down = true;
    drop();
    await pause(300);
    down = false;
    await pause(1300);
    assert.equal(streams, 2);
  } finally {
    controller.unmount();
  }
});

test("a stream that is open but silent does not strand the stage", async () => {
  const stream = openStream();
  let reads = 0;
  let step = 1;
  const drawn: unknown[] = [];
  const registry = new RendererRegistry();
  registry.register(
    defineRenderer({
      gameId: "fixture-game",
      phone: {
        mount: () => ({
          update: (state: { runtimeState?: Record<string, unknown> }) =>
            void drawn.push(state.runtimeState?.step),
          handleEvent() {},
          unmount() {},
        }),
      },
    } as Parameters<typeof defineRenderer>[0]),
  );
  let game: "before" | "on" | "after" = "before";
  const fetcher = (async (input: RequestInfo | URL) => {
    const url = String(input);
    if (url.includes("/events?since=")) return stream.response();
    if (!url.includes("/mini-games/active")) return notFound();
    reads += 1;
    if (game !== "on") return notFound();
    const body = (await activeGame().json()) as Record<string, unknown>;
    return Response.json(
      { ...body, runtime_state: { step } },
      { headers: { "X-Arcwright-Server-Time": new Date().toISOString() } },
    );
  }) as typeof fetch;
  const stage = happy.document.createElement(
    "section",
  ) as unknown as HTMLElement;
  const state = () => stage.getAttribute("data-mini-game-state");
  const controller = await bootMiniGameStage(stage, {
    registry,
    baseUrl: "https://arcwright.test",
    sessionId: "s",
    surface: "phone",
    participantId: "p",
    characterId: "",
    loadDefinition: async () => definition,
    fetcher,
    perfTransport: "none",
    retry: { quietStreamMs: 150, resultWaitMs: 0 },
  });
  try {
    assert.equal(state(), "idle");
    game = "on";
    await pause(400);
    assert.equal(state(), "active:fixture-game", "it found the game");

    // Drawing the same state again would replay a game's animations.
    const readsBefore = reads;
    const drawnBefore = drawn.length;
    await pause(500);
    assert.ok(reads > readsBefore, "it kept reading");
    assert.equal(drawn.length, drawnBefore, "nothing new, nothing redrawn");
    step = 2;
    await pause(400);
    assert.equal(drawn.at(-1), 2, "a change it was never told about is drawn");

    // Each event asks for its own read. The quiet timer adds none.
    const before = reads;
    for (let i = 0; i < 8; i += 1) {
      stream.signal();
      await pause(50);
    }
    assert.ok(reads - before <= 9, `${reads - before} reads for 8 events`);

    game = "after";
    await pause(400);
    assert.equal(state(), "idle", "it saw the game end");
    const ended = reads;
    await pause(400);
    assert.equal(reads, ended, "a finished game is not read again");
  } finally {
    controller.unmount();
  }
});

test("a finished game stays up until its result lands, and not for ever", async () => {
  for (const lands of [true, false]) {
    const stream = openStream();
    let over = false;
    let ready = false;
    let shown = 0;
    let gone = 0;
    const registry = new RendererRegistry();
    registry.register(
      defineRenderer({
        gameId: "fixture-game",
        phone: {
          mount: () => ({
            update: () => void (shown += 1),
            handleEvent() {},
            unmount: () => void (gone += 1),
          }),
        },
      } as Parameters<typeof defineRenderer>[0]),
    );
    const fetcher = (async (input: RequestInfo | URL) => {
      const url = String(input);
      if (url.includes("/events?since=")) return stream.response();
      if (url.endsWith("/room")) return Response.json({ phase_entry: 3 });
      if (url.includes("/result/display")) {
        const live = (await activeGame().json()) as Record<string, unknown>;
        return ready
          ? Response.json({ ...live, phase_entry: 3, standing: [["p"]] })
          : notFound();
      }
      if (!url.includes("/mini-games/active")) return notFound();
      return over ? notFound() : activeGame();
    }) as typeof fetch;
    const stage = happy.document.createElement(
      "section",
    ) as unknown as HTMLElement;
    const state = () => stage.getAttribute("data-mini-game-state");
    const results: unknown[] = [];
    stage.addEventListener("mini-game-result", (event) =>
      results.push((event as CustomEvent).detail),
    );
    const controller = await bootMiniGameStage(stage, {
      registry,
      baseUrl: "https://arcwright.test",
      sessionId: "s",
      surface: "phone",
      participantId: "p",
      characterId: "",
      loadDefinition: async () => definition,
      fetcher,
      perfTransport: "none",
      retry: { resultWaitMs: lands ? 5_000 : 600 },
    });
    try {
      await pause(50);
      over = true;
      stream.signal();
      await pause(300);
      assert.equal(state(), "active:fixture-game", "no empty screen");
      assert.equal(gone, 0);
      ready = lands;
      const before = shown;
      await pause(1100);
      if (lands) {
        assert.equal(results.length, 1, "nobody had to tell it");
        assert.ok(shown > before, "the same game shows its result");
        assert.equal(gone, 0);
        // The engine puts the result away a moment before the round moves on.
        ready = false;
        stream.signal();
        await pause(300);
        assert.equal(state(), "active:fixture-game", "the winner stays up");
        assert.equal(gone, 0);
      } else {
        assert.equal(state(), "idle", "a game with no result is let go");
        assert.equal(gone, 1);
      }
    } finally {
      controller.unmount();
    }
  }
});

test("an older 200 that lands after a newer 404 does not report unavailable", async () => {
  const stream = openStream();
  let reads = 0;
  let releaseOlder: () => void = () => {};
  let releaseResult: () => void = () => {};
  const older = new Promise<void>((done) => {
    releaseOlder = done;
  });
  const result = new Promise<void>((done) => {
    releaseResult = done;
  });
  const fetcher = (async (input: RequestInfo | URL) => {
    const url = String(input);
    if (url.includes("/events?since=")) return stream.response();
    if (url.includes("/result/display")) {
      await result;
      return notFound();
    }
    if (!url.includes("/mini-games/active")) return notFound();
    reads += 1;
    // Reads 1 and 2 are the boot's and the stream's first. Read 3 is slow.
    if (reads <= 2) return activeGame();
    if (reads === 3) {
      await older;
      return activeGame();
    }
    return notFound();
  }) as typeof fetch;
  const states: string[] = [];
  const onStageState = (state: string) => {
    states.push(state);
  };
  const services = {
    registry: fixtureRegistry(),
    loadDefinition: async () => definition,
    fetcher,
    perfTransport: "none" as const,
  };
  const host = happy.document.createElement("div");
  happy.document.body.appendChild(host);
  globals.MutationObserver = (
    happy as unknown as Record<string, unknown>
  ).MutationObserver;
  const root = createRoot(host as unknown as HTMLElement);
  try {
    await act(async () => {
      root.render(
        createElement(RoundMiniGameStage, {
          surface: "shared_display",
          sessionId: "s",
          participantId: "display",
          characterId: "",
          onStageState,
          services,
        }),
      );
      await pause(100);
    });
    assert.equal(reads, 2);
    await act(async () => {
      stream.signal();
      await pause(50);
      stream.signal();
      await pause(50);
      releaseOlder();
      await pause(50);
      releaseResult();
      await pause(100);
    });
    assert.equal(reads, 4);
    assert.equal(
      states.at(-1),
      "active:fixture-game",
      "the finished game waits for its result",
    );
    assert.ok(!states.includes("unavailable"), states.join(", "));
  } finally {
    await act(async () => {
      root.unmount();
    });
  }
});

test("a stream whose read rejects is opened again even when the read that follows succeeds", async () => {
  let streams = 0;
  let fail: () => void = () => {};
  const fetcher = (async (input: RequestInfo | URL) => {
    const url = String(input);
    if (url.includes("/events?since=")) {
      streams += 1;
      return new Response(
        new ReadableStream<Uint8Array>({
          start(c) {
            fail = () => c.error(new TypeError("connection reset"));
          },
        }),
        { status: 200 },
      );
    }
    if (url.includes("/mini-games/active")) return activeGame();
    return notFound();
  }) as typeof fetch;
  const stage = happy.document.createElement(
    "section",
  ) as unknown as HTMLElement;
  const controller = await bootMiniGameStage(stage, {
    registry: fixtureRegistry(),
    baseUrl: "https://arcwright.test",
    sessionId: "s",
    surface: "shared_display",
    participantId: "display",
    characterId: "",
    loadDefinition: async () => definition,
    fetcher,
    perfTransport: "none",
    retry: { initialDelayMs: 5, maxRetries: 1 },
  });
  try {
    await pause(50);
    assert.equal(streams, 1);
    fail();
    await pause(1500);
    assert.equal(streams, 2);
  } finally {
    controller.unmount();
  }
});
