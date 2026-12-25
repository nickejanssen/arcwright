// A tap in the lock race reaches the TV while the race is still on: its pins,
// its sounds and the shorter clock once somebody is through all come from it.

import assert from "node:assert/strict";
import test from "node:test";
import { Window as HappyWindow } from "happy-dom";

import { bootMiniGameStage } from "../src/mini-games/client.js";
import { RendererRegistry } from "../src/mini-games/registry.js";
import type {
  MiniGameContext,
  MiniGameDefinition,
} from "../src/mini-game-kit/index.js";

const tap = `data: ${JSON.stringify({
  category: "state_transition",
  event_type: "mini_game_lock_tap",
  payload: {},
})}\n\n`;

// What the feed replays from earlier in the evening when a screen opens it.
const earlier = [
  "ballot_updated",
  "phase_changed",
  "mini_game_started",
  "mini_game_claim",
  "mini_game_completed",
]
  .map(
    (event_type) =>
      `data: ${JSON.stringify({ category: "state_transition", event_type, payload: {} })}\n\n`,
  )
  .join("");

const pause = (ms: number) => new Promise((done) => setTimeout(done, ms));

async function race(
  surface: "shared_display" | "phone",
  options: { replayed?: number; quietStreamMs?: number } = {},
) {
  const window = new HappyWindow();
  const stage = window.document.createElement(
    "section",
  ) as unknown as HTMLElement;
  let send!: (text: string) => void;
  let pins = 0;
  let reads = 0;
  let open = 0;
  let mostOpen = 0;
  let hang = false;
  let refuse = false;
  let saveMs = 0;
  const saved: string[] = [];
  let context!: MiniGameContext;
  const shown: number[] = [];
  const registry = new RendererRegistry();
  registry.register({
    gameId: "lock-race",
    mount: (_root, ctx) => {
      context = ctx;
      return {
        update: (state) => {
          shown.push((state.runtimeState as { pins: number }).pins);
        },
        handleEvent: () => {},
        unmount: () => {},
      };
    },
  });
  const controller = await bootMiniGameStage(stage, {
    registry,
    baseUrl: "https://arcwright.test",
    sessionId: "session-1",
    ...(surface === "phone" ? { token: "token-x" } : {}),
    surface,
    participantId: "p-1",
    characterId: "c-1",
    loadDefinition: async () =>
      ({ mechanic_type: "lock-race" }) as unknown as MiniGameDefinition,
    view: window as unknown as Window,
    perfTransport: "none",
    ...(options.quietStreamMs
      ? { retry: { quietStreamMs: options.quietStreamMs } }
      : {}),
    fetcher: (async (input: RequestInfo | URL, init?: RequestInit) => {
      const url = String(input);
      if (url.includes("/events?since="))
        return new Response(
          new ReadableStream<Uint8Array>({
            start(stream) {
              send = (text) => stream.enqueue(new TextEncoder().encode(text));
              for (let i = 0; i < (options.replayed ?? 0); i += 1)
                send(earlier);
            },
          }),
          { status: 200 },
        );
      if (url.endsWith("/submissions")) {
        if (refuse) return new Response("{}", { status: 409 });
        const { submission_id } = JSON.parse(String(init?.body)) as {
          submission_id: string;
        };
        const save = () => {
          pins += 1;
          saved.push(submission_id);
        };
        if (saveMs) setTimeout(save, saveMs);
        else save();
        // Somebody's tap is always being said, so the feed is never quiet.
        send(tap);
        return new Response(
          JSON.stringify({ submission_id, is_accepted: true }),
          { status: 200 },
        );
      }
      if (!url.includes("/mini-games/active"))
        return new Response("{}", { status: 404 });
      reads += 1;
      if (hang) return new Promise<Response>(() => undefined);
      open += 1;
      mostOpen = Math.max(mostOpen, open);
      const body = {
        run_id: "run-1",
        game_id: "lock-race",
        definition_version: "0.1.0",
        status: "active",
        deadline_at: null,
        runtime_state: { pins },
        my_submissions: saved.map((submission_id) => ({
          submission_id,
          is_accepted: true,
        })),
      };
      await pause(20);
      open -= 1;
      return new Response(JSON.stringify(body), { status: 200 });
    }) as typeof fetch,
  });
  await pause(60);
  const atStart = { reads, mostOpen };
  reads = 0;
  mostOpen = 0;
  return {
    shown,
    atStart,
    start: () => send(earlier),
    setHang(now: boolean) {
      hang = now;
    },
    setSaveMs(ms: number) {
      saveMs = ms;
    },
    setRefuse(now: boolean) {
      refuse = now;
    },
    tapMine: () => context.submit({ tap: true, at_ms: 4000 }),
    tap() {
      pins += 1;
      send(tap);
    },
    reads: () => reads,
    mostOpen: () => mostOpen,
    async close() {
      controller.unmount();
      await window.happyDOM.close();
    },
  };
}

