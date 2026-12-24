// AW-399: while a mini-game is played, the TV has one strip of players, a small
// quip from Vesper that clears itself, and the most room for the game.

import assert from "node:assert/strict";
import test from "node:test";
import { act, createElement } from "react";

import { holdSeats, seatOf } from "../src/mini-game-kit/index.js";
import MiniGameTv from "../src/screens/round/MiniGameTv.js";
import { QUIP_MS } from "../src/screens/round/PlayStrip.js";
import { copy } from "../src/shell/copy.js";
import { TROUBLE_AFTER_MS } from "../src/shell/useLasted.js";
import { TvNotices, TvTrouble } from "../src/tv/TvLayout.js";
import { mount, settle } from "./helpers/dom.js";
import type { Mounted } from "./helpers/dom.js";
import { fixtureServices } from "./helpers/mini-game-fixture.js";
import { lobby, round } from "./helpers/round-fixtures.js";

const PLAYERS = ["p1", "p2", "p3"].map((participantId, i) => ({
  participantId,
  name: ["Ada", "Ben", "Cleo"][i],
  ready: false,
  locked: false,
  budget: i + 1,
  wins: 1,
}));

const screen = (
  waitingFor: string[] = [],
  gameId = "lock-race",
  services = fixtureServices([], gameId),
  players: object[] = PLAYERS,
) =>
  createElement(MiniGameTv, {
    sessionId: "game-uuid-1111",
    lobby: lobby(),
    seat: null,
    getToken: undefined,
    round: round({
      phase: "mini_game",
      phaseEntry: 12,
      players,
      waitingFor,
    }),
    stageServices: services,
  } as never);

async function show(first = screen()) {
  const page = await mount(first);
  await settle();
  const panel = page.container.querySelector(".tv-mini-game")!;
  const tell = (type: string, detail: unknown) =>
    act(async () => {
      panel.dispatchEvent(new window.CustomEvent(type, { detail }));
    });
  return { page, tell };
}

const cards = (page: Mounted) =>
  [...page.container.querySelectorAll(".tv-play-player")].map((card) => ({
    seat: card.getAttribute("data-seat"),
    lead: card.hasAttribute("data-lead"),
    text: card.textContent,
  }));

test("one strip shows each player's score, sleuths and state, the leader starred", async () => {
  const { page, tell } = await show();
  try {
    await tell("mini-game-scores", [
      { id: "p3", score: 0, of: 4, note: "Jammed" },
      { id: "p1", score: 1, of: 4 },
      { id: "p2", score: 3, of: 4, lead: true },
    ]);
    assert.deepEqual(cards(page), [
      { seat: "1", lead: false, text: "Ada1/41 sleuth" },
      { seat: "2", lead: true, text: "★ Ben3/42 sleuths" },
      { seat: "3", lead: false, text: "CleoJammed0/43 sleuths" },
    ]);
    assert.equal(page.container.querySelector(".cf-ledger"), null);
    assert.ok(!page.text().includes("win"), "no wins count during play");
  } finally {
    await page.unmount();
  }
});

test("the clock is in the top band and turns red when the game says hurry", async () => {
  const { page, tell } = await show();
  try {
    const clock = () => page.container.querySelector(".tv-play-clock");
    assert.equal(clock(), null, "no clock until the game has one");
    await tell("mini-game-clock", { text: "0:09", hurry: true });
    assert.equal(clock()?.textContent, "0:09");
    assert.ok(clock()?.closest('[data-zone="title"]'));
    assert.ok(clock()?.hasAttribute("data-hurry"));
    await tell("mini-game-clock", { text: "", hurry: false });
    assert.equal(clock(), null);
  } finally {
    await page.unmount();
  }
});

test("Vesper's bar is gone during play; her quip is small and clears itself", async (t) => {
  const { page, tell } = await show();
  t.mock.timers.enable({ apis: ["setTimeout"] });
  try {
    const quip = () => page.container.querySelector(".tv-quip-line");
    assert.equal(page.container.querySelector('[data-zone="host"]'), null);
    await tell("mini-game-say", "Nimble.");
    assert.equal(quip()?.textContent, "Nimble.");
    await act(async () => t.mock.timers.tick(QUIP_MS + 1));
    assert.equal(quip(), null);
  } finally {
    t.mock.timers.reset();
    await page.unmount();
  }
});

test("the result brings back Vesper's bar with her last line, and the ledger", async () => {
  const { page, tell } = await show();
  try {
    await tell("mini-game-say", "Take your prize and go.");
    await tell("mini-game-result", { phaseEntry: 12, standing: [["p1"]] });
    const host = page.container.querySelector('[data-zone="host"]');
    assert.match(host?.textContent ?? "", /Take your prize and go\./);
    assert.equal(
      page.container.querySelectorAll(".cf-ledger-player").length,
      3,
    );
    assert.equal(page.container.querySelector(".tv-play-strip"), null);
  } finally {
    await page.unmount();
  }
});

