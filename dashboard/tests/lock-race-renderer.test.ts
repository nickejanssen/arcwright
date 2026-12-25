// The Lock Race screens: every lane on the TV, one big lane and a TAP pad on a phone.

import assert from "node:assert/strict";
import test from "node:test";
import { Window as HappyWindow } from "happy-dom";

import renderer, {
  goldCentre,
  pinPosition,
} from "../../nightcap/mini_games/lock-race/client/renderer.ts";
import definition from "../../nightcap/mini_games/lock-race/definitions/0.1.0.json";
import type {
  MiniGameContext,
  MiniGameDefinition,
} from "../src/mini-game-kit/index.js";
import { gameReports } from "./helpers/game-reports.js";
import type { MiniGameState } from "../src/mini-game-kit/wire-types.js";

function mount(
  surface: MiniGameContext["surface"],
  racers: string[],
  extra: Record<string, unknown> = {},
  sinceOpenMs = 4000,
  hold: MiniGameState["resultHold"] = undefined,
) {
  const window = new HappyWindow();
  const root = window.document.createElement("section");
  const sent: unknown[] = [];
  const says: string[] = [];
  root.addEventListener("mini-game-say", (event) =>
    says.push(String((event as unknown as CustomEvent).detail)),
  );
  const zero = Object.fromEntries(racers.map((id) => [id, 0]));
  const opens = new Date(Date.now() - sinceOpenMs).toISOString();
  const state: MiniGameState = {
    runId: "r",
    gameId: "lock-race",
    status: hold ? "completed" : "active",
    deadlineAt: new Date(Date.now() + 40_000).toISOString(),
    runtimeState: {
      racers,
      seats: Object.fromEntries(racers.map((id) => [`seat-${id}`, id])),
      total: 4,
      seed: 120,
      opens_at: opens,
      pins: { ...zero },
      since: Object.fromEntries(racers.map((id) => [id, 3000])),
      jam_until: { ...zero },
      lock_until: { ...zero },
      finish: {},
      reached: { ...zero },
      hits: { ...zero },
      misses: { ...zero },
      last: Object.fromEntries(racers.map((id) => [id, [0, ""]])),
      ...extra,
    },
    mySubmissions: [],
    playerNames: Object.fromEntries(racers.map((id) => [id, `Name ${id}`])),
    resultHold: hold,
  };
  const ctx: MiniGameContext = {
    surface,
    sessionId: "s",
    participantId: "seat-a",
    characterId: racers[0],
    state,
    definition: definition as unknown as MiniGameDefinition,
    submit: async (payload) => {
      sent.push(payload);
      return { submissionId: "x", isAccepted: true };
    },
    onEvent: () => () => {},
    reportPerf: () => {},
  };
  const view = renderer.mount(root as unknown as HTMLElement, ctx);
  const press = () => {
    const pad = root.querySelector(".lr-tap") as unknown as HTMLElement;
    pad.dispatchEvent(
      new window.Event("pointerdown", { bubbles: true, cancelable: true }),
    );
  };
  return { root, view, sent, says, state, ctx, press, window };
}

// The first sound of a race starts the phone's audio, which took a quarter of a
// second on a PC. The tap was stamped after it and missed (AW-457).
test("a slow first sound does not make the tap late", () => {
  const phone = mount("phone", ["a", "b"]);
  (phone.window as unknown as Record<string, unknown>).AudioContext = class {
    constructor() {
      const until = Date.now() + 150;
      while (Date.now() < until);
    }
  };
  const raceStart =
    Date.parse(String(phone.state.runtimeState?.opens_at)) - 3000;
  const tapped = Date.now() - raceStart;
  phone.press();
  const held = Date.now() - raceStart - tapped;
  phone.view.unmount();
  const [sent] = phone.sent as { at_ms: number }[];
  assert.ok(held >= 150, "the sound was slow");
  assert.ok(sent.at_ms - tapped < 75, `stamped ${sent.at_ms - tapped} ms late`);
});

