// Screen 9, the phone notebook: what this player found, grouped by the subject
// it came from in the engine's order, with the round it was found in, and no
// word that ranks or judges an item.

import assert from "node:assert/strict";
import test from "node:test";

import { act, createElement } from "react";
import Notebook from "../src/screens/notebook/Notebook.js";
import {
  CaseBriefPage,
  PrivateCaseBrief,
} from "../src/screens/briefing/CaseBriefPage.js";
import { mount } from "./helpers/dom.js";
import { OPENING, fakeEngine, withFetch } from "./helpers/round-fixtures.js";
import type { FixtureHolding } from "./helpers/round-fixtures.js";

const sampleBrief = {
  title: "Fixture",
  summary: "An incident",
  where: "Office",
  when: "Dusk",
  people: [{ id: "visitor", name: "Visitor", description: "Guest" }],
  shared: [],
  shared_count: 0,
  pin_open: true,
  questions_visible: true,
  tonight: [],
  pin: null,
};

test("the TV brief displays newly read location and timing after a person appears", async () => {
  const page = await mount(
    createElement(CaseBriefPage, {
      tv: true,
      page: { ...sampleBrief, questions_visible: false },
    }),
  );
  try {
    assert.ok(page.text().includes(sampleBrief.summary));
    assert.ok(page.text().includes(sampleBrief.where));
    assert.ok(page.text().includes(sampleBrief.when));
    assert.ok(page.text().includes(sampleBrief.people[0].name));
  } finally {
    await page.unmount();
  }
});

test("an open notebook refreshes the shared brief", async () => {
  const original = globalThis.fetch;
  const engine = fakeEngine({ holdings: [] });
  let shared = false;
  globalThis.fetch = (async (input, init) =>
    String(input).endsWith("/me/case-brief")
      ? Response.json({
          ...sampleBrief,
          pin_open: false,
          shared: shared ? ["New shared note"] : [],
          shared_count: shared ? 1 : 0,
        })
      : engine.fetch(input, init)) as typeof fetch;
  try {
    const page = await mount(screen());
    assert.ok(!page.text().includes("New shared note"));
    shared = true;
    await act(async () => {
      await new Promise((resolve) => setTimeout(resolve, 1100));
    });
    assert.ok(page.text().includes("New shared note"));
    await page.unmount();
  } finally {
    globalThis.fetch = original;
  }
});

test("an older in-flight brief read cannot replace a newly saved pin", async () => {
  const original = globalThis.fetch;
  let reads = 0;
  let release: ((response: Response) => void) | undefined;
  globalThis.fetch = (async (_input, init) => {
    if (init?.method === "POST")
      return Response.json({ ...sampleBrief, pin: "visitor" });
    reads += 1;
    if (reads === 2)
      return new Promise<Response>((resolve) => {
        release = resolve;
      });
    return Response.json(
      reads > 2 ? { ...sampleBrief, pin: "visitor" } : sampleBrief,
    );
  }) as typeof fetch;
  try {
    const page = await mount(
      createElement(PrivateCaseBrief, {
        sessionId: "fixture",
        getToken: async () => "fixture",
      }),
    );
    await act(async () => {
      await new Promise((resolve) => setTimeout(resolve, 1100));
    });
    const pin = page.container.querySelector<HTMLButtonElement>(
      '[aria-label="Pin first read: Visitor"]',
    );
    assert.ok(pin && release);
    await act(async () => {
      pin.click();
    });
    await act(async () => {
      release?.(Response.json(sampleBrief));
    });
    assert.equal(pin.getAttribute("aria-pressed"), "true");
    await page.unmount();
  } finally {
    globalThis.fetch = original;
  }
});

