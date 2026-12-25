// AW-457: taps must not set every screen's shell reading the lobby and room
// again. Five screens doing that made the engine judge taps late.

import assert from "node:assert/strict";
import test from "node:test";

import { subscribeEvents } from "../src/api/events.js";
import type { EventSignal } from "../src/api/events.js";

test("a burst of taps from four racers asks for no lobby or room read", async () => {
  // What one tap puts on the stream, ten taps each from four racers, then the
  // game ending, which the screen must still read.
  const types: string[] = [];
  for (let tap = 0; tap < 10; tap += 1) {
    for (let racer = 0; racer < 4; racer += 1) {
      types.push(
        "mini_game_submission_accepted",
        "mini_game_lock_tap",
        "mini_game_submission_progress",
      );
    }
  }
  types.push("mini_game_completed");
  const body = types
    .map((event_type, index) => {
      const event = { sequence_number: index + 1, event_type };
      return `data: ${JSON.stringify(event)}\r\n\r\n`;
    })
    .join("");

  const signals: EventSignal[] = [];
  const stop = subscribeEvents({
    sessionId: "game-1",
    onSignal: (signal) => signals.push(signal),
    fetcher: (async () => new Response(body)) as typeof fetch,
    retryMs: 60_000,
  });
  for (let i = 0; i < 6; i += 1) await new Promise((r) => setTimeout(r, 0));
  stop();

  assert.deepEqual(signals, ["reconnect", "event"]);
});
