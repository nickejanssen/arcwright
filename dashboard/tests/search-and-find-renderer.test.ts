// The Search and Find screens (AW-399 M5): two or four racers on one floor.

import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { join } from "node:path";
import test from "node:test";
import { Window as HappyWindow } from "happy-dom";

import { OBJECT_ART } from "../../nightcap/mini_games/search-and-find/client/art.ts";
import renderer from "../../nightcap/mini_games/search-and-find/client/renderer.ts";
import definition from "../../nightcap/mini_games/search-and-find/definitions/0.2.0.json";
import type {
  MiniGameContext,
  MiniGameDefinition,
} from "../src/mini-game-kit/index.js";
import type { MiniGameState } from "../src/mini-game-kit/wire-types.js";
import { holdSeats } from "../src/mini-game-kit/index.js";
import { gameReports } from "./helpers/game-reports.js";

// The picture has every object painted in; phones get names only. The first three are wanted.
const items = [
  { id: "duck", label: "Rubber duck" },
  { id: "trumpet", label: "Brass trumpet" },
  { id: "starfish", label: "Starfish" },
  { id: "heel", label: "High-heel shoe" },
  { id: "sunglasses", label: "Sunglasses" },
];
const wanted = ["duck", "trumpet", "starfish"];

function mount(
  surface: MiniGameContext["surface"],
  racers: string[],
  reply: () => Promise<void> = async () => {},
  leftMs = 90_000,
  extra: Record<string, unknown> = {},
  status: MiniGameState["status"] = "active",
  prepare: (window: HappyWindow) => void = () => {},
) {
  const window = new HappyWindow();
  prepare(window);
  const root = window.document.createElement("section");
  const sent: unknown[] = [];
  // Every sound the screen asks for, from the moment it is mounted.
  const heard: string[] = [];
  root.addEventListener("mini-game-cue", (event) =>
    heard.push(String((event as unknown as CustomEvent).detail)),
  );
  // What Vesper says in her own box on the TV.
  const says: string[] = [];
  root.addEventListener("mini-game-say", (event) =>
    says.push(String((event as unknown as CustomEvent).detail)),
  );
  const state: MiniGameState = {
    runId: "current-run",
    gameId: "search-and-find",
    status,
    deadlineAt: new Date(Date.now() + leftMs).toISOString(),
    runtimeState: {
      items,
      wanted,
      claims: {},
      points: {},
      racers,
      freeze_ms: 1500,
      ...extra,
    },
    mySubmissions: [],
    playerNames: Object.fromEntries(racers.map((id) => [id, `Name ${id}`])),
  };
  const ctx: MiniGameContext = {
    surface,
    sessionId: "s",
    participantId: "p",
    characterId: racers[0],
    state,
    definition: definition as unknown as MiniGameDefinition,
    submit: async (payload) => {
      sent.push(payload);
      await reply();
      return { submissionId: "x", isAccepted: true };
    },
    onEvent: () => () => {},
    reportPerf: () => {},
  };
  const view = renderer.mount(root as unknown as HTMLElement, ctx);
  // A finger on the board: the map is 400 by 225 on this pretend screen.
  const viewport = root.querySelector(
    ".snf-viewport",
  ) as unknown as HTMLElement;
  const map = root.querySelector(".snf-map") as unknown as HTMLElement | null;
  if (map)
    map.getBoundingClientRect = () =>
      ({ left: 0, top: 0, width: 400, height: 225 }) as DOMRect;
  const touch = (type: string, x: number, y: number, id = 1) =>
    viewport.dispatchEvent(
      Object.assign(new window.Event(type, { bubbles: true }), {
        pointerId: id,
        clientX: x * 400,
        clientY: y * 225,
      }) as unknown as Event,
    );
  const tap = (x: number, y: number) => {
    touch("pointerdown", x, y);
    touch("pointerup", x, y);
  };
  const frozen = () =>
    root.querySelector(".snf")?.classList.contains("snf-frozen") ?? false;
  return {
    window,
    root,
    ctx,
    state,
    view,
    sent,
    tap,
    touch,
    frozen,
    heard,
    says,
  };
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
    const told = gameReports(tv.root);
    assert.equal(tv.root.querySelector(".snf-race"), null, "one list only");
    assert.equal(tv.root.querySelectorAll("button").length, 0);
    tv.view.update({
      ...tv.state,
      runtimeState: {
        ...tv.state.runtimeState,
        claims: { duck: ["b"] },
        points: { b: 1 },
      },
    });
    assert.deepEqual(
      told.scores.map(({ id, score, lead }) => [id, score, lead]),
      racers.map((id) => [id, id === "b" ? 1 : 0, id === "b"]),
    );
    assert.match(told.clock, /^1:(29|30)$/);
    assert.deepEqual(cues, ["claim"]);
    tv.view.unmount();
  });
}

