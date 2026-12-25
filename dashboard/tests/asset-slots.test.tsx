// AW-414: the tutorial and briefing fill their picture and sound slots from
// files, and go on as before when a file is not there.

import { mount, settle } from "./helpers/dom.js";

import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { readFileSync } from "node:fs";
import { join } from "node:path";
import test from "node:test";

import { act, createElement } from "react";
import { TvShot } from "../src/screens/round/ShotStage.js";
import StoryTv from "../src/screens/round/StoryTv.js";
import ThinkingTv from "../src/screens/round/ThinkingTv.js";
import MiniGameTv from "../src/screens/round/MiniGameTv.js";
import { playCue, playTune, setSound } from "../src/tv/sfx.js";
import { miniGameMusic } from "../src/tv/music.js";
import {
  BRIEFING_ART,
  EFFECTS,
  LOCAL_CARDS,
  MUSIC_FILES,
  TUTORIAL_ART,
  musicFile,
  type MusicSlot,
  shotArt,
  storyOf,
} from "../src/tv/slots.js";
import { ME, lobby, round } from "./helpers/round-fixtures.js";
import { fixtureServices } from "./helpers/mini-game-fixture.js";

const dashboard = process.env.DASHBOARD_DIR ?? process.cwd();
const root = join(dashboard, "..");

const arc = JSON.parse(
  readFileSync(join(root, "nightcap", "agency-race-1a.arc.json"), "utf8"),
);
const tutorial: Array<{ sceneId: string }> = arc.beats
  .find((beat: { beat_id: string }) => beat.beat_id === "how_to_play")
  .phases[0].lines.map((line: { hints: { scene_id: string } }) => ({
    sceneId: line.hints.scene_id,
  }));
const briefing = Array.from({ length: 8 }, () => ({ sceneId: "briefing" }));

const cards = (letter: string, count: number) =>
  Array.from({ length: count }, (_, i) => `${letter}-0${i + 1}`);

test("the manifest names only allowed slots", () => {
  const drawn = [...cards("T", 9), "T-11", ...cards("B", 5)];
  const used = [
    ...Object.values(TUTORIAL_ART).map(([, card]) => card),
    ...Object.values(BRIEFING_ART),
  ];
  assert.deepEqual([...new Set(used)].sort(), drawn.sort());
  assert.deepEqual(LOCAL_CARDS, ["B-02", "B-03", "B-04", "B-05"]);
});

test("each tutorial picture sits on the shot the arc draws there", () => {
  assert.equal(storyOf(tutorial), "tutorial");
  for (const [shot, [sceneId, card]] of Object.entries(TUTORIAL_ART)) {
    const index = Number(shot) - 1;
    assert.equal(tutorial[index]?.sceneId, sceneId, `shot ${shot}`);
    const paths = shotArt(tutorial, index);
    assert.equal(
      paths[index === 1 ? paths.length - 3 : 0],
      `/assets/images/${card}.png`,
    );
  }
});

// The real briefing: the sheet's eight lines, with four more after the fourth
// that each introduce one person on the case page.
const people = (count: number) => ({
  sceneId: "briefing",
  caseBrief: { people: Array.from({ length: count }, () => ({})) },
});
const introduced = [
  ...[0, 0, 0, 0].map(people),
  ...[1, 2, 3, 4].map(people),
  ...[4, 4, 4, 4].map(people),
];

test("a line that introduces someone shows the case page, and the sheet's pictures stay on their lines", () => {
  const pictures = introduced.map(
    (_, i) => shotArt(introduced, i)[0]?.match(/B-0\d/)?.[0] ?? null,
  );
  assert.deepEqual(pictures, [
    "B-01",
    "B-02",
    "B-03",
    "B-04",
    null,
    null,
    null,
    null,
    "B-01",
    "B-05",
    null,
    "B-05",
  ]);
});

const casePage = {
  title: "The Pier",
  summary: "Someone drained the pier.",
  where: "",
  when: "",
  people: [],
  shared: [],
  shared_count: 0,
  pin_open: false,
  questions_visible: false,
  tonight: [],
};

