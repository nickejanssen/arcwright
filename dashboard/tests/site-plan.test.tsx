// AW-399 M2: sleuthing by tapping the site plan on the phone, each finding
// pinned as found with its small drawing, "Show everyone" on the phone, and the
// shared plan on the TV. The TV's plan holds only what the room view says:
// pins, who found something, and what players chose to show. Where the pins
// sit is the map's manifest's business (L1b); map-plate.test.tsx holds that.

import assert from "node:assert/strict";
import test from "node:test";

import { act, createElement } from "react";
import { TvView } from "../src/screens/DisplayScreen.js";
import InvestigatePhone from "../src/screens/round/InvestigatePhone.js";
import { groupPlaces } from "../src/screens/round/planNumbers.js";
import { finishUndo, mount as mountBare } from "./helpers/dom.js";
import { withMap } from "./helpers/map-fixtures.js";
import {
  ITEMS,
  ME,
  fakeEngine,
  lobby,
  round,
  withFetch,
} from "./helpers/round-fixtures.js";
import type { FixtureItem } from "./helpers/round-fixtures.js";

// Every screen here has a map that pins these invented subjects.
const SUBJECTS = [
  "subj_internal_A",
  "subj_internal_B",
  "subj_internal_L",
  "subj_internal_C",
  "subj_internal_P",
  "hall",
  "boiler",
  "cellar",
  "a",
  "b",
];
const mount: typeof mountBare = (element) =>
  withMap(SUBJECTS, () => mountBare(element));

const PIT_TEXT = "SECRET-PIT-TEXT the sluice was open all night.";
const HALL_TEXT = "SECRET-HALL-TEXT the ledger was torn.";

const PLAN_ITEMS: FixtureItem[] = [
  {
    opportunity_id: "opp_internal_1",
    subject_id: "subj_internal_A",
    subject_kind: "place",
    subject_label: "The Boiler House",
    subject_name: "Boiler",
    label: "Climb the stairs",
    cost: 1,
    taken: false,
    content: PIT_TEXT,
    gives: ["concept_internal_1"],
    plan: { x: 70, y: 40, number: 2 },
    found: [
      {
        concept_id: "concept_internal_1",
        label: "A brass key with a green ribbon, found behind the door",
        name: "Brass key",
        drawing: "key",
      },
    ],
  },
  {
    opportunity_id: "opp_internal_2",
    subject_id: "subj_internal_A",
    subject_kind: "place",
    subject_label: "The Boiler House",
    subject_name: "Boiler",
    label: "Check the dials",
    cost: 1,
    taken: false,
    content: "The dials are all at zero.",
    gives: ["concept_internal_2"],
    plan: { x: 70, y: 40, number: 2 },
    found: [],
  },
  {
    opportunity_id: "opp_internal_3",
    subject_id: "subj_internal_B",
    subject_kind: "place",
    subject_label: "The Hall",
    subject_name: "Hall",
    label: "Search the desk",
    cost: 0,
    taken: false,
    content: HALL_TEXT,
    gives: ["concept_internal_3"],
    plan: { x: 20, y: 60, number: 1 },
    found: [
      {
        concept_id: "concept_internal_3",
        label: "A torn page",
        drawing: "ledger",
      },
    ],
  },
  {
    opportunity_id: "opp_internal_4",
    subject_id: "subj_internal_C",
    subject_kind: "record",
    subject_label: "The Night Clerk's brief",
    label: "Read the Night Clerk's brief",
    cost: 1,
    taken: false,
    content: "A brief.",
    gives: [],
  },
  {
    opportunity_id: "opp_internal_1b",
    subject_id: "subj_internal_P",
    subject_kind: "person",
    subject_label: "The Butler",
    label: "Speak to the Butler",
    cost: 1,
    taken: false,
    content: "He coughs.",
    gives: [],
    found: [
      { concept_id: "concept_internal_2", label: "A cough", drawing: null },
    ],
  },
];

const LOCKED = {
  subject_id: "subj_internal_L",
  subject_kind: "place",
  subject_label: "The Locked Vault",
  subject_name: "Vault",
  plan_x: 45,
  plan_y: 20,
  plan_number: 3,
};

function nameOf(pin: Element): string | null {
  return pin.querySelector(".rd-pin-name")!.textContent;
}

