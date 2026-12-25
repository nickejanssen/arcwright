// AW-462 N2: what the TV's living map shows, one thing at a time, and which
// lamps are lit in Last Call. living-tv.test.tsx plays whole phases in a real
// browser; these pin the rules underneath.

import { mount } from "./helpers/dom.js";

import assert from "node:assert/strict";
import test from "node:test";
import { act, createElement } from "react";
import type { RoundState } from "../src/api/round.js";
import {
  FINAL_SECONDS,
  lampsAt,
  lastLamp,
} from "../src/screens/endgame/lightsOut.js";
import {
  REST_MS,
  allPlayed,
  holdMs,
  houseBeat,
  nextEvent,
  played,
} from "../src/screens/round/beats.js";
import type { Beat, Turns } from "../src/screens/round/beats.js";
import { standing } from "../src/screens/round/MapLife.js";
import ThinkingTv from "../src/screens/round/ThinkingTv.js";
import LastCallTv from "../src/screens/endgame/LastCallTv.js";
import { copy } from "../src/shell/copy.js";
import { withMap } from "./helpers/map-fixtures.js";
import { lobby, round } from "./helpers/round-fixtures.js";

type Plan = NonNullable<RoundState["plan"]>;

const PLACES = ["hall", "attic", "shed", "pier"];
const PLAYERS = ["Avery", "Blair", "Casey", "Drew"].map((name, i) => ({
  participantId: `p${i}`,
  name,
  ready: false,
  locked: false,
  budget: 3,
  wins: 0,
}));

function plan(over: Partial<Plan> = {}, places = PLACES): Plan {
  return {
    places: places.map((id, i) => ({
      subjectId: id,
      number: i + 1,
      kind: "place",
      label: `The ${id}`,
      name: null,
      x: 50,
      y: 50,
      visitors: [],
      searched: false,
    })),
    cards: [],
    squirms: [],
    whereabouts: [],
    ...over,
  };
}
const move = (seq: number, who: number, subjectId: string) => ({
  seq,
  participantId: `p${who}`,
  subjectId,
});
const card = (seq: number, label = `Thing ${seq}`) => ({
  seq,
  participantId: "p0",
  subjectId: "hall",
  subjectLabel: "The hall",
  subjectName: null,
  number: 1,
  found: [{ label, name: null, drawing: null }],
});
const squirm = (seq: number) => ({
  seq,
  participantId: "p1",
  subjectId: "butler",
  subjectLabel: "The Butler",
  subjectName: null,
});

test("every kind of beat stays up for at least three seconds", () => {
  const beats: Beat[] = [
    { kind: "moves", moves: [move(1, 0, "hall")] },
    { kind: "moves", moves: [0, 1, 2, 3].map((i) => move(i + 1, i, "hall")) },
    { kind: "squirm", squirm: squirm(1) },
    { kind: "shared", card: card(1, "x") },
    { kind: "quiet", place: plan().places[0] },
  ];
  for (const beat of beats) assert.ok(holdMs(beat) >= 3000, beat.kind);
});

test("everything that happens has its turn once, and none crowds out another", () => {
  const busy = plan({
    whereabouts: [0, 1, 2, 3].map((i) => move(i + 1, i, "hall")),
    cards: [card(1), card(2)],
    squirms: [squirm(1)],
  });
  let done = { moves: 0, cards: 0, squirms: 0 };
  let last: Beat["kind"] | null = null;
  const order: string[] = [];
  for (;;) {
    const beat = nextEvent(busy, done, last);
    if (!beat) break;
    order.push(beat.kind);
    done = played(done, beat);
    last = beat.kind;
  }
  assert.deepEqual(order, ["moves", "shared", "squirm", "shared"]);
  assert.deepEqual(done, allPlayed(busy));
});

test("with nothing going on the house takes turns, and only what is true", () => {
  const quiet = plan({
    places: plan().places.map((p, i) => ({ ...p, searched: i > 1 })),
    whereabouts: [move(1, 0, "shed")],
    cards: [card(1)],
  });
  let turns: Turns = [0, 0, 0];
  const seen: string[] = [];
  for (let i = 0; i < 6; i += 1) {
    const next = houseBeat(quiet, turns)!;
    turns = next.turns;
    seen.push(
      next.beat.kind === "quiet" ? next.beat.place.subjectId : next.beat.kind,
    );
  }
  assert.deepEqual(seen, [
    "hall",
    "shared",
    "moves",
    "attic",
    "shared",
    "moves",
  ]);
  assert.equal(houseBeat(plan({}, []), [0, 0, 0]), null);
});