test("the TV flashes who got what, then clears it", (t) => {
  t.mock.timers.enable({ apis: ["setTimeout"] });
  const tv = mount("shared_display", ["a", "b"]);
  const flash = () =>
    tv.root.querySelector(".snf-flash-line")?.textContent ?? "";
  assert.equal(flash(), "");
  tv.view.update({
    ...tv.state,
    runtimeState: {
      ...tv.state.runtimeState,
      claims: { duck: ["b"] },
      points: { b: 1 },
    },
  });
  assert.match(flash(), /Name b got the rubber duck!/);
  assert.equal(
    tv.root.querySelector(".snf-flash-card")?.classList.contains("snf-p1"),
    true,
    "in the claimer's colour",
  );
  t.mock.timers.tick(2_400);
  assert.equal(flash(), "");
  tv.view.unmount();
});

test("nothing is drawn over the picture until a find, then a ring goes where it was", () => {
  const tv = mount("shared_display", ["a", "b"]);
  const rings = () => [...tv.root.querySelectorAll(".snf-obj")];
  assert.equal(rings().length, 0);
  const after = {
    ...tv.state,
    runtimeState: {
      ...tv.state.runtimeState,
      claims: { duck: ["a"] },
      found: { duck: [0.25, 0.4] },
      points: { a: 1 },
      // The engine wants the next thing as soon as one is taken.
      wanted: ["trumpet", "starfish", "heel"],
    },
  };
  tv.view.update(after);
  const [duck] = rings() as HTMLElement[];
  assert.equal(rings().length, 1);
  assert.equal(duck.classList.contains("snf-taken"), true);
  assert.equal(duck.classList.contains("snf-p0"), true);
  assert.equal(duck.style.left, "25%");
  assert.equal(duck.style.top, "40%");
  // On the TV the ring colour matches the name chip; initials only clip.
  assert.equal(duck.querySelector(".snf-owner")?.textContent, "");
  // A later paint moves nothing.
  tv.view.update({ ...after });
  assert.equal(rings()[0], duck);
  tv.view.unmount();
});

test("the TV lists everything hidden, each in its place, and says which is wanted, coming up or found", () => {
  const tv = mount("shared_display", ["a", "b"]);
  const cards = () =>
    [...tv.root.querySelectorAll(".snf-card")] as unknown as HTMLElement[];
  const list = () => cards().map((it) => [it.textContent, it.dataset.is]);
  assert.deepEqual(list(), [
    ["Brass trumpet", "wanted"],
    ["High-heel shoe", "later"],
    ["Rubber duck", "wanted"],
    ["Starfish", "wanted"],
    ["Sunglasses", "later"],
  ]);
  const before = cards();
  tv.view.update({
    ...tv.state,
    runtimeState: {
      ...tv.state.runtimeState,
      claims: { duck: ["b"] },
      points: { b: 1 },
      wanted: ["trumpet", "starfish", "heel"],
    },
  });
  assert.deepEqual(list(), [
    ["Brass trumpet", "wanted"],
    ["High-heel shoe", "wanted"],
    ["Rubber duck", "found"],
    ["Starfish", "wanted"],
    ["Sunglasses", "later"],
  ]);
  assert.deepEqual(cards(), before, "nothing moves or is rebuilt");
  assert.ok(before[2].classList.contains("snf-p1"), "in the finder's colour");
  assert.deepEqual(
    [...tv.root.querySelectorAll(".snf-key-mark")].map((it) => it.textContent),
    ["Wanted now", "Found"],
  );
  // The stylesheet takes one of these by the screen's shape.
  const listed = tv.root.querySelector(".snf-wanted") as HTMLElement | null;
  assert.deepEqual(
    [1, 2, 4].map((n) => listed?.style.getPropertyValue(`--snf-rows-${n}`)),
    ["5", "3", "2"],
  );
  tv.view.unmount();
});

test("the TV's list and its key keep the 40 px minimum", () => {
  const css = readFileSync(
    join(process.env.DASHBOARD_DIR ?? process.cwd(), "src", "index.css"),
    "utf8",
  );
  for (const part of ["snf-card-label", "snf-key-mark"]) {
    const size = new RegExp(
      `\\.snf-tv \\.${part} \\{[^}]*?font-size: ([\\d.]+)rem`,
    ).exec(css);
    assert.ok(Number(size?.[1]) >= 2.5, `${part} is ${size?.[1]}rem`);
  }
});

test("a phone still shows only the three things wanted now", () => {
  const phone = mount("phone", ["a", "b"]);
  assert.deepEqual(
    [...phone.root.querySelectorAll(".snf-card")].map((it) => it.textContent),
    ["Rubber duck", "Brass trumpet", "Starfish"],
  );
  assert.equal(phone.root.querySelector(".snf-key"), null);
  phone.view.unmount();
});

