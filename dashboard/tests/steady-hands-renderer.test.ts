// Steady Hands and the tie-break (#658): the lock on the TV, a lane per
// player, each tap landing where it was judged, and the phone's one big button.

import assert from "node:assert/strict";
import test from "node:test";
import { Window as HappyWindow } from "happy-dom";

import steady from "../../nightcap/mini_games/steady-hands/client/renderer.ts";
import duel, {
  course,
  miss,
  moment,
  needle,
} from "../../nightcap/mini_games/pin-precision/client/renderer.ts";
import steadyDefinition from "../../nightcap/mini_games/steady-hands/definitions/0.1.0.json";
import duelDefinition from "../../nightcap/mini_games/pin-precision/definitions/0.1.0.json";
import type {
  MiniGameContext,
  MiniGameDefinition,
} from "../src/mini-game-kit/index.js";
import type { MiniGameState } from "../src/mini-game-kit/wire-types.js";
import { EFFECTS } from "../src/tv/slots.js";

const PLAN = course(
  steadyDefinition.rules,
  steadyDefinition.duration_seconds * 1000,
);
const DURATION = steadyDefinition.duration_seconds * 1000;
// The first moment a pin's needle is on its gold line.
const onGold = (pin: number) =>
  PLAN.pins[pin].start + (PLAN.pins[pin].period * PLAN.pins[pin].target) / 2000;

interface Mount {
  surface?: MiniGameContext["surface"];
  players?: string[];
  at?: number;
  taps?: Record<string, (number | null)[]>;
  resultHold?: MiniGameState["resultHold"];
  status?: MiniGameState["status"];
  duelGame?: boolean;
  me?: string;
  reply?: () => Promise<{ submissionId: string; isAccepted: boolean }>;
}

function mount(options: Mount = {}) {
  const players = options.players ?? ["a", "b"];
  const window = new HappyWindow();
  const root = window.document.createElement("section");
  window.document.body.append(root);
  const sent: unknown[] = [];
  const ids: (string | undefined)[] = [];
  const cues: unknown[] = [];
  root.addEventListener("mini-game-cue", (event) =>
    cues.push((event as unknown as CustomEvent).detail),
  );
  // What Vesper is given to say in the host's box.
  const says: string[] = [];
  root.addEventListener("mini-game-say", (event) =>
    says.push((event as unknown as CustomEvent<string>).detail),
  );
  const definition = options.duelGame ? duelDefinition : steadyDefinition;
  const duration = definition.duration_seconds * 1000;
  // The server's clock, set so the game is ``at`` ms in.
  const serverMs = 1_700_000_000_000;
  const state: MiniGameState = {
    runId: "run",
    gameId: definition.game_id,
    status: options.status ?? (options.resultHold ? "completed" : "active"),
    deadlineAt: new Date(serverMs - (options.at ?? 0) + duration).toISOString(),
    clock: { serverMs, localMs: window.performance.now() },
    runtimeState: {
      contenders: players,
      pressed: [],
      eligible: { a: true },
      ...(options.duelGame
        ? {}
        : {
            taps:
              options.taps ??
              Object.fromEntries(players.map((id) => [id, [null, null, null]])),
          }),
    },
    resultHold: options.resultHold,
    mySubmissions: [],
    playerNames: Object.fromEntries(players.map((id) => [id, `Name ${id}`])),
  };
  const ctx: MiniGameContext = {
    surface: options.surface ?? "shared_display",
    sessionId: "s",
    participantId: options.me ?? "a",
    characterId: options.me ?? "a",
    state,
    definition: definition as unknown as MiniGameDefinition,
    submit: async (payload, id) => {
      sent.push(payload);
      ids.push(id);
      return options.reply
        ? options.reply()
        : { submissionId: id ?? "x", isAccepted: true };
    },
    onEvent: () => () => {},
    reportPerf: () => {},
  };
  const renderer = options.duelGame ? duel : steady;
  const view = renderer.mount(root as unknown as HTMLElement, ctx);
  const text = () => root.textContent ?? "";
  const button = () =>
    root.querySelector(".lk-tap") as unknown as HTMLButtonElement;
  return { window, root, state, view, sent, ids, cues, says, text, button };
}