test("a briefing picture takes the stage once it has loaded; the case page stands in until then", async () => {
  const showing = {
    index: 0,
    shot: {
      text: "The pier is closed.",
      speaker: "Vesper",
      sceneId: "briefing",
      data: {},
      ms: 4000,
      caseBrief: casePage,
    },
  };
  const tv = await mount(
    createElement(TvShot, {
      showing,
      art: ["/briefing.jpg"],
      over: "none",
      captionInHost: true,
    }),
  );
  try {
    assert.ok(tv.text().includes("Someone drained the pier."));
    const image =
      tv.container.querySelector<HTMLImageElement>("img.tv-shot-image")!;
    assert.equal(image.hidden, true);
    await act(async () => {
      image.dispatchEvent(new Event("load"));
    });
    assert.ok(!tv.text().includes("Someone drained the pier."));
    assert.equal(
      tv.container.querySelector<HTMLImageElement>("img.tv-shot-image")!.hidden,
      false,
    );
  } finally {
    await tv.unmount();
  }
});

test("case pictures come from the local folder, and only for eight screens", () => {
  assert.equal(shotArt(briefing, 0)[0], "/assets/images/B-01.png");
  assert.equal(shotArt(briefing, 1)[0], "/assets/local-case/B-02.png");
  assert.deepEqual(shotArt(briefing, 6), []);
  assert.deepEqual(shotArt(briefing.slice(0, 2), 1), []);
  assert.equal(storyOf([{ sceneId: "card" }]), null);
});

test("a missing picture leaves the shot as it was, with no broken icon", async () => {
  const showing = {
    index: 0,
    shot: {
      text: "The pier is closed.",
      speaker: null,
      sceneId: "door",
      data: { label: "Upstairs" },
      ms: 4000,
    },
  };
  const tv = await mount(
    createElement(TvShot, { showing, art: ["/a.png", "/a.jpg"] }),
  );
  try {
    for (const tried of ["/a.png", "/a.jpg"]) {
      const image = tv.container.querySelector("img")!;
      assert.equal(image.getAttribute("src"), tried);
      assert.equal(image.hidden, true, "nothing shows until it has loaded");
      await act(async () => {
        image.dispatchEvent(new Event("error"));
      });
    }
    assert.equal(tv.container.querySelector("img"), null);
    assert.equal(tv.container.querySelector(".tv-shot-art"), null);
    assert.ok(tv.text().includes("The pier is closed."));
    assert.ok(tv.container.querySelector(".tv-door"));
  } finally {
    await tv.unmount();
  }
});

test("a picture that loads goes behind the shot", async () => {
  const showing = {
    index: 0,
    shot: {
      text: "The pier is closed.",
      speaker: null,
      sceneId: "door",
      data: {},
      ms: 4000,
    },
  };
  const tv = await mount(createElement(TvShot, { showing, art: ["/a.png"] }));
  try {
    const image = tv.container.querySelector("img")!;
    await act(async () => {
      image.dispatchEvent(new Event("load"));
    });
    assert.equal(image.hidden, false);
    assert.ok(tv.container.querySelector(".tv-shot-art"));
    assert.equal(
      tv.container.querySelector(".tv-door"),
      null,
      "the picture has its own door",
    );
    // The next shot with the same picture has it from the start.
    await tv.rerender(
      createElement(TvShot, {
        showing: { ...showing, index: 1 },
        art: ["/a.png"],
      }),
    );
    assert.equal(tv.container.querySelector("img")!.hidden, false);
  } finally {
    await tv.unmount();
  }
});

// Just enough of Web Audio to count what was started.
const started = { files: 0, synth: 0 };
const param = () => ({
  value: 0,
  setValueAtTime() {},
  linearRampToValueAtTime() {},
  exponentialRampToValueAtTime() {},
});
// A source holding a decoded file counts as a file; the synth's own noise and
// oscillators do not.
// The name of every file started, in order.
const played: string[] = [];
const musicStarts: Array<{ file: string; loop: boolean }> = [];
const musicStops: string[] = [];
const isMusic = (name?: string) => /\/M-\d\d\.flac$/.test(name ?? "");
const node = () => ({
  buffer: null as { name: string } | null,
  loop: false,
  gain: param(),
  frequency: param(),
  connect() {},
  start() {
    if (this.buffer?.name) played.push(this.buffer.name);
    if (isMusic(this.buffer?.name))
      musicStarts.push({ file: this.buffer!.name, loop: this.loop });
    started[this.buffer?.name ? "files" : "synth"] += 1;
  },
  stop() {
    if (isMusic(this.buffer?.name)) musicStops.push(this.buffer!.name);
  },
});
// The first gain made is the one everything goes out through.
const gains: Array<ReturnType<typeof node>> = [];
class FakeAudio {
  currentTime = 0;
  sampleRate = 100;
  destination = {};
  resume = async () => {};
  createGain = () => {
    const made = node();
    gains.push(made);
    return made;
  };
  createOscillator = node;
  createBiquadFilter = node;
  createBuffer = (_: number, count: number) => ({
    getChannelData: () => new Float32Array(count),
  });
  createBufferSource = node;
  // The fake files hold their own address.
  decodeAudioData = async (bytes: ArrayBuffer) => ({
    name: new TextDecoder().decode(bytes),
  });
}