test("the TV crowns a clear winner, and a tie wins nothing", () => {
  const tv = mount("shared_display", ["a", "b"]);
  const winner = () => tv.root.querySelector(".mgk-winner")?.textContent;
  const finish = (standing: string[][]) => {
    tv.view.update({
      ...tv.state,
      runtimeState: {
        ...tv.state.runtimeState,
        claims: { duck: ["a"] },
        points: { a: 1 },
      },
      resultHold: { phaseEntry: 1, standing },
    });
    return tv.root.textContent ?? "";
  };
  // The kit's standing, with each racer's finds beside the name.
  const won = finish([["a"], ["b"]]);
  assert.equal(winner(), "Name a found the most! +1 sleuth");
  assert.match(won, /1\. Name a: 1/);
  assert.match(won, /2\. Name b: 0/);
  finish([["a", "b"]]);
  assert.equal(winner(), "A tie. Nobody gets the sleuth.");
  // The engine sends no places when the lead is shared, with or without a tail.
  finish([]);
  assert.equal(winner(), "A tie. Nobody gets the sleuth.");
  tv.view.unmount();
});

test("the result's standing names seats, and each counts its racer's finds", () => {
  // The runtime's standing lists participant IDs; claims list character IDs.
  const tv = mount("shared_display", ["a", "b"], undefined, 60_000, {
    seats: { "seat-a": "a", "seat-b": "b" },
  });
  tv.view.update({
    ...tv.state,
    runtimeState: {
      ...tv.state.runtimeState,
      seats: { "seat-a": "a", "seat-b": "b" },
      claims: { duck: ["b"] },
      points: { b: 1 },
    },
    playerNames: {
      ...tv.state.playerNames,
      "seat-a": "Name a",
      "seat-b": "Name b",
    },
    resultHold: { phaseEntry: 1, standing: [["seat-b"], ["seat-a"]] },
  });
  const shown = tv.root.textContent ?? "";
  assert.match(shown, /1\. Name b: 1/);
  assert.match(shown, /2\. Name a: 0/);
  tv.view.unmount();
});

test("the last find ends the run, and the result counts what the engine scored", () => {
  // The final claim completes the run in the same move, so no screen ever
  // sees the floor with it; the result read carries the engine's count.
  const result = {
    status: "completed" as const,
    runtimeState: undefined,
    resultHold: {
      phaseEntry: 1,
      standing: [["seat-a"], ["seat-b"]],
      claimCounts: { "seat-a": 1, "seat-b": 0, p: 2 },
    },
  };
  const tv = mount("shared_display", ["a", "b"], undefined, 60_000, {
    seats: { "seat-a": "a", "seat-b": "b" },
  });
  tv.view.update({
    ...tv.state,
    ...result,
    playerNames: { "seat-a": "Name a", "seat-b": "Name b" },
  });
  const shown = tv.root.textContent ?? "";
  assert.equal(
    tv.root.querySelector(".mgk-winner")?.textContent,
    "Name a found the most! +1 sleuth",
  );
  assert.match(shown, /1\. Name a: 1/);
  assert.match(shown, /2\. Name b: 0/);
  tv.view.unmount();
  // The phone counts by its own seat, not by the floor it last saw.
  const phone = mount("phone", ["a", "b"]);
  phone.view.update({ ...phone.state, ...result });
  assert.match(phone.root.textContent ?? "", /You scored 2\./);
  phone.view.unmount();
});

test("a phone with a wrong clock counts and thaws on the server's", (t) => {
  t.mock.timers.enable({ apis: ["setTimeout"] });
  const phone = mount("phone", ["a", "b"]);
  phone.view.unmount();
  // The server is a minute behind this device.
  const serverMs = Date.now() - 60_000;
  const reloaded = renderer.mount(phone.root as unknown as HTMLElement, {
    ...phone.ctx,
    state: {
      ...phone.state,
      deadlineAt: new Date(serverMs + 30_000).toISOString(),
      clock: { serverMs, localMs: phone.window.performance.now() },
      runtimeState: {
        ...phone.state.runtimeState,
        frozen_until: { a: new Date(serverMs + 1_000).toISOString() },
      },
    },
  });
  assert.match(
    phone.root.querySelector(".snf-timer")?.textContent ?? "",
    /0:(30|29)/,
  );
  assert.equal(phone.frozen(), true);
  t.mock.timers.tick(1_000);
  assert.equal(phone.frozen(), false);
  reloaded.unmount();
});

test("a phone reloaded during the result does not claim it found nothing", () => {
  const phone = mount("phone", ["a", "b"]);
  phone.view.unmount();
  const root = phone.window.document.createElement("section");
  const view = renderer.mount(root as unknown as HTMLElement, {
    ...phone.ctx,
    state: {
      ...phone.state,
      runtimeState: undefined,
      resultHold: { phaseEntry: 1, standing: [["a"], ["b"]] },
    },
  });
  assert.doesNotMatch(root.textContent ?? "", /You found/);
  assert.match(root.textContent ?? "", /Eyes on the TV/);
  view.unmount();
});

