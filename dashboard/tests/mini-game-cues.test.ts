// The sounds of a mini-game's moments: a screen asks for a cue by name, the TV
// plays it, and a muted phone stays quiet.

import { prefersReducedMotion } from "../src/mini-game-kit/dom.js";
import assert from "node:assert/strict";
import test from "node:test";
import { Window } from "happy-dom";

import {
  phoneFx,
  showStandings,
  STANDING_STEP_MS,
} from "../src/mini-game-kit/index.js";
import { playCue, setSound } from "../src/tv/sfx.js";

function page() {
  const window = new Window();
  const root = window.document.createElement("div") as unknown as HTMLElement;
  window.document.body.append(root as never);
  const cues: string[] = [];
  root.addEventListener("mini-game-cue", (event) =>
    cues.push((event as CustomEvent<string>).detail),
  );
  return { window, root, cues };
}

const names: Record<string, string> = { a: "Ada", b: "Ben" };

for (const [standing, nobody, cue] of [
  [[["a"], ["b"]], false, "winner"],
  [[["a", "b"]], true, "wrong"],
] as const) {
  test(`the result lands with the ${cue} cue, once`, async () => {
    const { window, root, cues } = page();
    const timers: ReturnType<typeof setTimeout>[] = [];
    const show = (elapsedMs: number) => {
      root.replaceChildren();
      showStandings(root, {
        standing: standing.map((tier) => [...tier]),
        name: (id) => names[id]!,
        headline: nobody ? "Nobody." : "Winner: Ada",
        nobody,
        elapsedMs,
        timers,
      });
    };
    show(0);
    const line = () => root.querySelector<HTMLElement>(".mgk-winner")!;
    assert.equal(line().hidden, true, "the standing counts up first");
    assert.deepEqual(cues, []);
    await new Promise((done) =>
      setTimeout(done, STANDING_STEP_MS * standing.length + 100),
    );
    assert.equal(line().hidden, false);
    assert.deepEqual(cues, [cue]);
    // A later redraw of the same result says nothing again.
    show(60_000);
    assert.deepEqual(cues, [cue]);
    await window.happyDOM.close();
  });
}

test("a phone clicks and buzzes until its player mutes it", async () => {
  const window = new Window();
  const buzzes: unknown[] = [];
  Object.defineProperty(window.navigator, "vibrate", {
    value: (pattern: unknown) => buzzes.push(pattern),
    configurable: true,
  });
  const fx = phoneFx(window as never);
  fx.tap();
  fx.right();
  fx.wrong();
  assert.equal(buzzes.length, 3);
  const root = window.document.createElement("div") as unknown as HTMLElement;
  const mute = fx.muteButton(root);
  mute.click();
  assert.equal(mute.getAttribute("aria-label"), "Sound off");
  assert.ok(mute.querySelector("svg"), "it is drawn as an icon");
  fx.tap();
  fx.wrong();
  assert.equal(buzzes.length, 3);
  await window.happyDOM.close();
});

test("every mini-game moment sounds without a file, and a file replaces it", async () => {
  const started = { files: 0, synth: 0 };
  const node = () => {
    const level = {
      value: 1,
      setValueAtTime() {},
      linearRampToValueAtTime() {},
      exponentialRampToValueAtTime() {},
    };
    return {
      gain: level,
      frequency: level,
      buffer: null as unknown,
      connect() {},
      stop() {},
      start() {
        if (this.buffer && "file" in (this.buffer as object))
          started.files += 1;
        else started.synth += 1;
      },
    };
  };
  class FakeAudio {
    currentTime = 0;
    sampleRate = 100;
    destination = {};
    createGain = node;
    createOscillator = node;
    createBiquadFilter = node;
    createBufferSource = node;
    createBuffer = (_: number, count: number) => ({
      getChannelData: () => new Float32Array(count),
    });
    decodeAudioData = async () => ({ file: true, duration: 1 });
    resume = async () => {};
  }
  const globals = globalThis as unknown as Record<string, unknown>;
  const realWindow = globals.window;
  const realFetch = globalThis.fetch;
  globals.window = { AudioContext: FakeAudio };
  const serve = (type: string) =>
    (globalThis.fetch = (async () =>
      new Response("x", {
        headers: { "content-type": type },
      })) as typeof fetch);
  const settle = () => new Promise((done) => setTimeout(done, 20));
  const moments = [
    "tick",
    "question",
    "lock",
    "right",
    "wrong",
    "urgent",
    "reveal",
    "winner",
    "go",
    "time-up",
  ] as const;
  try {
    serve("text/html");
    setSound(true);
    await settle();
    for (const cue of moments) {
      started.synth = 0;
      playCue(cue);
      assert.ok(started.synth > 0, `${cue} is synthesised`);
    }
    serve("audio/mpeg");
    setSound(false);
    setSound(true);
    await settle();
    for (const cue of moments) {
      started.synth = 0;
      started.files = 0;
      playCue(cue);
      assert.deepEqual(
        started,
        { files: 1, synth: 0 },
        `${cue} plays its file`,
      );
    }
  } finally {
    setSound(false);
    globals.window = realWindow;
    globalThis.fetch = realFetch;
  }
});

test("the app's own Reduce motion setting stills a game, OS motion or not", () => {
  const view = (set: string) =>
    ({
      matchMedia: () => ({ matches: false }),
      document: { documentElement: { getAttribute: () => set } },
    }) as unknown as Window;
  assert.equal(prefersReducedMotion(view("always")), true);
  assert.equal(prefersReducedMotion(view("system")), false);
});
