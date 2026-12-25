// The founder's sound effects: every file is where the TV looks for it, and
// every moment on the screens is heard once, at its level, and never in a heap.
// docs/design/audio/sound-map.md says what each one is for.

import { mount as mountPage, settle } from "./helpers/dom.js";

import assert from "node:assert/strict";
import { readdirSync, readFileSync } from "node:fs";
import { join } from "node:path";
import test from "node:test";
import { act, createElement } from "react";

import type { RoundState } from "../src/api/round.js";
import AccusedTv from "../src/screens/endgame/AccusedTv.js";
import PostmortemTv from "../src/screens/endgame/PostmortemTv.js";
import WinnerTv from "../src/screens/endgame/WinnerTv.js";
import { TvView, WAITING_MS } from "../src/screens/DisplayScreen.js";
import MiniGameTv from "../src/screens/round/MiniGameTv.js";
import StoryTv from "../src/screens/round/StoryTv.js";
import ThinkingTv from "../src/screens/round/ThinkingTv.js";
import {
  endEffects,
  forgetMoments,
  playCue,
  playTune,
  setSound,
  type Cue,
} from "../src/tv/sfx.js";
import { EFFECTS, type Effect } from "../src/tv/slots.js";
import { fixtureServices } from "./helpers/mini-game-fixture.js";
import { ME, lobby, round } from "./helpers/round-fixtures.js";

const dashboard = process.env.DASHBOARD_DIR ?? process.cwd();
const audio = join(dashboard, "public", "assets", "audio");
// Delivered, but the game has no moment for them yet.
const NO_MOMENT = ["S-07", "S-10", "S-28", "S-34", "S-35"];
const PHONE_TAP = "S-04";

interface Started {
  file: string;
  level: () => number;
  stopped: boolean;
}
let started: Started[] = [];
let synths = 0;

function param() {
  return {
    value: 1,
    setValueAtTime(value: number) {
      this.value = value;
    },
    linearRampToValueAtTime(value: number) {
      this.value = value;
    },
    exponentialRampToValueAtTime() {},
    cancelScheduledValues() {},
  };
}
type Level = ReturnType<typeof param>;
class FakeAudio {
  currentTime = 0;
  sampleRate = 100;
  destination = {};
  resume = async () => {};
  createGain = () => ({ gain: param(), connect() {} });
  createOscillator = () => ({
    frequency: param(),
    connect() {},
    start: () => void (synths += 1),
    stop() {},
  });
  createBiquadFilter = () => ({ frequency: param(), Q: param(), connect() {} });
  createBuffer = (_: number, count: number) => ({
    getChannelData: () => new Float32Array(count),
  });
  createBufferSource = () => {
    let gain: Level | undefined;
    const record: Started = {
      file: "",
      level: () => gain?.value ?? 1,
      stopped: false,
    };
    return {
      buffer: null as { name?: string } | null,
      loop: false,
      connect(to: { gain?: Level }) {
        gain = to.gain;
      },
      start() {
        if (!this.buffer?.name) {
          synths += 1;
          return;
        }
        record.file = this.buffer.name;
        started.push(record);
      },
      stop() {
        record.stopped = true;
      },
    };
  };
  // The fake files hold their own address.
  decodeAudioData = async (bytes: ArrayBuffer) => ({
    name: new TextDecoder().decode(bytes),
    duration: 1,
  });
}
(window as unknown as Record<string, unknown>).AudioContext = FakeAudio;

// A test that fails half-way still takes its page down: one left up keeps its
// timers, and the whole run then never ends.
const up = new Set<() => Promise<void>>();
async function mount(element: Parameters<typeof mountPage>[0]) {
  const page = await mountPage(element);
  const unmount = async () => {
    if (up.delete(unmount)) await page.unmount();
  };
  up.add(unmount);
  return { ...page, unmount };
}

async function withSound(run: () => Promise<void>): Promise<void> {
  const real = globalThis.fetch;
  globalThis.fetch = (async (url: unknown) =>
    new Response(String(url), {
      headers: { "content-type": "audio/flac" },
    })) as typeof fetch;
  forgetMoments();
  started = [];
  synths = 0;
  setSound(true);
  await settle();
  try {
    await run();
  } finally {
    for (const unmount of [...up]) await unmount();
    playTune(null);
    setSound(false);
    globalThis.fetch = real;
  }
}