const thinking = (state: Plan, over: Partial<RoundState> = {}) =>
  createElement(ThinkingTv, {
    sessionId: "beats",
    lobby: lobby(),
    round: round({
      phase: "choices",
      phaseEntry: 5,
      secondsLeft: 200,
      players: PLAYERS,
      plan: state,
      ...over,
    }),
  });

test("one beat at a time, in the room's order; a TV that reloads replays nothing", async (t) => {
  t.mock.timers.enable({ apis: ["setTimeout", "Date"], now: 1_000_000 });
  const pass = (ms: number) => act(async () => t.mock.timers.tick(ms));
  const before = plan({ whereabouts: [move(1, 0, "hall")] });
  await withMap(PLACES, async () => {
    const page = await mount(thinking(before));
    const beat = () => page.container.querySelector(".tv-beat");
    assert.equal(beat(), null, "what was already there is not shown again");

    const now = plan({
      whereabouts: [move(1, 0, "hall"), move(2, 1, "attic")],
      cards: [card(1)],
    });
    await page.rerender(thinking(now));
    assert.equal(
      beat()?.textContent?.replace(/\s+/g, " ").trim(),
      `2 ${copy.round.tvSearched("Blair")} The attic`,
    );
    await pass(2900);
    assert.equal(beat()?.getAttribute("data-beat"), "moves");
    assert.ok(!page.text().includes("Thing 1"), "the find waits its turn");
    await pass(2200);
    assert.equal(beat()?.getAttribute("data-beat"), "shared");
    assert.ok(page.text().includes("Thing 1"));
    await pass(8100);
    assert.equal(beat(), null);
    assert.ok(page.text().includes("Thing 1"), "then it is on the table");
    await pass(REST_MS + 100);
    assert.equal(beat()?.getAttribute("data-beat"), "quiet");
    assert.ok(page.text().includes(copy.round.tvUnsearched));

    // A new round starts clean.
    await page.rerender(thinking(now, { phaseEntry: 9 }));
    assert.equal(beat(), null);
    await page.unmount();
  });
  t.mock.timers.reset();
});

test("a visit off the map changes nothing beside or on the map", async (t) => {
  t.mock.timers.enable({ apis: ["setTimeout", "Date"], now: 1_000_000 });
  await withMap(PLACES, async () => {
    const stage = (page: { container: HTMLElement }) =>
      page.container.querySelector('[data-zone="stage"]')!.innerHTML;
    const state = plan({
      whereabouts: [move(1, 0, "hall")],
      visitRevision: 1,
    });
    const page = await mount(thinking(state));
    const before = stage(page);
    await page.rerender(
      thinking(
        { ...state, visitRevision: 2 },
        // The ledger's count is public already; it is not on the stage.
        { players: PLAYERS.map((p, i) => ({ ...p, budget: i ? 3 : 1 })) },
      ),
    );
    assert.equal(stage(page), before);
    await page.unmount();
  });
  t.mock.timers.reset();
});

test("the last sleuth is said only with a move the room can see", async (t) => {
  t.mock.timers.enable({ apis: ["setTimeout", "Date"], now: 1_000_000 });
  await withMap(PLACES, async () => {
    const last = { players: PLAYERS.map((p) => ({ ...p, budget: 1 })) };
    const page = await mount(thinking(plan(), last));
    assert.ok(!page.text().includes(copy.round.left(1)));
    await page.rerender(
      thinking(plan({ whereabouts: [move(1, 2, "pier")] }), last),
    );
    assert.ok(page.text().includes(copy.round.left(1)));
    await page.unmount();
  });
  t.mock.timers.reset();
});

