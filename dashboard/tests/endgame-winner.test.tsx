// The ending says who won and why, and a sealed case shows no marks (AW-409).
// All names are invented.

import assert from "node:assert/strict";
import test from "node:test";
import { createElement } from "react";
import type { RoundResult } from "../src/api/round.js";
import { copy } from "../src/shell/copy.js";
import WinnerCard from "../src/screens/endgame/WinnerCard.js";
import CaseFileCard, {
  cardDetails,
} from "../src/screens/endgame/CaseFileCard.js";
import {
  caseStamp,
  caseStatus,
  scoresOf,
  winReason,
} from "../src/screens/endgame/outcome.js";
import { mount } from "./helpers/dom.js";
import { round } from "./helpers/round-fixtures.js";

const players = [
  { participantId: "a", name: "Avery", ready: false },
  { participantId: "b", name: "Blair", ready: false },
];

function result(over: Partial<RoundResult> = {}): RoundResult {
  return {
    decided_by: "closest",
    winners: [{ participant_id: "a", proof: null }],
    players: [
      { participant_id: "a", solved: false, correct_count: 2 },
      { participant_id: "b", solved: false, correct_count: 1 },
    ],
    solution_sealed: true,
    report_size: 4,
    closest_wins: true,
    ...over,
  };
}

test("every way of deciding the evening has a reason", () => {
  for (const decided_by of [
    "only_solver",
    "mini_game_wins",
    "mini_game_placings",
    "shared",
    "closest",
    "closest_tie",
    "duel",
    "duel_shared",
    "duel_unavailable",
    "no_solver",
  ]) {
    const value = result({ decided_by });
    assert.ok(winReason(value, scoresOf(value, players)), decided_by);
  }
});

test("a sealed case reads as got away, not as solved or unsolved", () => {
  assert.equal(caseStatus(result()), copy.endgame.gotAway);
  assert.equal(
    caseStatus(result({ solution_sealed: false })),
    copy.endgame.caseUnsolved,
  );
});

test("stamps distinguish sealed, solved and revealed but unsolved results", () => {
  const unsolved = result({
    solution_sealed: false,
    decided_by: "no_solver",
    winners: [],
  });
  const state = round({
    phase: "recap",
    players,
    closing: { result: unsolved },
  });
  assert.equal(caseStamp(result()), "CASE STILL OPEN");
  assert.equal(caseStamp(unsolved), "CASE UNSOLVED");
  assert.equal(cardDetails(state, "a", "12345678")?.status, "CASE UNSOLVED");
  assert.equal(
    caseStamp(
      result({
        solution_sealed: false,
        players: [{ participant_id: "a", solved: true }],
      }),
    ),
    "SOLVED",
  );
});

test("a sealed result names the winner without any scores or marks", async () => {
  const state = round({
    phase: "winner",
    players,
    closing: { result: result() },
  });
  const page = await mount(
    createElement(WinnerCard, { round: state, me: "b" }),
  );
  try {
    assert.match(page.text(), /Avery wins the evening/);
    assert.match(page.text(), /Avery came closest/);
    assert.doesNotMatch(page.text(), /\b[0-4]\b|cards right/i);
    assert.match(page.text(), /The culprit got away/);
    assert.doesNotMatch(page.text(), /Right|Wrong/);
  } finally {
    await page.unmount();
  }
});

async function cardFor(value: RoundResult): Promise<string> {
  const state = round({
    phase: "recap",
    players,
    closing: { result: value },
  });
  const page = await mount(
    createElement(WinnerCard, { round: state, me: "a" }),
  );
  try {
    return page.text();
  } finally {
    await page.unmount();
  }
}

test("a two-card case counts out of two", async () => {
  const text = await cardFor(
    result({
      decided_by: "only_solver",
      players: [
        { participant_id: "a", solved: true, correct_count: 2 },
        { participant_id: "b", solved: false, correct_count: 1 },
      ],
      solution_sealed: false,
      report_size: 2,
      closest_wins: false,
    }),
  );
  assert.match(text, /Avery got every card right/);
  assert.match(text, /Avery\s*2 of 2/);
  assert.match(text, /Blair\s*1 of 2/);
  assert.doesNotMatch(text, /of 4|four/);
});

