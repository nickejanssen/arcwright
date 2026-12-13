// The Search and Find screens (AW-399 M5): two or four racers on one floor.

import assert from "node:assert/strict";
import test from "node:test";
import { Window as HappyWindow } from "happy-dom";

import renderer from "../../nightcap/mini_games/search-and-find/client/renderer.ts";
import definition from "../../nightcap/mini_games/search-and-find/definitions/0.1.0.json";
import type {
  MiniGameContext,
  MiniGameDefinition,
} from "../src/mini-game-kit/index.js";
import type { MiniGameState } from "../src/mini-game-kit/wire-types.js";

const items = [{ id: "duck", label: "Rubber duck", glyph: "D" }];
const tiles = [
  { id: "duck", glyph: "D" },
  { id: "junk-0", glyph: "J" },
];

function mount(surface: MiniGameContext["surface"], racers: string[]) {
  const window = new HappyWindow();
  const root = window.document.createElement("section");
  const sent: unknown[] = [];
  const state: MiniGameState = {
    runId: "current-run",
    gameId: "search-and-find",
    status: "active",
    deadlineAt: new Date(Date.now() + 60_000).toISOString(),
    runtimeState: { items, floor: tiles, claims: {}, racers, freeze_ms: 1500 },
    mySubmissions: [],
    playerNames: Object.fromEntries(racers.map((id) => [id, `Name ${id}`])),
  };
  const view = renderer.mount(root as unknown as HTMLElement, {
    surface,
    sessionId: "s",
    participantId: "p",
    characterId: racers[0],
    state,
    definition: definition as unknown as MiniGameDefinition,
    submit: async (payload) => {
      sent.push(payload);
      return { submissionId: "x", isAccepted: true };
    },
    onEvent: () => () => {},
    reportPerf: () => {},
  });
  const click = (tile: string) =>
    (
      root.querySelector(`[data-tile="${tile}"]`) as unknown as HTMLElement
    ).click();
  return { root, state, view, sent, click };
}

for (const racers of [
  ["a", "b"],
  ["a", "b", "c", "d"],
]) {
  test(`the TV shows ${racers.length} racers and cues each find`, () => {
    const tv = mount("shared_display", racers);
    const cues: unknown[] = [];
    tv.root.addEventListener("mini-game-cue", (event) =>
      cues.push((event as unknown as CustomEvent).detail),
    );
    assert.equal(
      tv.root.querySelectorAll(".snf-race li").length,
      racers.length,
    );
    assert.equal(tv.root.querySelectorAll("button").length, 0);
    tv.view.update({
      ...tv.state,
      runtimeState: { ...tv.state.runtimeState, claims: { duck: "b" } },
    });
    assert.match(
      tv.root.querySelector(".snf-race li")?.textContent ?? "",
      /Name b: 1/,
    );
    assert.deepEqual(cues, ["found"]);
    tv.view.unmount();
  });
}

test("a phone claims a wanted tile, and junk freezes it", async () => {
  const phone = mount("phone", ["a", "b"]);
  phone.click("duck");
  await new Promise((done) => setTimeout(done, 0));
  assert.deepEqual(phone.sent, [{ action: "claim", object_id: "duck" }]);
  assert.match(phone.root.textContent ?? "", /You have 1/);
  phone.click("junk-0");
  assert.deepEqual(phone.sent[1], { action: "miss" });
  assert.match(phone.root.textContent ?? "", /frozen/);
  phone.view.unmount();
});
