// AW-399 M2: sleuthing by tapping the site plan on the phone, each finding
// pinned as found with its small drawing, "Show everyone" on the phone, and the
// shared plan on the TV. The TV's plan holds only what the room view says:
// pins, who found something, and what players chose to show.

import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { join } from "node:path";
import test from "node:test";

import { createElement } from "react";
import { TvView } from "../src/screens/DisplayScreen.js";
import InvestigatePhone from "../src/screens/round/InvestigatePhone.js";
import { groupPlaces } from "../src/screens/round/planNumbers.js";
import { mount } from "./helpers/dom.js";
import {
  ITEMS,
  ME,
  fakeEngine,
  lobby,
  round,
  withFetch,
} from "./helpers/round-fixtures.js";
import type { FixtureItem } from "./helpers/round-fixtures.js";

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

function numberOf(pin: Element): string | null {
  return pin.querySelector(".rd-pin-num")!.textContent;
}

function screen() {
  return createElement(InvestigatePhone, {
    sessionId: "game-uuid-1111",
    lobby: lobby(),
    round: round({ phase: "choices" }),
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
    assert.equal(pins.length, 2, "two places are on the plan");
    assert.deepEqual(
      pins.map((p) => p.textContent).filter((n) => n !== null).length,
      2,
    );
    for (const n of ["1", "2"]) {
      assert.ok(
        pins.some((p) => numberOf(p) === n),
        "each pin wears the number the engine gave it",
      );
    }
    assert.ok(page.text().includes("The scene, from above"));
    const labels = pins.map((p) => p.getAttribute("aria-label") ?? "");
    assert.ok(labels.includes("1. The Hall"));
    assert.ok(labels.includes("2. The Boiler House"));

    // Opening a place is free; its options show their price.
    await page.clickContaining("The Boiler House");
    const text = page.text();
    assert.ok(text.includes("Climb the stairs"));
    assert.ok(text.includes("costs 1 sleuth"));
    assert.ok(text.includes("Check the dials"));
    assert.equal(engine.calls.filter((c) => c.method === "POST").length, 0);
    await page.unmount();
  });
});

test("people, briefs and place names share one closed menu, apart from the pins", async () => {
  const engine = fakeEngine({ items: PLAN_ITEMS });
  await withFetch(engine, async () => {
    const page = await mount(screen());
    const folds = [...page.container.querySelectorAll("details.rd-fold")];
    assert.deepEqual(
      folds.map((f) => f.querySelector("summary")!.textContent),
      ["People, briefs and place names"],
    );
    assert.ok(!folds[0].hasAttribute("open"), "closed so the plan leads");
    assert.deepEqual(
      [...folds[0].querySelectorAll(".rd-section-head")].map(
        (h) => h.textContent,
      ),
      ["People and their things", "Briefs to read", "On the map, by name"],
    );
    // A brief or a person is not a pin.
    assert.ok(
      ![...page.container.querySelectorAll(".rd-pin")].some((p) =>
        /brief|butler/i.test(p.getAttribute("aria-label") ?? ""),
      ),
    );
    await page.unmount();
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
    assert.equal(numberOf(found[0]), "2");
    await page.unmount();
  });
});

test("a place that needs a find is a locked pin with its number, and says so", async () => {
  const engine = fakeEngine({ budget: 3, items: PLAN_ITEMS });
  engine.lockedPlaces = [LOCKED];
  await withFetch(engine, async () => {
    const page = await mount(screen());
    const locked = page.container.querySelector(".rd-pin-locked")!;
    assert.ok(locked, "the locked place is drawn");
    assert.equal(numberOf(locked), "3");
    assert.equal(
      locked.getAttribute("aria-label"),
      "3. The Locked Vault, needs a find first",
    );
    assert.ok(locked.querySelector(".rd-pin-lock"), "a lock, not colour alone");
    assert.equal(page.container.querySelectorAll(".rd-pin").length, 3);
    // Tapping it says why, and spends nothing.
    await page.clickContaining("The Locked Vault");
    assert.ok(page.text().includes("Needs a find first."));
    assert.equal(engine.calls.filter((c) => c.method === "POST").length, 0);
    await page.unmount();
  });
});