test("a missing sound is silent or synthesised, and a file plays when added", async () => {
  (window as unknown as Record<string, unknown>).AudioContext = FakeAudio;
  const real = globalThis.fetch;
  // The dev server's answer for a file that is not there.
  let reply: (url: string) => Response = () =>
    new Response("<!doctype html>", {
      headers: { "content-type": "text/html" },
    });
  globalThis.fetch = (async (url: unknown) =>
    reply(String(url))) as typeof fetch;
  try {
    setSound(true);
    for (const cue of ["flush", "boss", "found"] as const) playCue(cue);
    await settle();
    assert.deepEqual(started, { files: 0, synth: 0 });

    playTune("M-03");
    await settle();
    assert.deepEqual(started, { files: 0, synth: 0 });
    playTune(null);

    reply = (url) =>
      new Response(url, { headers: { "content-type": "audio/mpeg" } });
    started.synth = 0;
    playCue("boss");
    playTune("M-03");
    await settle();
    assert.equal(started.files, 2);
    assert.equal(started.synth, 0);

    // "Sound off" silences a cue that is still playing.
    assert.ok(gains[0].gain.value > 0);
    setSound(false);
    assert.equal(gains[0].gain.value, 0);
  } finally {
    playTune(null);
    setSound(false);
    globalThis.fetch = real;
  }
});

// How often a cue's file has been started since `played` was last emptied.
const heard = (cue: keyof typeof EFFECTS) =>
  played.filter((name) => name === EFFECTS[cue].file).length;

async function withSound(run: () => Promise<void>): Promise<void> {
  (window as unknown as Record<string, unknown>).AudioContext = FakeAudio;
  const real = globalThis.fetch;
  globalThis.fetch = (async (url: unknown) =>
    new Response(String(url), {
      headers: { "content-type": "audio/mpeg" },
    })) as typeof fetch;
  try {
    setSound(true);
    await settle();
    played.length = 0;
    await run();
  } finally {
    playTune(null);
    setSound(false);
    globalThis.fetch = real;
  }
}

test("founder music uses its full buffer, loops only the beds, and stops on a change", async () => {
  await withSound(async () => {
    musicStarts.length = 0;
    musicStops.length = 0;
    for (const slot of Object.keys(MUSIC_FILES) as MusicSlot[]) {
      playTune(slot);
      await settle();
      const expected = { file: musicFile(slot), loop: MUSIC_FILES[slot].loop };
      assert.deepEqual(musicStarts.at(-1), expected);
      const count = musicStarts.length;
      playTune(slot);
      await settle();
      assert.equal(musicStarts.length, count);
    }
    playTune(null);
    assert.deepEqual(
      musicStops,
      musicStarts.map((item) => item.file),
    );
    playTune("M-13");
    await settle();
    const count = musicStarts.length;
    setSound(false);
    setSound(true);
    await settle();
    assert.equal(
      musicStarts.length,
      count,
      "a one-shot does not replay on unmute",
    );
  });
});

test("mini-game music is selected by the active package ID", () => {
  assert.equal(miniGameMusic("battle-of-wits"), "M-06");
  assert.equal(miniGameMusic("search-and-find"), "M-07");
  assert.equal(miniGameMusic("alibi-hour"), "M-08");
  assert.equal(miniGameMusic("lock-race"), "M-09");
  assert.equal(miniGameMusic("pin-precision"), "M-10");
  assert.equal(miniGameMusic("unknown"), undefined);
});

