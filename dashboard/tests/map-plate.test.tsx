// L1b (#696): one picture and one list of positions, drawn the same on the TV
// and on a phone, in every round and at every size. The last tests draw the
// real screens in headless Chrome, as tv-zones.test.tsx does, and measure where
// the pins land. Every fixture here is invented or from the practice map.

import { mount } from "./helpers/dom.js";

import assert from "node:assert/strict";
import { execFileSync, spawn } from "node:child_process";
import {
  existsSync,
  mkdirSync,
  mkdtempSync,
  readFileSync,
  readdirSync,
  rmSync,
} from "node:fs";
import { createServer } from "node:http";
import type { AddressInfo } from "node:net";
import { tmpdir } from "node:os";
import { extname, join, relative } from "node:path";
import test from "node:test";

import { build } from "esbuild";
import { act, createElement } from "react";
import {
  MAP_RETRY_MS,
  WHOLE,
  clampView,
  manifestProblem,
  priceFor,
  ratioFits,
  resetMaps,
  zoomTo,
} from "../src/art/sitePlan.js";
import type { MapManifest } from "../src/art/sitePlan.js";
import { portraitSlots } from "../src/art/portrait.js";
import InvestigatePhone from "../src/screens/round/InvestigatePhone.js";
import SitePlan from "../src/screens/round/SitePlan.js";
import type { PlanPin } from "../src/screens/round/SitePlan.js";
import ThinkingTv from "../src/screens/round/ThinkingTv.js";
import { PORTRAIT_FOLDERS } from "../src/tv/slots.js";
import { openChrome } from "./helpers/cdp.js";
import {
  PRACTICE_FOLDER,
  committedManifest,
  practiceManifest,
  withMap,
} from "./helpers/map-fixtures.js";
import {
  ME,
  fakeEngine,
  lobby,
  round,
  withFetch,
} from "./helpers/round-fixtures.js";

const dashboard = process.env.DASHBOARD_DIR ?? process.cwd();
const root = join(dashboard, "..");

const pin = (id: string, extra: Partial<PlanPin> = {}): PlanPin => ({
  id,
  number: 1,
  x: 50,
  y: 50,
  name: id,
  drawings: [],
  found: false,
  ...extra,
});

async function quietly<T>(run: () => Promise<T>): Promise<T> {
  const { error, warn } = console;
  console.error = () => {};
  console.warn = () => {};
  try {
    return await run();
  } finally {
    console.error = error;
    console.warn = warn;
  }
}

// Where each pin is drawn, by the name it wears, and which picture is under them.
function drawn(container: HTMLElement) {
  return {
    src: container.querySelector(".sp-image")?.getAttribute("src") ?? null,
    at: Object.fromEntries(
      [...container.querySelectorAll<HTMLElement>(".rd-pin-spot")].map((s) => [
        s.querySelector(".rd-pin-name")!.textContent,
        `${s.style.left} ${s.style.top}`,
      ]),
    ),
  };
}

const SUBJECTS = ["subj_one", "subj_two", "subj_three", "subj_four"];

function tvWith(subjects: string[], point = 20) {
  return createElement(ThinkingTv, {
    sessionId: "g",
    lobby: lobby(),
    round: round({
      phase: "choices",
      plan: {
        places: subjects.map((subjectId, i) => ({
          subjectId,
          number: i + 1,
          kind: "place",
          label: subjectId,
          name: subjectId,
          x: point,
          y: point,
          visitors: [],
        })),
        cards: [],
      },
    }),
  });
}

test("the TV and a phone draw the same picture with every place at the same point", async () => {
  const manifest = practiceManifest(SUBJECTS);
  const tv = await withMap(manifest, () => mount(tvWith(SUBJECTS, 20)));
  const onTv = drawn(tv.container);
  await tv.unmount();

  const engine = fakeEngine({
    items: SUBJECTS.map((id, i) => ({
      opportunity_id: `opp-${i}`,
      subject_id: id,
      subject_kind: "place",
      subject_label: id,
      subject_name: id,
      label: "Look",
      cost: 1,
      taken: false,
      content: "Words.",
      gives: [],
      // The phone's payload says somewhere else entirely. It is not listened to.
      plan: { x: 80, y: 70, number: SUBJECTS.length - i },
      found: [],
    })),
  });
  await withFetch(engine, () =>
    withMap(manifest, async () => {
      const phone = await mount(
        createElement(InvestigatePhone, {
          sessionId: "game-uuid-1111",
          lobby: lobby(),
          round: round({ phase: "choices" }),
          seat: { participantId: ME, displayName: "Jordan" },
          getToken: async () => "player-sign-in",
        }),
      );
      const onPhone = drawn(phone.container);
      await phone.unmount();
      assert.equal(onPhone.src, "/assets/maps/practice/map.jpg");
      assert.deepEqual(onPhone, onTv);
      assert.equal(Object.keys(onPhone.at).length, SUBJECTS.length);
    }),
  );
});