function screen(secondsLeft = 102) {
  return createElement(InvestigatePhone, {
    sessionId: "game-uuid-1111",
    lobby: lobby(),
    round: round({ phase: "choices", secondsLeft }),
    seat: { participantId: ME, displayName: "Jordan" },
    getToken: async () => "player-sign-in",
  });
}

test("items about one place gather under one pin, in the order given", () => {
  const groups = groupPlaces([
    { subjectId: "b", label: "B", x: 70, y: 40, number: 2 },
    { subjectId: "a", label: "A", x: 20, y: 60, number: 1 },
    { subjectId: "b", label: "B", x: 70, y: 40, number: 2 },
  ]);
  assert.deepEqual(
    groups.map((p) => [p.subjectId, p.number, p.items.length]),
    [
      ["b", 2, 2],
      ["a", 1, 1],
    ],
  );
});

test("a phone shows the plan with a pin for each place, and every option names its cost", async () => {
  const engine = fakeEngine({ budget: 3, items: PLAN_ITEMS });
  await withFetch(engine, async () => {
    const page = await mount(screen());
    const pins = [...page.container.querySelectorAll(".rd-pin")];
    assert.equal(pins.length, 2, "only authored positions are on the plan");
    assert.deepEqual(
      pins.map((p) => p.textContent).filter((n) => n !== null).length,
      2,
    );
    assert.deepEqual(pins.map(nameOf).sort(), ["Boiler", "Hall"]);
    for (const pin of pins) {
      assert.ok(pin.querySelector(".rd-pin-price"), "the price is on the pin");
    }
    assert.ok(page.container.querySelector(".rd-map"));
    const labels = pins.map((p) => p.getAttribute("aria-label") ?? "");
    assert.ok(labels.includes("The Hall"));
    assert.ok(labels.includes("The Boiler House"));

    // Opening a place is free; its options show their price.
    await page.clickContaining("Boiler");
    const text = page.text();
    assert.ok(text.includes("Climb the stairs"));
    assert.ok(text.includes("costs 1 sleuth"));
    assert.ok(text.includes("Check the dials"));
    assert.equal(engine.calls.filter((c) => c.method === "POST").length, 0);
    await page.unmount();
  });
});

test("every paid search is reachable from its visible map, person, object or Brief control", async () => {
  const unplacedObject: FixtureItem = {
    opportunity_id: "object-search",
    subject_id: "subj_internal_object",
    subject_kind: "object",
    subject_label: "A parcel",
    label: "Inspect the parcel",
    cost: 1,
    taken: false,
    content: "A ribbon is tied around it.",
    gives: [],
  };
  const engine = fakeEngine({ items: [...PLAN_ITEMS, unplacedObject] });
  await withFetch(engine, async () => {
    const page = await mount(screen());
    const folds = [...page.container.querySelectorAll("details.rd-fold")];
    assert.equal(folds.length, 0);
    try {
      const visible = (label: string) =>
        page
          .buttons()
          .some(
            (button) =>
              button.textContent?.includes(label) &&
              !button.disabled &&
              !button.closest("details:not([open])"),
          );
      assert.ok(visible("Speak to the Butler"));
      assert.ok(visible("Inspect the parcel"));
      await page.clickContaining("Boiler");
      assert.ok(visible("Climb the stairs"));
      assert.ok(visible("Check the dials"));
      assert.ok(!visible("Read the Night Clerk's brief"));
      await page.click("Brief");
      assert.ok(visible("Read the Night Clerk's brief"));
      await page.clickContaining("Read the Night Clerk's brief");
      assert.ok(page.text().includes("Sleuthing…"));
      await finishUndo();
      assert.ok(page.text().includes("A brief."));
      assert.equal(engine.effects.length, 1);
      assert.equal(page.container.querySelector(".rd-help"), null);
    } finally {
      await page.unmount();
    }
  });
});

test("an expired record tap shows the deadline status on Brief without a purchase", async () => {
  const engine = fakeEngine({ items: PLAN_ITEMS });
  await withFetch(engine, async () => {
    const page = await mount(screen(0));
    try {
      await page.click("Brief");
      await page.clickContaining("Read the Night Clerk's brief");
      assert.ok(
        page.text().includes("Check your notebook for any saved findings."),
      );
      assert.equal(engine.effects.length, 0);
      assert.equal(
        engine.calls.filter((c) => c.path.endsWith("/me/choices")).length,
        0,
      );
    } finally {
      await page.unmount();
    }
  });
});

