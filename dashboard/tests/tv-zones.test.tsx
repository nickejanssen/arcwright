// AW-399: nothing on the TV overlaps or is cut off. The four zones are checked
// as rectangles at the two screen sizes, the stylesheet may place nothing
// outside them, and every TV screen is drawn to show that all its words sit
// inside a zone. Zones hide what overflows them, and only a real browser can
// say where words end up, so the last test draws each screen with long text in
// headless Chrome and measures it. It needs no package: it uses the Chrome or
// Chromium already installed (CI's Ubuntu runners have one; CHROME_PATH names
// another). Without one it is skipped on a developer's machine and fails in CI.

import assert from "node:assert/strict";
import { execFile } from "node:child_process";
import {
  existsSync,
  mkdirSync,
  mkdtempSync,
  readFileSync,
  rmSync,
  writeFileSync,
} from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import test from "node:test";
import { pathToFileURL } from "node:url";
import { promisify } from "node:util";

import { build } from "esbuild";
import { createElement } from "react";
import type { LobbyState } from "../src/api/lobby.js";
import type { RoundState } from "../src/api/round.js";
import { TvView } from "../src/screens/DisplayScreen.js";
import BriefingTv from "../src/screens/briefing/BriefingTv.js";
import TvLayout from "../src/tv/TvLayout.js";
import {
  TV_ZONES,
  TV_ZONES_PLAY,
  TV_ZONES_WITH_PLAYERS,
  zoneStyle,
} from "../src/tv/zones.js";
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

// The plan's zones in pixels at 1920 by 1080: left, top, width, height. Vesper's
// bar and the controls took 45 from the stage, as the plan allowed for, so the
// longest notice still fits.
const PLAN: Record<"plain" | "players" | "play", Record<string, number[]>> = {
  plain: {
    title: [48, 30, 1824, 90],
    stage: [48, 135, 1824, 669],
    host: [48, 819, 1329, 231],
    controls: [1392, 819, 480, 231],
  },
  players: {
    title: [48, 30, 1824, 90],
    stage: [48, 135, 1824, 549],
    players: [48, 699, 1824, 105],
    host: [48, 819, 1329, 231],
    controls: [1392, 819, 480, 231],
  },
  // The approved mini-game layout: the game gets 762 of the 1080.
  play: {
    title: [48, 30, 1656, 84],
    stage: [48, 130, 1824, 762],
    players: [48, 908, 1824, 142],
    controls: [1716, 30, 156, 84],
  },
};