test("a later round moves no pin it shares with an earlier one", async () => {
  const manifest = practiceManifest(SUBJECTS);
  await withMap(manifest, async () => {
    const tv = await mount(tvWith(SUBJECTS.slice(0, 3), 20));
    const first = drawn(tv.container);
    await tv.rerender(tvWith(SUBJECTS.slice(1).reverse(), 75));
    const third = drawn(tv.container);
    await tv.unmount();
    assert.equal(third.src, first.src);
    assert.equal(Object.keys(third.at).length, 3);
    for (const shared of ["subj_two", "subj_three"]) {
      assert.equal(third.at[shared], first.at[shared], shared);
    }
    assert.ok(!("subj_one" in third.at), "not in this round, not drawn");
  });
});

function sourceFiles(dir: string): string[] {
  return readdirSync(dir, { withFileTypes: true }).flatMap((entry) =>
    entry.isDirectory()
      ? sourceFiles(join(dir, entry.name))
      : [join(dir, entry.name)],
  );
}

test("one image, one manifest: nothing but the map's own two files knows either", () => {
  const src = join(dashboard, "src");
  const wrong: string[] = [];
  for (const file of sourceFiles(src)) {
    const name = relative(src, file).replaceAll("\\", "/");
    if (!/\.(tsx?|css|json)$/.test(name)) continue;
    const text = readFileSync(file, "utf8");
    if (
      name !== "art/sitePlan.ts" &&
      /assets\/maps\/|local-case\/map\/(?!portraits)|map\/manifest\.json|map\.jpg|SITE_PLAN_SVG/.test(
        text,
      )
    ) {
      wrong.push(`${name} names a map picture or manifest`);
    }
    if (
      /\.tsx?$/.test(name) &&
      name !== "screens/round/SitePlan.tsx" &&
      // The developers' component gallery shows the empty frame.
      !name.startsWith("gallery/") &&
      /sp-layer|sp-image|<MapPlate/.test(text)
    ) {
      wrong.push(`${name} draws a map layer`);
    }
    // The tutorial's text tiles are the one other "map", until the onboarding
    // slice puts the lesson on the practice plate.
    if (
      /\.tsx$/.test(name) &&
      name !== "screens/round/ShotStage.tsx" &&
      /sceneId === "map"/.test(text)
    ) {
      wrong.push(`${name} draws a map of its own`);
    }
  }
  assert.deepEqual(wrong, []);
});

test("the price on a pin follows the player's menu", () => {
  const item = (subjectId: string, cost: number, taken: boolean) => ({
    subjectId,
    cost,
    taken,
  });
  const menu = {
    lockedPlaces: [{ subjectId: "shut" }],
    items: [
      item("open", 3, false),
      item("open", 1, true),
      item("open", 2, false),
      item("spent", 1, true),
      item("gift", 0, false),
    ],
  };
  assert.deepEqual(priceFor("shut", menu), { kind: "locked" });
  assert.deepEqual(priceFor("open", menu), { kind: "price", cost: 2 });
  assert.deepEqual(priceFor("gift", menu), { kind: "price", cost: 0 });
  assert.deepEqual(priceFor("spent", menu), { kind: "done" });
  assert.equal(priceFor("elsewhere", menu), null);
});

test("a pin draws the token, the lock or done that it is given, and nothing unasked", async () => {
  const pins = [
    pin("open", { price: { kind: "price", cost: 2 } }),
    pin("shut", { price: { kind: "locked" } }),
    pin("spent", { price: { kind: "done" } }),
    pin("quiet"),
  ];
  const page = await withMap(
    pins.map((p) => p.id),
    () => mount(createElement(SitePlan, { pins, onPick() {} })),
  );
  const at = (name: string) =>
    [...page.container.querySelectorAll(".rd-pin")].find(
      (p) => p.querySelector(".rd-pin-name")?.textContent === name,
    )!;
  assert.equal(at("open").querySelector(".cf-token-coin")!.textContent, "2");
  assert.ok(at("shut").classList.contains("rd-pin-locked"));
  assert.ok(at("shut").querySelector(".rd-pin-lock"));
  assert.equal(at("shut").querySelector(".rd-pin-price"), null);
  assert.equal(at("spent").querySelector(".rd-pin-done")!.textContent, "done");
  assert.equal(at("quiet").querySelector(".rd-pin-price"), null);
  await page.unmount();
});

