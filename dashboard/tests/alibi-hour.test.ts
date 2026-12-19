import { test } from "node:test";
import assert from "node:assert/strict";
import { Window } from "happy-dom";
import renderer from "../../nightcap/mini_games/alibi-hour/client/renderer";
import type { MiniGameContext } from "../src/mini-game-kit";

test("the TV stamps new answers and sounds the truth once, after suspense", () => {
  const window = new Window();
  const root = window.document.createElement("div");
  const cues: string[] = [];
  root.addEventListener("mini-game-cue", (event) =>
    cues.push((event as CustomEvent<string>).detail),
  );
  const board = {
    players: ["a", "b", "c"],
    seats: { a: "1", b: "2", c: "3" },
    question: "Where?",
    subject: "a",
    scores: { a: 0, b: 0, c: 0 },
    turn: 0,
    ready: [],
    revealed: [],
    phase: "write",
  };
  const state = {
    status: "active",
    playerNames: { "1": "Red", "2": "Blue", "3": "Green" },
    runtimeState: board,
  };
  const ctx = {
    surface: "shared_display",
    state,
  } as unknown as MiniGameContext;
  const game = renderer.mount(root as unknown as HTMLElement, ctx);
  const update = (patch: Record<string, unknown>) =>
    game.update({ ...ctx.state, runtimeState: { ...board, ...patch } });
  try {
    assert.equal(root.querySelectorAll(".ah-file").length, 3);
    update({ ready: ["b"] });
    assert.match(
      root.querySelector(".ah-filed")!.textContent,
      /Blue.*Locked in/,
    );
    update({ ready: ["b"] });
    assert.equal(cues.filter((c) => c === "lock").length, 1);
    update({ phase: "suspense" });
    assert.equal(root.querySelector(".ah-votes"), null);
    const reveal = {
      phase: "reveal",
      revealed: [
        { truth: true, text: "Kitchen", author: "a", voters: ["b", "c"] },
      ],
    };
    update(reveal);
    update(reveal);
    assert.deepEqual(
      Array.from(root.querySelectorAll(".ah-votes b"), (x) => x.textContent),
      ["Blue", "Green"],
    );
    assert.equal(cues.filter((c) => c === "right").length, 1);
    assert.equal(root.querySelector(".ah")?.getAttribute("data-card"), "truth");
  } finally {
    game.unmount();
    window.close();
  }
});