test("a pin carries its place's short name, and a find makes it a different shape", async () => {
  const engine = fakeEngine({ budget: 3, items: PLAN_ITEMS });
  engine.items[0].taken = true;
  await withFetch(engine, async () => {
    const page = await mount(screen());
    const names = [...page.container.querySelectorAll(".rd-pin-name")].map(
      (n) => n.textContent,
    );
    assert.deepEqual(names.sort(), ["Boiler", "Hall"]);
    const pins = [...page.container.querySelectorAll(".rd-pin")];
    const found = pins.filter((p) => p.classList.contains("rd-pin-found"));
    assert.equal(found.length, 1, "only the place with a find is filled");
    assert.equal(nameOf(found[0]), "Boiler");
    await page.unmount();
  });
});

test("a place that needs a find is a locked pin, and says so", async () => {
  const engine = fakeEngine({ budget: 3, items: PLAN_ITEMS });
  engine.lockedPlaces = [LOCKED];
  await withFetch(engine, async () => {
    const page = await mount(screen());
    const locked = page.container.querySelector(".rd-pin-locked")!;
    assert.ok(locked, "the locked place is drawn");
    assert.equal(nameOf(locked), "Vault");
    assert.equal(
      locked.getAttribute("aria-label"),
      "The Locked Vault, needs a find first",
    );
    assert.ok(locked.querySelector(".rd-pin-lock"), "a lock, not colour alone");
    assert.equal(page.container.querySelectorAll(".rd-pin").length, 3);
    // Tapping it says why, and spends nothing.
    await page.clickContaining("Vault");
    assert.ok(page.text().includes("Needs a find first."));
    assert.equal(engine.calls.filter((c) => c.method === "POST").length, 0);
    await page.unmount();
  });
});

test("a future authored place shows its opening round and cannot spend a sleuth", async () => {
  const engine = fakeEngine({ budget: 3, items: PLAN_ITEMS });
  engine.lockedPlaces = [{ ...LOCKED, opens_round: 2 }];
  await withFetch(engine, async () => {
    const page = await mount(screen());
    try {
      const pin =
        page.container.querySelector<HTMLButtonElement>(".rd-pin-future")!;
      assert.equal(pin.textContent?.trim(), "R2");
      assert.equal(pin.getAttribute("aria-label"), "Vault, Opens round 2");
      await page.clickContaining("R2");
      assert.ok(page.text().includes("Opens round 2"));
      assert.equal(engine.effects.length, 0);
      assert.equal(engine.budget, 3);
    } finally {
      await page.unmount();
    }
  });
});

test("a remote visit refreshes phone lead status without spending or revealing a finding", async () => {
  const engine = fakeEngine({ budget: 3, items: PLAN_ITEMS });
  const phone = (visitRevision: number) =>
    createElement(InvestigatePhone, {
      sessionId: "visits-fixture",
      lobby: lobby(),
      round: round({
        phase: "choices",
        plan: { places: [], cards: [], visitRevision },
      }),
      seat: { participantId: ME, displayName: "Jordan" },
      getToken: async () => "fixture",
    });
  await withFetch(engine, async () => {
    const page = await mount(phone(0));
    try {
      assert.ok(page.text().includes("Nobody has spoken to them yet."));
      engine.items.find(
        (item) => item.subject_kind === "person",
      )!.visited_by_anyone = true;
      await page.rerender(phone(1));
      assert.ok(!page.text().includes("Nobody has spoken to them yet."));
      assert.equal(engine.budget, 3);
      assert.equal(engine.effects.length, 0);
    } finally {
      await page.unmount();
    }
  });
});

test("a find at a person can be shown to the room from the map", async () => {
  const engine = fakeEngine({ budget: 3, items: PLAN_ITEMS });
  await withFetch(engine, async () => {
    const page = await mount(screen());
    await page.clickContaining("Speak to the Butler");
    await finishUndo();
    assert.ok(page.container.querySelector(".rd-finding"));
    await page.click("Show everyone");
    assert.deepEqual(engine.shared, ["opp_internal_1b"]);
    assert.ok(page.text().includes("Shown on the TV."));
    await page.unmount();
  });
});