test("a TV pin shows no price while the public plan sends none", async () => {
  const tv = await withMap(SUBJECTS, () => mount(tvWith(SUBJECTS)));
  assert.equal(tv.container.querySelectorAll(".rd-pin").length, 4);
  assert.equal(tv.container.querySelector(".rd-pin-price"), null);
  await tv.unmount();
});

test("the validator accepts the practice manifest and refuses what would misplace or leak", () => {
  const open = { geometryOnly: false };
  assert.equal(manifestProblem(committedManifest(), open), null);
  const broken: Array<[string, (m: MapManifest) => void, RegExp]> = [
    ["x past the edge", (m) => void (m.pins[0].x = 1.2), /pins\[0\]\.x/],
    ["y negative", (m) => void (m.pins[0].y = -0.1), /pins\[0\]\.y/],
    [
      "duplicate subject",
      (m) => void (m.pins[1].subject = m.pins[0].subject),
      /duplicate/,
    ],
    [
      "picture outside the folder",
      (m) => void (m.image.file = "../map.jpg"),
      /image\.file/,
    ],
    [
      "picture in a subfolder",
      (m) => void (m.image.file = "a/b.jpg"),
      /image\.file/,
    ],
    [
      "unknown kind",
      (m) => void ((m.pins[0] as { kind: string }).kind = "ghost"),
      /kind/,
    ],
    [
      "portrait on a place",
      (m) => void (m.pins[0].portrait = "a.webp"),
      /people only/,
    ],
    [
      "portrait path",
      (m) => {
        m.pins[0].kind = "person";
        m.pins[0].portrait = "../a.webp";
      },
      /portrait/,
    ],
    [
      "unknown field",
      (m) => void Object.assign(m.pins[0], { clue: "x" }),
      /clue/,
    ],
    ["no size", (m) => void (m.image.width = 0), /image\.width/],
  ];
  for (const [what, breakIt, says] of broken) {
    const manifest = committedManifest();
    breakIt(manifest);
    assert.match(manifestProblem(manifest, open) ?? "accepted", says, what);
  }
});

test("a manifest from a case's folder may not name a pin (D-153)", () => {
  const manifest = practiceManifest(SUBJECTS);
  assert.equal(manifestProblem(manifest, { geometryOnly: true }), null);
  manifest.pins[2].name = "An invented name";
  assert.match(
    manifestProblem(manifest, { geometryOnly: true }) ?? "accepted",
    /name is not allowed/,
  );
});

test("a picture of another shape than the manifest says is refused", () => {
  const manifest = committedManifest();
  assert.ok(ratioFits(manifest, 1920, 1080));
  assert.ok(ratioFits(manifest, 2688, 1512));
  assert.ok(!ratioFits(manifest, 1920, 1200));
  assert.ok(!ratioFits(manifest, 0, 0));
});

test("with no manifest, or a bad one, every place is in a list and still opens", async () => {
  const bad = practiceManifest(SUBJECTS);
  bad.pins[0].x = 7;
  for (const map of [null, bad]) {
    const picked: string[] = [];
    await quietly(() =>
      withMap(map, async () => {
        const page = await mount(
          createElement(SitePlan, {
            pins: SUBJECTS.map((id) => pin(id)),
            onPick: (id: string) => picked.push(id),
          }),
        );
        assert.equal(page.container.querySelector(".sp-image"), null);
        for (const id of SUBJECTS) await page.click(id);
        await page.unmount();
      }),
    );
    assert.deepEqual(picked, SUBJECTS);
  }
});

test("a manifest fetch that fails once is tried again and the map appears", async () => {
  const delays = MAP_RETRY_MS.splice(0, MAP_RETRY_MS.length, 400, 400, 400);
  const manifest = practiceManifest(SUBJECTS);
  manifest.image = { ...manifest.image, width: 1600, height: 1200 };
  const before = globalThis.fetch;
  let asked = 0;
  let fails = 1;
  globalThis.fetch = (async (input: RequestInfo | URL) => {
    if (!String(input).startsWith("/assets/maps/practice/")) {
      return new Response("", { status: 404 });
    }
    asked += 1;
    if (fails-- > 0) throw new TypeError("network down");
    return new Response(JSON.stringify(manifest));
  }) as typeof fetch;
  resetMaps();
  const wait = (ms: number) =>
    act(() => new Promise<void>((done) => setTimeout(done, ms)));
  try {
    await quietly(async () => {
      const page = await mount(
        createElement(SitePlan, { pins: SUBJECTS.map((id) => pin(id)) }),
      );
      assert.equal(asked, 1);
      for (let i = 0; i < 120; i += 1) {
        if (page.container.querySelector(".sp-image")) break;
        await wait(25);
      }
      assert.ok(page.container.querySelector(".sp-image"));
      assert.equal(asked, 2);
      // The TV's height-fitting rule takes its shape from the manifest.
      const plan = page.container.querySelector<HTMLElement>(".rd-plan")!;
      assert.equal(
        Number(plan.style.getPropertyValue("--sp-aspect")),
        1600 / 1200,
      );
      await page.unmount();

      // And it gives up: the first try and one per delay, then no more.
      resetMaps();
      asked = 0;
      fails = Infinity;
      let logged = 0;
      console.error = (message: unknown) => {
        if (String(message).includes("map manifest")) logged += 1;
      };
      const dark = await mount(
        createElement(SitePlan, { pins: SUBJECTS.map((id) => pin(id)) }),
      );
      await wait(2600);
      assert.equal(asked, 1 + MAP_RETRY_MS.length);
      assert.equal(logged, 1, "said once, not once per try");
      assert.equal(dark.container.querySelector(".sp-image"), null);
      await dark.unmount();
    });
  } finally {
    globalThis.fetch = before;
    MAP_RETRY_MS.splice(0, MAP_RETRY_MS.length, ...delays);
    resetMaps();
  }
});