test("the mini-game bed continues from rules into a new active phase entry", async () => {
  await withSound(async () => {
    musicStarts.length = 0;
    musicStops.length = 0;
    const services = fixtureServices();
    services.fetcher = async () => new Response("not found", { status: 404 });
    const props = {
      sessionId: "music-room",
      lobby: lobby(),
      stageServices: services,
    };
    const room = await mount(
      createElement(MiniGameTv, {
        ...props,
        round: round({
          phase: "mini_game",
          phaseEntry: 7,
          briefing: { gameId: "search-and-find", definitionVersion: "0.2.0" },
        }),
      }),
    );
    try {
      assert.deepEqual(musicStarts, [{ file: musicFile("M-07"), loop: true }]);
      await room.rerender(
        createElement(MiniGameTv, {
          ...props,
          round: round({ phase: "mini_game", phaseEntry: 8, briefing: null }),
        }),
      );
      await settle();
      assert.equal(musicStarts.length, 1);
      assert.deepEqual(musicStops, []);
    } finally {
      await room.unmount();
    }
  });
});

const wait = (ms: number) =>
  act(async () => {
    await new Promise((done) => setTimeout(done, ms));
  });

const staged = (scenes: string[]) =>
  scenes.map((scene_id) => ({
    text: "The pier is closed.",
    speaker: "Vesper",
    hints: { scene_id, scene_data: { flushes: 5 }, duration_ms: 60_000 },
  }));

test("shot 2 flushes five times", async () => {
  await withSound(async () => {
    const showing = {
      index: 1,
      shot: {
        text: "Go.",
        speaker: null,
        sceneId: "flush",
        data: { flushes: 5 },
        ms: 4000,
      },
    };
    const tv = await mount(createElement(TvShot, { showing }));
    try {
      // Five flushes, 560 ms apart.
      for (let i = 0; i < 6; i += 1) await wait(600);
      assert.equal(heard("flush"), 5);
    } finally {
      await tv.unmount();
    }
  });
});

test("the boss stings once for the tutorial and once for the briefing", async () => {
  await withSound(async () => {
    const story = (phaseEntry: number, scenes: string[]) =>
      createElement(StoryTv, {
        sessionId: "g",
        lobby: lobby(),
        round: round({
          phaseEntry,
          lines: staged(scenes),
          secondsLeft: scenes.length * 60,
        }),
      });
    const tutorialShots = ["door", "flush"];
    const tv = await mount(story(3, tutorialShots));
    try {
      // The room is read again and again during one visit.
      await tv.rerender(story(3, tutorialShots));
      await tv.rerender(story(3, tutorialShots));
      assert.equal(heard("boss"), 1);
      await tv.rerender(story(4, ["briefing", "briefing"]));
      await tv.rerender(story(4, ["briefing", "briefing"]));
      assert.equal(heard("boss"), 2);
    } finally {
      await tv.unmount();
    }
  });
});

test("the case briefing plays the founder's M-03", async () => {
  await withSound(async () => {
    const tv = await mount(
      createElement(StoryTv, {
        sessionId: "g",
        lobby: lobby(),
        round: round({ lines: staged(["briefing", "briefing"]) }),
      }),
    );
    try {
      await settle();
      assert.ok(played.some((name) => name.endsWith("M-03.flac")));
    } finally {
      await tv.unmount();
    }
  });
});

test("a finding is heard when newly shown, not when the TV reloads", async () => {
  await withSound(async () => {
    const card = (seq: number) => ({
      seq,
      participantId: ME,
      subjectId: "jetty",
      subjectLabel: "Jetty",
      subjectName: null,
      number: 1,
      found: [{ label: "A gull", name: null, drawing: null }],
    });
    const thinking = (seqs: number[]) =>
      createElement(ThinkingTv, {
        sessionId: "g",
        lobby: lobby(),
        round: round({
          phase: "choices",
          plan: {
            places: [
              {
                subjectId: "jetty",
                number: 1,
                kind: "place",
                label: "Jetty",
                name: null,
                x: 50,
                y: 50,
                visitors: [ME],
              },
            ],
            cards: seqs.map(card),
            squirms: [],
          },
        }),
      });
    // A reload: a finding is already on the TV.
    const tv = await mount(thinking([1]));
    try {
      assert.equal(heard("found"), 0);
      await tv.rerender(thinking([1, 2]));
      await tv.rerender(thinking([1, 2]));
      assert.equal(heard("found"), 1);
    } finally {
      await tv.unmount();
    }
  });
});

test("nothing in the local case folder is tracked by git", () => {
  const git = (...args: string[]) =>
    execFileSync("git", args, { cwd: root, encoding: "utf8" });
  const folder = "dashboard/public/assets/local-case";
  assert.equal(git("ls-files", folder), "");
  assert.equal(
    git("check-ignore", `${folder}/B-02.png`).trim(),
    `${folder}/B-02.png`,
  );
});
