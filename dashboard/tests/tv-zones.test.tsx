// AW-399: nothing on the TV overlaps. The four zones are checked as rectangles
// at the two screen sizes, the stylesheet may place nothing outside them, and
// every TV screen is drawn to show that all its words sit inside a zone. (What
// a browser does with long words inside a zone was measured on the real build.)

import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { join } from "node:path";
import test from "node:test";

import { createElement } from "react";
import type { LobbyState } from "../src/api/lobby.js";
import type { RoundState } from "../src/api/round.js";
import { TvView } from "../src/screens/DisplayScreen.js";
import BriefingTv from "../src/screens/briefing/BriefingTv.js";
import { TV_ZONES, zoneStyle } from "../src/tv/zones.js";
import type { ZoneName } from "../src/tv/zones.js";
import { mount } from "./helpers/dom.js";
import type { Mounted } from "./helpers/dom.js";
import {
  fakeEngine,
  lobby,
  round,
  withFetch,
} from "./helpers/round-fixtures.js";

const dashboard = process.env.DASHBOARD_DIR ?? process.cwd();
const names = Object.keys(TV_ZONES) as ZoneName[];

for (const [width, height] of [
  [1280, 720],
  [1920, 1080],
]) {
  test(`the TV zones fit and never overlap at ${width} by ${height}`, () => {
    const boxes = names.map((name) => {
      const style = zoneStyle(name);
      const px = (value: string, of: number) => (parseFloat(value) / 100) * of;
      return {
        name,
        left: px(style.left, width),
        top: px(style.top, height),
        right: px(style.left, width) + px(style.width, width),
        bottom: px(style.top, height) + px(style.height, height),
      };
    });
    for (const box of boxes) {
      assert.ok(box.left >= 0 && box.top >= 0, box.name);
      assert.ok(box.right <= width && box.bottom <= height, box.name);
    }
    for (const [i, a] of boxes.entries()) {
      for (const b of boxes.slice(i + 1)) {
        const apart =
          a.right <= b.left ||
          b.right <= a.left ||
          a.bottom <= b.top ||
          b.bottom <= a.top;
        assert.ok(apart, `${a.name} overlaps ${b.name}`);
      }
    }
    const place = Object.fromEntries(boxes.map((box) => [box.name, box]));
    assert.ok(place.title.bottom <= place.stage.top, "title band on top");
    assert.ok(place.host.top >= place.stage.bottom, "host box below the stage");
    assert.ok(place.host.right <= place.controls.left, "host box to the left");
  });
}

test("the stylesheet places nothing on the TV outside the zones", () => {
  const css = readFileSync(join(dashboard, "src", "index.css"), "utf8").replace(
    /\/\*[\s\S]*?\*\//g,
    "",
  );
  for (const rule of css.matchAll(/([^{};]+)\{([^{}]*)\}/g)) {
    const selector = rule[1].trim();
    if (!selector.includes(".tv-")) continue;
    if (!/position:\s*(absolute|fixed|sticky)/.test(rule[2])) continue;
    assert.ok(
      [".tv-frame", ".tv-zone"].includes(selector),
      `${selector} is positioned over the zones`,
    );
  }
  assert.match(css, /\.tv-zone\s*\{[^}]*overflow:\s*hidden/);
});

const PLAYERS = [
  {
    participantId: "p1",
    name: "Alexandria Quill",
    ready: false,
    locked: false,
    isHost: true,
  },
  { participantId: "p2", name: "Bo", ready: true, locked: true },
];

function seated(status: string): LobbyState {
  return lobby({
    status,
    players: PLAYERS.map((p) => ({
      participant_id: p.participantId,
      display_name: p.name,
    })) as LobbyState["players"],
  });
}

function view(l: LobbyState | null, r: RoundState | null, unreachable = false) {
  return createElement(TvView, {
    sessionId: "game-uuid-1111",
    feed: { lobby: l, round: r, unreachable, gone: false },
    joinBaseUrl: "https://app.test",
  });
}

function playing(over: Partial<RoundState>): RoundState {
  return round({
    players: PLAYERS,
    waitingFor: ["p1"],
    lines: [{ text: "A line.", speaker: "Someone", hints: {} }],
    ...over,
  });
}

// Every piece of text on the page is inside one of the four zones.
function assertAllInZones(page: Mounted, screen: string): void {
  const frame = page.container.querySelector("main.tv-root > .tv-frame");
  assert.ok(frame, `${screen} draws in the TV frame`);
  const zones = [...frame.children];
  assert.deepEqual(
    zones.map((zone) => zone.getAttribute("data-zone")),
    names,
    screen,
  );
  const root = page.container.querySelector("main.tv-root")!;
  const walk = (node: Node) => {
    if (node.nodeType === 3 && node.textContent?.trim()) {
      assert.ok(
        node.parentElement?.closest("[data-zone]"),
        `${screen}: "${node.textContent}" is outside the zones`,
      );
    }
    node.childNodes.forEach(walk);
  };
  walk(root);
  assert.ok(
    root.querySelector('[data-zone="host"] .tv-host-line')?.textContent?.trim(),
    `${screen}: the host says something`,
  );
}

const SCREENS: Array<[string, ReturnType<typeof view>]> = [
  ["connecting", view(null, null)],
  ["lobby", view(seated("created"), null)],
  ["paused", view(seated("paused"), playing({ status: "paused" }))],
  ["ended", view(seated("completed"), null)],
  ["scene", view(seated("active"), playing({ phase: "scene" }))],
  ["choices", view(seated("active"), playing({ phase: "choices" }))],
  ["bridge", view(seated("active"), playing({ phase: "bridge" }))],
  ["Last Call", view(seated("active"), playing({ phase: "commit" }))],
  [
    "accused",
    view(
      seated("active"),
      playing({
        phase: "reveal",
        hostPaced: true,
        waitingFor: ["p1"],
        closing: {
          reveal: {
            players: [{ participant_id: "p1", answer: { label: "An answer" } }],
          },
        },
      }),
    ),
  ],
  [
    "verdict",
    view(
      seated("active"),
      playing({ phase: "result", hostPaced: true, waitingFor: ["p1"] }),
    ),
  ],
  [
    "postmortem",
    view(
      seated("active"),
      playing({ phase: "recap", hostPaced: true, waitingFor: ["p1"] }),
    ),
  ],
  [
    "unreachable mid-game",
    view(seated("active"), playing({ phase: "choices" }), true),
  ],
  [
    "game moved on",
    view(
      seated("active"),
      playing({ phase: "bridge", notice: "mini_game_stalled" }),
    ),
  ],
];

for (const [screen, element] of SCREENS) {
  test(`all TV text sits in a zone: ${screen}`, async () => {
    await withFetch(fakeEngine(), async () => {
      const page = await mount(element);
      try {
        assertAllInZones(page, screen);
      } finally {
        await page.unmount();
      }
    });
  });
}

test("all TV text sits in a zone: the rules before a game", async () => {
  const card = JSON.parse(
    readFileSync(
      join(
        dashboard,
        "..",
        "nightcap",
        "mini_games",
        "battle-of-wits",
        "client",
        "briefing.json",
      ),
      "utf8",
    ),
  );
  const page = await mount(
    createElement(
      "main",
      { className: "tv-root" },
      createElement(BriefingTv, {
        round: playing({
          phase: "mini_game",
          briefing: { gameId: "battle-of-wits", definitionVersion: "0.1.0" },
        }),
        load: async () => card,
      }),
    ),
  );
  try {
    assertAllInZones(page, "briefing");
    assert.ok(page.text().includes(card.rules[0]));
  } finally {
    await page.unmount();
  }
});
