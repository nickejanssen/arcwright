// #658 item 9: once the run is over and no result is held, a phone stops
// asking for it. A stream that closes straight away must not turn into a
// tight loop of 404 reads.

import assert from "node:assert/strict";
import test from "node:test";
import { Window as HappyWindow } from "happy-dom";

import { bootMiniGameStage } from "../src/mini-games/client.js";
import { RendererRegistry } from "../src/mini-games/registry.js";
import type { MiniGameDefinition } from "../src/mini-game-kit/index.js";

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
