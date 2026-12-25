// AW-462, package N1: picking evidence at Last Call. Finds are grouped only by
// facts (starred, where each was found, or told to everyone at the start), a
// star set in the notebook survives a reload, the chosen find is read in full
// before the report is sealed, and a refused seal says so beside the button.

import assert from "node:assert/strict";
import test from "node:test";
import { act, createElement } from "react";

import type { Holding } from "../src/api/player.js";
import { endgameScreens } from "../src/screens/endgame/index.js";
import { groupFinds } from "../src/screens/endgame/evidenceGroups.js";
import Notebook from "../src/screens/notebook/Notebook.js";
import { mount, settle } from "./helpers/dom.js";
import { ME, lobby, round, withFetch } from "./helpers/round-fixtures.js";

const option = (value: string) => ({
  value,
  label: `Name ${value}`,
  text: `Whole words of ${value}.`,
});
const OPTIONS = ["a", "b", "c", "d", "e"].map(option);

const held = (
  conceptId: string,
  foundFrom: string | null,
  foundKind: string | null,
): Holding => ({
  conceptId,
  label: `Name ${conceptId}`,
  text: `Whole words of ${conceptId}.`,
  foundFrom,
  foundKind,
  roundTitle: null,
  roundNumber: foundFrom ? 1 : null,
});
const FINDS = [
  held("a", "Attic", "place"),
  held("b", "Zed", "person"),
  held("c", null, null),
  held("d", "Bo", "person"),
  held("e", "Attic", "place"),
];

const shape = (groups: ReturnType<typeof groupFinds>) =>
  groups.map((group) => [group.title, group.options.map((o) => o.value)]);

test("finds are grouped by who or where, people first, the start last", () => {
  assert.deepEqual(shape(groupFinds(OPTIONS, FINDS, new Set())), [
    ["Bo", ["d"]],
    ["Zed", ["b"]],
    ["Attic", ["a", "e"]],
    ["Opening facts", ["c"]],
  ]);
});

test("starred finds come first and are listed once", () => {
  assert.deepEqual(shape(groupFinds(OPTIONS, FINDS, new Set(["e", "c"]))), [
    ["Starred", ["c", "e"]],
    ["Bo", ["d"]],
    ["Zed", ["b"]],
    ["Attic", ["a"]],
  ]);
});

test("every find is still offered when the notebook cannot be read", () => {
  assert.deepEqual(shape(groupFinds(OPTIONS, null, new Set(["d"]))), [
    ["Starred", ["d"]],
    [null, ["a", "b", "c", "e"]],
  ]);
});

const wire = (finds: Holding[]) => ({
  concepts: finds.map((f) => ({
    concept_id: f.conceptId,
    label: f.label,
    text: f.text,
    found_from: f.foundFrom,
    found_kind: f.foundKind,
    found_in_round_number: f.roundNumber,
  })),
});

const FORM = {
  open: true,
  phase_entry: 7,
  deadline_at: null,
  seconds_left: 60,
  slots: ["Suspect", "Motive", "Method", "Evidence"].map((label, i) => ({
    slot_id: `card${i}`,
    label,
    kind: "concept",
    options:
      label === "Evidence"
        ? OPTIONS
        : [{ value: `pick${i}`, label: `Choice ${i}`, text: null }],
  })),
  account: [],
  proof_options: [],
  four_card_report: true,
  theory: {
    state: "drafting",
    answers: { card0: "pick0", card1: "pick1", card2: "pick2" },
    proof: null,
    revision: 3,
  },
};

interface Room {
  saved: Record<string, string>[];
  refuseLock: boolean;
}

function room(): Room & { fetch: typeof fetch } {
  const state: Room = { saved: [], refuseLock: false };
  let answers: Record<string, string> = FORM.theory.answers;
  return Object.assign(state, {
    fetch: (async (input: RequestInfo | URL, init?: RequestInit) => {
      const url = String(input);
      if (url.endsWith("/holdings")) return Response.json(wire(FINDS));
      if (url.endsWith("/case-brief")) return Response.json(null);
      if (url.endsWith("/lock"))
        return state.refuseLock
          ? Response.json(
              { detail: { code: "phase_time_up" } },
              { status: 409 },
            )
          : Response.json({ ...FORM.theory, state: "locked", answers });
      if (init?.method === "PUT") {
        answers = JSON.parse(String(init.body)).answers;
        state.saved.push(answers);
        return Response.json({ ...FORM.theory, answers });
      }
      return Response.json({ ...FORM, theory: { ...FORM.theory, answers } });
    }) as typeof fetch,
  });
}

const phone = () =>
  createElement(endgameScreens.commit.phone!, {
    sessionId: "game",
    lobby: lobby(),
    round: round({ phase: "commit", phaseEntry: 7 }),
    seat: { participantId: ME, displayName: "Jordan" },
    getToken: async () => "token",
  });

const headings = (root: Element) =>
  [...root.querySelectorAll("[data-find-group] h3")].map((h) => h.textContent);

const row = (root: Element, name: string) =>
  root.querySelector<HTMLButtonElement>(`[aria-label="Evidence: ${name}"]`)!;

const tap = async (button: Element | null) => {
  assert.ok(button, "there is something to tap");
  await act(async () => {
    (button as HTMLButtonElement).click();
  });
  await settle();
};

const openEvidence = async (root: Element) =>
  tap(
    [...root.querySelectorAll(".report-card-tab")].find((tab) =>
      tab.textContent?.startsWith("Evidence"),
    )!,
  );

