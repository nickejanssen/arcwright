// AW-410: each part of the phone is explained once per game, the map's one key
// covers every mark on it, and a shared find stays on the TV long enough to read.

import assert from "node:assert/strict";
import test from "node:test";

import { createElement } from "react";
import ThinkingTv from "../src/screens/round/ThinkingTv.js";
import SitePlan from "../src/screens/round/SitePlan.js";
import type { PlanPin } from "../src/screens/round/SitePlan.js";
import {
  advanceHeld,
  resumeHeld,
  startHeld,
} from "../src/screens/round/heldCards.js";
import type { SharedCard } from "../src/screens/round/heldCards.js";
import { dwellMs } from "../src/screens/round/pages.js";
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

const card = (seq: number): SharedCard => ({
  seq,
  participantId: "p1",
  subjectId: "s",
  subjectLabel: "A place",
  subjectName: null,
  number: 1,
  found: [{ label: `Thing ${seq}`, name: null, drawing: null }],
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

const seqs = (held: { slots: Array<{ seq: number }> }) =>
  held.slots.map((s) => s.seq).sort((a, b) => a - b);

test("a shared find is not replaced before it could be read", () => {
  const read = dwellMs("Thing 1".length);
  const start = startHeld([card(1), card(2)], 2, 0);
  const all = [card(1), card(2), card(3)];

  const early = advanceHeld(start, all, 2, 1000);
  assert.deepEqual(seqs(early.held), [1, 2]);
  assert.equal(early.waitMs, read - 1000);

  const later = advanceHeld(early.held, all, 2, read);
  assert.deepEqual(seqs(later.held), [2, 3]);
  assert.equal(later.waitMs, null);
});

test("a find still waiting its turn is not counted as shown", async () => {
  const thinking = (seqs: number[]) =>
    createElement(ThinkingTv, {
      sessionId: "g",
      lobby: lobby(),
      round: round({
        phase: "choices",
        plan: {
          places: [
            {
              subjectId: "s",
              number: 1,
              kind: "place",
              label: "A place",
              name: null,
              x: 50,
              y: 50,
              visitors: [],
            },
          ],
          cards: seqs.map(card),
          squirms: [],
        },
      }),
    });
  const tv = await mount(thinking([1, 2]));
  await tv.rerender(thinking([1, 2, 3]));
  assert.ok(!tv.text().includes("Thing 3"), "it waits");
  assert.ok(!tv.text().includes("more shown"));
  await tv.unmount();
});

test("a reaction costs a card only the time it was out of view", () => {
  // Two cards up, then a reaction at 3 s that lasts 7 s with a third waiting.
  const three = [card(1), card(2), card(3)];
  const first = resumeHeld(startHeld([card(1), card(2)], 2, 0), 3000, 10_000);
  // Card 2 stayed in view for 10 s, so the third goes up at once.
  const after = advanceHeld(first, three, 2, 10_000).held;
  assert.deepEqual(seqs(after), [1, 3]);

  // A second reaction: card 3 stays in view and has now been read.
  const second = resumeHeld(after, 12_000, 19_000);
  const four = [...three, card(4)];
  assert.deepEqual(
    seqs(advanceHeld(second, four, 2, 19_000).held),
    [1, 4],
    "card 1 has had 5 s in view and stays",
  );
});

test("the key explains the count the TV draws for a crowd", async () => {
  const names = ["Avery", "Blair", "Casey"];
  const tv = await mount(
    createElement(ThinkingTv, {
      sessionId: "g",
      lobby: lobby(),
      round: round({
        phase: "choices",
        players: names.map((name) => ({
          participantId: name,
          name,
          ready: false,
        })),
        plan: {
          places: [
            {
              subjectId: "s",
              number: 1,
              kind: "place",
              label: "A place",
              name: null,
              x: 50,
              y: 50,
              visitors: names,
            },
          ],
          cards: [],
          squirms: [],
        },
      }),
    }),
  );
  const marks = [...tv.container.querySelectorAll(".rd-pin-mark")].map(
    (m) => m.textContent,
  );
  await tv.unmount();
  assert.deepEqual(marks, ["A", "+2"]);
  const line = practiceManifest(["s"]).key.find((k) => k.icon === "visitor");
  assert.ok(line!.label.includes("+2"));
});

test("an empty side takes a new find at once", () => {
  const next = advanceHeld(startHeld([], 2, 0), [card(1)], 2, 10);
  assert.deepEqual(seqs(next.held), [1]);
});
