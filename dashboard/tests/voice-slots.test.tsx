// AW-414: each narrated line can be voiced from a file, and nothing drawn
// fights the picture behind it.

import { mount, settle, type Mounted } from "./helpers/dom.js";

import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { join } from "node:path";
import test, { afterEach, beforeEach, mock } from "node:test";

import { act, createElement } from "react";
import { TvShot } from "../src/screens/round/ShotStage.js";
import StoryTv from "../src/screens/round/StoryTv.js";
import { copy } from "../src/shell/copy.js";
import { playTune, setSound } from "../src/tv/sfx.js";
import { overlayAt, shotVoice } from "../src/tv/slots.js";
import { lobby, round } from "./helpers/round-fixtures.js";

// The clock is the test's own. It moves only when a test moves it, so a busy
// machine cannot land a flush or age a line between two steps of a test.
beforeEach(() => {
  mock.timers.enable({
    apis: ["Date", "setTimeout", "setInterval"],
    now: 1_000_000,
  });
});
afterEach(() => mock.timers.reset());

async function tick(ms: number): Promise<void> {
  await act(async () => {
    mock.timers.tick(ms);
  });
  await settle();
}

const dashboard = process.env.DASHBOARD_DIR ?? process.cwd();
const tutorial: Array<{
  hints: {
    scene_id: string;
    pause_before_ms?: number;
    scene_data: { flushes?: number };
  };
}> = JSON.parse(
  readFileSync(
    join(dashboard, "..", "nightcap", "agency-race-1a.arc.json"),
    "utf8",
  ),
).beats.find((beat: { beat_id: string }) => beat.beat_id === "how_to_play")
  .phases[0].lines;
const scenes = tutorial.map((line) => ({
  sceneId: line.hints.scene_id,
  voiceMs: 1000,
}));

test("a voiced line's file is named by its beat and number", () => {
  assert.equal(shotVoice(scenes, 0), "/assets/voice/how_to_play-01.mp3");
  assert.equal(shotVoice(scenes, 23), "/assets/voice/how_to_play-24.mp3");
  const briefing = [
    { sceneId: "briefing", voiceMs: null },
    { sceneId: "briefing", voiceMs: 900 },
  ];
  assert.equal(shotVoice(briefing, 0), null, "no time recorded, no voice");
  assert.equal(
    shotVoice(briefing, 1),
    "/assets/local-case/voice/briefing_room-02.mp3",
  );
  assert.equal(shotVoice([{ sceneId: "card", voiceMs: 900 }], 0), null);
});

test("the flush line's voice waits for the last flush", () => {
  const flush = tutorial.find((line) => line.hints.scene_id === "flush")!;
  const flushes = flush.hints.scene_data.flushes!;
  assert.ok(flush.hints.pause_before_ms! >= (flushes - 1) * 560);
});

test("drawn pieces are placed clear of what the picture shows", () => {
  const at = (shot: number) => overlayAt(scenes, shot - 1);
  assert.equal(at(1), "none", "an office picture is not labelled upstairs");
  assert.equal(at(4), "none", "the picture shows the cleaners at work");
  assert.equal(at(9), "left");
  assert.equal(at(10), "right");
  assert.equal(at(14), "wide");
  assert.equal(at(19), "centre");
});

const showing = (sceneId: string, data: Record<string, unknown>) => ({
  index: 0,
  shot: {
    text: "The pier is closed.",
    speaker: "Vesper",
    sceneId,
    data,
    ms: 4000,
  },
});

async function load(container: Element): Promise<void> {
  await act(async () => {
    container.querySelector("img")!.dispatchEvent(new Event("load"));
  });
}

test("a drawn piece the picture makes needless goes once it loads", async () => {
  const paper = showing("card", { label: "Gulls", body: "Meeting" });
  const tv = await mount(
    createElement(TvShot, { showing: paper, art: ["/n.png"], over: "none" }),
  );
  try {
    assert.ok(tv.container.querySelector(".tv-paper"), "no picture yet");
    await load(tv.container);
    assert.equal(tv.container.querySelector(".tv-paper"), null);
    assert.ok(tv.text().includes("The pier is closed."));
    await tv.rerender(
      createElement(TvShot, { showing: paper, art: ["/l.png"], over: "left" }),
    );
    await load(tv.container);
    assert.ok(tv.container.querySelector(".tv-shot-over-left .tv-paper"));
  } finally {
    await tv.unmount();
  }
});

