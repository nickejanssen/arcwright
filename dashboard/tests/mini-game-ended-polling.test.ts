// #658 item 9: once the run is over and no result is held, a phone stops
// asking for it. A stream that closes straight away must not turn into a
// tight loop of 404 reads.

import assert from "node:assert/strict";
import test, { mock } from "node:test";
import { Window as HappyWindow } from "happy-dom";

import { bootMiniGameStage } from "../src/mini-games/client.js";
import { RendererRegistry } from "../src/mini-games/registry.js";
import { defineRenderer } from "../src/mini-game-kit/index.js";
import type {
  MiniGameDefinition,
  Surface,
} from "../src/mini-game-kit/index.js";

test("a phone stops reading active and result after the end, 404 means done", async () => {
  const window = new HappyWindow();
  const stage = window.document.createElement(
    "section",
  ) as unknown as HTMLElement;
  let reads = 0;
  let streams = 0;
  const fetcher = (async (input: RequestInfo | URL): Promise<Response> => {
    const url = String(input);
    if (url.includes("/mini-games/active") || url.includes("/result/display")) {
      reads += 1;
      return new Response("gone", { status: 404 });
    }
    if (url.includes("/events?since=")) {
      streams += 1;
      return new Response(
        new ReadableStream<Uint8Array>({ start: (c) => c.close() }),
        { status: 200 },
      );
    }
    return new Response("not found", { status: 404 });
  }) as typeof fetch;
  const controller = await bootMiniGameStage(stage, {
    registry: new RendererRegistry(),
    baseUrl: "https://arcwright.test",
    sessionId: "s",
    token: "t",
    surface: "phone",
    participantId: "p",
    characterId: "c",
    loadDefinition: async () => ({}) as MiniGameDefinition,
    view: window as unknown as Window,
    fetcher,
    perfTransport: "none",
    retry: { initialDelayMs: 5, maxRetries: 2 },
  });
  await new Promise((r) => setTimeout(r, 300));
  controller.unmount();
  assert.ok(streams >= 2, "the stream still reconnects");
  // One boot read: active (404) then result (404). No more after that.
  assert.ok(
    reads <= 2,
    `expected no polling after the end, saw ${reads} reads`,
  );
});

// The results screen: while a result is held, the game it belongs to is over,
// so asking for the active game is a 404 by definition.
function holdingAResult(surface: Surface) {
  const seen: string[] = [];
  let next = false;
  let send: (event: unknown) => void = () => {};
  const json = (body: unknown) =>
    new Response(JSON.stringify(body), { status: 200 });
  const fetcher = (async (input: RequestInfo | URL): Promise<Response> => {
    const url = String(input);
    seen.push(url);
    if (url.includes("/mini-games/active")) {
      return next
        ? json({
            run_id: "run-2",
            game_id: "fixture-game",
            definition_version: "0.1.0",
            status: "active",
            deadline_at: null,
            my_submissions: [],
          })
        : new Response("gone", { status: 404 });
    }
    if (url.includes("/result/display")) {
      return next
        ? new Response("gone", { status: 404 })
        : json({
            run_id: "run-1",
            game_id: "fixture-game",
            definition_version: "0.1.0",
            phase_entry: 3,
            deadline_at: null,
            standing: [],
          });
    }
    if (url.endsWith("/room")) return json({ phase_entry: 3 });
    if (url.endsWith("/lobby")) return json({ players: [] });
    if (url.includes("/events?since=")) {
      const body = new ReadableStream<Uint8Array>({
        start(c) {
          send = (event) =>
            c.enqueue(
              new TextEncoder().encode(`data: ${JSON.stringify(event)}\n\n`),
            );
        },
      });
      return new Response(body, { status: 200 });
    }
    return new Response("not found", { status: 404 });
  }) as typeof fetch;
  const registry = new RendererRegistry();
  const view = {
    mount: () => ({ update() {}, handleEvent() {}, unmount() {} }),
  };
  registry.register(
    defineRenderer({
      gameId: "fixture-game",
      phone: view,
      sharedDisplay: view,
    } as Parameters<typeof defineRenderer>[0]),
  );
  const window = new HappyWindow();
  const stage = window.document.createElement(
    "section",
  ) as unknown as HTMLElement;
  return {
    seen,
    stage,
    startNextGame() {
      next = true;
      send({
        category: "state_transition",
        event_type: "mini_game_started",
        sequence_number: 1,
        audience: { kind: "all" },
      });
    },
    boot: () =>
      bootMiniGameStage(stage, {
        registry,
        baseUrl: "https://arcwright.test",
        sessionId: "s",
        ...(surface === "phone" ? { token: "t" } : {}),
        surface,
        participantId: "p",
        characterId: "c",
        loadDefinition: async () => ({}) as MiniGameDefinition,
        fetcher,
        perfTransport: "none",
      }),
  };
}

const flush = async () => {
  for (let i = 0; i < 20; i += 1) {
    await new Promise<void>((done) => setImmediate(done));
  }
};

for (const surface of ["phone", "shared_display"] as const) {
  test(`holding a result never asks for the active game (${surface})`, async () => {
    mock.timers.enable({ apis: ["setTimeout"] });
    const game = holdingAResult(surface);
    const controller = await game.boot();
    try {
      await flush();
      game.seen.length = 0;
      for (let second = 0; second < 60; second += 1) {
        mock.timers.tick(1000);
        await flush();
      }
      const count = (part: string) =>
        game.seen.filter((url) => url.includes(part)).length;
      assert.ok(count("/result/display") >= 20, "the result is still polled");
      assert.equal(count("/mini-games/active"), 0);
    } finally {
      controller.unmount();
      mock.timers.reset();
    }
  });
}

test("a new game that starts while a result is held still mounts", async () => {
  const game = holdingAResult("shared_display");
  const controller = await game.boot();
  try {
    await flush();
    game.startNextGame();
    await flush();
    assert.equal(
      game.stage.getAttribute("data-mini-game-state"),
      "active:fixture-game",
    );
  } finally {
    controller.unmount();
  }
});
