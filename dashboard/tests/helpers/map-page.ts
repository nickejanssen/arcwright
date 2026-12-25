// The real map over http in a real browser, for the tests that measure or watch
// it: one page of tests/browser/, in a frame of exactly the size asked for.

import assert from "node:assert/strict";
import { spawn } from "node:child_process";
import {
  existsSync,
  mkdirSync,
  mkdtempSync,
  readFileSync,
  rmSync,
} from "node:fs";
import { createServer } from "node:http";
import type { AddressInfo } from "node:net";
import { tmpdir } from "node:os";
import { extname, join } from "node:path";
import { build } from "esbuild";
import { committedManifest } from "./map-fixtures.js";

const dashboard = process.env.DASHBOARD_DIR ?? process.cwd();

export function findBrowser(): string | null {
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

// Each page is built once, however many tests draw it.
const built = new Map<string, Promise<string>>();

async function bundle(entry: string): Promise<string> {
  const out = join(dashboard, "node_modules", ".cache", entry);
  mkdirSync(out, { recursive: true });
  await build({
    entryPoints: [join(dashboard, "tests", "browser", `${entry}.entry.tsx`)],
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
  return out;
}

function bundled(entry: string): Promise<string> {
  const ready = built.get(entry) ?? bundle(entry);
  built.set(entry, ready);
  return ready;
}

// The map's test page, built and served: the address of each page, and how to
// stop serving them.
export async function servePage(
  entry: string,
  mode: string,
  width: number,
  height: number,
  unpinned?: string,
) {
  const out = await bundled(entry);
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
export async function drawPage<T>(
  browser: string,
  entry: string,
  mode: string,
  width: number,
  height: number,
  unpinned?: string,
): Promise<T> {
  const served = await servePage(entry, mode, width, height, unpinned);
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
          "--virtual-time-budget=600000",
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
    return JSON.parse(decodeURIComponent(found[1])) as T;
  } finally {
    served.close();
    rmSync(profile, { recursive: true, force: true, maxRetries: 5 });
  }
}