const flush = async () => {
  for (let i = 0; i < 5; i += 1) await Promise.resolve();
};

test("the screen's sweep is the engine's sweep", () => {
  const pin = PLAN.pins[0];
  assert.equal(needle(pin, pin.start), 0);
  assert.equal(needle(pin, pin.start + pin.period / 2), 1000);
  assert.equal(needle(pin, pin.start + pin.period / 4), 500);
  for (const [i, p] of PLAN.pins.entries()) {
    assert.ok(Math.abs(needle(p, onGold(i)) - p.target) < 1);
  }
  assert.equal(PLAN.pins.length, 3);
  assert.deepEqual(moment(PLAN, 0), { kind: "count", left: PLAN.lead });
  assert.equal(moment(PLAN, PLAN.pins[0].end + 10).kind, "between");
  assert.equal(moment(PLAN, DURATION).kind, "over");
  // The tie-break is one pin with its gold on the middle, from the first ms.
  const one = course(duelDefinition.rules, 8000);
  assert.equal(one.pins.length, 1);
  assert.equal(one.lead, 0);
  assert.equal(one.pins[0].target, 500);
});

for (const players of [
  ["a", "b"],
  ["a", "b", "c", "d"],
]) {
  test(`the TV draws a lane for each of ${players.length} players`, () => {
    const tv = mount({ players, at: onGold(0) });
    assert.equal(tv.root.querySelectorAll(".lk-lane").length, players.length);
    assert.equal(tv.root.querySelectorAll("button").length, 0);
    assert.match(tv.text(), /Pin 1 of 3/);
    assert.match(tv.text(), /Waiting on Name a, Name b/);
    tv.view.unmount();
  });
}

test("the TV counts in before the first pin", () => {
  const tv = mount({ at: 500 });
  assert.equal(tv.root.querySelector(".lk-count")?.textContent, "3");
  // The one verb, in eight words or fewer.
  assert.match(tv.text(), /Tap when the needle hits gold\./);
  assert.ok("Tap when the needle hits gold.".split(" ").length <= 8);
  // One tick for the 3, not one per frame.
  tv.view.update({ ...tv.state });
  assert.deepEqual(tv.cues, ["tick"]);
  tv.view.unmount();
});