for (const [width, height, mode] of [
  [1280, 720, "plain"],
  [1920, 1080, "plain"],
  [1280, 720, "players"],
  [1920, 1080, "players"],
  [1280, 720, "play"],
  [1920, 1080, "play"],
] as const) {
  test(`the TV zones fit and never overlap at ${width} by ${height}, ${mode}`, () => {
    const set = Object.keys(
      {
        plain: TV_ZONES,
        players: TV_ZONES_WITH_PLAYERS,
        play: TV_ZONES_PLAY,
      }[mode],
    ) as ZoneName[];
    assert.deepEqual(set, Object.keys(PLAN[mode]));
    const scale = width / 1920;
    const boxes = set.map((name) => {
      const style = zoneStyle(name, mode);
      const [x, y, w, h] = PLAN[mode][name].map((value) => value * scale);
      const near = (got: number, want: number, what: string) =>
        assert.ok(Math.abs(got - want) < 0.05, `${name} ${what}: ${got}`);
      near((parseFloat(style.left) / 100) * width, x, "left");
      near((parseFloat(style.top) / 100) * height, y, "top");
      near((parseFloat(style.width) / 100) * width, w, "width");
      near((parseFloat(style.height) / 100) * height, h, "height");
      const px = (value: string, of: number) => (parseFloat(value) / 100) * of;
      return {
        name,
        left: px(style.left, width),
        top: px(style.top, height),
        right: px(style.left, width) + px(style.width, width),
        bottom: px(style.top, height) + px(style.height, height),
      };
    });
    // Inside the safe margin, to within the rounding of a percentage.
    for (const box of boxes) {
      assert.ok(box.left >= 48 * scale - 0.05, box.name);
      assert.ok(box.top >= 30 * scale - 0.05, box.name);
      assert.ok(box.right <= width - 48 * scale + 0.05, box.name);
      assert.ok(box.bottom <= height - 30 * scale + 0.05, box.name);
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
    if (mode === "play") {
      assert.ok(place.players.top >= place.stage.bottom, "strip below stage");
      return;
    }
    assert.ok(place.host.top >= place.stage.bottom, "host box below the stage");
    assert.ok(place.host.right <= place.controls.left, "host box to the left");
    if (mode === "players") {
      assert.ok(place.players.top >= place.stage.bottom, "strip below stage");
      assert.ok(place.players.bottom <= place.host.top, "strip above the host");
    }
  });
}

test("a false or true player strip is no strip at all", async () => {
  for (const players of [false, true]) {
    const page = await mount(
      createElement(TvLayout, { vesper: "Hello.", players }, "Stage"),
    );
    assert.ok(!page.container.querySelector('[data-zone="players"]'));
    assert.equal(
      page.container.querySelector<HTMLElement>('[data-zone="stage"]')?.style
        .height,
      zoneStyle("stage").height,
    );
    await page.unmount();
  }
});

test("a screen that gives a player strip gets the fifth zone; one that does not, keeps the space", async () => {
  const layout = (players?: string) =>
    createElement(
      TvLayout,
      { vesper: "Hello.", players },
      createElement("p", null, "Stage"),
    );
  const page = await mount(layout("Ada, Ben"));
  const zone = (name: string) =>
    page.container.querySelector<HTMLElement>(`[data-zone="${name}"]`);
  assert.equal(zone("players")?.textContent, "Ada, Ben");
  assert.equal(
    zone("stage")?.style.height,
    zoneStyle("stage", "players").height,
  );
  await page.rerender(layout());
  assert.equal(zone("players"), null);
  assert.equal(zone("stage")?.style.height, zoneStyle("stage").height);
  await page.unmount();
});

test("the stylesheet places nothing on the TV outside the zones", () => {
  const css = readFileSync(join(dashboard, "src", "index.css"), "utf8").replace(
    /\/\*[\s\S]*?\*\//g,
    "",
  );
  for (const rule of css.matchAll(/([^{};]+)\{([^{}]*)\}/g)) {
    const selector = rule[1].trim();
    if (!selector.includes(".tv-")) continue;
    if (!/position:\s*(absolute|fixed|sticky)/.test(rule[2])) continue;
    // Both picture layers fill their own positioned containers (checked below).
    assert.ok(
      [".tv-frame", ".tv-zone", ".tv-shot-image", ".tv-backdrop"].includes(
        selector,
      ),
      `${selector} is positioned over the zones`,
    );
  }
  assert.match(
    css,
    /\.tv-painted,\s*\.tv-story,\s*\.tv-mg-intro\s*\{[^}]*position:\s*relative[^}]*isolation:\s*isolate/,
  );
  assert.match(
    css,
    /\.tv-backdrop\s*\{[^}]*position:\s*absolute[^}]*inset:\s*0;[^}]*z-index:\s*-1;[^}]*overflow:\s*hidden/,
  );
  // A picture with no words over it keeps its light.
  assert.match(
    css,
    /\.tv-story > \.tv-backdrop:only-child::after\s*\{\s*display:\s*none/,
  );
  assert.match(css, /\.tv-shot-art\s*\{[^}]*position:\s*relative/);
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
  // Where the stage narrates, Vesper's box stays away (one voice at a time).
  const narrating = ["scene", "bridge", "game moved on"].includes(screen);
  assert.deepEqual(
    zones.map((zone) => zone.getAttribute("data-zone")),
    names.filter((name) => !(narrating && name === "host")),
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
    narrating ||
      root
        .querySelector('[data-zone="host"] .cf-vesper-line')
        ?.textContent?.trim(),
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

const fontRule = () => {
  const css = readFileSync(join(dashboard, "src", "index.css"), "utf8");
  const rule = /html:has\(\.tv-root\) \{\s*font-size: ([^;]+);/.exec(css);
  assert.ok(rule, "the TV's text size rule");
  return rule[1].replace(/\s+/g, " ");
};

const card = () =>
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
  );

function findBrowser(): string | null {
  const local = process.env.LOCALAPPDATA ?? "";
  return (
    [
      process.env.CHROME_PATH,
      "/usr/bin/google-chrome",
      "/usr/bin/google-chrome-stable",
      "/usr/bin/chromium",
      "/usr/bin/chromium-browser",
      "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
      "C:/Program Files/Google/Chrome/Application/chrome.exe",
      "C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe",
      local && join(local, "Google/Chrome/Application/chrome.exe"),
    ].find((path): path is string => Boolean(path) && existsSync(path!)) ?? null
  );
}

// Bundles the browser page once: the TV screens, the real stylesheet and fonts.
async function fitPage(): Promise<string> {
  const out = join(dashboard, "node_modules", ".cache", "tv-fit");
  mkdirSync(out, { recursive: true });
  await build({
    entryPoints: [join(dashboard, "tests", "browser", "tv-fit.entry.tsx")],
    outfile: join(out, "page.js"),
    bundle: true,
    format: "iife",
    platform: "browser",
    jsx: "automatic",
    logLevel: "error",
    loader: { ".woff2": "dataurl", ".woff": "dataurl", ".ttf": "dataurl" },
    define: {
      "process.env.NODE_ENV": '"production"',
      "import.meta.env": "{}",
      FIT_CARD: card(),
      // The stylesheet's own rule, so the check sizes words as a TV does.
      FIT_FONT: JSON.stringify(fontRule()),
    },
    alias: {
      "@arcwright/mini-game-kit": join(
        dashboard,
        "src",
        "mini-game-kit",
        "index.ts",
      ),
    },
  });
  const page = join(out, "page.html");
  writeFileSync(
    page,
    '<!doctype html><meta charset="utf-8">' +
      '<link rel="stylesheet" href="page.css"><body>' +
      '<script src="page.js"></script>',
  );
  return page;
}

const spawned = promisify(execFile);

async function measure(browser: string, page: string, size: string) {
  const profile = mkdtempSync(join(tmpdir(), "tv-fit-"));
  try {
    const run = await spawned(
      browser,
      [
        "--headless=new",
        "--disable-gpu",
        "--hide-scrollbars",
        "--no-first-run",
        ...(process.env.CI ? ["--no-sandbox"] : []),
        `--user-data-dir=${profile}`,
        `--window-size=${/^[pcres]/.test(size) ? `${size.slice(1)},${size[0] === "e" ? 568 : 900}` : "2560,1200"}`,
        // The page's own clock runs as fast as it can.
        "--virtual-time-budget=3000000",
        "--dump-dom",
        `${pathToFileURL(page).href}#${size}`,
      ],
      { encoding: "utf8", timeout: 180_000, maxBuffer: 64 * 1024 * 1024 },
    ).catch((error: Error) => ({ stdout: "", stderr: String(error) }));
    const found = /<pre id="fit-report">([^<]*)<\/pre>/.exec(run.stdout);
    assert.ok(found, `the browser gave no report: ${run.stderr}`);
    return JSON.parse(decodeURIComponent(found[1])) as Array<{
      screen: string;
      problems: string[];
      // How many pages the screen's lines took, where they took more than one.
      pages: string;
    }>;
  } finally {
    rmSync(profile, { recursive: true, force: true, maxRetries: 5 });
  }
}

test("in a real browser, no TV words are cut off or overlap on any shape of screen", async (t) => {
  const browser = findBrowser();
  if (!browser) {
    assert.ok(!process.env.CI, "CI must have a Chrome to measure with");
    t.skip("no Chrome or Chromium here; set CHROME_PATH to run this");
    return;
  }
  const page = await fitPage();
  const wrong: string[] = [];
  const paged: string[][] = [];
  // Two televisions, an old projector, an ultrawide, and half a PC screen. A
  // rem follows the screen, so only its shape matters, not its size.
  const sizes = ["1920x1080", "1280x720", "1440x1080", "2560x1080", "960x1040"];
  const reports = await Promise.all(
    sizes.map((size) => measure(browser, page, size)),
  );
  for (const [i, size] of sizes.entries()) {
    const report = reports[i];
    assert.ok(report.length > 10, "every screen was measured");
    paged.push(report.map((r) => `${r.screen}: ${r.pages}`));
    for (const { screen, problems } of report) {
      wrong.push(...problems.map((p) => `${size} ${screen}: ${p}`));
    }
  }
  assert.deepEqual(wrong, []);
  assert.deepEqual(paged[1], paged[0], "both sizes page the same words alike");
});

test("in a real browser, the site plan's pins are on the map and big enough to tap on phones", async (t) => {
  const browser = findBrowser();
  if (!browser) {
    assert.ok(!process.env.CI, "CI must have a Chrome to measure with");
    t.skip("no Chrome or Chromium here; set CHROME_PATH to run this");
    return;
  }
  const page = await fitPage();
  const wrong: string[] = [];
  for (const width of [360, 375, 390]) {
    const report = await measure(browser, page, `p${width}`);
    assert.equal(report.length, 1, `the phone at ${width} was measured`);
    wrong.push(...report[0].problems);
  }
  assert.deepEqual(wrong, []);
});

test("the four-card phone report wraps and keeps every card readable from 320px to 390px", async (t) => {
  const browser = findBrowser();
  if (!browser) {
    assert.ok(!process.env.CI, "CI must have a Chrome to measure with");
    t.skip("no Chrome or Chromium here; set CHROME_PATH to run this");
    return;
  }
  const page = await fitPage();
  for (const width of [320, 360, 390]) {
    const report = await measure(browser, page, `r${width}`);
    assert.equal(report.length, 1);
    assert.deepEqual(report[0].problems, []);
  }
});

test("in a real browser, 40 long finds fit a 320px phone at the usual and largest text", async (t) => {
  const browser = findBrowser();
  if (!browser) {
    assert.ok(!process.env.CI, "CI must have a Chrome to measure with");
    t.skip("no Chrome or Chromium here; set CHROME_PATH to run this");
    return;
  }
  const report = await measure(browser, await fitPage(), "e320");
  assert.equal(report.length, 1);
  assert.deepEqual(report[0].problems, []);
});

test("in a real browser, a refused seal leaves the error and Retry reachable above the sheet, at both text sizes", async (t) => {
  const browser = findBrowser();
  if (!browser) {
    assert.ok(!process.env.CI, "CI must have a Chrome to measure with");
    t.skip("no Chrome or Chromium here; set CHROME_PATH to run this");
    return;
  }
  const report = await measure(browser, await fitPage(), "s375");
  assert.equal(report.length, 1);
  assert.deepEqual(report[0].problems, []);
});

test("in a real browser, a conversation on a phone is readable: nothing cut off or overlapping, the reply and the catch on screen", async (t) => {
  const browser = findBrowser();
  if (!browser) {
    assert.ok(!process.env.CI, "CI must have a Chrome to measure with");
    t.skip("no Chrome or Chromium here; set CHROME_PATH to run this");
    return;
  }
  const page = await fitPage();
  const wrong: string[] = [];
  for (const width of [320, 360, 390]) {
    const report = await measure(browser, page, `c${width}`);
    assert.equal(report.length, 1, `the conversation at ${width} was measured`);
    wrong.push(...report[0].problems);
  }
  assert.deepEqual(wrong, []);
});

test("in a real browser, Search and Find fits one phone screen, with every name whole", async (t) => {
  const browser = findBrowser();
  if (!browser) {
    assert.ok(!process.env.CI, "CI must have a Chrome to measure with");
    t.skip("no Chrome or Chromium here; set CHROME_PATH to run this");
    return;
  }
  const report = await measure(browser, await fitPage(), "g");
  assert.equal(report.length, 1);
  assert.deepEqual(report[0].problems, []);
});
