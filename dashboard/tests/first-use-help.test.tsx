// AW-410: each part of the phone is explained once per game, the plan's key
// covers every mark on it, and a shared find stays on the TV long enough to read.

import assert from "node:assert/strict";
import test from "node:test";

import { createElement } from "react";
import ThinkingTv from "../src/screens/round/ThinkingTv.js";
import SitePlan, { PlanKey, symbolsIn } from "../src/screens/round/SitePlan.js";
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

// Each class a shape can draw, and the key line that explains it.
const EXPLAINS: Record<string, string> = {
  "rd-pin-num": "number",
  "rd-pin-found": "found",
  "rd-pin-badge": "picture",
  "rd-pin-locked": "locked",
  "rd-pin-lock": "locked",
  "rd-pin-selected": "selected",
  "rd-pin-mark": "letter",
};
// Layout only: nothing a player has to read.
const STRUCTURE = [
  "rd-pin",
  "rd-pin-spot",
  "rd-pin-top",
  "rd-pin-extras",
  "rd-pin-name",
];

test("the key explains every mark a shape can draw", async () => {
  const pins = [
    pin("a", { found: true, drawings: ["key"], selected: true }),
    pin("b", { locked: true }),
    pin("c", { marks: ["A"] }),
  ];
  const plan = await mount(createElement(SitePlan, { pins }));
  const drawn = new Set(
    [...plan.container.querySelectorAll("[class]")].flatMap((el) =>
      (el.getAttribute("class") ?? "")
        .split(/\s+/)
        .filter((c) => c.startsWith("rd-pin")),
    ),
  );
  await plan.unmount();

  const key = await mount(createElement(PlanKey, { pins }));
  const explained = [...key.container.querySelectorAll("[data-symbol]")].map(
    (row) => row.getAttribute("data-symbol"),
  );
  await key.unmount();
  for (const name of drawn) {
    if (STRUCTURE.includes(name)) continue;
    assert.ok(name in EXPLAINS, `${name} has no line in the key`);
    assert.ok(explained.includes(EXPLAINS[name]), EXPLAINS[name]);
  }
  assert.deepEqual(explained.sort(), Object.keys(copy.map.key).sort());
});

test("the key leaves out marks the plan is not showing", () => {
  assert.deepEqual(symbolsIn([pin("a", {})]), ["number", "letter"]);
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
  assert.ok(copy.map.key.letter.includes("+2"));
});

test("an empty side takes a new find at once", () => {
  const next = advanceHeld(startHeld([], 2, 0), [card(1)], 2, 10);
  assert.deepEqual(seqs(next.held), [1]);
});