test("each tap lands on its lane with how close it was, and its sound", () => {
  const tv = mount({ at: onGold(0) + 100 });
  const taps = { a: [onGold(0), null, null], b: [onGold(0) + 400, null, null] };
  const next = {
    ...tv.state,
    runtimeState: { ...tv.state.runtimeState, taps },
  };
  tv.view.update(next);
  tv.view.update(next);
  const labels = [...tv.root.querySelectorAll(".lk-drop-label")].map(
    (label) => label.textContent,
  );
  assert.equal(labels[0], "Bullseye");
  assert.match(labels[1] ?? "", /^(Close|Wide) \d+$/);
  // The sweep rises as the pin goes live; gold rings, a near miss clicks.
  assert.deepEqual(tv.cues, ["tension", "hit", "lock"]);
  assert.match(tv.text(), /Everyone's in/);
  tv.view.unmount();
});

test("between pins the TV names who was closest and what comes next", () => {
  const tv = mount({
    at: PLAN.pins[0].end + 500,
    taps: { a: [onGold(0) + 300, null, null], b: [onGold(0), null, null] },
  });
  assert.match(tv.text(), /Pin 1 to Name b\. Next pin in 2: faster/);
  tv.view.unmount();
});

const hold = (standing: string[][], marks: Record<string, unknown>) => ({
  phaseEntry: 4,
  standing,
  landingMarks: marks as Record<string, (number | null)[]>,
});

test("a lone tapper is shown taking the sleuth the engine gives them", () => {
  const tv = mount({
    players: ["a", "b", "c"],
    resultHold: hold([["b"], ["a", "c"]], { b: [null, onGold(1), null] }),
  });
  assert.match(tv.text(), /Name b takes the extra sleuth\./);
  const rows = [...tv.root.querySelectorAll(".lk-row")];
  assert.equal(rows.length, 3);
  assert.ok(rows[0].classList.contains("lk-winner"));
  assert.deepEqual(
    [...rows[0].querySelectorAll(".lk-result-pin")].map((pin) =>
      pin.getAttribute("data-tone"),
    ),
    ["miss", "hit", "miss"],
  );
  assert.doesNotMatch(rows[0].textContent ?? "", /off/);
  assert.deepEqual(
    [...rows[1].querySelectorAll(".lk-result-pin")].map((pin) =>
      pin.getAttribute("data-tone"),
    ),
    ["miss", "miss", "miss"],
  );
  // A ready tap elsewhere updates the hold, and the table is not drawn again.
  tv.view.update({
    ...tv.state,
    resultHold: { ...tv.state.resultHold!, readyCount: 1 },
  });
  assert.equal(tv.root.querySelector(".lk-row"), rows[0]);
  tv.view.unmount();
});

// Every result the engine can pay, on the TV (words, gold rows, sound) and on
// each phone (its own line). Only a sole first place earns the prize (D-213).
const RESULTS = [
  {
    what: "a shared first",
    standing: [["a", "b"], ["c"]],
    tv: /Tied first\. Nobody gets the extra sleuth\./,
    gold: [],
    sound: "wrong",
    phones: {
      a: /Tied first\. Nobody gets the extra sleuth\./,
      b: /Tied first\. Nobody gets the extra sleuth\./,
      c: /Tied first\. Nobody gets the extra sleuth\./,
    },
  },
  {
    what: "a full tie",
    standing: [["a", "b", "c"]],
    tv: /Tied first\. Nobody gets the extra sleuth\./,
    gold: [],
    sound: "wrong",
    phones: {
      a: /Tied first\. Nobody gets the extra sleuth\./,
      c: /Tied first\. Nobody gets the extra sleuth\./,
    },
  },
  {
    what: "a lone tapper",
    standing: [["b"], ["a", "c"]],
    tv: /Name b takes the extra sleuth\./,
    gold: ["b"],
    sound: "winner",
    phones: {
      b: /You get an extra sleuth\./,
      a: /Name b takes the extra sleuth\./,
    },
  },
  {
    what: "a duel won",
    duelGame: true,
    standing: [["a"], ["b"]],
    tv: /Name a takes it\./,
    gold: ["a"],
    sound: "winner",
    phones: { a: /You take it\./, b: /Name a takes it\./ },
  },
  {
    what: "a level duel",
    duelGame: true,
    standing: [["a", "b"]],
    tv: /Dead level\./,
    gold: [],
    sound: "wrong",
    phones: { a: /Dead level\./, b: /Dead level\./ },
  },
];

for (const result of RESULTS) {
  test(`${result.what}: the TV and each phone say what the engine pays`, async () => {
    const players = result.standing.flat();
    const shown = {
      players,
      duelGame: result.duelGame,
      resultHold: hold(result.standing, {}),
    };
    const tv = mount(shown);
    assert.match(tv.text(), result.tv);
    const gold = [
      ...tv.root.querySelectorAll(".lk-row.lk-winner .lk-row-name"),
    ].map((row) => row.getAttribute("data-id"));
    assert.deepEqual(gold.sort(), result.gold);
    await new Promise((done) => setTimeout(done, players.length * 900 + 100));
    assert.deepEqual(tv.cues, ["reveal", result.sound]);
    tv.view.unmount();
    for (const [me, line] of Object.entries(result.phones)) {
      const phone = mount({ ...shown, surface: "phone", me });
      assert.match(phone.text(), line, `${result.what}, phone ${me}`);
      assert.doesNotMatch(phone.text(), /Eyes on the TV/);
      phone.view.unmount();
    }
  });
}

test("the tie-break keeps its own words and its one-tap marks", () => {
  const tv = mount({
    duelGame: true,
    resultHold: hold([["a"], ["b"]], { a: 500, b: 900 }),
  });
  assert.match(tv.text(), /Name a takes it\./);
  assert.match(tv.text(), /The pin is in/);
  tv.view.unmount();
});

test("the phone counts in, then takes one tap per pin", async () => {
  const early = mount({ surface: "phone", at: 1200 });
  assert.equal(early.button().disabled, true);
  assert.equal(early.root.querySelector(".lk-count")?.textContent, "2");
  early.button().click();
  await flush();
  assert.deepEqual(early.sent, []);
  early.view.unmount();

  const phone = mount({ surface: "phone", at: onGold(1) });
  assert.match(phone.text(), /Pin 2 of 3/);
  assert.equal(phone.button().disabled, false);
  phone.button().click();
  phone.button().click();
  await flush();
  assert.equal(phone.sent.length, 1);
  const [payload] = phone.sent as Array<{ tap: boolean; offset_ms: number }>;
  assert.equal(payload.tap, true);
  assert.ok(Math.abs(payload.offset_ms - onGold(1)) < 50);
  assert.equal(phone.button().textContent, "Locked in");
  assert.match(phone.text(), /Locked in\. (Bullseye|Gold)\./);
  phone.view.unmount();
});

test("a phone whose tap was lost sends the same tap again", async () => {
  let calls = 0;
  const phone = mount({
    surface: "phone",
    at: onGold(0),
    reply: async () => {
      calls += 1;
      if (calls < 3) throw new Error("offline");
      return { submissionId: "x", isAccepted: true };
    },
  });
  phone.button().click();
  await flush();
  // One quiet retry, then the player is asked.
  await new Promise((done) => setTimeout(done, 800));
  await flush();
  assert.equal(phone.button().textContent, "Send again");
  phone.button().click();
  await flush();
  assert.equal(phone.sent.length, 3);
  assert.equal(new Set(phone.sent.map((p) => JSON.stringify(p))).size, 1);
  assert.equal(new Set(phone.ids).size, 1);
  assert.equal(phone.button().textContent, "Locked in");
  phone.view.unmount();
});

test("a phone not in the game is told to watch", () => {
  const phone = mount({ surface: "phone", players: ["b", "c"], at: onGold(0) });
  phone.state.runtimeState!.eligible = {};
  phone.view.update({ ...phone.state });
  assert.match(phone.text(), /Eyes on the TV\./);
  assert.equal(phone.button().hidden, true);
  phone.view.unmount();
});

test("the reveal sounds, then the winner's fanfare or the sorry sound", async () => {
  const won = mount({
    players: ["a", "b"],
    resultHold: hold([["a"], ["b"]], { a: [onGold(0), null, null] }),
  });
  const level = mount({ resultHold: hold([["a", "b"]], {}) });
  assert.deepEqual(won.cues, ["reveal"]);
  assert.deepEqual(level.cues, ["reveal"]);
  await new Promise((done) => setTimeout(done, 2 * 900 + 100));
  assert.deepEqual(won.cues, ["reveal", "winner"]);
  assert.deepEqual(level.cues, ["reveal", "wrong"]);
  won.view.unmount();
  level.view.unmount();
});

test("each Steady Hands sound has a file slot that can replace it", () => {
  for (const cue of [
    "tick",
    "tension",
    "hit",
    "lock",
    "reveal",
    "winner",
    "wrong",
  ])
    assert.ok(cue in EFFECTS, cue);
});

test("a tap clicks and buzzes the phone, unless its player muted it", async () => {
  for (const muted of [false, true]) {
    const phone = mount({ surface: "phone", at: onGold(0) });
    const buzzes: unknown[] = [];
    const nav = phone.window.navigator as unknown as Record<string, unknown>;
    nav.vibrate = (pattern: unknown) => buzzes.push(pattern) > 0;
    const mute = phone.root.querySelector(
      ".mgk-mute",
    ) as unknown as HTMLButtonElement;
    assert.equal(mute.getAttribute("aria-label"), "Sound on");
    if (muted) mute.click();
    phone.button().click();
    await flush();
    assert.equal(phone.sent.length, 1);
    // A click and buzz on the tap, then a chime and buzz for the gold.
    assert.deepEqual(buzzes, muted ? [] : [15, [30, 60, 30]]);
    phone.view.unmount();
    phone.window.localStorage.clear();
  }
});

test("names that arrive late reach the lanes and the table", () => {
  const tv = mount({ at: onGold(0) });
  tv.view.update({ ...tv.state, playerNames: { a: "Ada", b: "Ben" } });
  assert.match(tv.text(), /Ada/);
  assert.doesNotMatch(tv.text(), /Name a/);
  tv.view.unmount();
  const result = mount({ resultHold: hold([["a"], ["b"]], {}) });
  const row = result.root.querySelector(".lk-row");
  result.view.update({ ...result.state, playerNames: { a: "Ada", b: "Ben" } });
  assert.equal(result.root.querySelector(".lk-row"), row);
  assert.match(
    result.root.querySelector(".lk-reveal")?.textContent ?? "",
    /Ada/,
  );
  result.view.unmount();
});

test("a lost tap is still sent after the next pin starts", async () => {
  let calls = 0;
  const phone = mount({
    surface: "phone",
    at: onGold(0),
    reply: async () => {
      calls += 1;
      if (calls < 3) throw new Error("offline");
      return { submissionId: "x", isAccepted: true };
    },
  });
  phone.button().click();
  await flush();
  await new Promise((done) => setTimeout(done, 800));
  await flush();
  assert.equal(phone.sent.length, 2, "the tap and its quiet retry both fail");
  // Pin 2 goes live: the pin 1 tap goes again, as it was, on its own.
  const serverMs = phone.state.clock!.serverMs;
  phone.view.update({
    ...phone.state,
    deadlineAt: new Date(serverMs - onGold(1) + DURATION).toISOString(),
  });
  await flush();
  assert.equal(phone.sent.length, 3);
  assert.equal(new Set(phone.sent.map((p) => JSON.stringify(p))).size, 1);
  assert.equal(phone.ids[2], phone.ids[0]);
  // And pin 2 still takes its own tap.
  assert.equal(phone.button().disabled, false);
  phone.button().click();
  await flush();
  assert.equal(phone.sent.length, 4);
  assert.notEqual(phone.ids[3], phone.ids[0]);
  phone.view.unmount();
});

test("the table scores taps with the engine's whole-number sums", () => {
  // Totals the engine's pin_miss gives for these marks: 62+71+112 and 79+81+86.
  const total = (marks: number[]) =>
    marks.reduce((sum, mark, i) => sum + miss(PLAN, i, mark), 0);
  assert.deepEqual(
    [3619, 11352, 19562].map((mark, i) => miss(PLAN, i, mark)),
    [62, 71, 112],
  );
  assert.equal(total([3619, 11352, 19562]), 245);
  assert.equal(total([3464, 11361, 19423]), 246);
});

test("players level with each other share a place in the table", () => {
  const tv = mount({
    players: ["a", "b", "c"],
    resultHold: hold([["a", "b"], ["c"]], {}),
  });
  const places = [...tv.root.querySelectorAll(".lk-place")].map(
    (place) => place.textContent,
  );
  assert.deepEqual(places, ["1", "1", "3"]);
  tv.view.unmount();
});

test("Vesper reacts to a bullseye, a wide miss and a new leader, once each", () => {
  const players = ["a", "b"];
  const tv = mount({ players, at: onGold(0) + 100 });
  const at = (ms: number, taps: Record<string, (number | null)[]>) => {
    const serverMs = tv.state.clock!.serverMs;
    tv.view.update({
      ...tv.state,
      deadlineAt: new Date(serverMs - ms + DURATION).toISOString(),
      runtimeState: { ...tv.state.runtimeState, taps },
    });
  };
  // Pin 1: a dead-centre tap from a, a wide one from b.
  // A quarter sweep past the gold is half the track away.
  const wideOf = (pin: number) => onGold(pin) + PLAN.pins[pin].period / 4;
  const pin1 = { a: [onGold(0), null, null], b: [wideOf(0), null, null] };
  at(onGold(0) + 100, { a: pin1.a, b: [null, null, null] });
  at(onGold(0) + 200, pin1);
  assert.ok(
    tv.says.some(
      (line) => /Name a/.test(line) && /centre|surgical|Bullseye/i.test(line),
    ),
  );
  assert.ok(tv.says.some((line) => /Name b/.test(line)));
  // After pin 1 a leads; after pin 2 b has overtaken.
  at(PLAN.pins[0].end + 100, pin1);
  // a misses pin 2 and b hits it: b now leads.
  const pin2 = { a: [onGold(0), null, null], b: [wideOf(0), onGold(1), null] };
  at(onGold(1) + 100, pin2);
  at(PLAN.pins[1].end + 100, pin2);
  assert.ok(
    tv.says.some((line) => /Name b/.test(line) && /lead|ahead/i.test(line)),
  );
  // Nothing he says repeats.
  assert.equal(new Set(tv.says).size, tv.says.length);
  tv.view.unmount();
});

// Marks on the first pin and how far off the engine's pin_miss judges them:
// rising through the gold, and falling back through it.
const JUDGED: Array<[number, number]> = [
  [3551, 0],
  [4649, 1],
  [4651, 0],
  [4652, 1],
];

test("the live TV and the table say what the engine judged, both ways", () => {
  for (const [mark, off] of JUDGED) {
    assert.equal(miss(PLAN, 0, mark), off, `table, ${mark}`);
    const tv = mount({
      players: ["a"],
      at: mark + 50,
      taps: { a: [mark, null, null] },
    });
    const label = tv.root.querySelector(".lk-drop-label")?.textContent;
    assert.equal(
      label,
      off === 0 ? "Bullseye" : `Bullseye ${off}`,
      `TV, ${mark}`,
    );
    tv.view.unmount();
  }
});

for (const order of [
  ["a", "b"],
  ["b", "a"],
]) {
  test(`a pin two players hit equally is a dead heat, roster ${order.join(", ")}`, () => {
    const tv = mount({
      players: order,
      at: PLAN.pins[0].end + 500,
      taps: { a: [3550, null, null], b: [3550, null, null] },
    });
    assert.match(tv.text(), /Pin 1: dead heat, Name (a|b) and Name (a|b)\./);
    assert.doesNotMatch(tv.text(), /Pin 1 to/);
    tv.view.unmount();
  });
}

test("a paused game holds where it was, and a screen opened mid-pause waits", () => {
  // Shown on pin 1, then paused; the deadline stays put until the resume, so
  // the clock 25 s on would put the game past its end.
  const tv = mount({ at: onGold(0) });
  const cues = tv.cues.length;
  const serverMs = tv.state.clock!.serverMs;
  const stale = new Date(
    serverMs - onGold(0) - 25_000 + DURATION,
  ).toISOString();
  tv.view.update({ ...tv.state, status: "paused", deadlineAt: stale });
  assert.match(tv.text(), /Pin 1 of 3/);
  assert.match(tv.text(), /Paused\./);
  assert.doesNotMatch(tv.text(), /Counting the pins/);
  assert.equal(tv.cues.length, cues);
  tv.view.unmount();

  // A TV that reloads during the pause never reads the running clock.
  const reloaded = mount({ at: DURATION + 5_000, status: "paused" });
  assert.match(reloaded.text(), /Paused\./);
  assert.doesNotMatch(reloaded.text(), /Counting the pins/);
  assert.deepEqual(reloaded.cues, []);
  assert.deepEqual(reloaded.says, []);
  reloaded.view.unmount();
});