test("a find at a person can be shown to the room from the folded section", async () => {
  const engine = fakeEngine({ budget: 3, items: PLAN_ITEMS });
  await withFetch(engine, async () => {
    const page = await mount(screen());
    await page.clickContaining("Speak to the Butler");
    await page.click("Sleuth it");
    assert.ok(page.container.querySelector(".rd-finding"));
    await page.click("Show everyone");
    assert.deepEqual(engine.shared, ["opp_internal_1b"]);
    assert.ok(page.text().includes("Shown on the TV."));
    await page.unmount();
  });
});

test("every place is a shape the size the engine's plan rule keeps apart", () => {
  const css = readFileSync(join(process.cwd(), "src", "index.css"), "utf8");
  const rules = readFileSync(
    join(process.cwd(), "..", "engine", "case", "authored", "rules.py"),
    "utf8",
  );
  const rule = (selector: string) =>
    [...css.replace(/\/\*[\s\S]*?\*\//g, "").matchAll(/([^{}]+)\{([^{}]*)\}/g)]
      .filter((m) => m[1].split(",").some((part) => part.trim() === selector))
      .map((m) => m[2])
      .join(";");
  const constant = (name: string) =>
    Number(new RegExp(`^${name} = ([0-9.]+)`, "m").exec(rules)![1]);
  const spot = rule(".rd-pin-spot");
  assert.match(
    spot,
    new RegExp(`width:\\s*${constant("PLAN_SHAPE_WIDTH")}%`),
    "as wide as A7 assumes",
  );
  assert.match(
    spot,
    new RegExp(`height:\\s*${constant("PLAN_SHAPE_HEIGHT")}%`),
    "as tall as A7 assumes",
  );
});

test("the list under the plan runs in pin order, a locked place in its numbered spot", async () => {
  const items = PLAN_ITEMS.map((i) =>
    i.plan && i.plan.number === 2
      ? { ...i, plan: { ...i.plan, number: 3 } }
      : i,
  );
  const engine = fakeEngine({ budget: 3, items });
  engine.lockedPlaces = [{ ...LOCKED, plan_number: 2 }];
  await withFetch(engine, async () => {
    const page = await mount(screen());
    const rows = [...page.container.querySelectorAll(".rd-legend-row")];
    assert.deepEqual(
      rows.map((r) => r.querySelector(".rd-legend-num")!.textContent),
      ["1", "2", "3"],
    );
    assert.ok(rows[1].classList.contains("rd-legend-locked"));
    assert.ok(rows[1].textContent!.includes("needs a find first"));
    assert.deepEqual(
      [...page.container.querySelectorAll(".rd-pin")].map(numberOf),
      ["1", "2", "3"],
      "the shapes are in the same order",
    );
    await page.unmount();
  });
});

test("a finding is pinned on the plan with its drawing and can be shown to the room", async () => {
  const engine = fakeEngine({ budget: 3, items: PLAN_ITEMS });
  await withFetch(engine, async () => {
    const page = await mount(screen());
    await page.clickContaining("The Boiler House");
    await page.clickContaining("Climb the stairs");
    assert.ok(page.text().includes("This costs 1 sleuth. You have 3."));
    await page.click("Sleuth it");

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
    await page.click("Back to the plan");
    const found = page.container.querySelector(".rd-pin-found");
    assert.ok(found, "the pin is filled once something is found");
    assert.equal(numberOf(found!), "2");
    assert.ok(
      found!.querySelectorAll(".rd-pin-badge").length >= 1,
      "the drawing sits inside the shape",
    );
    await page.unmount();
  });
});

test("a failed share says so and can be tried again", async () => {
  const engine = fakeEngine({ budget: 3, items: PLAN_ITEMS });
  await withFetch(engine, async () => {
    const page = await mount(screen());
    await page.clickContaining("The Hall");
    await page.clickContaining("Search the desk");
    await page.click("Sleuth it");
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
    await page.click("Sleuth it");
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
