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
import { playCue, playTune, setSound } from "../src/tv/sfx.js";
import {
  BRIEFING_ART,
  LOCAL_CARDS,
  SOUND_FILES,
  TUTORIAL_ART,
  shotArt,
  storyOf,
} from "../src/tv/slots.js";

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
  const drawn = [...cards("T", 8), ...cards("B", 5)];
  const used = [
    ...Object.values(TUTORIAL_ART).map(([, card]) => card),
    ...Object.values(BRIEFING_ART),
  ];
  assert.deepEqual([...new Set(used)].sort(), drawn.sort());
  assert.deepEqual(LOCAL_CARDS, ["B-02", "B-03", "B-04", "B-05"]);
  assert.deepEqual(Object.keys(SOUND_FILES), [
    "flush",
    "boss",
    "found",
    "tutorial",
  ]);
});

test("each tutorial picture sits on the shot the arc draws there", () => {
  assert.equal(storyOf(tutorial), "tutorial");
  for (const [shot, [sceneId, card]] of Object.entries(TUTORIAL_ART)) {
    const index = Number(shot) - 1;
    assert.equal(tutorial[index]?.sceneId, sceneId, `shot ${shot}`);
    assert.equal(shotArt(tutorial, index)[0], `/assets/images/${card}.png`);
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
const FILE = { decoded: true };
const node = () => ({
  buffer: null as unknown,
  gain: param(),
  frequency: param(),
  connect() {},
  start() {
    started[this.buffer === FILE ? "files" : "synth"] += 1;
  },
  stop() {},
});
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
  decodeAudioData = async () => FILE;
}

test("a missing sound is silent or synthesised, and a file plays when added", async () => {
  (window as unknown as Record<string, unknown>).AudioContext = FakeAudio;
  const real = globalThis.fetch;
  // The dev server's answer for a file that is not there.
  let reply = () =>
    new Response("<!doctype html>", {
      headers: { "content-type": "text/html" },
    });
  globalThis.fetch = (async () => reply()) as typeof fetch;
  try {
    setSound(true);
    for (const cue of ["flush", "boss", "found"] as const) playCue(cue);
    await settle();
    assert.deepEqual(started, { files: 0, synth: 0 });

    playTune("tutorial");
    await settle();
    assert.equal(started.files, 0);
    assert.ok(started.synth > 0, "the lobby tune stands in");
    playTune(null);

    reply = () =>
      new Response("sound", { headers: { "content-type": "audio/mpeg" } });
    started.synth = 0;
    playCue("flush");
    playTune("tutorial");
    await settle();
    assert.equal(started.files, 2);
    assert.equal(started.synth, 0);
  } finally {
    playTune(null);
    setSound(false);
    globalThis.fetch = real;
  }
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
