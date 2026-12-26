// D-229: the tutorial is told on the TV. Every phone shows one still line for
// all of it, whichever opening the host picked, and has nothing to tap but the
// menu. The words come from the arc itself, so a new line cannot bring the
// practice screens back.

import "./helpers/dom.js";

import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { join } from "node:path";
import test from "node:test";

import { createElement } from "react";
import type { Controls } from "../src/api/controls.js";
import { PhoneView } from "../src/screens/WaitingScreen.js";
import { DEFAULT_SETTINGS } from "../src/shell/settings.js";
import { mount, settle } from "./helpers/dom.js";
import {
  ME,
  fakeEngine,
  lobby,
  round,
  withFetch,
} from "./helpers/round-fixtures.js";

const dashboard = process.env.DASHBOARD_DIR ?? process.cwd();
const arc = JSON.parse(
  readFileSync(
    join(dashboard, "..", "nightcap", "agency-race-1a.arc.json"),
    "utf8",
  ),
);
const opening = arc.beats[0].phases[0];
const HOLD = 60_000;

for (const [name, raw] of [
  ["the practice case", opening.lines],
  ["the short opening", opening.alternate_opening_lines],
] as const) {
  test(`every phone stays still and empty through ${name}`, async () => {
    const lines = raw.map((line: { hints: object }) => ({
      ...line,
      hints: { ...line.hints, duration_ms: HOLD },
    }));
    const noop = async () => undefined;
    const controls = new Proxy({}, { get: () => noop }) as Controls;
    const seen = new Set<string>();
    await withFetch(fakeEngine(), async () => {
      for (let i = 0; i < lines.length; i += 1) {
        const feed = {
          lobby: lobby(),
          round: round({
            phase: "scene",
            beatName: "How to Play",
            lines,
            secondsLeft: ((lines.length - i) * HOLD) / 1000 - 1,
          }),
          unreachable: false,
          gone: false,
        };
        const phone = await mount(
          createElement(PhoneView, {
            sessionId: "game-uuid-1111",
            displayName: "Jordan",
            joinCode: "K7QP",
            joinUrl: "https://app.test/join?code=K7QP",
            feed,
            role: "host",
            participantId: ME,
            getToken: async () => "player-sign-in",
            controls,
            settings: DEFAULT_SETTINGS,
            onSettingsChange: () => undefined,
          }),
        );
        await settle();
        const body = phone.container.querySelector(".rd-tv-only");
        assert.equal(
          body?.textContent,
          "The tutorial is on the TV.",
          `line ${i + 1}`,
        );
        assert.equal(phone.container.querySelector("img"), null);
        assert.deepEqual(
          phone.buttons().map((b) => b.getAttribute("aria-label")),
          ["Pause", "Menu"],
          `line ${i + 1}`,
        );
        seen.add(phone.container.innerHTML);
        await phone.unmount();
      }
    });
    assert.equal(seen.size, 1, "nothing on the phone ever changes");
  });
}