test("a two-card case nobody solved does not speak of two cards", async () => {
  const text = await cardFor(
    result({
      decided_by: "no_solver",
      winners: [],
      report_size: 2,
      closest_wins: false,
    }),
  );
  assert.match(text, /Nobody solved it, so nobody wins/);
  assert.doesNotMatch(text, /two cards/);
});

test("a result with no report size shows the count alone", async () => {
  const text = await cardFor(
    result({ report_size: undefined, solution_sealed: false }),
  );
  assert.match(text, /most cards right: 2\./);
  assert.match(text, /Blair\s*1 card right/);
  assert.doesNotMatch(text, /of 4/);
});

test("a sealed result with no winner gives no numeric threshold", async () => {
  const text = await cardFor(result({ decided_by: "no_solver", winners: [] }));
  assert.match(text, /Nobody came close enough/);
  assert.doesNotMatch(text, /\b[0-9]+\b|two cards|cards right/i);
});

test("the saveable card omits sealed scores even if stale data contains them", () => {
  const state = round({
    phase: "recap",
    players,
    closing: { result: result() },
  });
  const card = cardDetails(state, "a", "12345678-1234-5678-1234-567812345678");
  assert.ok(card);
  assert.equal(card.status, "CASE STILL OPEN");
  assert.equal(card.score, null);
  assert.doesNotMatch(JSON.stringify(card), /Avery|Blair|2 of 4/);
});

test("the card line reflects this player's recorded activity without scores", () => {
  const state = round({
    phase: "recap",
    players,
    closing: {
      result: result(),
      recap: {
        lines: [],
        awards: [{ kind: "subjects_looked_into", participants: ["a"] }],
      },
    },
  });
  const first = cardDetails(state, "a", "12345678-1234-5678-1234-567812345678");
  const second = cardDetails(
    state,
    "b",
    "12345678-1234-5678-1234-567812345678",
  );
  assert.equal(first?.reference, "123456781234");
  assert.equal(first?.line, "You covered the ground. Thoroughly.");
  assert.equal(second?.line, "You stayed on the case. Noted.");
  assert.equal(first?.score, null);
  assert.equal(second?.score, null);
});

test("saving a sealed card downloads an image without a score", async () => {
  const state = round({
    phase: "recap",
    players,
    closing: { result: result() },
  });
  const page = await mount(
    createElement(CaseFileCard, {
      round: state,
      participantId: "a",
      sessionId: "12345678-1234-5678-1234-567812345678",
    }),
  );
  const originalCreate = document.createElement.bind(document);
  const originalStyle = globalThis.getComputedStyle;
  const originalCreateUrl = URL.createObjectURL;
  const originalRevoke = URL.revokeObjectURL;
  const text: string[] = [];
  let downloaded = false;
  const context = {
    fillRect() {},
    strokeRect() {},
    fillText(value: string) {
      text.push(value);
    },
  };
  try {
    globalThis.getComputedStyle = (() => ({
      getPropertyValue: () => "black",
    })) as typeof getComputedStyle;
    URL.createObjectURL = () => "blob:test";
    URL.revokeObjectURL = () => {};
    document.createElement = ((name: string) => {
      if (name === "canvas")
        return {
          getContext: () => context,
          toBlob: (callback: (blob: Blob) => void) => callback(new Blob()),
        };
      if (name === "a")
        return {
          click: () => {
            downloaded = true;
          },
        };
      return originalCreate(name);
    }) as typeof document.createElement;
    await page.click("Save card");
    assert.equal(downloaded, true);
    assert.ok(text.includes("CASE STILL OPEN"));
    assert.ok(text.includes("SESSION REF 123456781234"));
    assert.ok(text.includes("VESPER"));
    assert.ok(text.includes("You stayed on the case. Noted."));
    assert.doesNotMatch(text.join(" "), /2 of 4|Avery|Blair/);
  } finally {
    document.createElement = originalCreate;
    globalThis.getComputedStyle = originalStyle;
    URL.createObjectURL = originalCreateUrl;
    URL.revokeObjectURL = originalRevoke;
    await page.unmount();
  }
});