test("the phone's message slot has one height, so the floor never moves", () => {
  const css = readFileSync(
    join(process.env.DASHBOARD_DIR ?? process.cwd(), "src", "index.css"),
    "utf8",
  );
  const rule = /\n\.snf-feedback \{([^}]*)\}/.exec(css)?.[1] ?? "";
  assert.match(rule, /(?:^|;|\s)block-size:\s*calc\(2\.4em/);
  assert.doesNotMatch(rule, /min-block-size/);
  assert.match(rule, /overflow:\s*hidden/);
  assert.match(rule, /line-height:\s*1\.2/);
});

// The founder's sound pass: each moment asks for its own cue.
test("the TV says go at the start, but not when it reloads mid-game", () => {
  const fresh = mount("shared_display", ["a", "b"]);
  assert.deepEqual(fresh.heard, ["go"]);
  fresh.view.unmount();
  const reloaded = mount("shared_display", ["a", "b"], undefined, 30_000);
  assert.deepEqual(reloaded.heard, []);
  reloaded.view.unmount();
});

test("the TV ticks in the last five seconds and whistles at nought", () => {
  const early = mount("shared_display", ["a", "b"], undefined, 9_500);
  assert.deepEqual(early.heard, []);
  early.view.unmount();
  const late = mount("shared_display", ["a", "b"], undefined, 4_500);
  assert.deepEqual(late.heard, ["urgent"]);
  late.view.unmount();
  const over = mount("shared_display", ["a", "b"], undefined, -1);
  assert.deepEqual(over.heard, ["time-up"]);
  over.view.unmount();
});

test("the TV whistles, then the kit plays the fanfare or the shrug", (t) => {
  t.mock.timers.enable({ apis: ["setTimeout", "Date"], now: Date.now() });
  const tv = mount("shared_display", ["a", "b"], undefined, 30_000);
  tv.view.update({
    ...tv.state,
    resultHold: { phaseEntry: 1, standing: [["a"], ["b"]] },
  });
  assert.deepEqual(tv.heard, ["time-up"]);
  t.mock.timers.tick(1_000);
  assert.deepEqual(tv.heard, ["time-up", "winner"]);
  // A repaint of the same result is not a second fanfare.
  tv.view.update({
    ...tv.state,
    playerNames: { a: "Ada", b: "Ben" },
    resultHold: { phaseEntry: 1, standing: [["a"], ["b"]] },
  });
  t.mock.timers.tick(1_000);
  assert.deepEqual(tv.heard, ["time-up", "winner"]);
  tv.view.unmount();

  const level = mount("shared_display", ["a", "b"], undefined, 30_000);
  level.view.update({
    ...level.state,
    resultHold: { phaseEntry: 1, standing: [["a", "b"]] },
  });
  t.mock.timers.tick(1_000);
  assert.deepEqual(level.heard, ["time-up", "wrong"]);
  level.view.unmount();
});

// The phone's sounds are the kit's: a buzz pattern for each moment.
function buzzer(phone: ReturnType<typeof mount>): unknown[] {
  const buzzes: unknown[] = [];
  Object.defineProperty(phone.window.navigator, "vibrate", {
    configurable: true,
    value: (pattern: unknown) => buzzes.push(pattern),
  });
  return buzzes;
}

test("a muted phone stays still, and its switch is on the screen", () => {
  const phone = mount("phone", ["a", "b"]);
  const buzzes = buzzer(phone);
  const toggle = phone.root.querySelector(
    ".snf-head .mgk-mute",
  ) as unknown as HTMLButtonElement;
  assert.ok(toggle, "the mute switch sits in the head");
  toggle.click();
  phone.tap(0.5, 0.5);
  assert.deepEqual(buzzes, []);
  phone.window.localStorage.removeItem("mini-game-muted");
  phone.view.unmount();
});