test("the TV follows a burst of taps, one read at a time, and ends up right", async () => {
  const tv = await race("shared_display");
  try {
    for (let i = 0; i < 12; i += 1) {
      tv.tap();
      await pause(8);
    }
    // Taps came faster than the reads, and the TV still kept moving.
    assert.ok(new Set(tv.shown).size > 2, `shown ${tv.shown}`);
    await pause(80);
    assert.equal(tv.shown.at(-1), 12);
    assert.equal(tv.mostOpen(), 1);
    assert.ok(tv.reads() < 12);
  } finally {
    await tv.close();
  }
});

test("other people's taps do not make a phone read again", async () => {
  const phone = await race("phone");
  try {
    phone.tap();
    await pause(60);
    assert.equal(phone.reads(), 0);
  } finally {
    await phone.close();
  }
});

// The engine starts the needle again after every tap. A phone that did not read
// that back drew the first pin all race, and every aimed tap missed (AW-457).
test("a player's own tap shows on their phone at once, accepted or not", async () => {
  const phone = await race("phone");
  try {
    for (let i = 1; i <= 3; i += 1) {
      await phone.tapMine();
      await pause(60);
      assert.equal(phone.shown.at(-1), i);
      assert.equal(phone.reads(), i);
    }
    // Refused means the phone was behind, so it looks again then too.
    phone.setRefuse(true);
    await assert.rejects(phone.tapMine());
    await pause(60);
    assert.equal(phone.reads(), 4);
  } finally {
    await phone.close();
  }
});

test("a tap answered before it is saved still reaches the player's phone", async () => {
  const phone = await race("phone");
  try {
    phone.setSaveMs(200);
    await phone.tapMine();
    await pause(80);
    assert.equal(phone.shown.at(-1), 0);
    await pause(600);
    assert.equal(phone.shown.at(-1), 1);
    // Once it has seen the tap it stops asking.
    const reads = phone.reads();
    await pause(500);
    assert.equal(phone.reads(), reads);
  } finally {
    await phone.close();
  }
});

for (const surface of ["shared_display", "phone"] as const) {
  test(`the evening so far, replayed as a game opens, costs a ${surface} a few reads`, async () => {
    const screen = await race(surface, { replayed: 20 });
    try {
      assert.equal(screen.atStart.mostOpen, 1);
      assert.ok(screen.atStart.reads <= 4, `${screen.atStart.reads} reads`);
    } finally {
      await screen.close();
    }
  });
}

test("an event during a read that never answers is still read, by itself", async () => {
  const phone = await race("phone", { quietStreamMs: 100 });
  try {
    phone.setHang(true);
    phone.start();
    await pause(20);
    phone.setHang(false);
    // The last event for now comes while the lost read is still waited for.
    phone.start();
    const before = phone.reads();
    await pause(200);
    assert.ok(phone.reads() > before);
  } finally {
    await phone.close();
  }
});
