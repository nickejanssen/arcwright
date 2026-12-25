// AW-410: each part of the phone is explained once per game, the map's one key
// covers every mark on it, and a shared find stays on the TV long enough to read.

import assert from "node:assert/strict";
import test from "node:test";

import { createElement } from "react";
import ThinkingTv from "../src/screens/round/ThinkingTv.js";
import SitePlan from "../src/screens/round/SitePlan.js";
import type { PlanPin } from "../src/screens/round/SitePlan.js";
import FirstUseHelp from "../src/shell/FirstUseHelp.js";
import { copy } from "../src/shell/copy.js";
import { helpKey } from "../src/shell/helpSeen.js";
import { mount } from "./helpers/dom.js";
import { practiceManifest, withMap } from "./helpers/map-fixtures.js";
import { lobby, round } from "./helpers/round-fixtures.js";

const help = (gameKey: string) =>
  createElement(FirstUseHelp, {
    key: gameKey,
    gameKey,
    topics: ["sleuths", "map"],
  });

test("a part is explained once, one at a time, and again in a new game", async () => {
  const first = helpKey("game-a", "p1");
  const page = await mount(help(first));
  assert.ok(page.text().includes(copy.help.sleuths.text));
  assert.ok(!page.text().includes(copy.help.map.text), "one idea at a time");
  await page.click("Yes, boss");
  assert.ok(page.text().includes(copy.help.map.text));
  await page.click("Yes, boss");
  assert.equal(page.container.querySelector(".rd-help"), null);
  await page.unmount();

  const again = await mount(help(first));
  assert.equal(again.container.querySelector(".rd-help"), null);
  await again.unmount();

  const newRoom = await mount(help(helpKey("game-b", "p1")));
  assert.ok(newRoom.text().includes(copy.help.sleuths.text));
  await newRoom.unmount();
});

const pin = (id: string, extra: Partial<PlanPin>): PlanPin => ({
  id,
  number: 1,
  x: 50,
  y: 50,
  drawings: [],
  found: false,
  ...extra,
});

// Each mark a pin can draw, and the key line that explains it.
const EXPLAINS: Record<string, string> = {
  "rd-pin-painted": "painted",
  "rd-pin-found": "found",
  "rd-pin-badge": "found",
  "rd-pin-locked": "locked",
  "rd-pin-lock": "locked",
  "rd-pin-person": "person",
  "rd-pin-price": "price",
  "rd-pin-mark": "visitor",
};
// Layout, and the ring round the place a player has just tapped: nothing a
// player has to look up.
const STRUCTURE = [
  "rd-pin",
  "rd-pin-spot",
  "rd-pin-extras",
  "rd-pin-name",
  "rd-pin-glyph",
  "rd-pin-selected",
];

test("the map's key explains every mark a pin can draw, whatever the state", async () => {
  const pins = [
    pin("a", { found: true, drawings: ["key"], selected: true }),
    pin("b", { locked: true }),
    pin("c", { marks: ["A"], price: { kind: "price", cost: 2 } }),
    pin("p", {}),
  ];
  const manifest = practiceManifest(["a", "b", "c", "p"]);
  manifest.pins[0].icon = "painted";
  manifest.pins[3].kind = "person";
  const explained = async (shown: PlanPin[]) => {
    const page = await withMap(manifest, () =>
      mount(createElement(SitePlan, { pins: shown })),
    );
    const drawn = [...page.container.querySelectorAll("[class]")]
      .filter((el) => !el.closest(".sp-key"))
      .flatMap((el) => (el.getAttribute("class") ?? "").split(/\s+/))
      .filter((c) => c.startsWith("rd-pin") && !STRUCTURE.includes(c));
    await page.click("?");
    const key = [...page.container.querySelectorAll(".sp-key [data-icon]")].map(
      (row) => row.getAttribute("data-icon"),
    );
    await page.unmount();
    return { drawn: new Set(drawn), key };
  };
  const busy = await explained(pins);
  assert.ok(busy.drawn.size >= 6, "the states are on the map");
  for (const name of busy.drawn) {
    assert.ok(name in EXPLAINS, `${name} has no line in the key`);
    assert.ok(busy.key.includes(EXPLAINS[name]), EXPLAINS[name]);
  }
  const quiet = await explained([pin("a", {})]);
  assert.deepEqual(quiet.key, busy.key, "the key does not change with state");
});

test("the host reacts to server activity once per forty seconds and never carries a caption into the next entry", async () => {
  let now = 100_000;
  const originalNow = Date.now;
  Date.now = () => now;
  const first = { seq: 1, kind: "first_find" };
  const shared = { seq: 2, kind: "shared" };
  const retained = { seq: 4, kind: "retained" };
  const thinking = (
    entry: number,
    activity: Array<{ seq: number; kind: string }>,
  ) =>
    createElement(ThinkingTv, {
      sessionId: "reaction-fixture",
      lobby: lobby(),
      round: round({
        phase: "choices",
        phaseEntry: entry,
        secondsLeft: 200,
        plan: { places: [], cards: [], activity },
      }),
    });
  const tv = await mount(thinking(7, [first]));
  try {
    assert.ok(tv.text().includes("That's the first find of the round."));
    now += 39_999;
    await tv.rerender(thinking(7, [first, shared]));
    assert.ok(!tv.text().includes("Something new on the table."));
    now += 1;
    await tv.rerender(thinking(7, [first, shared]));
    assert.ok(tv.text().includes("Something new on the table."));
    await tv.rerender(thinking(8, []));
    assert.ok(!tv.text().includes("Something new on the table."));
    now += 40_000;
    await tv.rerender(thinking(8, [{ seq: 3, kind: "first_find" }]));
    assert.ok(tv.text().includes("Our first find."));
    assert.ok(!tv.text().includes("That's the first find of the round."));
    now += 40_000;
    await tv.rerender(thinking(8, [retained]));
    assert.ok(tv.text().includes("hasn't shared a thing"));
    await tv.rerender(thinking(8, [{ seq: 5, kind: "shared" }]));
    assert.ok(!tv.text().includes("hasn't shared a thing"));
    assert.ok(!tv.text().includes("One of you has shared."));
    now += 40_000;
    await tv.rerender(thinking(8, [{ seq: 5, kind: "shared" }]));
    assert.ok(tv.text().includes("One of you has shared."));
  } finally {
    Date.now = originalNow;
    await tv.unmount();
  }
});

test("the key explains the numbers the TV draws for the agents", async () => {
  const manifest = practiceManifest(["s"]);
  const page = await withMap(manifest, () =>
    mount(
      createElement(SitePlan, {
        pins: [
          {
            id: "s",
            number: 1,
            x: 50,
            y: 50,
            name: "A place",
            drawings: [],
            found: false,
          },
        ],
      }),
    ),
  );
  await page.click("?");
  assert.ok(page.text().includes(copy.map.key.agent));
  await page.unmount();
});