test("the picture fills a phone's window again when it turns", () => {
  let turned = () => {};
  const phone = mount(
    "phone",
    ["a", "b"],
    undefined,
    90_000,
    {},
    "active",
    (w) =>
      Object.assign(w, {
        ResizeObserver: class {
          constructor(changed: () => void) {
            turned = changed;
          }
          observe() {}
          disconnect() {
            turned = () => assert.fail("still watching");
          }
        },
      }),
  );
  const viewport = phone.root.querySelector(".snf-viewport")!;
  const map = phone.root.querySelector(".snf-map") as unknown as HTMLElement;
  const zoomAt = (width: number, height: number) => {
    viewport.getBoundingClientRect = () => ({ width, height }) as never;
    turned();
    return Number(/scale\(([\d.]+)\)/.exec(map.style.transform)![1]);
  };
  // The scene is 16 wide by 9 tall, so a window's own shape sets the least.
  const fills = (w: number, h: number) => (h * 16) / 9 / w;
  assert.ok(zoomAt(354, 424) >= fills(354, 424));
  assert.ok(zoomAt(354, 503) >= fills(354, 503));
  assert.ok(zoomAt(444, 224) >= fills(444, 224));
  assert.ok(zoomAt(354, 503) >= fills(354, 503));
  // A player who zoomed out to see it all is left alone.
  const out = phone.root.querySelector(
    '[aria-label="Zoom out"]',
  ) as unknown as HTMLButtonElement;
  for (let i = 0; i < 6; i++) out.click();
  assert.equal(zoomAt(354, 424), 1);
  phone.view.unmount();
});

test("the TV cheers a find and groans at junk", () => {
  const tv = mount("shared_display", ["a", "b"]);
  tv.view.update({
    ...tv.state,
    runtimeState: { ...tv.state.runtimeState, misses: { b: 1 } },
  });
  assert.deepEqual(tv.heard.slice(-1), ["freeze"]);
  tv.view.unmount();
});

test("racer names that land after the floor reach the score chips", () => {
  const tv = mount("phone", ["a", "b"]);
  const chips = () =>
    [...tv.root.querySelectorAll(".snf-race .snf-racer")].map(
      (chip) => chip.textContent,
    );
  tv.view.update({ ...tv.state, playerNames: {} });
  // The lookup has not answered yet: no names, so the fallback.
  assert.deepEqual(chips(), ["You", "Detective"]);
  const before = tv.root.querySelectorAll(".snf-race li");
  tv.view.update({ ...tv.state, playerNames: { a: "Ada", b: "Ben" } });
  assert.deepEqual(chips(), ["You", "Ben"]);
  const after = tv.root.querySelectorAll(".snf-race li");
  assert.equal(after[0], before[0], "the chips stay where they are");
  tv.view.unmount();
});

// The mini-game bar (docs/design/fun-redesign/mini-game-bar.md), M1, M6, M10.

const words = (text: string | null | undefined) =>
  (text ?? "").trim().split(/\s+/).filter(Boolean).length;

test("the TV and the phone each say what to do, in the founder's words", () => {
  const tv = mount("shared_display", ["a", "b"]);
  const phone = mount("phone", ["a", "b"]);
  const tvVerb = tv.root.querySelector(".snf-kicker")?.textContent;
  const phoneVerb = phone.root.querySelector(".snf-feedback")?.textContent;
  assert.equal(tvVerb, "Race to find the most hidden objects!");
  // Ten words, two over the bar's eight: his line of 25 December 2026.
  assert.equal(
    phoneVerb,
    "Spot the hidden objects and tap them before everyone else!",
  );
  for (const line of [
    tvVerb,
    tv.root.querySelector(".snf-go-verb")?.textContent,
  ]) {
    assert.ok(words(line) > 0 && words(line) <= 8, `"${line}"`);
  }
  tv.view.unmount();
  phone.view.unmount();
});

test("a 3-2-1 covers the board before it opens, then it says go", () => {
  const opens = (ms: number) => new Date(Date.now() + ms).toISOString();
  // The engine sets both from one moment: the board opens ninety seconds before the end.
  const counting = (surface: MiniGameContext["surface"]) => {
    const screen = mount(surface, ["a", "b"], undefined, 92_500, {
      opens_at: opens(2_500),
    });
    const end = Date.parse(screen.state.deadlineAt ?? "");
    screen.view.update({
      ...screen.state,
      runtimeState: {
        ...screen.state.runtimeState,
        opens_at: new Date(end - 90_000).toISOString(),
      },
    });
    return screen;
  };
  const phone = counting("phone");
  const panel = () => phone.root.querySelector(".snf");
  assert.equal(panel()?.classList.contains("snf-counting"), true);
  assert.equal(phone.root.querySelector(".snf-go-count")?.textContent, "3");
  // The clock holds the full ninety seconds of play through the count-in.
  assert.equal(phone.root.querySelector(".snf-timer")?.textContent, "1:30");
  phone.tap(0.2, 0.3);
  assert.deepEqual(phone.sent, [], "nothing can be taken yet");
  phone.view.update({
    ...phone.state,
    runtimeState: { ...phone.state.runtimeState, opens_at: opens(-100) },
  });
  assert.equal(phone.root.querySelector(".snf-go-count")?.textContent, "Go!");
  phone.tap(0.2, 0.3);
  assert.equal(phone.sent.length, 1);
  phone.view.unmount();

  const tv = counting("shared_display");
  assert.deepEqual(tv.heard, ["tick"], "the TV counts out loud");
  tv.view.update({
    ...tv.state,
    runtimeState: { ...tv.state.runtimeState, opens_at: opens(-100) },
  });
  assert.deepEqual(tv.heard, ["tick", "go"]);
  tv.view.unmount();
});

