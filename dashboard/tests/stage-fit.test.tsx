// Text on the TV's stage sizes itself (src/tv/stageFit.ts). The real-browser
// check in tv-zones.test.tsx proves the words fit; these prove the rule.

import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { join } from "node:path";
import test from "node:test";
import { fitStage } from "../src/tv/stageFit";

// A stand-in stage whose words are `tall` at full size, in a box of 100.
function stage(tall: number) {
  const set: Record<string, string> = {};
  const box = {
    clientHeight: 100,
    clientWidth: 100,
    scrollWidth: 100,
    get scrollHeight() {
      return Math.max(100, tall * Number(set["--tv-fit"]));
    },
    style: {
      setProperty: (name: string, value: string) => (set[name] = value),
    },
    querySelectorAll: () => [],
  };
  fitStage(box as unknown as HTMLElement);
  return set["--tv-fit"];
}

test("words that fit keep their full size, and longer ones come down only as far as they must", () => {
  assert.equal(stage(100), "1");
  assert.equal(stage(140), "0.7");
  // Never smaller than this: the stylesheet's floor has been reached.
  assert.equal(stage(10_000), "0.4");
});

test("no size on the stage can go below what a room can read", () => {
  const css = readFileSync(
    join(process.env.DASHBOARD_DIR ?? process.cwd(), "src", "index.css"),
    "utf8",
  );
  const sizes = /\.tv-stage \{\s*(--tv-text: 2\.5rem;[^}]*)\}/.exec(css);
  assert.ok(sizes, "the stage's text sizes");
  const scaled = sizes[1].match(/--tv-(name|lead|big|hero): [^;]+;/g) ?? [];
  assert.equal(scaled.length, 4);
  for (const size of scaled) assert.match(size, /max\(var\(--tv-text\), /);
});