for (const racers of [
  ["a", "b"],
  ["a", "b", "c", "d"],
]) {
  test(`the TV shows a lane for each of ${racers.length} racers and no buttons`, () => {
    const tv = mount("shared_display", racers);
    assert.equal(tv.root.querySelectorAll(".lr-lane").length, racers.length);
    assert.equal(tv.root.querySelectorAll("button").length, 0);
    assert.equal(
      tv.root.querySelectorAll(".lr-lane:first-child .lr-pin").length,
      4,
    );
    assert.match(tv.root.textContent ?? "", /Set all four pins first!/);
    tv.view.unmount();
  });
}

test("the TV sends pins, a jam and the clock to the score strip", async () => {
  const tv = mount("shared_display", ["a", "b"], {
    pins: { a: 1, b: 0 },
    jam_until: { a: 0, b: 9_999_999 },
  });
  const told = gameReports(tv.root);
  await new Promise((done) => setTimeout(done, 60));
  assert.deepEqual(told.scores, [
    { id: "a", score: 1, of: 4, note: undefined, lead: true },
    { id: "b", score: 0, of: 4, note: "Jammed", lead: false },
  ]);
  assert.match(told.clock, /^0:\d\d$/);
  assert.equal(tv.root.querySelector(".lr-name, .lr-count, .lr-timer"), null);
  tv.view.unmount();
});

test("the phone shows one lane, the others as chips, and says the one verb", () => {
  const phone = mount("phone", ["a", "b", "c"]);
  assert.equal(phone.root.querySelectorAll(".lr-lane").length, 1);
  assert.equal(phone.root.querySelectorAll(".lr-chip").length, 2);
  assert.match(phone.root.textContent ?? "", /Tap when the needle hits gold\./);
  assert.match(phone.root.querySelector(".lr-name")?.textContent ?? "", /You/);
  phone.view.unmount();
});

test("a tap sends when the phone tapped, on the needle's own clock, and nothing else", async () => {
  const phone = mount("phone", ["a", "b"]);
  phone.press();
  await new Promise((done) => setTimeout(done, 10));
  assert.equal(phone.sent.length, 1);
  const sent = phone.sent[0] as { tap: boolean; at_ms: number };
  assert.equal(sent.tap, true);
  assert.ok(Number.isInteger(sent.at_ms) && sent.at_ms >= 3000);
  assert.deepEqual(Object.keys(sent).sort(), ["at_ms", "tap"]);
  phone.view.unmount();
});

test("the pad is dead during the 3-2-1 and while jammed", async () => {
  const counting = mount("phone", ["a", "b"], {}, -2000);
  counting.press();
  await new Promise((done) => setTimeout(done, 10));
  assert.deepEqual(counting.sent, []);
  counting.view.unmount();
  const jammed = mount(
    "phone",
    ["a", "b"],
    { jam_until: { a: 1e12, b: 0 } },
    5000,
  );
  jammed.press();
  await new Promise((done) => setTimeout(done, 10));
  assert.deepEqual(jammed.sent, []);
  assert.match(
    jammed.root.querySelector(".lr-tap")?.textContent ?? "",
    /JAMMED/,
  );
  jammed.view.unmount();
});

test("pins set lift the tumblers in order", () => {
  const tv = mount("shared_display", ["a", "b"], { pins: { a: 3, b: 1 } });
  const lit = (lane: number) =>
    tv.root.querySelectorAll(".lr-lane")[lane].querySelectorAll(".lr-set")
      .length;
  assert.equal(lit(0), 3);
  assert.equal(lit(1), 1);
  tv.view.unmount();
});

test("the phone tells you what your tap did, and the TV cues and teases", () => {
  const racers = ["a", "b"];
  const phone = mount("phone", racers);
  phone.view.update({
    ...phone.state,
    runtimeState: {
      ...phone.state.runtimeState,
      pins: { a: 1, b: 0 },
      last: { a: [1, "hit"], b: [0, ""] },
      hits: { a: 1, b: 0 },
    },
  });
  assert.match(
    phone.root.querySelector(".lr-feedback")?.textContent ?? "",
    /Pin 1 set!/,
  );
  phone.view.update({
    ...phone.state,
    runtimeState: {
      ...phone.state.runtimeState,
      pins: { a: 0, b: 0 },
      last: { a: [2, "drop"], b: [0, ""] },
    },
  });
  assert.match(
    phone.root.querySelector(".lr-feedback")?.textContent ?? "",
    /dropped a pin/,
  );
  phone.view.unmount();
  const tv = mount("shared_display", racers);
  const cues: unknown[] = [];
  tv.root.addEventListener("mini-game-cue", (event) =>
    cues.push((event as unknown as CustomEvent).detail),
  );
  tv.view.update({
    ...tv.state,
    runtimeState: {
      ...tv.state.runtimeState,
      last: { a: [1, "jam"], b: [0, ""] },
    },
  });
  assert.ok(tv.says.some((line) => /Name a/.test(line)));
  assert.match(tv.root.textContent ?? "", /Name a is jammed!/);
  assert.deepEqual(cues, ["slip"]);
  tv.view.unmount();
});