test("the phone shows the live race, so a frozen player still watches it", () => {
  const phone = mount("phone", ["a", "b"]);
  const chips = () =>
    [...phone.root.querySelectorAll(".snf-race li")].map((chip) =>
      chip.textContent?.replace(/\s+/g, " ").trim(),
    );
  assert.deepEqual(chips(), ["You0", "Name b0"]);
  phone.view.update({
    ...phone.state,
    runtimeState: {
      ...phone.state.runtimeState,
      claims: { duck: ["b"] },
      points: { b: 1 },
    },
  });
  assert.deepEqual(chips(), ["You0", "Name b1"]);
  phone.view.unmount();
});

test("Vesper reacts to the first find, a new leader and a junk tap", (t) => {
  t.mock.timers.enable({ apis: ["setTimeout"] });
  const tv = mount("shared_display", ["a", "b"]);
  const quip = () => tv.says[tv.says.length - 1];
  const line = () => tv.root.querySelector(".snf-flash-line")?.textContent;
  let claims: Record<string, string[]> = {};
  let points: Record<string, number> = {};
  const play = (extra: Record<string, unknown>) => {
    tv.view.update({
      ...tv.state,
      runtimeState: { ...tv.state.runtimeState, claims, points, ...extra },
    });
  };
  play({});
  const heardSoFar: string[] = [];
  const find = (item: string, who: string) => {
    claims = { ...claims, [item]: [who] };
    points = { ...points, [who]: (points[who] ?? 0) + 1 };
    play({});
    const said = quip() ?? "";
    heardSoFar.push(said);
    t.mock.timers.tick(2_400);
    return said;
  };
  assert.match(find("duck", "a"), /First in the bag\. Name a/);
  assert.equal(find("trumpet", "b"), "Grubby little fingers. Good.");
  assert.match(find("starfish", "b"), /Name b/, "b takes the lead from a");

  play({ misses: { a: 1 } });
  assert.equal(line(), "Name a grabbed junk!");
  assert.match(quip() ?? "", /Name a/);
  heardSoFar.push(quip() ?? "");
  // No line twice in a game.
  assert.equal(new Set(heardSoFar).size, heardSoFar.length);
  tv.view.unmount();
});

test("Vesper never repeats a line: once a pool is used up she says nothing", (t) => {
  t.mock.timers.enable({ apis: ["setTimeout"] });
  const tv = mount("shared_display", ["a", "b"]);
  const said: string[] = [];
  for (let miss = 1; miss <= 6; miss += 1) {
    const before = tv.says.length;
    tv.view.update({
      ...tv.state,
      runtimeState: { ...tv.state.runtimeState, misses: { b: miss } },
    });
    said.push(...tv.says.slice(before));
    assert.match(
      tv.root.querySelector(".snf-flash-line")?.textContent ?? "",
      /Name b grabbed junk!/,
    );
    t.mock.timers.tick(2_400);
  }
  assert.ok(said.length >= 3);
  assert.equal(new Set(said).size, said.length);
  tv.view.unmount();
});

test("the TV calls the last ten seconds once", () => {
  const tv = mount("shared_display", ["a", "b"], undefined, 9_500);
  assert.equal(
    tv.root.querySelector(".snf-flash-line")?.textContent,
    "Ten seconds!",
  );
  tv.view.unmount();
  const reloaded = mount("shared_display", ["a", "b"], undefined, 4_000);
  assert.equal(reloaded.root.querySelector(".snf-flash-line"), null);
  reloaded.view.unmount();
});

const settle = () => new Promise((done) => setTimeout(done, 0));

test("a phone sends only where the finger landed, as a share of the map", async () => {
  const phone = mount("phone", ["a", "b"]);
  phone.tap(0.25, 0.5);
  await settle();
  assert.deepEqual(phone.sent, [{ action: "tap", x: 0.25, y: 0.5 }]);
  // The ring at the finger shows at once, before the engine has answered.
  assert.ok(phone.root.querySelector(".snf-ripple"));
  // The phone does not judge: a tap on nothing is sent all the same.
  phone.tap(0.95, 0.95);
  assert.equal(phone.sent.length, 2);
  phone.view.unmount();
});

test("a drag pans the map and is not a tap", async () => {
  const phone = mount("phone", ["a", "b"]);
  phone.touch("pointerdown", 0.5, 0.5);
  phone.touch("pointermove", 0.6, 0.6);
  phone.touch("pointerup", 0.6, 0.6);
  await settle();
  assert.deepEqual(phone.sent, []);
  phone.view.unmount();
});