test("places retain their order, with a locked place in its numbered spot", async () => {
  const items = PLAN_ITEMS.map((i) =>
    i.plan && i.plan.number === 2
      ? { ...i, plan: { ...i.plan, number: 3 } }
      : i,
  );
  const engine = fakeEngine({ budget: 3, items });
  engine.lockedPlaces = [{ ...LOCKED, plan_number: 2 }];
  await withFetch(engine, async () => {
    const page = await mount(screen());
    const rows = [...page.container.querySelectorAll(".rd-pin")];
    assert.ok(rows[1].classList.contains("rd-pin-locked"));
    assert.ok(
      rows[1].getAttribute("aria-label")?.includes("needs a find first"),
    );
    assert.deepEqual(
      [...page.container.querySelectorAll(".rd-pin")].map(nameOf),
      ["Hall", "Vault", "Boiler"],
      "the pins are in the same order",
    );
    await page.unmount();
  });
});

test("a finding is pinned on the plan with its drawing and can be shown to the room", async () => {
  const engine = fakeEngine({ budget: 3, items: PLAN_ITEMS });
  await withFetch(engine, async () => {
    const page = await mount(screen());
    await page.clickContaining("Boiler");
    await page.clickContaining("Climb the stairs");
    assert.ok(page.text().includes("Sleuthing…"));
    await finishUndo();

    // The finding: its name, its drawing and its words, here on this phone.
    const view = page.container.querySelector(".rd-finding")!;
    assert.ok(view.textContent!.includes("Brass key"), "the short name");
    assert.ok(!view.textContent!.includes("green ribbon"));
    assert.ok(view.textContent!.includes(PIT_TEXT));
    assert.equal(view.querySelectorAll(".rd-found-art").length, 1);

    // Show everyone sends the opportunity, once.
    await page.click("Show everyone");
    assert.deepEqual(engine.shared, ["opp_internal_1"]);
    assert.ok(page.text().includes("Shown on the TV."));

    // Back on the plan, that pin is filled and wears the drawing.
    await page.click("Back to the list");
    const found = page.container.querySelector(".rd-pin-found");
    assert.ok(found, "the pin is filled once something is found");
    assert.equal(nameOf(found!), "Boiler");
    assert.ok(
      found!.querySelectorAll(".rd-pin-badge").length >= 1,
      "the drawing sits on the pin",
    );
    await page.unmount();
  });
});

test("a failed share says so and can be tried again", async () => {
  const engine = fakeEngine({ budget: 3, items: PLAN_ITEMS });
  await withFetch(engine, async () => {
    const page = await mount(screen());
    await page.clickContaining("Hall");
    await page.clickContaining("Search the desk");
    await finishUndo();
    engine.failNextShare = true;
    await page.click("Show everyone");
    assert.ok(page.text().includes("That did not reach the TV. Try again."));
    await page.click("Show everyone");
    assert.deepEqual(engine.shared, ["opp_internal_3"]);
    await page.unmount();
  });
});

test("a case with no plan still shows the plain list, and offers no share", async () => {
  const engine = fakeEngine({ budget: 3, items: ITEMS });
  await withFetch(engine, async () => {
    const page = await mount(screen());
    assert.equal(page.container.querySelectorAll(".rd-pin").length, 0);
    await page.clickContaining("Ask about the evening");
    await finishUndo();
    assert.ok(!page.text().includes("Show everyone"));
    await page.unmount();
  });
});

// --- the TV ----------------------------------------------------------------

const PLAYERS = [
  { participantId: "p1", name: "Avery", ready: false },
  { participantId: "p2", name: "Jordan", ready: true },
];

function tv(plan: ReturnType<typeof round>["plan"]) {
  return createElement(TvView, {
    sessionId: "game-uuid-1111",
    feed: {
      lobby: lobby(),
      round: round({ phase: "choices", players: PLAYERS, plan }),
      unreachable: false,
      gone: false,
    },
    joinBaseUrl: "https://app.test",
  });
}

const place = (
  subjectId: string,
  number: number,
  name: string | null,
  x: number,
  y: number,
  visitors: string[],
) => ({
  subjectId,
  number,
  kind: "place",
  label: `The ${subjectId} in full`,
  name,
  x,
  y,
  visitors,
});

const card = (
  seq: number,
  who: string,
  subjectId: string,
  number: number | null,
  label: string,
  name: string | null = null,
) => ({
  seq,
  participantId: who,
  subjectId,
  subjectLabel: `The ${subjectId} in full`,
  subjectName: null,
  number,
  found: [{ label, name, drawing: "key" }],
});

