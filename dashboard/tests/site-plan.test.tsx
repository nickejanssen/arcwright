// AW-399 M2: sleuthing by tapping the site plan on the phone, each finding
// pinned as found with its small drawing, "Show everyone" on the phone, and the
// shared plan on the TV. The TV's plan holds only what the room view says:
// pins, who found something, and what players chose to show.

import assert from "node:assert/strict";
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
    label: "Climb the stairs",
    cost: 1,
    taken: false,
    content: PIT_TEXT,
    gives: ["concept_internal_1"],
    plan: { x: 70, y: 40, number: 2 },
    found: [
      {
        concept_id: "concept_internal_1",
        label: "A brass key",
        drawing: "key",
      },
    ],
  },
  {
    opportunity_id: "opp_internal_2",
    subject_id: "subj_internal_A",
    subject_kind: "place",
    subject_label: "The Boiler House",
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
    subject_label: "The Chairman's brief",
    label: "Read the Chairman's brief",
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
  },
];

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
        pins.some((p) => p.textContent === n),
        "each pin wears the number the engine gave it",
      );
    }
    assert.ok(page.text().includes("Tap a place on the plan."));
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

test("briefs and people read apart from the places", async () => {
  const engine = fakeEngine({ items: PLAN_ITEMS });
  await withFetch(engine, async () => {
    const page = await mount(screen());
    const text = page.text();
    assert.ok(text.includes("Briefs to read"));
    assert.ok(text.includes("People to question"));
    const heads = [...page.container.querySelectorAll(".rd-section-head")];
    assert.deepEqual(
      heads.map((h) => h.textContent),
      ["People to question", "Briefs to read"],
    );
    // A brief is not a pin.
    assert.ok(
      ![...page.container.querySelectorAll(".rd-pin")].some((p) =>
        (p.getAttribute("aria-label") ?? "").includes("brief"),
      ),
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
    assert.ok(view.textContent!.includes("A brass key"));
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
    assert.equal(found!.textContent, "2");
    assert.ok(
      found!.closest(".rd-pin-spot")!.querySelectorAll(".rd-pin-badge")
        .length >= 1,
      "the drawing sits beside the pin",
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

test("the TV shows the shared plan: pins, who found something, and what players chose to show", async () => {
  const page = await mount(
    tv({
      places: [
        {
          subjectId: "a",
          number: 1,
          kind: "place",
          label: "The Hall",
          x: 20,
          y: 60,
          visitors: ["p1"],
          shared: [],
        },
        {
          subjectId: "b",
          number: 2,
          kind: "place",
          label: "The Boiler House",
          x: 70,
          y: 40,
          visitors: ["p1", "p2"],
          shared: [
            {
              participantId: "p2",
              found: [{ label: "A brass key", drawing: "key" }],
            },
          ],
        },
        {
          subjectId: "c",
          number: 3,
          kind: "place",
          label: "The Cellar",
          x: 45,
          y: 20,
          visitors: [],
          shared: [],
        },
      ],
    }),
  );
  const text = page.text();
  const pins = [...page.container.querySelectorAll(".rd-pin")];
  assert.equal(pins.length, 3);
  assert.equal(
    page.container.querySelectorAll(".rd-pin-found").length,
    2,
    "two places have a visitor",
  );
  assert.ok(text.includes("Jordan shows: A brass key"));
  // Visitors are marked under their pin by first letter.
  assert.equal(
    page.container.querySelectorAll(".rd-pin-mark").length,
    3,
    "three visits",
  );
  // The TV draws the plan and the shown finding; nothing else about a place.
  assert.equal(page.container.querySelectorAll("button.rd-pin").length, 0);
  assert.ok(!text.includes("SECRET"));
  await page.unmount();
});

test("the TV keeps its newest two shown findings and says how many more", async () => {
  const shared = (name: string, id: string) => ({
    participantId: id,
    found: [{ label: `Thing from ${name}`, drawing: null }],
  });
  const page = await mount(
    tv({
      places: [
        {
          subjectId: "a",
          number: 1,
          kind: "place",
          label: "A",
          x: 20,
          y: 60,
          visitors: ["p1", "p2"],
          shared: [
            shared("one", "p1"),
            shared("two", "p2"),
            shared("three", "p1"),
            shared("four", "p2"),
            shared("five", "p1"),
          ],
        },
      ],
    }),
  );
  const text = page.text();
  assert.ok(!text.includes("Thing from one"));
  assert.ok(!text.includes("Thing from three"));
  assert.ok(text.includes("Thing from four"));
  assert.ok(text.includes("Thing from five"));
  assert.ok(text.includes("and 3 more shown"));
  await page.unmount();
});

test("with no plan the TV is the quiet screen", async () => {
  const page = await mount(tv(null));
  assert.equal(page.container.querySelectorAll(".rd-pin").length, 0);
  assert.ok(page.text().includes("Sleuth on your phones."));
  await page.unmount();
});