test("the chosen find is read in full before the report is sealed", async () => {
  window.localStorage.clear();
  const engine = room();
  await withFetch(engine, async () => {
    const page = await mount(phone());
    try {
      await settle();
      await openEvidence(page.container);
      assert.deepEqual(headings(page.container), [
        "Bo",
        "Zed",
        "Attic",
        "Opening facts",
      ]);
      assert.ok(!page.text().includes("Whole words of b."));

      await tap(row(page.container, "Name b"));
      assert.ok(page.text().includes("Whole words of b."));
      assert.equal(engine.saved.length, 0, "reading is not choosing");
      const scrolled: string[] = [];
      const plain = HTMLElement.prototype.scrollIntoView;
      HTMLElement.prototype.scrollIntoView = function (this: HTMLElement) {
        scrolled.push(this.className);
      };
      try {
        await tap(page.container.querySelector('[aria-label="Choose Name b"]'));
      } finally {
        HTMLElement.prototype.scrollIntoView = plain;
      }
      assert.equal(engine.saved.at(-1)?.card3, "b");
      assert.deepEqual(scrolled, ["report-chosen"], "the choice is in view");
      const chosen = page.container.querySelector(".report-chosen")!;
      assert.match(chosen.textContent!, /Name b.*Whole words of b\./s);
      assert.equal(
        page.text().split("Whole words of b.").length - 1,
        1,
        "the find closes once it is chosen",
      );
      assert.equal(
        document.activeElement,
        row(page.container, "Name b"),
        "focus stays on the find, not lost with the button",
      );
      // A tap opens a row, it never toggles it: the chosen one is "current".
      assert.equal(
        row(page.container, "Name b").getAttribute("aria-current"),
        "true",
      );
      assert.equal(
        row(page.container, "Name b").getAttribute("aria-pressed"),
        null,
      );

      await page.click("File my report");
      const dialog = page.container.querySelector('[role="dialog"]')!;
      assert.match(dialog.textContent!, /Name b.*Whole words of b\./s);
    } finally {
      await page.unmount();
    }
  });
});

test("a refused seal keeps the choice and says so beside the button", async () => {
  window.localStorage.clear();
  const engine = room();
  engine.refuseLock = true;
  await withFetch(engine, async () => {
    const page = await mount(phone());
    try {
      await settle();
      await openEvidence(page.container);
      await tap(row(page.container, "Name d"));
      await tap(page.container.querySelector('[aria-label="Choose Name d"]'));
      await page.click("File my report");
      await page.click("Seal report");
      await settle();
      assert.equal(
        page.container.querySelector('[role="dialog"]'),
        null,
        "the sheet would hide the reason",
      );
      assert.ok(
        page.container.querySelector('.report-actions-sticky [role="alert"]'),
      );
      assert.ok(!page.text().includes("Report filed"));
      assert.match(
        page.container.querySelector(".report-chosen")!.textContent!,
        /Name d/,
      );
    } finally {
      await page.unmount();
    }
  });
});

const notebook = () =>
  createElement(Notebook, {
    sessionId: "game",
    getToken: async () => "token",
    hideCaseBrief: true,
    participantId: ME,
  });

test("a star set in the notebook survives a reload and leads the evidence", async () => {
  window.localStorage.clear();
  const engine = room();
  await withFetch(engine, async () => {
    const first = await mount(notebook());
    await settle();
    const star = () =>
      first.container.querySelector('[aria-label="Star Name e"]');
    assert.equal(star()?.getAttribute("aria-pressed"), "false");
    await tap(star());
    assert.equal(star()?.getAttribute("aria-pressed"), "true");
    await first.unmount();

    // A reload: nothing is kept but what the phone stored.
    const second = await mount(notebook());
    await settle();
    const starred = second.container.querySelector("[data-starred]")!;
    assert.match(starred.textContent!, /Starred.*Name e/s);
    assert.equal(
      second.container.querySelectorAll('[aria-label="Star Name e"]').length,
      1,
      "a starred find is listed once",
    );
    await second.unmount();

    const report = await mount(phone());
    await settle();
    await openEvidence(report.container);
    assert.equal(headings(report.container)[0], "Starred");
    assert.ok(
      report.container
        .querySelector("[data-find-group]")!
        .textContent?.includes("Name e"),
    );
    await report.unmount();
  });
});

test("a star set on the Notebook tab reaches the evidence without a reload", async () => {
  window.localStorage.clear();
  await withFetch(room(), async () => {
    const page = await mount(phone());
    try {
      await settle();
      await page.click("Notebook");
      await settle();
      await tap(page.container.querySelector('[aria-label="Star Name e"]'));
      await page.click("Now");
      await settle();
      await openEvidence(page.container);
      assert.equal(headings(page.container)[0], "Starred");
    } finally {
      await page.unmount();
    }
  });
});

test("starring keeps the row under the finger; it moves on the next visit", async () => {
  window.localStorage.clear();
  await withFetch(room(), async () => {
    const page = await mount(notebook());
    try {
      await settle();
      const star = () =>
        page.container.querySelector<HTMLButtonElement>(
          '[aria-label="Star Name e"]',
        )!;
      const button = star();
      button.focus();
      await tap(button);
      assert.ok(star() === button, "the same button, not a new one higher up");
      assert.ok(document.activeElement === button, "focus is not lost");
      assert.equal(button.getAttribute("aria-pressed"), "true");
    } finally {
      await page.unmount();
    }
  });
});

test("another player's stars on the same browser are not shown", async () => {
  window.localStorage.clear();
  window.localStorage.setItem(
    "nightcap:stars:game:someone-else",
    JSON.stringify(["e"]),
  );
  await withFetch(room(), async () => {
    const page = await mount(notebook());
    await settle();
    assert.equal(page.container.querySelector("[data-starred]"), null);
    await page.unmount();
  });
});
