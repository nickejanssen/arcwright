// AW-411: a mini-game is announced, with its name and prize, before its rules.

import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { join } from "node:path";
import test from "node:test";
import { createElement } from "react";

import { mount } from "./helpers/dom.js";
import { lobby, round } from "./helpers/round-fixtures.js";
import MiniGameTv from "../src/screens/round/MiniGameTv.js";

const root = process.env.DASHBOARD_DIR ?? process.cwd();

test("the TV announces the game and its prize before the rules", async () => {
  const card = JSON.parse(
    readFileSync(
      join(root, "../nightcap/mini_games/search-and-find/client/briefing.json"),
      "utf8",
    ),
  );
  const page = await mount(
    createElement(MiniGameTv, {
      sessionId: "g",
      lobby: lobby(),
      round: round({
        phase: "mini_game",
        phaseEntry: 7,
        briefing: { gameId: "search-and-find", definitionVersion: "0.2.0" },
      }),
      loadBriefing: async () => card,
    }),
  );
  try {
    assert.match(page.text(), /Mini-game time/);
    assert.ok(page.text().includes(card.title));
    assert.ok(page.text().includes(card.prize));
    assert.ok(!page.text().includes(card.rules[0]));
  } finally {
    await page.unmount();
  }
});