test("in Last Call a lamp changes at least every 30 seconds, whatever the map's size", () => {
  for (let count = 2; count <= 10; count += 1) {
    const ids = Array.from({ length: count }, (_, i) => `s${i}`);
    const state = plan({ whereabouts: [move(1, 0, "s1")] }, ids);
    const at = (left: number) => JSON.stringify([...lampsAt(state, left)]);
    let since = 240;
    for (let left = 239; left >= FINAL_SECONDS; left -= 1) {
      if (at(left) === at(left + 1)) continue;
      assert.ok(since - left <= 30, `${count} places: ${since - left} s`);
      since = left;
    }
    assert.equal(since, FINAL_SECONDS, "the last change starts the final part");
    const lit = [...lampsAt(state, FINAL_SECONDS)].filter(([, l]) => l > 0);
    assert.deepEqual(lit, [["s1", 1]], `${count} places end with one lamp`);
    const start = [...lampsAt(state, 240).values()];
    assert.ok(
      start.every((l) => l === 1),
      "all lit at the start",
    );
  }
});

test("the last lamp is where the most agents are, and empty rooms go dark first", () => {
  const state = plan({
    whereabouts: [move(1, 0, "shed"), move(2, 1, "pier"), move(3, 2, "pier")],
  });
  assert.equal(lastLamp(state).subjectId, "pier");
  const wentAt = (id: string) => {
    for (let left = 240; left >= 0; left -= 1)
      if (lampsAt(state, left).get(id) === 0) return left;
    return -1;
  };
  assert.ok(wentAt("hall") > wentAt("shed"));
  assert.ok(wentAt("attic") > wentAt("shed"));
  assert.equal(wentAt("pier"), -1);
});

const lastCall = (locked: boolean[], left = 100) =>
  createElement(LastCallTv, {
    sessionId: "beats",
    lobby: lobby(),
    round: round({
      phase: "commit",
      secondsLeft: left,
      players: PLAYERS.map((p, i) => ({ ...p, locked: locked[i] })),
      plan: plan({ whereabouts: [move(1, 0, "hall")] }),
    }),
  });

test("reports sealed together are stamped one after another, three seconds each", async (t) => {
  t.mock.timers.enable({ apis: ["setTimeout", "Date"], now: 1_000_000 });
  const pass = (ms: number) => act(async () => t.mock.timers.tick(ms));
  await withMap(PLACES, async () => {
    const page = await mount(lastCall([true, false, false, false]));
    const sealed = () =>
      page.container.querySelectorAll(".tv-seal[data-sealed]").length;
    const landing = () =>
      page.container.querySelector(".tv-seal[data-landing] .tv-seal-name")
        ?.textContent;
    assert.equal(sealed(), 1);
    assert.equal(landing(), undefined, "already sealed when the TV opened");
    await page.rerender(lastCall([true, true, true, false]));
    assert.equal(landing(), "Blair");
    assert.equal(sealed(), 2);
    await pass(2900);
    assert.equal(landing(), "Blair");
    await pass(200);
    assert.equal(landing(), "Casey");
    assert.equal(sealed(), 3);
    await pass(3100);
    assert.equal(landing(), undefined);
    await page.unmount();
  });
  t.mock.timers.reset();
});

test("no agent covers another or a pin, however close two busy places are", () => {
  const near = [
    { x: 60, y: 40 },
    { x: 76, y: 46 },
  ];
  // Every way four agents can stand at two neighbouring places.
  for (let way = 0; way < 16; way += 1) {
    const spots = standing(
      [0, 1, 2, 3].map((i) => ({ seat: i + 1, at: near[(way >> i) & 1] })),
      near,
      178,
    ) as Array<{ x: number; y: number }>;
    spots.forEach((a, i) => {
      for (const b of spots.slice(i + 1))
        assert.ok(Math.hypot(a.x - b.x, a.y - b.y) > 10.4, `way ${way}`);
    });
  }
});

