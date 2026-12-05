// AW-399 M3: talking to a person opens a conversation on the phone. The reply
// to a question is on screen right under the question, one finding can be
// shown, and a catch reads differently from a shrug. The fake route holds the
// script; the screen only draws what the route says. Every name and line here
// is invented.

import assert from "node:assert/strict";
import test from "node:test";

import { createElement } from "react";
import InvestigatePhone from "../src/screens/round/InvestigatePhone.js";
import { mount } from "./helpers/dom.js";
import {
  ME,
  fakeEngine,
  lobby,
  round,
  withFetch,
} from "./helpers/round-fixtures.js";
import type { FixtureItem } from "./helpers/round-fixtures.js";

const OPENER: FixtureItem = {
  opportunity_id: "opp-talk",
  subject_id: "person-pip",
  subject_kind: "person",
  subject_label: "Pip the porter",
  subject_name: null,
  label: "Talk to Pip",
  cost: 1,
  taken: false,
  content: "Pip looks up from a crossword.",
  gives: [],
  talks: true,
  found: [],
};

function scripted() {
  const engine = fakeEngine({ budget: 3, items: [OPENER] });
  engine.conversations["person-pip"] = {
    subject_id: "person-pip",
    subject_label: "Pip the porter",
    opener_id: "opp-talk",
    greeting: "Pip: Make it quick, the crossword will not solve itself.",
    questions: [
      {
        id: "q-night",
        label: "Where were you at night?",
        reply: "At the desk.",
      },
      { id: "q-keys", label: "Who had the keys?", reply: "Only me. Mostly." },
    ],
    options: [
      { concept_id: "c-ledger", label: "The torn ledger", drawing: "ledger" },
      { concept_id: "c-glove", label: "A yellow glove", drawing: null },
    ],
    catch_concept: "c-ledger",
    catch_line: "Pip goes pale. Fine, I looked.",
    shrug_line: "Pip shrugs. Never seen it.",
    asked: [],
    shown: null,
    unlocked_by_catch: [],
  };
  return engine;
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

test("talking costs one sleuth and opens a chat with the first line in it", async () => {
  const engine = scripted();
  await withFetch(engine, async () => {
    const page = await mount(screen());
    await page.clickContaining("Talk to Pip");
    await page.click("Sleuth it");
    assert.equal(engine.budget, 2, "one sleuth spent");
    assert.ok(page.text().includes("Talking to Pip the porter"));
    assert.ok(page.text().includes("the crossword will not solve itself"));
    assert.ok(page.text().includes("Where were you at night?"));
    await page.unmount();
  });
});

test("a reply appears right under its question, and the question is spent", async () => {
  const engine = scripted();
  await withFetch(engine, async () => {
    const page = await mount(screen());
    await page.clickContaining("Talk to Pip");
    await page.click("Sleuth it");
    const before = engine.budget;
    await page.clickContaining("Where were you at night?");
    const bubbles = [...page.container.querySelectorAll(".rd-bubble")].map(
      (b) => b.textContent ?? "",
    );
    const ask = bubbles.findIndex((b) =>
      b.includes("Where were you at night?"),
    );
    assert.ok(ask >= 0, "the question is in the chat");
    assert.ok(
      bubbles[ask + 1].includes("At the desk."),
      "the reply follows it",
    );
    assert.equal(engine.budget, before, "questions cost nothing");
    assert.ok(
      ![...page.container.querySelectorAll(".rd-item")].some((b) =>
        (b.textContent ?? "").includes("Where were you at night?"),
      ),
      "an asked question is not offered again",
    );
    await page.unmount();
  });
});

test("a catch reads as a squirm, and a finding can be shown only once", async () => {
  const engine = scripted();
  await withFetch(engine, async () => {
    const page = await mount(screen());
    await page.clickContaining("Talk to Pip");
    await page.click("Sleuth it");
    await page.click("Show a finding");
    await page.clickContaining("The torn ledger");
    assert.ok(page.text().includes("Pip goes pale. Fine, I looked."));
    assert.ok(page.container.querySelector(".rd-bubble-catch"));
    assert.ok(
      page.container.querySelector(".rd-bubble-you .rd-bubble-art"),
      "the shown finding drawing comes with the exchange",
    );
    assert.ok(page.text().includes("They squirmed."));
    assert.ok(
      ![...page.container.querySelectorAll("button")].some(
        (b) => (b.textContent ?? "").trim() === "Show a finding",
      ),
      "no second show",
    );
    assert.ok(page.text().includes("shown them something already"));
    await page.unmount();
  });
});

test("a finding that means nothing gets a shrug, not a squirm", async () => {
  const engine = scripted();
  await withFetch(engine, async () => {
    const page = await mount(screen());
    await page.clickContaining("Talk to Pip");
    await page.click("Sleuth it");
    await page.click("Show a finding");
    await page.clickContaining("A yellow glove");
    assert.ok(page.text().includes("Pip shrugs. Never seen it."));
    assert.equal(page.container.querySelector(".rd-bubble-catch"), null);
    assert.ok(!page.text().includes("They squirmed."));
    await page.unmount();
  });
});
