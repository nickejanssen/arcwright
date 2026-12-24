import { test } from "node:test";
import assert from "node:assert/strict";
import { Window } from "happy-dom";
import renderer from "../../nightcap/mini_games/alibi-hour/client/renderer";
import { holdSeats } from "../src/mini-game-kit";
import type { MiniGameContext } from "../src/mini-game-kit";
import { gameReports } from "./helpers/game-reports.js";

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

test("the clock counts the engine's time, whatever this screen's clock says (#746)", () => {
  const window = new Window();
  const root = window.document.createElement("div");
  const told = gameReports(root);
  // The engine is an hour ahead of this PC, and answered two seconds ago.
  const serverMs = Date.now() + 3_600_000;
  const ctx = {
    surface: "shared_display",
    state: {
      status: "active",
      deadlineAt: new Date(serverMs + 20_000).toISOString(),
      clock: { serverMs, localMs: window.performance.now() - 2_000 },
      runtimeState: {
        players: ["a", "b"],
        seats: { a: "1", b: "2" },
        question: "Where?",
        subject: "a",
        scores: { a: 0, b: 2 },
        turn: 0,
        ready: ["b"],
        revealed: [],
        phase: "vote",
      },
    },
  } as unknown as MiniGameContext;
  const game = renderer.mount(root as unknown as HTMLElement, ctx);
  try {
    assert.ok(["17", "18"].includes(told.clock), told.clock);
    assert.deepEqual(told.scores, [
      { id: "1", score: 0, note: undefined, lead: false },
      { id: "2", score: 2, note: "✓ Locked in", lead: true },
    ]);
    assert.equal(root.querySelector(".ah-rail > *"), null);
  } finally {
    game.unmount();
    window.close();
  }
});

test("a phone paints each player in the strip's colour, not the engine's order", () => {
  const window = new Window();
  const panel = window.document.createElement("div");
  const root = window.document.createElement("div");
  panel.append(root);
  // The strip has Ann first; the engine lists Ben's seat first.
  holdSeats(panel as unknown as HTMLElement, ["ann", "ben"]);
  const game = renderer.mount(
    root as unknown as HTMLElement,
    {
      surface: "phone",
      characterId: "ann",
      state: {
        status: "active",
        playerNames: { ann: "Ann", ben: "Ben" },
        runtimeState: {
          players: ["a", "b"],
          seats: { a: "ben", b: "ann" },
          question: "Where?",
          subject: "a",
          scores: { a: 0, b: 0 },
          turn: 0,
          ready: [],
          revealed: [],
          phase: "write",
        },
      },
    } as unknown as MiniGameContext,
  );
  try {
    assert.deepEqual(
      Array.from(root.querySelectorAll(".ah-seat"), (cell) => [
        cell.textContent.replace(/[^A-Za-z]/g, ""),
        cell.getAttribute("data-seat"),
      ]),
      [
        ["Ben", "2"],
        ["Ann", "1"],
      ],
    );
  } finally {
    game.unmount();
    window.close();
  }
});