test("the result says pins and time, never raw numbers, and a tie pays nobody", () => {
  const racers = ["a", "b"];
  const won = mount(
    "shared_display",
    racers,
    { pins: { a: 4, b: 3 }, finish: { a: 34_200 } },
    5000,
    {
      phaseEntry: 1,
      standing: [["seat-a"], ["seat-b"]],
      claimCounts: { "seat-a": 4, "seat-b": 3 },
    },
  );
  const text = won.root.textContent ?? "";
  assert.match(text, /Name a wins\. \+1 sleuth/);
  assert.match(text, /4 pins in 31\.2 s/);
  assert.match(text, /3 pins/);
  won.view.unmount();
  const tie = mount("shared_display", racers, { pins: { a: 2, b: 2 } }, 5000, {
    phaseEntry: 1,
    standing: [],
    claimCounts: { "seat-a": 2, "seat-b": 2 },
  });
  assert.match(tie.root.textContent ?? "", /A tie\. Nobody gets the sleuth\./);
  tie.view.unmount();
});

test("no emoji and nothing fetched from the web", () => {
  const tv = mount("shared_display", ["a", "b"]);
  assert.equal(
    /\p{Extended_Pictographic}/u.test(tv.root.textContent ?? ""),
    false,
  );
  assert.equal(/https?:/.test(tv.root.innerHTML), false);
  tv.view.unmount();
});

// The same numbers the engine's own functions give for the same inputs
// (engine/mini_games/plugins/_lock_race.py gold_centre and _precision_tap pin_position).
test("the drawn gold line and needle match the engine's formulas", () => {
  const pins = (
    definition.rules as { pins: Parameters<typeof goldCentre>[0][] }
  ).pins;
  const gold = [
    [0, 0, 609],
    [1, 12345, 670],
    [2, 40000, 662],
    [3, 63000, 361],
  ];
  for (const [pin, at, expected] of gold) {
    assert.equal(goldCentre(pins[pin], 120, at), expected);
  }
  const needle = [
    [2564, 0, 0],
    [1905, 777, 815],
    [1515, 12345, 297],
    [1235, 61999, 403],
  ];
  for (const [period, at, expected] of needle) {
    assert.equal(pinPosition(at, period), expected);
  }
});

test("taps are never swallowed while waiting, and the lane holds at the tap until the engine answers", async () => {
  const phone = mount("phone", ["a", "b"]);
  const needle = () =>
    (phone.root.querySelector(".lr-needle") as unknown as HTMLElement).style
      .insetInlineStart;
  phone.press();
  await new Promise((done) => setTimeout(done, 40));
  const held = needle();
  await new Promise((done) => setTimeout(done, 60));
  phone.press();
  await new Promise((done) => setTimeout(done, 10));
  assert.equal(phone.sent.length, 2);
  assert.equal(needle(), held);
  // The engine's state (a new tap sequence) is what releases it.
  phone.view.update({
    ...phone.state,
    runtimeState: {
      ...phone.state.runtimeState,
      last: { a: [1, "miss"], b: [0, ""] },
    },
  });
  await new Promise((done) => setTimeout(done, 40));
  assert.notEqual(needle(), held);
  phone.view.unmount();
});

test("a paused run holds the needle where it stood", async () => {
  const phone = mount("phone", ["a", "b"]);
  const needle = () =>
    (phone.root.querySelector(".lr-needle") as unknown as HTMLElement).style
      .insetInlineStart;
  phone.view.update({ ...phone.state, status: "paused" });
  await new Promise((done) => setTimeout(done, 40));
  const held = needle();
  await new Promise((done) => setTimeout(done, 80));
  assert.equal(needle(), held);
  phone.view.unmount();
});