test("a phone cannot tap while frozen, paused or in the 3-2-1", async () => {
  const frozen = mount("phone", ["a", "b"], undefined, 90_000, {
    frozen_until: { a: new Date(Date.now() + 1_000).toISOString() },
  });
  frozen.tap(0.2, 0.3);
  assert.deepEqual(frozen.sent, []);
  frozen.view.unmount();
  const paused = mount("phone", ["a", "b"], undefined, 90_000, {}, "paused");
  paused.tap(0.2, 0.3);
  assert.deepEqual(paused.sent, []);
  paused.view.unmount();
});

test("a phone is told when the engine gave it the find, and thanks the double", () => {
  const phone = mount("phone", ["a", "b"]);
  const said = () =>
    phone.root.querySelector(".snf-feedback") as unknown as HTMLElement;
  phone.view.update({
    ...phone.state,
    runtimeState: {
      ...phone.state.runtimeState,
      claims: { duck: ["a"] },
      points: { a: 1 },
      wanted: ["trumpet", "starfish", "heel"],
    },
  });
  assert.equal(said().dataset.kind, "found");
  assert.equal(said().textContent, "Got the rubber duck!");
  assert.match(
    phone.root.querySelector(".snf-race")?.textContent ?? "",
    /You\s*1/,
  );
  phone.view.update({
    ...phone.state,
    runtimeState: {
      ...phone.state.runtimeState,
      claims: { duck: ["a"], trumpet: ["a"] },
      points: { a: 3 },
    },
  });
  assert.equal(said().textContent, "Got the brass trumpet! Double!");
  phone.view.unmount();
});

test("a wrong tap freezes the phone until the engine's end, and a pause holds it", (t) => {
  t.mock.timers.enable({ apis: ["setTimeout", "Date"], now: Date.now() });
  const phone = mount("phone", ["a", "b"]);
  const buzzes: unknown[] = [];
  Object.defineProperty(phone.window.navigator, "vibrate", {
    configurable: true,
    value: (pattern: unknown) => buzzes.push(pattern),
  });
  const miss = (until: number) =>
    phone.view.update({
      ...phone.state,
      runtimeState: {
        ...phone.state.runtimeState,
        misses: { a: 1 },
        frozen_until: { a: new Date(until).toISOString() },
      },
    });
  miss(Date.now() + 1_500);
  assert.equal(phone.frozen(), true);
  assert.ok(phone.root.querySelector(".snf-ice"), "the freeze is drawn");
  assert.equal(
    phone.root.querySelector(".snf")?.classList.contains("snf-shake"),
    true,
  );
  assert.match(phone.root.textContent ?? "", /frozen/);
  assert.equal(buzzes.length, 1, "a buzz for the miss");
  phone.tap(0.2, 0.3);
  assert.deepEqual(phone.sent, [], "frozen fingers send nothing");
  t.mock.timers.tick(1_000);
  assert.equal(phone.frozen(), true);
  // A pause stops the freeze where it stood; the engine moves its end on.
  phone.view.update({ ...phone.state, status: "paused" });
  t.mock.timers.tick(10_000);
  assert.equal(phone.frozen(), true);
  phone.view.update({
    ...phone.state,
    status: "active",
    runtimeState: {
      ...phone.state.runtimeState,
      frozen_until: { a: new Date(Date.now() + 800).toISOString() },
    },
  });
  t.mock.timers.tick(799);
  assert.equal(phone.frozen(), true);
  t.mock.timers.tick(1);
  assert.equal(phone.frozen(), false);
  phone.view.unmount();
});

test("a phone reloaded during a pause keeps a freeze that is still on", () => {
  const phone = mount(
    "phone",
    ["a", "b"],
    undefined,
    90_000,
    { frozen_until: { a: new Date(Date.now() + 1_000).toISOString() } },
    "paused",
  );
  assert.equal(phone.frozen(), true);
  phone.view.unmount();
});

test("a phone that loses a race says so, and is not frozen for it", async () => {
  const phone = mount("phone", ["a", "b"]);
  phone.view.unmount();
  const root = phone.window.document.createElement("section");
  const view = renderer.mount(root as unknown as HTMLElement, {
    ...phone.ctx,
    submit: async () => ({ submissionId: "x", isAccepted: false }),
  });
  const viewport = root.querySelector(
    ".snf-viewport",
  ) as unknown as HTMLElement;
  (
    root.querySelector(".snf-map") as unknown as HTMLElement
  ).getBoundingClientRect = () =>
    ({ left: 0, top: 0, width: 400, height: 225 }) as DOMRect;
  for (const type of ["pointerdown", "pointerup"]) {
    viewport.dispatchEvent(
      Object.assign(new phone.window.Event(type, { bubbles: true }), {
        pointerId: 1,
        clientX: 80,
        clientY: 70,
      }) as unknown as Event,
    );
  }
  await settle();
  const said = root.querySelector(".snf-feedback") as unknown as HTMLElement;
  assert.equal(said.dataset.kind, "slow");
  assert.match(said.textContent ?? "", /Too slow/);
  assert.equal(
    root.querySelector(".snf")?.classList.contains("snf-frozen"),
    false,
  );
  view.unmount();
});