// Web Audio, just enough to see what plays and how loud the music is.
const sounding = new Set<string>();
// How far into each recording it was started, in seconds.
const startedAt: number[] = [];
let flushesHeard = 0;
const beds: Array<{ value: number }> = [];
const node = () => {
  const gain = {
    value: 0,
    setValueAtTime() {},
    linearRampToValueAtTime(value: number) {
      gain.value = value;
    },
    exponentialRampToValueAtTime() {},
  };
  const made = {
    buffer: null as { name: string } | null,
    loop: false,
    gain,
    frequency: { ...gain },
    connect(to: { gain?: { value: number } }) {
      if (made.loop && to.gain) beds.push(to.gain);
    },
    start(_when?: number, offset = 0) {
      if (made.buffer?.name) sounding.add(made.buffer.name);
      if (made.buffer?.name.includes("/voice/")) startedAt.push(offset);
      if (made.buffer?.name.endsWith("flush.wav")) flushesHeard += 1;
    },
    stop() {
      if (made.buffer?.name) sounding.delete(made.buffer.name);
    },
  };
  return made;
};
class FakeAudio {
  currentTime = 0;
  sampleRate = 100;
  destination = {};
  resume = async () => {};
  createGain = node;
  createOscillator = node;
  createBiquadFilter = node;
  createBuffer = (_: number, count: number) => ({
    getChannelData: () => new Float32Array(count),
  });
  createBufferSource = node;
  // Every recording is ten seconds long, but for the flush line's real 1.829.
  decodeAudioData = async (bytes: ArrayBuffer) => {
    const name = new TextDecoder().decode(bytes);
    return { name, duration: name.endsWith("-02.mp3") ? 1.829 : 10 };
  };
}

const VOICE = "/assets/voice/how_to_play-01.mp3";

test("the voice plays over lowered music and stops with its screen", async () => {
  (window as unknown as Record<string, unknown>).AudioContext = FakeAudio;
  const real = globalThis.fetch;
  let recorded = false;
  globalThis.fetch = (async (url: unknown) =>
    new Response(String(url), {
      headers: {
        "content-type":
          String(url).includes("/voice/") && !recorded
            ? "text/html"
            : "audio/mpeg",
      },
    })) as typeof fetch;
  const story = (status: "running" | "paused") =>
    createElement(StoryTv, {
      sessionId: "g",
      lobby: lobby(),
      round: round({
        status,
        secondsLeft: 120,
        lines: ["door", "flush"].map((scene_id) => ({
          text: "The pier is closed.",
          speaker: "Vesper",
          hints: { scene_id, duration_ms: 60_000, voice_ms: 2000 },
        })),
      }),
    });
  try {
    setSound(true);
    // No recording yet: the music stays up and the words are there.
    let tv = await mount(story("running"));
    await settle();
    assert.ok(!sounding.has(VOICE));
    const bed = beds.at(-1)!;
    const full = bed.value;
    assert.ok(tv.text().includes("The pier is closed."));
    await tv.unmount();

    recorded = true;
    tv = await mount(story("running"));
    await settle();
    assert.ok(sounding.has(VOICE));
    assert.ok(beds.at(-1)!.value < full, "the music is lowered");
    await tv.rerender(story("paused"));
    assert.ok(!sounding.has(VOICE), "a pause stops the voice");
    assert.equal(beds.at(-1)!.value, full);
    await tv.rerender(story("running"));
    await settle();
    assert.ok(sounding.has(VOICE));
    await tv.unmount();
    assert.ok(!sounding.has(VOICE), "leaving the story stops it");
  } finally {
    playTune(null);
    setSound(false);
    globalThis.fetch = real;
  }
});

