// The Search and Find screens (AW-399 M5): two or four racers on one floor.

import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { join } from "node:path";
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

function mount(
  surface: MiniGameContext["surface"],
  racers: string[],
  reply: () => Promise<void> = async () => {},
  leftMs = 60_000,
  extra: Record<string, unknown> = {},
  status: MiniGameState["status"] = "active",
) {
  const window = new HappyWindow();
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
      floor: tiles,
      claims: {},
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
  const click = (tile: string) =>
    (
      root.querySelector(`[data-tile="${tile}"]`) as unknown as HTMLElement
    ).click();
  return { window, root, ctx, state, view, sent, click, heard, says };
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
    const chips = () =>
      [...tv.root.querySelectorAll(".snf-race li")].map((chip) => [
        chip.querySelector(".snf-racer")?.textContent,
        chip.querySelector(".snf-score")?.textContent,
      ]);
    assert.equal(chips().length, racers.length);
    assert.equal(tv.root.querySelectorAll("button").length, 0);
    tv.view.update({
      ...tv.state,
      runtimeState: { ...tv.state.runtimeState, claims: { duck: "b" } },
    });
    // The strip keeps its order, so nobody hunts for their chip mid-race.
    assert.deepEqual(
      chips(),
      racers.map((id) => [`Name ${id}`, id === "b" ? "1" : "0"]),
    );
    assert.deepEqual(cues, ["right"]);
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
    runtimeState: { ...tv.state.runtimeState, claims: { duck: "b" } },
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

test("a claim stamps the tile in place: no tile is rebuilt or moved", () => {
  const tv = mount("shared_display", ["a", "b"]);
  const tiles = () => [...tv.root.querySelectorAll(".snf-tile")];
  const before = tiles();
  tv.view.update({
    ...tv.state,
    runtimeState: { ...tv.state.runtimeState, claims: { duck: "a" } },
  });
  const after = tiles();
  assert.equal(after.length, before.length);
  after.forEach((tile, index) => assert.equal(tile, before[index]));
  const duck = after[0];
  assert.equal(duck.classList.contains("snf-taken"), true);
  // The stamp shares the glyph's grid cell; nothing is added to the floor.
  assert.equal(duck.children.length, 2);
  assert.equal(duck.querySelector(".snf-owner")?.textContent, "Na");
  const card = tv.root.querySelector('[data-item="duck"]');
  assert.equal(card?.classList.contains("snf-found"), true);
  assert.match(
    card?.textContent ?? "",
    /Rubber duck/,
    "the name stays readable",
  );
  tv.view.unmount();
});

test("the TV crowns a clear winner, and a tie wins nothing", () => {
  const tv = mount("shared_display", ["a", "b"]);
  const winner = () => tv.root.querySelector(".mgk-winner")?.textContent;
  const finish = (standing: string[][]) => {
    tv.view.update({
      ...tv.state,
      runtimeState: { ...tv.state.runtimeState, claims: { duck: "a" } },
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
  assert.equal(winner(), "A tie. Nobody gets the sleuth, and I'm keeping it.");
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
      claims: { duck: "b" },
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
  assert.match(phone.root.textContent ?? "", /You found 2 things\./);
  phone.view.unmount();
});

test("a phone reloaded during a pause keeps its freeze, and the engine's end decides", (t) => {
  t.mock.timers.enable({ apis: ["setTimeout", "Date"], now: Date.now() });
  const frozen = (phone: ReturnType<typeof mount>) =>
    (
      phone.root.querySelector(
        '[data-tile="duck"]',
      ) as unknown as HTMLButtonElement
    ).disabled;
  const resume = (phone: ReturnType<typeof mount>, ms: number) =>
    phone.view.update({
      ...phone.state,
      status: "active",
      runtimeState: {
        ...phone.state.runtimeState,
        frozen_until: { a: new Date(Date.now() + ms).toISOString() },
      },
    });
  // Frozen when the pause began, with a second still to serve.
  const left = mount(
    "phone",
    ["a", "b"],
    undefined,
    60_000,
    { frozen_until: { a: new Date(Date.now() + 1_000).toISOString() } },
    "paused",
  );
  assert.match(left.root.textContent ?? "", /Paused/);
  t.mock.timers.tick(10_000);
  resume(left, 700);
  t.mock.timers.tick(699);
  assert.equal(frozen(left), true);
  t.mock.timers.tick(1);
  assert.equal(frozen(left), false);
  left.view.unmount();
  // Reloaded so late in the pause that the old end has passed: the engine
  // still moved it on, so the freeze comes back with the resume.
  const late = mount(
    "phone",
    ["a", "b"],
    undefined,
    60_000,
    { frozen_until: { a: new Date(Date.now() - 100).toISOString() } },
    "paused",
  );
  resume(late, 600);
  t.mock.timers.tick(599);
  assert.equal(frozen(late), true);
  t.mock.timers.tick(1);
  assert.equal(frozen(late), false);
  late.view.unmount();
  // A freeze that ended before the pause stays ended after it.
  const done = mount(
    "phone",
    ["a", "b"],
    undefined,
    60_000,
    { frozen_until: { a: new Date(Date.now() - 100).toISOString() } },
    "paused",
  );
  resume(done, -100);
  assert.equal(frozen(done), false);
  done.view.unmount();
});

test("a pause holds a phone's freeze, and the engine's end wins after it", async (t) => {
  t.mock.timers.enable({ apis: ["setTimeout", "Date"], now: Date.now() });
  const phone = mount("phone", ["a", "b"]);
  const frozen = () =>
    (
      phone.root.querySelector(
        '[data-tile="duck"]',
      ) as unknown as HTMLButtonElement
    ).disabled;
  phone.click("junk-0");
  for (let i = 0; i < 4; i++) await Promise.resolve();
  t.mock.timers.tick(500);
  assert.equal(frozen(), true);
  // Paused well past the phone's own thaw time: the freeze does not run.
  phone.view.update({ ...phone.state, status: "paused" });
  t.mock.timers.tick(10_000);
  assert.equal(frozen(), true);
  // Resumed with no word from the engine yet: the second that was left.
  phone.view.update({ ...phone.state, status: "active" });
  t.mock.timers.tick(999);
  assert.equal(frozen(), true);
  t.mock.timers.tick(1);
  assert.equal(frozen(), false);

  // Again, but the engine's refresh says when its moved freeze ends.
  phone.click("junk-0");
  for (let i = 0; i < 4; i++) await Promise.resolve();
  phone.view.update({ ...phone.state, status: "paused" });
  t.mock.timers.tick(10_000);
  phone.view.update({
    ...phone.state,
    status: "active",
    runtimeState: {
      ...phone.state.runtimeState,
      frozen_until: { a: new Date(Date.now() + 800).toISOString() },
    },
  });
  t.mock.timers.tick(799);
  assert.equal(frozen(), true);
  t.mock.timers.tick(1);
  assert.equal(frozen(), false);
  phone.view.unmount();
});

test("a phone claims a wanted tile, and junk freezes it", async () => {
  const phone = mount("phone", ["a", "b"]);
  const said = () =>
    phone.root.querySelector(".snf-feedback") as unknown as HTMLElement;
  assert.equal(said().dataset.kind, "hint");
  phone.click("duck");
  await new Promise((done) => setTimeout(done, 0));
  assert.deepEqual(phone.sent, [{ action: "claim", object_id: "duck" }]);
  assert.match(
    phone.root.querySelector(".snf-race")?.textContent ?? "",
    /You\s*1/,
  );
  assert.equal(said().dataset.kind, "found");
  assert.equal(
    phone.root.querySelector('[data-tile="duck"] .snf-owner')?.textContent,
    "You",
  );
  phone.click("junk-0");
  assert.deepEqual(phone.sent[1], { action: "miss" });
  assert.match(phone.root.textContent ?? "", /frozen/);
  assert.equal(said().dataset.kind, "junk");
  const panel = phone.root.querySelector(".snf");
  assert.equal(panel?.classList.contains("snf-frozen"), true);
  assert.ok(phone.root.querySelector(".snf-ice"), "the freeze is drawn");
  assert.equal(
    phone.root
      .querySelector('[data-tile="junk-0"]')
      ?.classList.contains("snf-shake"),
    true,
  );
  phone.view.unmount();
});

test("a phone that loses a race says so", async () => {
  const window = new HappyWindow();
  const root = window.document.createElement("section");
  const phone = mount("phone", ["a", "b"]);
  phone.view.unmount();
  const view = renderer.mount(root as unknown as HTMLElement, {
    ...phone.ctx,
    submit: async () => ({ submissionId: "x", isAccepted: false }),
  });
  (root.querySelector('[data-tile="duck"]') as unknown as HTMLElement).click();
  await new Promise((done) => setTimeout(done, 0));
  const said = root.querySelector(".snf-feedback") as unknown as HTMLElement;
  assert.equal(said.dataset.kind, "slow");
  assert.match(said.textContent ?? "", /Too slow/);
  assert.equal(
    root.querySelector('[data-tile="duck"] .snf-owner')?.textContent,
    "",
  );
  view.unmount();
});

test("the floor stays frozen until the engine has had the miss", async (t) => {
  t.mock.timers.enable({ apis: ["setTimeout"] });
  let answer: () => void = () => {};
  const phone = mount(
    "phone",
    ["a", "b"],
    () => new Promise<void>((done) => (answer = done)),
  );
  const frozen = () =>
    (
      phone.root.querySelector(
        '[data-tile="duck"]',
      ) as unknown as HTMLButtonElement
    ).disabled;
  phone.click("junk-0");
  // A slow send: the engine has not started its freeze yet.
  t.mock.timers.tick(5_000);
  assert.equal(frozen(), true);
  answer();
  await Promise.resolve();
  await Promise.resolve();
  await Promise.resolve();
  t.mock.timers.tick(1_499);
  assert.equal(frozen(), true);
  t.mock.timers.tick(1);
  assert.equal(frozen(), false);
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
  const duck = () =>
    phone.root.querySelector(
      '[data-tile="duck"]',
    ) as unknown as HTMLButtonElement;
  assert.match(
    phone.root.querySelector(".snf-timer")?.textContent ?? "",
    /0:(30|29)/,
  );
  assert.equal(duck().disabled, true);
  t.mock.timers.tick(1_000);
  assert.equal(duck().disabled, false);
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

test("the TV ticks in the last ten seconds and whistles at nought", () => {
  const late = mount("shared_display", ["a", "b"], undefined, 9_500);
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

test("a phone clicks on a tap, chimes on its find and buzzes on junk", async () => {
  const phone = mount("phone", ["a", "b"]);
  const buzzes = buzzer(phone);
  assert.deepEqual(phone.heard, [], "the TV is the speaker");
  phone.click("duck");
  assert.deepEqual(buzzes, [15]);
  await new Promise((done) => setTimeout(done, 0));
  assert.deepEqual(buzzes, [15, [30, 60, 30]]);
  phone.click("junk-0");
  assert.deepEqual(buzzes, [15, [30, 60, 30], 200]);
  assert.deepEqual(phone.heard, []);
  phone.view.unmount();
});

test("a muted phone stays still, and its switch is on the screen", () => {
  const phone = mount("phone", ["a", "b"]);
  const buzzes = buzzer(phone);
  const toggle = phone.root.querySelector(
    ".snf-head .mgk-mute",
  ) as unknown as HTMLButtonElement;
  assert.ok(toggle, "the mute switch sits in the head");
  toggle.click();
  phone.click("junk-0");
  assert.deepEqual(buzzes, []);
  phone.window.localStorage.removeItem("mini-game-muted");
  phone.view.unmount();
});

test("the TV cheers a find and groans at junk", () => {
  const tv = mount("shared_display", ["a", "b"]);
  tv.view.update({
    ...tv.state,
    runtimeState: { ...tv.state.runtimeState, misses: { b: 1 } },
  });
  assert.deepEqual(tv.heard.slice(-1), ["wrong"]);
  tv.view.unmount();
});

test("racer names that land after the floor reach the score chips", () => {
  const tv = mount("shared_display", ["a", "b"]);
  const chips = () =>
    [...tv.root.querySelectorAll(".snf-race .snf-racer")].map(
      (chip) => chip.textContent,
    );
  tv.view.update({ ...tv.state, playerNames: {} });
  // The lookup has not answered yet: no names, so the fallback.
  assert.deepEqual(chips(), ["Detective", "Detective"]);
  const before = tv.root.querySelectorAll(".snf-race li");
  tv.view.update({ ...tv.state, playerNames: { a: "Ada", b: "Ben" } });
  assert.deepEqual(chips(), ["Ada", "Ben"]);
  const after = tv.root.querySelectorAll(".snf-race li");
  assert.equal(after[0], before[0], "the chips stay where they are");
  tv.view.unmount();
});

// The mini-game bar (docs/design/fun-redesign/mini-game-bar.md), M1, M6, M10.

const words = (text: string | null | undefined) =>
  (text ?? "").trim().split(/\s+/).filter(Boolean).length;

test("the TV and the phone each say what to do in eight words or fewer", () => {
  const tv = mount("shared_display", ["a", "b"]);
  const phone = mount("phone", ["a", "b"]);
  const tvVerb = tv.root.querySelector(".snf-kicker")?.textContent;
  const phoneVerb = phone.root.querySelector(".snf-feedback")?.textContent;
  assert.match(tvVerb ?? "", /Tap your phone/);
  assert.match(phoneVerb ?? "", /^Tap/);
  for (const line of [
    tvVerb,
    phoneVerb,
    tv.root.querySelector(".snf-go-verb")?.textContent,
    phone.root.querySelector(".snf-go-verb")?.textContent,
  ]) {
    assert.ok(words(line) > 0 && words(line) <= 8, `"${line}"`);
  }
  tv.view.unmount();
  phone.view.unmount();
});

test("a 3-2-1 covers the floor before it opens, then it says go", () => {
  const opens = (ms: number) => new Date(Date.now() + ms).toISOString();
  // The engine sets both from one moment: the floor opens a minute before the end.
  const counting = (surface: MiniGameContext["surface"]) => {
    const screen = mount(surface, ["a", "b"], undefined, 62_500, {
      opens_at: opens(2_500),
    });
    const end = Date.parse(screen.state.deadlineAt ?? "");
    screen.view.update({
      ...screen.state,
      runtimeState: {
        ...screen.state.runtimeState,
        opens_at: new Date(end - 60_000).toISOString(),
      },
    });
    return screen;
  };
  const phone = counting("phone");
  const panel = () => phone.root.querySelector(".snf");
  assert.equal(panel()?.classList.contains("snf-counting"), true);
  assert.equal(phone.root.querySelector(".snf-go-count")?.textContent, "3");
  // The clock holds the full minute of play through the count-in.
  assert.equal(phone.root.querySelector(".snf-timer")?.textContent, "1:00");
  const duck = () =>
    phone.root.querySelector('[data-tile="duck"]') as unknown as {
      disabled: boolean;
    };
  assert.equal(duck().disabled, true, "nothing can be taken yet");
  phone.view.update({
    ...phone.state,
    runtimeState: { ...phone.state.runtimeState, opens_at: opens(-100) },
  });
  assert.equal(phone.root.querySelector(".snf-go-count")?.textContent, "Go!");
  assert.equal(duck().disabled, false);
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
    runtimeState: { ...phone.state.runtimeState, claims: { duck: "b" } },
  });
  assert.deepEqual(chips(), ["You0", "Name b1"]);
  phone.view.unmount();
});

const many = [
  { id: "duck", label: "Rubber duck", glyph: "D" },
  { id: "key", label: "Key", glyph: "K" },
  { id: "tooth", label: "Tooth", glyph: "T" },
  { id: "comb", label: "Comb", glyph: "C" },
];

test("Vesper reacts to the first find, a new leader and a junk tap", (t) => {
  t.mock.timers.enable({ apis: ["setTimeout"] });
  const tv = mount("shared_display", ["a", "b"]);
  const quip = () => tv.says[tv.says.length - 1];
  const line = () => tv.root.querySelector(".snf-flash-line")?.textContent;
  let claims: Record<string, string> = {};
  const play = (extra: Record<string, unknown>) => {
    tv.view.update({
      ...tv.state,
      runtimeState: {
        ...tv.state.runtimeState,
        items: many,
        floor: many.map(({ id, glyph }) => ({ id, glyph })),
        claims,
        ...extra,
      },
    });
  };
  play({});
  const heardSoFar: string[] = [];
  const find = (item: string, who: string) => {
    claims = { ...claims, [item]: who };
    play({});
    const said = quip() ?? "";
    heardSoFar.push(said);
    t.mock.timers.tick(2_400);
    return said;
  };
  assert.match(find("duck", "a"), /First in the bag\. Name a/);
  assert.equal(find("key", "b"), "Grubby little fingers. Good.");
  assert.match(find("tooth", "b"), /Name b/, "b takes the lead from a");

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