test("in a new round with new places, no move is told without the place it went to", async (t) => {
  t.mock.timers.enable({ apis: ["setTimeout", "Date"], now: 1_000_000 });
  const pass = (ms: number) => act(async () => t.mock.timers.tick(ms));
  // The painted map holds the whole house; each round's plan marks part of it.
  const first = ["hall", "attic"];
  const second = ["shed", "pier", "porter"];
  const round2 = (whereabouts: Plan["whereabouts"]) => {
    const state = plan({ whereabouts, squirms: [squirm(1)] }, second);
    state.places[2].kind = "person";
    return state;
  };
  await withMap([...first, ...second], async () => {
    const page = await mount(thinking(plan({}, first)));
    const agents = () =>
      [...page.container.querySelectorAll<HTMLElement>(".sp-agent")].map(
        (agent) => [agent.style.left, agent.style.top].join(),
      );
    const named = () => {
      const beat = page.container.querySelector(".tv-beat");
      for (const move of beat?.querySelectorAll(".tv-move") ?? [])
        assert.ok(
          move.querySelector(".tv-move-place")?.textContent?.trim(),
          `"${move.textContent}" names no place`,
        );
      return beat?.getAttribute("data-beat") ?? null;
    };
    const old = [0, 1, 2, 3].map((i) => move(i + 1, i, first[i % 2]));
    await page.rerender(thinking(plan({ whereabouts: old }, first)));
    assert.equal(named(), "moves");
    await pass(9000);
    const stood = agents();
    assert.equal(new Set(stood).size, 4);

    // Round 2: everybody still stands where they last were, none of it marked.
    const next = { phaseEntry: 9 };
    await page.rerender(thinking(round2(old), next));
    assert.deepEqual(agents(), stood, "the agents stay where they were");
    const seen = new Set<string | null>();
    for (let s = 0; s < 120; s += 1) {
      seen.add(named());
      await pass(1000);
    }
    assert.ok(seen.has("quiet"), "the house still has something to say");
    assert.ok(!seen.has("moves"), "and nobody to place on this map");

    // One goes to a place this round marks, then one questions a person.
    const now = [...old.slice(1), move(5, 0, "pier")];
    await page.rerender(thinking(round2(now), next));
    await pass(9000);
    const later = [...now.slice(1), move(6, 1, "porter")];
    await page.rerender(thinking(round2(later), next));
    const told = new Set<string>();
    for (let s = 0; s < 120; s += 1) {
      if (named() === "moves")
        told.add(
          page.container
            .querySelector(".tv-beat")!
            .textContent!.replace(/\s+/g, " ")
            .trim(),
        );
      await pass(1000);
    }
    assert.deepEqual([...told].sort(), [
      `1 ${copy.round.tvSearched("Avery")} The pier`,
      `2 ${copy.round.tvQuestioned("Blair")} The porter`,
    ]);
    await page.unmount();
  });
  t.mock.timers.reset();
});

test("a search anywhere this round's map does not mark is not told as news", () => {
  const state = plan({
    whereabouts: [move(1, 0, "elsewhere"), move(2, 1, "hall")],
  });
  const none = { moves: 0, cards: 0, squirms: 0 };
  assert.deepEqual(nextEvent(state, none, null), {
    kind: "moves",
    moves: [move(2, 1, "hall")],
  });
  assert.equal(
    nextEvent(plan({ whereabouts: [move(1, 0, "elsewhere")] }), none, null),
    null,
  );
});

const clocks = (page: { container: HTMLElement }) => [
  page.container.querySelectorAll(".tv-clock").length,
  page.container.querySelectorAll(".sp-last-clock").length,
];

test("Last Call always shows exactly one clock, with a map or without", async () => {
  const open = [false, false, false, false];
  const all = [true, true, true, true];
  await withMap(PLACES, async () => {
    const page = await mount(lastCall(open, 31));
    assert.deepEqual(clocks(page), [1, 0]);
    await page.rerender(lastCall(open, 20));
    assert.deepEqual(clocks(page), [0, 1], "the large clock takes over");
    // The picture turns out not to load.
    await act(async () => {
      page.container
        .querySelector(".sp-image")!
        .dispatchEvent(new window.Event("error"));
    });
    assert.ok(page.container.querySelector('[data-map="list"]'));
    assert.deepEqual(clocks(page), [1, 0], "a picture that fails to load");
    await page.unmount();

    const sealed = await mount(lastCall(all, 20));
    assert.deepEqual(clocks(sealed), [1, 0], "every report sealed");
    await sealed.unmount();
  });
  await withMap(null, async () => {
    const page = await mount(lastCall(open, 20));
    assert.ok(page.container.querySelector('[data-map="list"]'));
    assert.deepEqual(clocks(page), [1, 0], "no map at all");
    await page.unmount();
  });
});