// Two one-minute shots, the first this many seconds gone.
const storyAt = (gone: number) =>
  createElement(StoryTv, {
    sessionId: "g",
    lobby: lobby(),
    round: round({
      secondsLeft: 120 - gone,
      lines: ["door", "flush"].map((scene_id) => ({
        text: "The pier is closed.",
        speaker: "Vesper",
        hints: { scene_id, duration_ms: 60_000, voice_ms: 10_000 },
      })),
    }),
  });

async function heardFrom(
  gone: number,
  { soundOnLater = false } = {},
): Promise<number[]> {
  (window as unknown as Record<string, unknown>).AudioContext = FakeAudio;
  const real = globalThis.fetch;
  globalThis.fetch = (async (url: unknown) =>
    new Response(String(url), {
      headers: { "content-type": "audio/mpeg" },
    })) as typeof fetch;
  try {
    setSound(!soundOnLater);
    startedAt.length = 0;
    const tv = await mount(storyAt(gone));
    await settle();
    if (soundOnLater) {
      assert.deepEqual(startedAt, [], "sound is off");
      await act(async () => {
        setSound(true);
      });
      await settle();
    }
    await tv.unmount();
    return [...startedAt];
  } finally {
    playTune(null);
    setSound(false);
    globalThis.fetch = real;
  }
}

test("a TV that joins part-way through a shot speaks only the rest", async () => {
  assert.deepEqual(await heardFrom(0), [0]);
  assert.deepEqual(await heardFrom(4), [4]);
  assert.deepEqual(await heardFrom(9.5), [], "too little of it is left");
});

test("sound turned on part-way speaks the rest of the line", async () => {
  assert.deepEqual(await heardFrom(0, { soundOnLater: true }), [0]);
  assert.deepEqual(await heardFrom(4, { soundOnLater: true }), [4]);
});

// The flush shot: five flushes 560 ms apart, then the words and the voice,
// after a one-minute first shot.
async function joinFlushShot(
  into: number,
  listen: (tv: Mounted) => Promise<void>,
) {
  (window as unknown as Record<string, unknown>).AudioContext = FakeAudio;
  const real = globalThis.fetch;
  globalThis.fetch = (async (url: unknown) =>
    new Response(String(url), {
      headers: { "content-type": "audio/mpeg" },
    })) as typeof fetch;
  const shot = (scene_id: string, duration_ms: number) => ({
    text: `The ${scene_id} line.`,
    speaker: "Vesper",
    hints: {
      scene_id,
      duration_ms,
      voice_ms: 1829,
      scene_data: { flushes: 5 },
    },
  });
  try {
    setSound(true);
    await settle();
    startedAt.length = 0;
    flushesHeard = 0;
    const tv = await mount(
      createElement(StoryTv, {
        sessionId: "g",
        lobby: lobby(),
        round: round({
          secondsLeft: 5 - into,
          lines: [shot("door", 60_000), shot("flush", 5000)],
        }),
      }),
    );
    try {
      await listen(tv);
    } finally {
      await tv.unmount();
    }
  } finally {
    playTune(null);
    setSound(false);
    globalThis.fetch = real;
  }
}

test("joining one second into the flushes plays only the ones to come", async () => {
  await joinFlushShot(1, async (tv) => {
    const landed = (n: number, heard: number) => {
      assert.ok(tv.text().includes(copy.round.flush(n, 5)), `flush ${n}`);
      assert.equal(flushesHeard, heard, `heard by flush ${n}`);
    };
    // The second flush is 440 ms gone, so the third is 120 ms off.
    landed(2, 0);
    await tick(119);
    landed(2, 0);
    await tick(1);
    landed(3, 1);
    await tick(560);
    landed(4, 2);
    assert.deepEqual(startedAt, [], "the flushes are still landing");
    await tick(560);
    landed(5, 3);
    assert.deepEqual(startedAt, [0], "the line is spoken whole, on time");
  });
});

test("joining after the last flush speaks the line at once", async () => {
  await joinFlushShot(2.5, async (tv) => {
    assert.ok(tv.text().includes(copy.round.flush(5, 5)));
    assert.equal(flushesHeard, 0);
    assert.deepEqual(startedAt, [0]);
  });
});