test("a picture that fails to load, or is the wrong shape, leaves the list", async () => {
  for (const event of ["error", "load"]) {
    await quietly(() =>
      withMap(SUBJECTS, async () => {
        const page = await mount(
          createElement(SitePlan, { pins: SUBJECTS.map((id) => pin(id)) }),
        );
        const image = page.container.querySelector(".sp-image")!;
        Object.defineProperties(image, {
          naturalWidth: { value: 800 },
          naturalHeight: { value: 800 },
        });
        await act(async () => {
          image.dispatchEvent(new window.Event(event));
        });
        assert.equal(page.container.querySelector(".sp-image"), null, event);
        assert.equal(
          page.container.querySelectorAll(".sp-list-row").length,
          SUBJECTS.length,
          event,
        );
        await page.unmount();
      }),
    );
  }
});

test("a subject the manifest does not pin is reachable under the map, with a warning", async () => {
  const warned: string[] = [];
  const { warn } = console;
  console.warn = (message: unknown) => void warned.push(String(message));
  const picked: string[] = [];
  try {
    await withMap(SUBJECTS.slice(1), async () => {
      const page = await mount(
        createElement(SitePlan, {
          pins: SUBJECTS.map((id) => pin(id)),
          onPick: (id: string) => picked.push(id),
        }),
      );
      assert.equal(page.container.querySelectorAll(".rd-pin-spot").length, 3);
      const rows = page.container.querySelectorAll(".sp-list-row");
      assert.equal(rows.length, 1);
      assert.ok(page.text().includes("Also here"));
      await page.click("subj_one");
      await page.unmount();
    });
  } finally {
    console.warn = warn;
  }
  assert.deepEqual(picked, ["subj_one"]);
  assert.ok(warned.some((line) => line.includes("subj_one")));
});

test("a person is a round pin: their portrait when there is one, the icon when not", async () => {
  const manifest = practiceManifest(["someone"]);
  manifest.pins[0].kind = "person";
  manifest.pins[0].icon = "person";
  manifest.pins[0].portrait = "someone.webp";
  await withMap(manifest, async () => {
    const page = await mount(
      createElement(SitePlan, { pins: [pin("someone")] }),
    );
    const person = page.container.querySelector(".rd-pin-person")!;
    const face = person.querySelector("img")!;
    assert.equal(
      face.getAttribute("src"),
      "/assets/maps/practice/portraits/someone.webp",
    );
    await act(async () => {
      face.dispatchEvent(new window.Event("error"));
    });
    assert.equal(person.querySelector("img"), null);
    assert.ok(person.querySelector(".rd-pin-glyph"));
    await page.unmount();
  });
});

test("portrait slots are named by the person's ID and nothing else", () => {
  assert.deepEqual(portraitSlots("person_a1", "neutral", PORTRAIT_FOLDERS), [
    "/assets/local-case/map/portraits/person_a1.webp",
    "/assets/images/portraits/person_a1.webp",
  ]);
  assert.match(
    portraitSlots("person_a1", "rattled", PORTRAIT_FOLDERS)[0],
    /person_a1-rattled\.webp$/,
  );
  assert.deepEqual(portraitSlots("../secret", "neutral", PORTRAIT_FOLDERS), []);
});