test("the case-file page keeps the report redacted and lets the player pin their first read", async () => {
  const pinned: string[] = [];
  const page = await mount(
    createElement(CaseBriefPage, {
      page: {
        title: "A fictional lighthouse",
        summary: "An incident needs investigating.",
        where: "Lighthouse",
        when: "Dusk",
        people: [
          { id: "visitor", name: "A visitor", description: "On holiday" },
        ],
        shared: ["A shared note"],
        shared_count: 2,
        shared_board: ["A shared note", "Another shared note"],
        pin_open: true,
        questions_visible: true,
        tonight: [{ game: "practice-game", prize: 1 }],
        sleuths: 4,
        find_count: 2,
        pin: null,
      },
      onPin: (id: string) => pinned.push(id),
    }),
  );
  assert.equal(page.container.querySelectorAll(".cf-redacted").length, 4);
  assert.ok(page.text().includes("4"));
  assert.ok(page.text().includes("+1 more"));
  const pin = page.container.querySelector<HTMLButtonElement>(
    '[aria-label="Pin first read: A visitor"]',
  );
  assert.ok(pin);
  await act(async () => {
    pin.click();
  });
  assert.deepEqual(pinned, ["visitor"]);
  await page.unmount();
});

function found(
  id: number,
  label: string,
  from: string,
  roundNumber: number,
  title: string,
): FixtureHolding {
  return {
    concept_id: `concept_internal_${id}`,
    label,
    text: `Text of ${label}.`,
    found_from: from,
    found_in_beat: "beat_internal_1",
    found_in_round_title: title,
    found_in_round_number: roundNumber,
  };
}

function screen() {
  return createElement(Notebook, {
    sessionId: "game-uuid-1111",
    getToken: async () => "player-sign-in",
  });
}

test("groups by subject in the engine's order, with the Brief on top, the round number, and a count", async () => {
  const engine = fakeEngine({
    holdings: [
      found(1, "Torn page", "The Study", 2, "Second Course"),
      OPENING,
      found(2, "Spare keys", "The Butler", 1, "First Course"),
      found(3, "Wet footprints", "The Study", 1, "First Course"),
    ],
  });
  await withFetch(engine, async () => {
    const page = await mount(screen());
    const text = page.text();
    assert.ok(text.includes("Notebook"));
    assert.ok(
      text.includes("3 found"),
      "what was found; the opening is not a find",
    );

    // The Brief sits on top wherever the engine lists its entries; found
    // groups then follow the order of their first item in the route's list.
    const brief = text.indexOf("Brief");
    const study = text.indexOf("The Study");
    const butler = text.indexOf("The Butler");
    assert.ok(brief >= 0 && study >= 0 && butler >= 0);
    assert.ok(brief < study && study < butler, "Brief, The Study, The Butler");

    // Items in a group keep the route's order and carry their round, without
    // the round's title.
    assert.ok(text.indexOf("Torn page") < text.indexOf("Wet footprints"));
    assert.ok(text.includes("Round 2"));
    assert.ok(text.includes("Round 1"));
    assert.ok(!text.includes("Second Course"));
    assert.ok(text.includes("Your cover story"));
    await page.unmount();
  });
});

// AW-406: a full notebook at round 1 read as finds left over from an earlier
// game. What every player starts with is the Brief: one closed bar.
function brief(container: HTMLElement): HTMLElement {
  const section = container.querySelector("details");
  assert.ok(section, "the Brief has its own section");
  return section as HTMLElement;
}

test("before anything is found, the notebook is an empty line and a closed Brief", async () => {
  const engine = fakeEngine({
    holdings: [
      OPENING,
      { ...OPENING, concept_id: "concept_internal_opening_2", label: "Two" },
    ],
  });
  await withFetch(engine, async () => {
    const page = await mount(screen());
    assert.ok(page.text().includes("Nothing yet. Go and sleuth."));
    const section = brief(page.container);
    assert.ok(!section.hasAttribute("open"), "closed until tapped");
    assert.equal(section.querySelector("summary")?.textContent, "Brief (2)");
    // The bar and the entries: no explaining paragraph.
    assert.equal(section.querySelectorAll("p").length, 0);
    assert.equal(section.querySelectorAll(".rd-note").length, 2);
    assert.equal(page.container.querySelectorAll(".rd-note").length, 2);
    assert.ok(!page.text().includes("Latest"), "nothing has been found");
    await page.unmount();
  });
});

