// AW-428: the TV's sound button says whether sound is on, and keeps the choice.

import { mount, settle } from "./helpers/dom.js";

import assert from "node:assert/strict";
import test from "node:test";

import { createElement } from "react";
import { setSound, soundIsOn } from "../src/tv/sfx.js";
import TvLayout from "../src/tv/TvLayout.js";

class FakeAudioContext {
  currentTime = 0;
  sampleRate = 8000;
  destination = {};
  createGain() {
    return {
      gain: {
        value: 1,
        setValueAtTime() {},
        linearRampToValueAtTime() {},
        exponentialRampToValueAtTime() {},
      },
      connect() {},
    };
  }
  resume() {
    return Promise.resolve();
  }
  decodeAudioData() {
    return Promise.reject(new Error("no audio in tests"));
  }
}
(window as unknown as { AudioContext: unknown }).AudioContext =
  FakeAudioContext;
(globalThis as { fetch: unknown }).fetch = async () =>
  new Response("", { status: 404 });

const screen = (lobby = false) =>
  createElement(TvLayout, { vesper: null, lobby, children: null });

// A new page load: sound starts off again, and only storage remembers.
function reload(): void {
  setSound(false);
}

function fresh(): void {
  window.localStorage.clear();
  reload();
}

const ASK = "Do you want sound? Your browser needs one tap first.";

test("the label states the current state", async () => {
  fresh();
  const page = await mount(screen());
  assert.ok(page.button("Sound: off"));
  await page.click("Sound: off");
  assert.equal(soundIsOn(), true);
  assert.ok(page.button("Sound: on"));
  await page.click("Sound: on");
  assert.equal(soundIsOn(), false);
  assert.ok(page.button("Sound: off"));
  await page.unmount();
  fresh();
});

test("a remembered choice survives a remount", async () => {
  fresh();
  const first = await mount(screen());
  await first.click("Sound: off");
  await first.unmount();

  reload();
  const again = await mount(screen());
  assert.ok(again.button("Sound: tap to turn on"));
  await again.click("Sound: tap to turn on");
  assert.equal(soundIsOn(), true);
  assert.ok(again.button("Sound: on"));

  await again.click("Sound: on");
  await again.unmount();
  reload();
  const off = await mount(screen());
  assert.ok(off.button("Sound: off"), "off is remembered too");
  await off.unmount();
  fresh();
});

test("remembered on waits for one tap before claiming sound is on", async () => {
  for (const tap of [
    () => new window.MouseEvent("click", { bubbles: true }),
    () => new window.KeyboardEvent("keydown", { key: "a", bubbles: true }),
  ]) {
    fresh();
    const first = await mount(screen());
    await first.click("Sound: off");
    await first.unmount();
    reload();

    const page = await mount(screen());
    await settle();
    assert.equal(soundIsOn(), false);
    assert.ok(!page.text().includes("Sound: on"));
    window.document.body.dispatchEvent(tap());
    await settle();
    assert.equal(soundIsOn(), true);
    assert.ok(page.button("Sound: on"));
    await page.unmount();
  }
  fresh();
});

test("the lobby asks once and not again after an answer", async () => {
  fresh();
  const elsewhere = await mount(screen());
  assert.ok(!elsewhere.text().includes(ASK), "only the lobby asks");
  await elsewhere.unmount();

  const lobby = await mount(screen(true));
  assert.ok(lobby.text().includes(ASK));
  await lobby.click("No sound");
  assert.ok(!lobby.text().includes(ASK));
  assert.equal(soundIsOn(), false);
  await lobby.unmount();

  reload();
  const again = await mount(screen(true));
  assert.ok(!again.text().includes(ASK));
  await again.unmount();

  fresh();
  const yes = await mount(screen(true));
  await yes.click("Turn sound on");
  assert.equal(soundIsOn(), true);
  assert.ok(!yes.text().includes(ASK));
  assert.ok(yes.button("Sound: on"));
  await yes.unmount();
  fresh();
});