test("zoom stays between 1 and 3, keeps the point under the fingers and covers the frame", () => {
  const [width, height] = [351, 197];
  assert.equal(zoomTo(WHOLE, 9, 100, 100, width, height).scale, 3);
  assert.equal(zoomTo(WHOLE, 0.2, 100, 100, width, height).scale, 1);
  assert.deepEqual(clampView({ scale: 1, x: -80, y: -40 }, width, height), {
    scale: 1,
    x: 0,
    y: 0,
  });
  const zoomed = zoomTo(WHOLE, 2, 120, 90, width, height);
  assert.equal(zoomed.x, -120);
  const far = clampView({ scale: 3, x: -9999, y: -9999 }, width, height);
  assert.equal(far.x, -(width * 2));
  assert.equal(far.y, -(height * 3 - 440));
});

test("the practice manifest is valid, its picture is committed, and its subjects are practice ones", () => {
  const manifest = committedManifest();
  assert.equal(manifestProblem(manifest, { geometryOnly: false }), null);
  assert.ok(existsSync(join(PRACTICE_FOLDER, manifest.image.file)));
  for (const p of manifest.pins) assert.match(p.subject, /^practice_/);
});

const git = (...args: string[]) =>
  execFileSync("git", args, { cwd: root, encoding: "utf8" });

test("a case's map, manifest and portraits cannot be committed (D-153)", () => {
  const folder = "dashboard/public/assets/local-case";
  assert.equal(git("ls-files", folder), "");
  for (const file of [
    "map/manifest.json",
    "map/map.jpg",
    "map/portraits/x.webp",
  ]) {
    assert.equal(
      git("check-ignore", `${folder}/${file}`).trim(),
      `${folder}/${file}`,
    );
  }
});

// Every picture that is allowed to be in git under public/assets. A case's map
// cannot come in under another name without a reviewer seeing it added here.
const COMMITTED_PICTURES = [
  "images/B-01.jpg",
  "images/T-01.jpg",
  "images/T-02.jpg",
  "images/T-03.jpg",
  "images/T-04.jpg",
  "images/T-05.jpg",
  "images/T-06.jpg",
  "images/T-07.jpg",
  "images/T-08.jpg",
  "images/vesper-head.jpg",
  "maps/practice/map.jpg",
  "search-scene/practice/scene.jpg",
];

test("only allowlisted pictures and practice manifests are committed (D-153)", () => {
  const tracked = git("ls-files", "dashboard/public/assets")
    .split("\n")
    .filter(Boolean)
    .map((path) => path.replace("dashboard/public/assets/", ""));
  const pictures = tracked.filter(
    (path) => !/\.(mp3|flac|wav|md|json)$/i.test(path),
  );
  assert.deepEqual(
    pictures.filter((path) => !COMMITTED_PICTURES.includes(path)),
    [],
  );
  for (const path of tracked.filter((p) => p.endsWith(".json"))) {
    const value = JSON.parse(
      readFileSync(join(dashboard, "public", "assets", path), "utf8"),
    ) as { pins?: Array<{ subject: string }> };
    for (const p of value.pins ?? []) assert.match(p.subject, /^practice_/);
  }
});

// --- in a real browser -----------------------------------------------------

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

interface Box {
  left: number;
  top: number;
  width: number;
  height: number;
}
interface Measured {
  image: Box;
  frame: Box;
  spots: Array<{
    name: string;
    x: number;
    y: number;
    ring: Box;
    label: Box | null;
    fontPx: number;
  }>;
}
interface Report {
  whole: Measured | null;
  zoomed?: Record<string, Measured | null>;
  stopsAt3?: boolean;
  sideways?: boolean;
  panOpened?: boolean;
  tapOpened?: boolean;
  also?: Array<{ text: string; visible: boolean }>;
  focused?: Array<{ scroll: number[]; inside: boolean }>;
}