test("the TV shows the shared plan: named pins, who found something, and what players chose to show", async () => {
  const page = await mount(
    tv({
      places: [
        place("hall", 1, "Hall", 20, 60, ["p1"]),
        place("boiler", 2, "Boiler", 70, 40, ["p1", "p2"]),
        place("cellar", 3, null, 45, 20, []),
      ],
      cards: [card(1, "p2", "boiler", 2, "A brass key with a green ribbon")],
    }),
  );
  const text = page.text();
  assert.equal(page.container.querySelectorAll(".rd-pin").length, 3);
  assert.equal(
    page.container.querySelectorAll(".rd-pin-found").length,
    2,
    "two places have a visitor or a shown find",
  );
  assert.deepEqual(
    [...page.container.querySelectorAll(".rd-pin-name")].map(
      (n) => n.textContent,
    ),
    ["Hall", "Boiler", "The cellar in full"],
    "the short name, else the whole label",
  );
  assert.ok(text.includes("Jordan shows: A brass key with a green ribbon"));
  assert.equal(page.container.querySelectorAll(".rd-pin-mark").length, 3);
  assert.equal(page.container.querySelectorAll("button.rd-pin").length, 0);
  assert.ok(!text.includes("SECRET"));
  await page.unmount();
});

test("a find shown at a person is a card named for them, not a number", async () => {
  const page = await mount(
    tv({
      places: [place("hall", 1, "Hall", 20, 60, [])],
      cards: [
        {
          ...card(1, "p1", "butler", null, "A cough"),
          subjectName: "The Butler",
        },
      ],
    }),
  );
  assert.equal(page.container.querySelectorAll(".tv-shared-num").length, 0);
  assert.equal(
    page.container.querySelector(".tv-shared-who")!.textContent,
    "The Butler",
  );
  assert.ok(page.text().includes("Avery shows: A cough"));
  await page.unmount();
});

test("the TV card prints a concept's short name, else its whole label", async () => {
  const long =
    "A very long description of the thing found, with a clause, and another, and an end.";
  const page = await mount(
    tv({
      places: [place("hall", 1, "Hall", 20, 60, [])],
      cards: [
        card(1, "p1", "hall", 1, long, "Torn streamer"),
        card(2, "p2", "hall", 1, long),
      ],
    }),
  );
  const text = page.text();
  assert.ok(text.includes("Avery shows: Torn streamer"));
  assert.ok(text.includes(`Jordan shows: ${long}`), "whole, never cut");
  assert.ok(!text.includes("..."));
  await page.unmount();
});

// A list of shared cards that is `tall` high in a box 300 high.
async function inShortBox(
  tall: (list: Element) => number,
  run: () => Promise<void>,
) {
  const proto = window.HTMLElement.prototype;
  const before = (["clientHeight", "scrollHeight"] as const).map(
    (name) => [name, Object.getOwnPropertyDescriptor(proto, name)] as const,
  );
  const height = (of: (list: Element) => number) => ({
    configurable: true,
    get(this: Element) {
      return this.classList.contains("tv-shared") ? of(this) : 0;
    },
  });
  Object.defineProperty(
    proto,
    "clientHeight",
    height(() => 300),
  );
  Object.defineProperty(proto, "scrollHeight", height(tall));
  try {
    await run();
  } finally {
    for (const [name, was] of before) {
      if (was) Object.defineProperty(proto, name, was);
      else delete (proto as unknown as Record<string, unknown>)[name];
    }
  }
}

test("a card with more finds than fit says how many it left out, and cuts none", async () => {
  const many = card(1, "p1", "butler", null, "Find 1");
  many.found = [1, 2, 3, 4, 5].map((n) => ({
    ...many.found[0],
    label: `Find ${n}`,
  }));
  // Room for three printed finds: the rest would run past the box.
  await inShortBox(
    (list) => list.querySelectorAll("strong").length * 100,
    async () => {
      const page = await mount(
        tv({ places: [place("hall", 1, "Hall", 20, 60, [])], cards: [many] }),
      );
      const printed = [
        ...page.container.querySelectorAll(".tv-shared strong"),
      ].map((find) => find.textContent);
      assert.deepEqual(printed, ["Find 1", "Find 2", "Find 3"]);
      assert.equal(
        page.container.querySelector(".tv-shared-more")?.textContent,
        "+2 more",
      );
      await page.unmount();
    },
  );
});