test("the last fifteen seconds are lit as double, and the TV says so once", (t) => {
  t.mock.timers.enable({ apis: ["setTimeout"] });
  const soon = new Date(Date.now() + 100_000).toISOString();
  const tv = mount("shared_display", ["a", "b"], undefined, 90_000, {
    double_at: soon,
  });
  const panel = () => tv.root.querySelector(".snf");
  assert.equal(panel()?.classList.contains("snf-lights-out"), false);
  tv.view.update({
    ...tv.state,
    runtimeState: {
      ...tv.state.runtimeState,
      double_at: new Date(Date.now() - 1_000).toISOString(),
    },
  });
  assert.equal(panel()?.classList.contains("snf-lights-out"), true);
  assert.match(
    tv.root.querySelector(".snf-flash-line")?.textContent ?? "",
    /Lights out/,
  );
  assert.equal(tv.says.filter((line) => /Lights out/.test(line)).length, 1);
  tv.view.unmount();
});

test("a dead heat is called out, and both finders are ringed", () => {
  const tv = mount("shared_display", ["a", "b"]);
  const told = gameReports(tv.root);
  tv.view.update({
    ...tv.state,
    runtimeState: {
      ...tv.state.runtimeState,
      claims: { duck: ["a"] },
      points: { a: 1 },
    },
  });
  tv.view.update({
    ...tv.state,
    runtimeState: {
      ...tv.state.runtimeState,
      claims: { duck: ["a", "b"] },
      points: { a: 1, b: 1 },
    },
  });
  assert.match(
    tv.root.querySelector(".snf-flash-line")?.textContent ?? "",
    /Dead heat! Name b too/,
  );
  assert.match(tv.says[tv.says.length - 1] ?? "", /Dead heat/);
  // Level at the top: both lead.
  assert.deepEqual(
    told.scores.map(({ score, lead }) => [score, lead]),
    [
      [1, true],
      [1, true],
    ],
  );
  tv.view.unmount();
});

test("no object, card or word on the board is a stock emoji (#691)", () => {
  const tv = mount("shared_display", ["a", "b"]);
  const emoji = /\p{Extended_Pictographic}/u;
  assert.equal(emoji.test(tv.root.textContent ?? ""), false);
  assert.equal(emoji.test(JSON.stringify(definition)), false);
  // Every card is a picture of its own.
  const pictures = [...tv.root.querySelectorAll(".snf-card-art")];
  assert.ok(pictures.length >= 3);
  for (const picture of pictures) {
    // A case's own painted icon first; a failed load drops to the committed prop.
    assert.match(
      picture.getAttribute("src") ?? "",
      /^\/assets\/local-case\/search-scene\/icons\/\w+\.png$/,
    );
    (picture as HTMLImageElement).onerror?.(new Event("error"));
    assert.match(picture.getAttribute("src") ?? "", /^data:image\/svg\+xml,/);
  }
  tv.view.unmount();
});

test("every authored object has its own art", () => {
  const authored = (
    definition as unknown as {
      authored_content: { items: { id: string }[] };
    }
  ).authored_content.items;
  assert.equal(authored.length, 22);
  for (const { id } of authored) assert.ok(OBJECT_ART[id], `no art for ${id}`);
});

test("the TV shows who a wrong tap froze, for as long as the freeze lasts", (t) => {
  t.mock.timers.enable({ apis: ["Date"], now: Date.now() });
  const tv = mount("shared_display", ["a", "b"]);
  const told = gameReports(tv.root);
  const notes = () => told.scores.map((entry) => entry.note);
  const after = {
    ...tv.state,
    runtimeState: { ...tv.state.runtimeState, misses: { b: 1 } },
  };
  tv.view.update(after);
  assert.deepEqual(notes(), [undefined, "Frozen"]);
  t.mock.timers.tick(1_600);
  tv.view.update(after);
  assert.deepEqual(notes(), [undefined, undefined]);
  tv.view.unmount();
});

test("a phone's chips take the TV's seat colours once the seats are known", () => {
  const phone = mount("phone", ["a", "b"]);
  holdSeats(phone.root as unknown as Element, ["pb", "pa"]);
  const colours = () =>
    [...phone.root.querySelectorAll(".snf-chip")].map(
      (chip) => /snf-p\d/.exec(chip.className)?.[0],
    );
  assert.deepEqual(colours(), ["snf-p0", "snf-p1"]);
  phone.view.update({
    ...phone.state,
    participantIds: { a: "pa", b: "pb" },
  });
  assert.deepEqual(colours(), ["snf-p1", "snf-p0"]);
  phone.view.unmount();
});