// The map's test page, built and served: the address of each page, and how to
// stop serving them.
async function servePage(
  mode: "tv" | "phone" | "touch",
  width: number,
  height: number,
  unpinned?: string,
) {
  const out = join(dashboard, "node_modules", ".cache", "map-plate");
  mkdirSync(out, { recursive: true });
  await build({
    entryPoints: [join(dashboard, "tests", "browser", "map-plate.entry.tsx")],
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
  const manifest = committedManifest();
  const config = {
    manifest: "/assets/maps/practice/manifest.json",
    names: Object.fromEntries(manifest.pins.map((p) => [p.subject, p.name])),
    unpinned,
  };
  const pages: Record<string, string> = {
    "/frame.html":
      '<!doctype html><meta charset="utf-8">' +
      '<meta name="viewport" content="width=device-width">' +
      '<link rel="stylesheet" href="/page.css"><body>' +
      `<script>window.__cfg=${JSON.stringify(config)}</script>` +
      '<script src="/page.js"></script>',
    "/":
      '<!doctype html><meta charset="utf-8"><body style="margin:0"><script>' +
      'addEventListener("message", (e) => {' +
      'const p = document.createElement("pre"); p.id = "map-report";' +
      "p.textContent = encodeURIComponent(JSON.stringify(e.data));" +
      "document.body.append(p); });" +
      'const f = document.createElement("iframe");' +
      `f.style.cssText = "border:0;width:${width}px;height:${height}px";` +
      `f.src = "/frame.html#${mode}"; document.body.append(f);</script>`,
  };
  const types: Record<string, string> = {
    ".js": "text/javascript",
    ".css": "text/css",
    ".json": "application/json",
    ".jpg": "image/jpeg",
  };
  const practice = "/assets/maps/practice/";
  const server = createServer((request, response) => {
    const path = new URL(request.url ?? "/", "http://x").pathname;
    if (pages[path]) {
      response.writeHead(200, { "content-type": "text/html" });
      return response.end(pages[path]);
    }
    const file =
      path === "/page.js" || path === "/page.css"
        ? join(out, path)
        : [`${practice}manifest.json`, `${practice}map.jpg`].includes(path)
          ? join(dashboard, "public", path)
          : null;
    if (!file || !existsSync(file)) {
      response.writeHead(404);
      return response.end();
    }
    response.writeHead(200, { "content-type": types[extname(file)] });
    response.end(readFileSync(file));
  });
  await new Promise<void>((done) => server.listen(0, "127.0.0.1", done));
  return {
    origin: `http://127.0.0.1:${(server.address() as AddressInfo).port}`,
    close: () => void server.close(),
  };
}

// Draws one screen at one size, in a frame of exactly that size, and returns
// what the page measured.
async function draw(
  browser: string,
  mode: "tv" | "phone",
  width: number,
  height: number,
  unpinned?: string,
): Promise<Report> {
  const served = await servePage(mode, width, height, unpinned);
  const profile = mkdtempSync(join(tmpdir(), "map-plate-"));
  try {
    const stdout = await new Promise<string>((done, fail) => {
      const run = spawn(
        browser,
        [
          "--headless=new",
          "--disable-gpu",
          "--hide-scrollbars",
          "--no-first-run",
          ...(process.env.CI ? ["--no-sandbox"] : []),
          `--user-data-dir=${profile}`,
          "--window-size=2100,1400",
          "--virtual-time-budget=120000",
          "--dump-dom",
          `${served.origin}/`,
        ],
        { stdio: ["ignore", "pipe", "ignore"], timeout: 180_000 },
      );
      let text = "";
      run.stdout.on("data", (chunk) => (text += String(chunk)));
      run.on("error", fail);
      run.on("close", () => done(text));
    });
    const found = /<pre id="map-report">([^<]*)<\/pre>/.exec(stdout);
    assert.ok(found, `the browser gave no report for ${mode} at ${width}`);
    return JSON.parse(decodeURIComponent(found[1])) as Report;
  } finally {
    served.close();
    rmSync(profile, { recursive: true, force: true, maxRetries: 5 });
  }
}

function offSpot(measured: Measured | null | undefined, tag: string): string[] {
  if (!measured) return [`${tag}: no map was drawn`];
  const manifest = committedManifest();
  const places = manifest.pins.filter((p) => p.kind !== "person");
  if (measured.spots.length !== places.length) {
    return [`${tag}: ${measured.spots.length} pins, not ${places.length}`];
  }
  return places.flatMap((p) => {
    const spot = measured.spots.find((s) => s.name === p.name);
    if (!spot) return [`${tag}: ${p.name} is not drawn`];
    const off = Math.max(Math.abs(spot.x - p.x), Math.abs(spot.y - p.y));
    return off > 0.005
      ? [`${tag}: ${p.name} is ${(off * 100).toFixed(2)}% off its spot`]
      : [];
  });
}

for (const [width, height] of [
  [1920, 1080],
  [1280, 720],
]) {
  test(`in a real browser, the TV's pins are on their spots and no names collide at ${width} by ${height}`, async (t) => {
    const browser = findBrowser();
    if (!browser) {
      assert.ok(!process.env.CI, "CI must have a Chrome to measure with");
      t.skip("no Chrome or Chromium here; set CHROME_PATH to run this");
      return;
    }
    const { whole } = await draw(browser, "tv", width, height);
    const wrong = offSpot(whole, `${width}`);
    const labels = (whole?.spots ?? []).flatMap((s) =>
      s.label ? [{ name: s.name, box: s.label }] : [],
    );
    assert.equal(
      labels.length,
      whole?.spots.length,
      "every TV pin wears a name",
    );
    const rings = (whole?.spots ?? []).map((s) => ({
      name: s.name,
      box: s.ring,
    }));
    for (const [i, a] of labels.entries()) {
      // A name may touch neither another name nor another place's pin.
      const others = rings.filter((r) => r.name !== a.name);
      for (const b of [...labels.slice(i + 1), ...others]) {
        const w =
          Math.min(a.box.left + a.box.width, b.box.left + b.box.width) -
          Math.max(a.box.left, b.box.left);
        const h =
          Math.min(a.box.top + a.box.height, b.box.top + b.box.height) -
          Math.max(a.box.top, b.box.top);
        if (w > 1 && h > 1) wrong.push(`"${a.name}" overlaps "${b.name}"`);
      }
    }
    assert.deepEqual(wrong, []);
  });
}

for (const [width, height] of [
  [1920, 1080],
  [1280, 720],
]) {
  test(`in a real browser, a place the map has no pin for can be read on the TV at ${width} by ${height}`, async (t) => {
    const browser = findBrowser();
    if (!browser) {
      assert.ok(!process.env.CI, "CI must have a Chrome to measure with");
      t.skip("no Chrome or Chromium here; set CHROME_PATH to run this");
      return;
    }
    const { whole, also } = await draw(
      browser,
      "tv",
      width,
      height,
      "The back porch",
    );
    assert.deepEqual(offSpot(whole, `${width}`), []);
    assert.deepEqual(also, [
      { text: "Also here", visible: true },
      { text: "The back porch", visible: true },
    ]);
  });
}

test("in a real browser, a phone's pins stay on their spots whole and zoomed to 3x, and a pan opens nothing", async (t) => {
  const browser = findBrowser();
  if (!browser) {
    assert.ok(!process.env.CI, "CI must have a Chrome to measure with");
    t.skip("no Chrome or Chromium here; set CHROME_PATH to run this");
    return;
  }
  const report = await draw(browser, "phone", 375, 812);
  assert.deepEqual(
    [
      ...offSpot(report.whole, "1x"),
      ...["1.5", "2", "2.5", "3"].flatMap((scale) =>
        offSpot(report.zoomed?.[scale], `${scale}x`),
      ),
    ],
    [],
  );
  const whole = report.whole!;
  assert.ok(
    whole.spots.every((s) => s.label === null),
    "unzoomed, a phone shows no names",
  );
  const near = report.zoomed!["3"]!;
  assert.ok(Math.abs(near.image.width / whole.image.width - 3) < 0.02);
  assert.ok(
    near.spots.every((s) => s.label !== null),
    "past 2x, every name shows",
  );
  assert.ok(report.stopsAt3, "the zoom stops at 3x");
  assert.equal(report.sideways, false, "the page does not scroll sideways");
  assert.equal(report.panOpened, false, "a pan opens no place");
  assert.equal(report.tapOpened, true, "a tap opens the place");
  // Keyboard or screen-reader focus on a pin outside the zoomed frame moves the
  // view to the pin, and leaves nothing scrolled that the pan cannot undo.
  assert.deepEqual(
    report.focused,
    whole.spots.map(() => ({ scroll: [0, 0, 0, 0], inside: true })),
  );
});

// Real fingers, over the DevTools protocol: what the browser claims for itself
// and where a tap's focus lands cannot be told from events a page makes up.
test("in a real browser, with real touches: one finger scrolls the page, a vertical pinch zooms, and a pin half off the frame opens without the map jumping", async (t) => {
  const browser = findBrowser();
  if (!browser) {
    assert.ok(!process.env.CI, "CI must have a Chrome to measure with");
    t.skip("no Chrome or Chromium here; set CHROME_PATH to run this");
    return;
  }
  const served = await servePage("touch", 375, 812);
  const page = await openChrome(browser);
  const wait = (ms: number) => new Promise((done) => setTimeout(done, ms));
  type Finger = [number, number];
  const touch = (type: string, fingers: Finger[]) =>
    page.send("Input.dispatchTouchEvent", {
      type,
      touchPoints: fingers.map(([x, y], id) => ({ x, y, id })),
    });
  const drag = async (from: Finger[], to: Finger[]) => {
    await touch("touchStart", from);
    for (let i = 1; i <= 12; i += 1) {
      await wait(40);
      await touch(
        "touchMove",
        from.map(([x, y], f) => [
          x + ((to[f][0] - x) * i) / 12,
          y + ((to[f][1] - y) * i) / 12,
        ]),
      );
    }
    await wait(120);
    await touch("touchEnd", []);
    await wait(500);
  };
  const scale = () =>
    page.run<number>(
      `new DOMMatrix(getComputedStyle(document.querySelector(".sp-layer")).transform).a`,
    );
  try {
    await page.send("Emulation.setDeviceMetricsOverride", {
      width: 375,
      height: 812,
      deviceScaleFactor: 1,
      mobile: true,
    });
    await page.send("Emulation.setTouchEmulationEnabled", {
      enabled: true,
      maxTouchPoints: 5,
    });
    await page.send("Page.navigate", {
      url: `${served.origin}/frame.html#touch`,
    });
    for (let i = 0; i < 300; i += 1) {
      if (await page.run<boolean>("!!window.__report").catch(() => false))
        break;
      await wait(200);
    }
    await page.run(
      `window.scrollTo(0, document.querySelector(".sp-view").getBoundingClientRect().top + scrollY - 250)`,
    );
    await wait(500);
    const frame = () =>
      page.run<{ x: number; y: number; width: number; height: number }>(
        `document.querySelector(".sp-view").getBoundingClientRect().toJSON()`,
      );

    let box = await frame();
    const before = await page.run<number>("scrollY");
    const bare: Finger = [box.x + 6, box.y + box.height - 6];
    await drag([bare], [[bare[0], bare[1] - 150]]);
    const after = await page.run<number>("scrollY");
    assert.ok(after > before + 50, "one finger at 1x scrolls the page");
    assert.equal(await scale(), 1);

    await page.run(`window.scrollTo(0, ${before})`);
    await wait(500);
    box = await frame();
    const mid = box.x + box.width / 2;
    const cy = box.y + box.height / 2;
    // Two fingers spreading up and down: left to itself, pan-y lets the browser
    // take that for a scroll.
    await drag(
      [
        [mid, cy - 15],
        [mid, cy + 15],
      ],
      [
        [mid, cy - 90],
        [mid, cy + 90],
      ],
    );
    assert.ok((await scale()) > 1.5, "a vertical pinch from 1x zooms");
    assert.equal(await page.run<number>("scrollY"), before);

    // To 3x, then pan until a pin hangs 14px over the frame's left edge.
    for (let i = 0; i < 4; i += 1) {
      await page.run(
        `document.querySelector('[aria-label="Zoom in"]').click()`,
      );
      await wait(300);
    }
    assert.equal(await scale(), 3);
    await page.run(
      `window.scrollTo(0, document.querySelector(".sp-view").getBoundingClientRect().top + scrollY - 200)`,
    );
    await wait(500);
    const plan = await page.run<{ index: number; dx: number } | null>(`(() => {
      const view = document.querySelector(".sp-view").getBoundingClientRect();
      const layer = document.querySelector(".sp-layer").getBoundingClientRect();
      const pins = [...document.querySelectorAll(".rd-pin-spot button.rd-pin")];
      for (const [index, pin] of pins.entries()) {
        const at = pin.getBoundingClientRect();
        const dx = view.x - 14 - at.x;
        const y = at.y + at.height / 2;
        if (y < view.y + 30 || y > view.bottom - 30) continue;
        if (Math.abs(dx) < 30 || Math.abs(dx) > 250) continue;
        if (layer.x + dx > view.x || layer.right + dx < view.right) continue;
        return { index, dx };
      }
      return null;
    })()`);
    assert.ok(plan, "a pin can be panned to the frame's edge");
    box = await frame();
    const startX = plan.dx < 0 ? box.x + box.width - 20 : box.x + 20;
    await drag([[startX, box.y + 12]], [[startX + plan.dx, box.y + 12]]);
    const edge = await page.run<{
      over: number;
      x: number;
      y: number;
    }>(`(() => {
      const view = document.querySelector(".sp-view").getBoundingClientRect();
      const at = document.querySelectorAll(".rd-pin-spot button.rd-pin")[${plan.index}].getBoundingClientRect();
      window.__moves = [];
      const layer = document.querySelector(".sp-layer");
      let last = layer.style.transform;
      new MutationObserver(() => {
        if (layer.style.transform !== last) window.__moves.push(layer.style.transform);
        last = layer.style.transform;
      }).observe(layer, { attributes: true, attributeFilter: ["style"] });
      return { over: view.x - at.x, x: (view.x + at.right) / 2, y: at.y + at.height / 2 };
    })()`);
    assert.ok(Math.abs(edge.over - 14) < 3, `the pin is ${edge.over}px over`);
    assert.equal(
      await page.run(`document.querySelector(".rd-place") !== null`),
      false,
    );
    await touch("touchStart", [[edge.x, edge.y]]);
    await wait(80);
    await touch("touchEnd", []);
    await wait(900);
    assert.deepEqual(
      await page.run("window.__moves"),
      [],
      "the view did not jump",
    );
    assert.ok(
      await page.run(`document.querySelector(".rd-place") !== null`),
      "the tap opened the place",
    );
  } finally {
    await page.close();
    served.close();
  }
});
