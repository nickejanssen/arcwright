// The ending says who won and why, and a sealed case shows no marks (AW-409).
// All names are invented.

import assert from "node:assert/strict";
import test from "node:test";
import { createElement } from "react";
import type { RoundResult } from "../src/api/round.js";
import { copy } from "../src/shell/copy.js";
import WinnerCard from "../src/screens/endgame/WinnerCard.js";
import {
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
      { participant_id: "a", solved: false, correct_count: 2, cards: [] },
      { participant_id: "b", solved: false, correct_count: 1, cards: [] },
    ],
    solution_sealed: true,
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

test("the phone names the winner, the reason and every score", async () => {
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
    assert.match(page.text(), /most cards right: 2 of 4/);
    assert.match(page.text(), /Blair\s*1 of 4/);
    assert.match(page.text(), /The culprit got away/);
    assert.doesNotMatch(page.text(), /Right|Wrong/);
  } finally {
    await page.unmount();
  }
});