test("only the first find the engine lists is tagged Latest, and no entry is listed twice", async () => {
  const engine = fakeEngine({
    holdings: [
      found(1, "Torn page", "The Study", 2, "Second Course"),
      found(2, "Spare keys", "The Butler", 1, "First Course"),
      OPENING,
    ],
  });
  await withFetch(engine, async () => {
    const page = await mount(screen());
    assert.ok(!page.text().includes("Nothing yet. Go and sleuth."));
    const section = brief(page.container);
    assert.ok(section.textContent?.includes("Your cover story"));
    assert.ok(!section.textContent?.includes("Torn page"));
    const notes = [...page.container.querySelectorAll(".rd-note")];
    const tagged = notes.filter((n) => n.textContent?.includes("Latest"));
    assert.equal(tagged.length, 1);
    assert.ok(tagged[0].textContent?.includes("Torn page"));
    const labels = [...page.container.querySelectorAll(".rd-note-label")].map(
      (n) => n.textContent,
    );
    assert.deepEqual(labels, ["Your cover story", "Torn page", "Spare keys"]);
    await page.unmount();
  });
});

test("Latest is shown without a round, and an untagged round has no stray space", async () => {
  const engine = fakeEngine({
    holdings: [
      {
        ...found(1, "Torn page", "The Study", 1, "First Course"),
        found_in_round_number: null,
        found_in_round_title: null,
      },
      found(2, "Spare keys", "The Butler", 1, "First Course"),
    ],
  });
  await withFetch(engine, async () => {
    const page = await mount(screen());
    const marks = [...page.container.querySelectorAll(".rd-note-round")].map(
      (n) => n.textContent?.trimEnd(),
    );
    assert.deepEqual(marks, ["Latest", "Round 1"]);
    await page.unmount();
  });
});

test("the same list in a different order is shown in that order", async () => {
  const items = [
    found(1, "Alpha", "Subject One", 1, "T1"),
    found(2, "Beta", "Subject Two", 1, "T1"),
  ];
  for (const holdings of [items, [...items].reverse()]) {
    const engine = fakeEngine({ holdings });
    await withFetch(engine, async () => {
      const page = await mount(screen());
      const text = page.text();
      assert.equal(
        text.indexOf(holdings[0].label) < text.indexOf(holdings[1].label),
        true,
      );
      await page.unmount();
    });
  }
});

test("tapping an item shows its full text and tapping again hides it", async () => {
  const engine = fakeEngine({
    holdings: [found(1, "Torn page", "The Study", 1, "First Course")],
  });
  await withFetch(engine, async () => {
    const page = await mount(screen());
    assert.ok(!page.text().includes("Text of Torn page."));
    await page.clickContaining("Torn page");
    assert.ok(page.text().includes("Text of Torn page."));
    await page.clickContaining("Torn page");
    assert.ok(!page.text().includes("Text of Torn page."));
    await page.unmount();
  });
});

test("an empty notebook says so in the approved words", async () => {
  const engine = fakeEngine({ holdings: [] });
  await withFetch(engine, async () => {
    const page = await mount(screen());
    assert.ok(page.text().includes("Nothing yet. Go and sleuth."));
    assert.ok(!page.text().includes("found"), "no count when nothing is found");
    await page.unmount();
  });
});

test("the notebook never ranks or judges: no supports, contradicts, suspicious or importance words", async () => {
  const engine = fakeEngine({
    holdings: [OPENING, found(1, "Torn page", "The Study", 1, "First Course")],
  });
  await withFetch(engine, async () => {
    const page = await mount(screen());
    await page.clickContaining("Torn page");
    const text = page.text().toLowerCase();
    for (const word of [
      "support",
      "contradict",
      "suspicious",
      "important",
      "key clue",
      "★",
      " rank",
      "guilty",
      "innocent",
    ]) {
      assert.ok(!text.includes(word), word);
    }
    await page.unmount();
  });
});

test("a failed read shows the approved error line, not a blank page", async () => {
  const globals = globalThis as Record<string, unknown>;
  const real = globals.fetch;
  globals.fetch = (async () =>
    new Response("{}", { status: 500 })) as typeof fetch;
  try {
    const page = await mount(screen());
    assert.ok(page.text().includes("That did not work. Try again."));
    await page.unmount();
  } finally {
    globals.fetch = real;
  }
});