test("when two cards cannot both fit, the older steps back and is counted, and the newest stays whole", async () => {
  await inShortBox(
    (list) => list.querySelectorAll(".tv-shared-card").length * 200,
    async () => {
      const page = await mount(
        tv({
          places: [place("hall", 1, "Hall", 20, 60, [])],
          cards: [
            card(1, "p1", "hall", 1, "Thing one"),
            card(2, "p2", "hall", 1, "Thing two"),
          ],
        }),
      );
      const text = page.text();
      assert.ok(text.includes("Thing two"));
      assert.ok(!text.includes("Thing one"));
      assert.ok(text.includes("and 1 more shown"));
      await page.unmount();
    },
  );
});

test("the TV shows the two newest by their number, whatever order they arrive in, and says how many more", async () => {
  const page = await mount(
    tv({
      places: [
        place("a", 1, "A", 20, 60, ["p1", "p2"]),
        place("b", 2, "B", 70, 40, []),
      ],
      cards: [
        card(4, "p2", "b", 2, "Thing four"),
        card(1, "p1", "a", 1, "Thing one"),
        card(5, "p1", "a", 1, "Thing five"),
        card(2, "p2", "a", 1, "Thing two"),
        card(3, "p1", "b", 2, "Thing three"),
      ],
    }),
  );
  const text = page.text();
  assert.ok(text.includes("Thing four"));
  assert.ok(text.includes("Thing five"));
  for (const old of ["one", "two", "three"]) {
    assert.ok(!text.includes(`Thing ${old}`));
  }
  assert.ok(text.includes("and 3 more shown"));
  await page.unmount();
});

test("a find shown in an earlier round stays on the TV, and keeps its pin when the place is on this plan", async () => {
  const page = await mount(
    tv({
      places: [place("hall", 1, "Hall", 20, 60, [])],
      cards: [
        card(1, "p1", "hall", 1, "Thing from before"),
        card(2, "p2", "gone", null, "Thing from elsewhere"),
      ],
    }),
  );
  assert.ok(page.text().includes("Thing from before"));
  assert.ok(page.text().includes("Thing from elsewhere"));
  // The place is not visited this round but wears a find: the shape shows it.
  assert.equal(page.container.querySelectorAll(".rd-pin-found").length, 1);
  assert.equal(
    page.container.querySelectorAll(".rd-pin-badge").length,
    1,
    "its drawing sits in the shape",
  );
  await page.unmount();
});

test("many visitors at one place show one initial and a count", async () => {
  const ids = ["p1", "p2", "p3", "p4", "p5"];
  const page = await mount(
    tv({ places: [place("hall", 1, "Hall", 20, 60, ids)], cards: [] }),
  );
  const marks = [...page.container.querySelectorAll(".rd-pin-mark")].map(
    (m) => m.textContent,
  );
  assert.equal(marks.length, 2, "two chips, so they fit the shape");
  assert.equal(marks[1], "+4");
  await page.unmount();
});

test("with no plan the TV is the quiet screen", async () => {
  const page = await mount(tv(null));
  assert.equal(page.container.querySelectorAll(".rd-pin").length, 0);
  assert.ok(page.text().includes("Sleuth on your phones."));
  await page.unmount();
});

// The Brief tab draws its notes three ways: beside records, alone, and (with no
// map) as the frame's own. The last two could hand their notes to the Notebook.
for (const [how, items] of [
  ["beside the records", PLAN_ITEMS],
  ["with no records", PLAN_ITEMS.filter((i) => i.subject_kind !== "record")],
  ["with no map", ITEMS],
] as const) {
  test(`a star set on the Brief tab ${how} is this player's, and leads the notebook`, async () => {
    window.localStorage.clear();
    const engine = fakeEngine({ items: [...items] });
    await withFetch(engine, async () => {
      const page = await mount(screen());
      try {
        await page.click("Brief");
        const star = page.container.querySelector<HTMLButtonElement>(
          '[aria-label="Star Your cover story"]',
        );
        assert.ok(star, "the Brief tab offers the star");
        await act(async () => star.click());
        assert.deepEqual(
          Object.keys(window.localStorage).filter((key) =>
            key.startsWith("nightcap:stars:"),
          ),
          [`nightcap:stars:game-uuid-1111:${ME}`],
          "saved under this player",
        );
        await page.click("Notebook");
        assert.ok(
          page.container
            .querySelector("[data-starred]")
            ?.textContent?.includes("Your cover story"),
          "on top of the notebook opened next",
        );
      } finally {
        await page.unmount();
      }
    });
  });
}