const all = Object.entries(EFFECTS) as Array<[Cue, Effect]>;
const nameOf = (file: string) =>
  all.find(([, effect]) => effect.file === file)?.[0] ?? file;
const music = (file: string) => /\/M-\d\d\./.test(file);
const heard = () =>
  started.filter(({ file }) => !music(file)).map(({ file }) => nameOf(file));
const pause = (ms: number) =>
  act(async () => {
    await new Promise((done) => setTimeout(done, ms));
  });

// First, while no file has been loaded yet.
test("a sound still loading when its screen ends is never heard", async () => {
  const real = globalThis.fetch;
  let arrive!: () => void;
  const files = new Promise<void>((done) => (arrive = done));
  globalThis.fetch = (async (url: unknown) => {
    await files;
    return new Response(String(url), {
      headers: { "content-type": "audio/flac" },
    });
  }) as typeof fetch;
  started = [];
  try {
    setSound(true);
    playCue("join");
    await pause(150);
    // The new screen's own sound is spared, as one already playing is.
    playCue("start");
    endEffects();
    arrive();
    await settle();
    await pause(20);
    assert.deepEqual(heard(), ["start"]);
  } finally {
    setSound(false);
    globalThis.fetch = real;
  }
});

test("every effect has its file, and every file has its place in the map", () => {
  const files = readdirSync(audio).filter((name) => /^S-\d\d/.test(name));
  const wired = all.map(([, effect]) => effect.file.split("/").at(-1)!);
  for (const [cue, { file }] of all) {
    assert.ok(readdirSync(audio).includes(file.split("/").at(-1)!), cue);
  }
  const codes = [...wired.filter((name) => name.startsWith("S-"))]
    .concat([PHONE_TAP, ...NO_MOMENT].map((code) => `${code}.flac`))
    .sort();
  assert.equal(new Set(codes).size, codes.length, "one moment each");
  assert.deepEqual(files.sort(), codes);
  const map = readFileSync(
    join(dashboard, "..", "docs", "design", "audio", "sound-map.md"),
    "utf8",
  );
  for (let n = 1; n <= 47; n += 1) {
    const code = `S-${String(n).padStart(2, "0")}`;
    const row = map.split("\n").find((line) => line.startsWith(`| ${code} `));
    assert.ok(row, `${code} is in the map`);
    assert.equal(
      /Not wired/.test(row),
      NO_MOMENT.includes(code),
      `${code} is marked as it is wired`,
    );
  }
  for (const [cue, { file, gain }] of all) {
    const code = /S-\d\d/.exec(file)?.[0];
    if (!code) continue;
    const measured = map
      .slice(map.indexOf("## What the files measure"))
      .split("\n")
      .find((line) => line.startsWith(`| ${code} `));
    const level = Number(/([\d.]+) \(/.exec(measured ?? "")?.[1]);
    assert.ok(Math.abs(level - gain) < 0.01 * gain, `${cue}: ${level}`);
  }
});

test("both kits are the same, so a cue one can send the other can too", () => {
  const kit = (app: string) =>
    readFileSync(
      join(dashboard, "..", app, "src", "mini-game-kit", "fx.ts"),
      "utf8",
    ).replace(/\r\n/g, "\n");
  assert.equal(kit("dashboard"), kit("nightcap-web"));
});

test("each effect plays its own file at its own level", async () => {
  await withSound(async () => {
    for (const [cue, { file, gain }] of all) {
      started = [];
      playCue(cue);
      assert.deepEqual(
        started.map((one) => [one.file, one.level()]),
        [[file, gain]],
        cue,
      );
      endEffects(0);
    }
    assert.equal(synths, 0);
  });
});

test("four players at once make one sound, and the next replaces it", async () => {
  await withSound(async () => {
    for (let i = 0; i < 4; i += 1) playCue("lock");
    assert.deepEqual(heard(), ["lock"]);
    await pause(EFFECTS.lock.gapMs + 20);
    playCue("lock");
    assert.deepEqual(heard(), ["lock", "lock"]);
    assert.deepEqual(
      started.map((one) => one.stopped),
      [true, false],
    );
  });
});

test("no more than four effects sound together", async () => {
  await withSound(async () => {
    for (const cue of ["join", "spend", "lock", "report", "right"] as const)
      playCue(cue);
    assert.deepEqual(
      started.map((one) => one.stopped),
      [true, false, false, false, false],
    );
  });
});

test("a moment sounds once, a new screen ends the old one's, and off is off", async () => {
  await withSound(async () => {
    playCue("truth", "9");
    playCue("truth", "9");
    assert.deepEqual(heard(), ["truth"]);
    // The new screen's own sound is spared; the last screen's is not.
    await pause(150);
    playCue("award");
    endEffects();
    assert.deepEqual(
      started.map((one) => one.stopped),
      [true, false],
    );
    setSound(false);
    assert.ok(started.every((one) => one.stopped));
    playCue("winner", "10");
    assert.equal(started.length, 2);
    // Turning sound on later does not bring back what has passed.
    setSound(true);
    await settle();
    playCue("winner", "10");
    assert.equal(started.length, 2);
  });
});

test("sudden death is heard on its own TV screen", async () => {
  await withSound(async () => {
    const page = await mount(
      createElement(MiniGameTv, {
        sessionId: "game-uuid-1111",
        lobby: lobby(),
        seat: null,
        getToken: undefined,
        round: round({ phase: "mini_game", phaseEntry: 12 }),
        stageServices: fixtureServices([], "pin-precision"),
      } as never),
    );
    await settle();
    started = [];
    await act(async () => {
      page.container
        .querySelector(".tv-mini-game")!
        .dispatchEvent(
          new window.CustomEvent("mini-game-cue", { detail: "tension" }),
        );
    });
    assert.deepEqual(heard(), ["tension"]);
    await page.unmount();
  });
});

test("what happens next cuts the tension", async () => {
  await withSound(async () => {
    playCue("tension");
    playCue("hit");
    assert.equal(started[0].stopped, false);
    playCue("reveal");
    assert.equal(started[0].stopped, true);
  });
});

test("the music makes way for a big moment, then comes back", async () => {
  await withSound(async () => {
    playTune("M-12");
    await settle();
    const track = started[0];
    assert.ok(music(track.file));
    const usual = track.level();
    playCue("winner");
    assert.ok(track.level() < usual / 2);
    await pause(EFFECTS.winner.dipMs! + 100);
    assert.equal(track.level(), usual);
  });
});

const closing = (sealed: boolean) =>
  ({
    result: {
      decided_by: sealed ? "closest" : "only_solver",
      winners: [{ participant_id: ME, proof: null }],
      players: [{ participant_id: ME, solved: !sealed, correct_count: 2 }],
      solution_sealed: sealed,
      report_size: 4,
      closest_wins: true,
    },
  }) as unknown as RoundState["closing"];
const screen = (Slot: typeof WinnerTv, over: Partial<RoundState>) =>
  createElement(Slot, { sessionId: "g", lobby: lobby(), round: round(over) });
const hiddenStamp = (page: { container: HTMLElement }) =>
  page.container.querySelector<HTMLElement>(".cf-stamp")?.parentElement?.style
    .visibility === "hidden";

test("a solved case is stamped at once; an unsolved one on the sound's thud", async () => {
  await withSound(async () => {
    const solved = await mount(screen(WinnerTv, { closing: closing(false) }));
    assert.deepEqual(heard(), ["solved"]);
    assert.equal(hiddenStamp(solved), false);
    await solved.unmount();

    started = [];
    const open = { phaseEntry: 8, closing: closing(true) };
    const unsolved = await mount(screen(WinnerTv, open));
    await unsolved.rerender(screen(WinnerTv, open));
    assert.deepEqual(heard(), ["unsolved"]);
    assert.equal(hiddenStamp(unsolved), true);
    await pause(EFFECTS.unsolved.hitMs!);
    assert.equal(hiddenStamp(unsolved), false);
    await unsolved.unmount();
    // The TV comes back to the same screen: stamped, and quiet.
    const again = await mount(screen(WinnerTv, open));
    assert.deepEqual(heard(), ["unsolved"]);
    assert.equal(hiddenStamp(again), false);
    await again.unmount();
  });
});

test("with the sound off, the unsolved stamp does not wait for it", async () => {
  forgetMoments();
  const page = await mount(screen(WinnerTv, { closing: closing(true) }));
  assert.equal(hiddenStamp(page), false);
  await page.unmount();
});

test("the reveal sounds once as The Truth opens, and never when they got away", async () => {
  await withSound(async () => {
    const truth = (phaseEntry: number, hint?: string) =>
      screen(StoryTv, {
        phaseEntry,
        closing: { reveal: { slots: [] } } as unknown as RoundState["closing"],
        lines: [
          {
            text: "A line.",
            speaker: null,
            hints: hint ? { animation_hint: hint } : {},
          },
        ] as unknown as RoundState["lines"],
      });
    const page = await mount(truth(3));
    await page.rerender(truth(3));
    assert.deepEqual(heard(), ["truth"]);
    await page.unmount();
    started = [];
    const away = await mount(truth(4, "got_away"));
    assert.deepEqual(heard(), []);
    await away.unmount();
  });
});

test("a sleuth spent on the map is heard once, one off it is not, and a reloaded TV repeats neither", async () => {
  await withSound(async () => {
    const searching = (visitRevision: number, moves: number) =>
      screen(ThinkingTv, {
        phase: "choices",
        secondsLeft: 200,
        plan: {
          visitRevision,
          places: [
            {
              subjectId: "hall",
              number: 1,
              kind: "place",
              label: "Hall",
              name: null,
              x: 50,
              y: 50,
              visitors: [],
            },
          ],
          cards: [],
          squirms: [],
          whereabouts: [{ seq: moves, participantId: ME, subjectId: "hall" }],
        },
      } as unknown as Partial<RoundState>);
    const page = await mount(searching(3, 1));
    assert.deepEqual(heard(), []);
    // Somebody visits a person or a record: that is private, so no sound.
    await page.rerender(searching(4, 1));
    assert.deepEqual(heard(), []);
    await page.rerender(searching(5, 2));
    await page.rerender(searching(5, 2));
    assert.deepEqual(heard(), ["spend"]);
    await page.unmount();
  });
});

const answered = (count: number) =>
  ({
    reveal: {
      players: [ME, "participant-uuid-3333", "participant-uuid-4444"]
        .slice(0, count)
        .map((participant_id) => ({
          participant_id,
          answer: { label: "Somebody" },
        })),
    },
  }) as unknown as RoundState["closing"];

test("each accusation sounds once, and the page of them all is quiet", async (t) => {
  await withSound(async () => {
    t.mock.timers.enable({ apis: ["setTimeout", "Date"], now: Date.now() });
    const step = () => act(async () => t.mock.timers.tick(2_000));
    const page = await mount(screen(AccusedTv, { closing: answered(3) }));
    assert.deepEqual(heard(), ["accusation"]);
    for (let i = 0; i < 4; i += 1) await step();
    assert.deepEqual(heard(), ["accusation", "accusation", "accusation"]);
    await page.unmount();
    t.mock.timers.reset();
  });
});

test("the awards come one at a time, each with its own sound", async (t) => {
  await withSound(async () => {
    t.mock.timers.enable({ apis: ["setTimeout", "Date"], now: Date.now() });
    const page = await mount(
      screen(PostmortemTv, {
        closing: {
          recap: {
            lines: [],
            awards: [
              { kind: "investigations_used", participants: [ME] },
              { kind: "investigations_left", participants: [ME] },
            ],
          },
        } as unknown as RoundState["closing"],
      }),
    );
    const shown = () =>
      Array.from(
        page.container.querySelectorAll<HTMLElement>("p.tv-award"),
      ).filter((line) => line.style.visibility !== "hidden").length;
    assert.equal(shown(), 1);
    assert.deepEqual(heard(), ["award"]);
    await act(async () => t.mock.timers.tick(1_600));
    assert.equal(shown(), 2);
    assert.deepEqual(heard(), ["award", "award"]);
    await page.unmount();
    t.mock.timers.reset();
  });
});

const tv = (seats: number, status: string, state: Partial<RoundState> | null) =>
  createElement(TvView, {
    sessionId: "g",
    feed: {
      lobby: lobby({
        status,
        player_count: seats,
        players: Array.from({ length: seats }, (_, i) => ({
          participant_id: `p${i}`,
          display_name: `P${i}`,
        })) as never,
      }),
      round: state && round(state),
      unreachable: false,
      gone: false,
    },
    joinBaseUrl: "https://app.test",
  });

test("the lobby greets whoever is new, once, and the start is heard", async () => {
  await withSound(async () => {
    const page = await mount(tv(1, "created", null));
    assert.deepEqual(heard(), [], "those already seated");
    await page.rerender(tv(3, "created", null));
    await page.rerender(tv(3, "created", null));
    assert.deepEqual(heard(), ["join"]);
    await page.rerender(tv(3, "active", null));
    await page.rerender(tv(3, "active", null));
    assert.deepEqual(heard(), ["join", "start"]);
    await page.unmount();
  });
});

test("a page turns when the game moves on, not when a read fails", async () => {
  await withSound(async () => {
    const choices = { phase: "choices", secondsLeft: 200 };
    const page = await mount(tv(3, "active", { ...choices, phaseEntry: 7 }));
    assert.deepEqual(heard(), []);
    await page.rerender(tv(3, "active", null));
    await page.rerender(tv(3, "active", { ...choices, phaseEntry: 7 }));
    assert.deepEqual(heard(), []);
    await page.rerender(tv(3, "active", { ...choices, phaseEntry: 8 }));
    assert.deepEqual(heard(), ["screen"]);
    await page.unmount();
  });
});

test("a sound just before the page turns does not silence the turn", async () => {
  await withSound(async () => {
    const at = (phaseEntry: number) =>
      tv(3, "active", { phase: "choices", secondsLeft: 200, phaseEntry });
    const page = await mount(at(7));
    playCue("lock");
    await page.rerender(at(8));
    assert.deepEqual(heard(), ["lock", "screen"]);
    await page.unmount();
  });
});

test("a screen that opens with its own sound has no page turn", async () => {
  await withSound(async () => {
    const page = await mount(
      tv(3, "active", { phase: "choices", secondsLeft: 200, phaseEntry: 7 }),
    );
    await page.rerender(
      tv(3, "active", {
        phase: "mini_game",
        phaseEntry: 8,
        briefing: { gameId: "pin-precision", definitionVersion: "0.1.0" },
      } as Partial<RoundState>),
    );
    assert.deepEqual(heard(), ["sudden"]);
    await page.unmount();
  });
});

test("Last Call hears each report and nobody's tap; other parts hear the tap", async () => {
  await withSound(async () => {
    const seats = (patch: object) =>
      [ME, "participant-uuid-3333"].map((participantId) => ({
        participantId,
        name: "Jordan",
        ready: false,
        ...patch,
      }));
    const at = (phase: string, phaseEntry: number, patch: object) =>
      tv(2, "active", { phase, phaseEntry, players: seats(patch) });
    const page = await mount(at("commit", 7, {}));
    await page.rerender(at("commit", 7, { ready: true }));
    assert.deepEqual(heard(), []);
    await page.rerender(at("commit", 7, { ready: true, locked: true }));
    assert.deepEqual(heard(), ["report"]);
    await page.rerender(at("scene", 8, {}));
    started = [];
    await page.rerender(at("scene", 8, { ready: true }));
    assert.deepEqual(heard(), ["lock"]);
    await page.unmount();
  });
});

test("one player holding everyone up is nudged once; pausing stops everything", async (t) => {
  await withSound(async () => {
    t.mock.timers.enable({ apis: ["setTimeout", "Date"], now: Date.now() });
    const waiting = (over: Partial<RoundState>) =>
      tv(3, "active", { phase: "choices", secondsLeft: 200, ...over });
    const page = await mount(waiting({ waitingFor: [ME, "x"] }));
    await act(async () => t.mock.timers.tick(WAITING_MS));
    assert.deepEqual(heard(), [], "two are still at work");
    await page.rerender(waiting({ waitingFor: [ME] }));
    await act(async () => t.mock.timers.tick(WAITING_MS - 1));
    assert.deepEqual(heard(), []);
    await act(async () => t.mock.timers.tick(1));
    assert.deepEqual(heard(), ["waiting"]);
    await page.rerender(waiting({ waitingFor: [ME, "x"] }));
    await page.rerender(waiting({ waitingFor: [ME] }));
    await act(async () => t.mock.timers.tick(WAITING_MS));
    assert.deepEqual(heard(), ["waiting"]);
    await page.rerender(waiting({ status: "paused" }));
    assert.ok(
      started.filter(({ file }) => !music(file)).every((one) => one.stopped),
    );
    await page.unmount();
    t.mock.timers.reset();
  });
});