test("a game paints a player in the strip's seat colour, whatever its own order", () => {
  const panel = document.createElement("div");
  holdSeats(panel, ["p1", "p2", "p3"]);
  const root = document.createElement("section");
  panel.append(root);
  const people = { c1: "p1", c2: "p2", c3: "p3" };
  assert.equal(seatOf(root, people, "c3", ["c3", "c1", "c2"]), 2);
  assert.equal(seatOf(root, undefined, "p2", ["p3", "p2"]), 1);
  // On its own page there are no seats, so the game's own order stands in.
  const alone = document.createElement("section");
  assert.equal(seatOf(alone, undefined, "b", ["a", "b"]), 1);
});

test("a finished game keeps its screen until its result lands", async () => {
  const { page, tell } = await show();
  try {
    // The engine has closed the game and awaits everyone's "ready".
    await page.rerender(screen(["p1", "p2", "p3"]));
    assert.ok(page.container.querySelector(".tv-play-strip"));
    // The small corner has no room for it until the usual screen is back.
    assert.doesNotMatch(page.text(), /Waiting for/);
    await tell("mini-game-result", { phaseEntry: 12, standing: [["p1"]] });
    assert.equal(page.container.querySelector(".tv-play-strip"), null);
    assert.match(page.text(), /Waiting for/);
  } finally {
    await page.unmount();
  }
});

const usualScreen = (page: Mounted) => {
  assert.ok(!page.container.querySelector(".tv-play-strip"), ".tv-play-strip");
  assert.ok(!page.container.querySelector(".tv-playing"), ".tv-playing");
  assert.equal(page.container.querySelectorAll(".cf-ledger-player").length, 3);
};

test("a game that sends no scores, such as sudden death, keeps the usual screen", async () => {
  const page = await mount(screen([], "pin-precision"));
  try {
    await settle();
    usualScreen(page);
  } finally {
    await page.unmount();
  }
});

test("trouble or a notice takes the quip's place and stays; the game keeps its size", async () => {
  for (const [told, words] of [
    [
      createElement(TvTrouble.Provider, { value: "Bear with me." }, screen()),
      "Bear with me.",
    ],
    [
      createElement(TvNotices.Provider, { value: ["Stalled."] }, screen()),
      "Stalled.",
    ],
  ] as const) {
    const page = await mount(told);
    try {
      await settle();
      assert.equal(
        page.container.querySelector(".tv-quip")?.textContent,
        words,
      );
      assert.ok(page.container.querySelector("[data-urgent]"));
      assert.ok(page.container.querySelector(".tv-play-strip"));
      assert.ok(!page.container.querySelector(".tv-notice"), ".tv-notice");
    } finally {
      await page.unmount();
    }
  }
});

test("a game out of reach is said in the band; once it is over, the usual screen says so", async (t) => {
  const services = fixtureServices([], "lock-race");
  const { page } = await show(screen([], "lock-race", services));
  t.mock.timers.enable({ apis: ["setTimeout"] });
  try {
    await act(async () => {
      page.container
        .querySelector("[data-mini-game-state]")!
        .setAttribute("data-mini-game-read-failed", "");
    });
    // The test browser reports the change on a timer of its own.
    await act(async () => t.mock.timers.tick(1));
    await settle();
    assert.ok(!page.container.querySelector("[data-urgent]"), "[data-urgent]");
    await act(async () => t.mock.timers.tick(TROUBLE_AFTER_MS));
    assert.equal(
      page.container.querySelector(".tv-quip")?.textContent,
      copy.vesper.miniGameUnreachable,
    );
    assert.ok(page.container.querySelector(".tv-play-strip"));
    t.mock.timers.reset();
    await page.rerender(screen(["p1", "p2", "p3"], "lock-race", services));
    usualScreen(page);
    assert.ok(page.text().includes(copy.vesper.miniGameOver));
    assert.match(page.text(), /Waiting for/);
  } finally {
    t.mock.timers.reset();
    await page.unmount();
  }
});

test("a game that keeps budgets private still shows its live scores", async () => {
  const hidden = PLAYERS.map((p) => ({ ...p, budget: null, wins: null }));
  const { page, tell } = await show(screen([], "lock-race", undefined, hidden));
  try {
    await tell("mini-game-scores", [{ id: "p2", score: 4, lead: true }]);
    assert.match(cards(page)[1].text ?? "", /Ben4$/);
    assert.doesNotMatch(page.text(), /sleuth/);
    await tell("mini-game-result", { phaseEntry: 12, standing: [["p2"]] });
    assert.ok(!page.container.querySelector(".tv-play-strip"));
  } finally {
    await page.unmount();
  }
});
