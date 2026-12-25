// AW-462 N2: the TV gives the room something new to look at while people play.
// A pretend five-minute search and a pretend four-minute Last Call are played in
// headless Chrome by the real screens, over the practice map, and watched four
// times a second.

import "./helpers/dom.js";

import assert from "node:assert/strict";
import { describe, test } from "node:test";
import { drawPage, findBrowser } from "./helpers/map-page.js";

interface Watched {
  longestStill: number;
  changes: number;
  beats: Array<{ kind: string; ms: number }>;
  crowded: number;
  tiny: string[];
  moved: number;
  agents: string[];
}

// Two browsers at a time: each plays minutes of the game.
describe("the living map", { concurrency: 2 }, () => {
  for (const [mode, what] of [
    ["search", "a busy search"],
    ["quiet", "a search where nobody does a thing"],
    ["lastcall", "Last Call"],
    ["search-still", "a busy search with motion turned off"],
    ["lastcall-still", "Last Call with motion turned off"],
  ] as const) {
    test(`in a real browser, the TV is never the same for over 30 seconds in ${what}`, async (t) => {
      const browser = findBrowser();
      if (!browser) {
        assert.ok(!process.env.CI, "CI must have a Chrome to measure with");
        t.skip("no Chrome or Chromium here; set CHROME_PATH to run this");
        return;
      }
      const seen = await drawPage<Watched>(
        browser,
        "living-tv",
        mode,
        1920,
        1080,
      );
      assert.ok(
        seen.longestStill <= 30_000,
        `unchanged for ${seen.longestStill / 1000} s`,
      );
      assert.ok(seen.beats.length > 2, "several things were shown");
      assert.ok(seen.crowded <= 1, "one beat at a time");
      for (const beat of seen.beats)
        assert.ok(beat.ms >= 2_750, `${beat.kind} was up ${beat.ms} ms`);
      assert.deepEqual(seen.tiny, [], "no words under 40 px");
      assert.deepEqual(seen.agents, ["1", "2", "3", "4"]);
      if (mode.endsWith("-still")) assert.equal(seen.moved, 0, "nothing moves");
      else assert.ok(seen.moved > 0, "something moves");
    });
  }
});
