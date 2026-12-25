// AW-436: the shared parts hold their words at the sizes people will see them:
// a 1920 by 1080 television, a 1280 by 720 one and a 375px phone. Uses the
// Chrome or Chromium already installed, as tv-zones.test.tsx does; without one
// it is skipped on a developer's machine and fails in CI.

import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import {
  existsSync,
  mkdirSync,
  mkdtempSync,
  rmSync,
  writeFileSync,
} from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import test from "node:test";
import { pathToFileURL } from "node:url";

import { build } from "esbuild";

const dashboard = process.env.DASHBOARD_DIR ?? process.cwd();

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

async function galleryPage(): Promise<string> {
  const out = join(dashboard, "node_modules", ".cache", "gallery-fit");
  mkdirSync(out, { recursive: true });
  await build({
    entryPoints: [join(dashboard, "tests", "browser", "gallery-fit.entry.tsx")],
    outfile: join(out, "page.js"),
    bundle: true,
    format: "iife",
    platform: "browser",
    jsx: "automatic",
    logLevel: "error",
    loader: { ".woff2": "dataurl", ".ttf": "dataurl" },
    define: {
      "process.env.NODE_ENV": '"production"',
      "import.meta.env": "{}",
    },
  });
  const page = join(out, "page.html");
  writeFileSync(
    page,
    '<!doctype html><meta charset="utf-8">' +
      '<link rel="stylesheet" href="page.css"><body><div id="root"></div>' +
      '<script src="page.js"></script>',
  );
  return page;
}

const SIZES = [
  { name: "a 1920 by 1080 television", window: "1920,1080", hash: "tv" },
  { name: "a 1280 by 720 television", window: "1280,720", hash: "tv" },
  { name: "a 375px phone", window: "500,900", hash: "phone" },
];

test("in a real browser, the shared parts fit at TV and phone sizes", async (t) => {
  const browser = findBrowser();
  if (!browser) {
    assert.ok(!process.env.CI, "CI must have a Chrome to measure with");
    t.skip("no Chrome or Chromium here; set CHROME_PATH to run this");
    return;
  }
  const page = await galleryPage();
  const wrong: string[] = [];
  for (const size of SIZES) {
    const profile = mkdtempSync(join(tmpdir(), "gallery-fit-"));
    try {
      const run = spawnSync(
        browser,
        [
          "--headless=new",
          "--disable-gpu",
          "--hide-scrollbars",
          "--no-first-run",
          "--force-prefers-reduced-motion",
          ...(process.env.CI ? ["--no-sandbox"] : []),
          `--user-data-dir=${profile}`,
          `--window-size=${size.window}`,
          "--virtual-time-budget=30000",
          "--dump-dom",
          `${pathToFileURL(page).href}#${size.hash}`,
        ],
        { encoding: "utf8", timeout: 120_000, maxBuffer: 64 * 1024 * 1024 },
      );
      const found = /<pre id="fit-report">([^<]*)<\/pre>/.exec(
        run.stdout ?? "",
      );
      assert.ok(
        found,
        `the browser gave no report: ${run.error ?? run.stderr}`,
      );
      const problems = JSON.parse(decodeURIComponent(found[1])) as string[];
      wrong.push(...problems.map((p) => `${size.name}: ${p}`));
    } finally {
      rmSync(profile, { recursive: true, force: true, maxRetries: 5 });
    }
  }
  assert.deepEqual(wrong, []);
});
