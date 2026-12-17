// A valid map for tests that draw the site plan: the committed practice
// manifest, re-pinned with the subjects a test invents.

import { readFileSync } from "node:fs";
import { join } from "node:path";
import { resetMaps } from "../../src/art/sitePlan.js";
import type { MapManifest } from "../../src/art/sitePlan.js";

const dashboard = process.env.DASHBOARD_DIR ?? process.cwd();

export const PRACTICE_FOLDER = join(
  dashboard,
  "public",
  "assets",
  "maps",
  "practice",
);

export function committedManifest(): MapManifest {
  return JSON.parse(
    readFileSync(join(PRACTICE_FOLDER, "manifest.json"), "utf8"),
  ) as MapManifest;
}

export function practiceManifest(subjects: readonly string[]): MapManifest {
  const manifest = committedManifest();
  manifest.pins = subjects.map((subject, i) => ({
    subject,
    kind: "place",
    x: (i + 1) / (subjects.length + 1),
    y: (i + 1) / (subjects.length + 1),
    icon: "place",
    label: "below",
  }));
  return manifest;
}

// Runs `run` with the manifest served where the practice map lives (and no
// case map), and every other request passed on as before.
export async function withMap<T>(
  map: MapManifest | readonly string[] | null,
  run: () => Promise<T>,
): Promise<T> {
  const manifest = Array.isArray(map)
    ? practiceManifest(map as string[])
    : (map as MapManifest | null);
  const before = globalThis.fetch;
  const serve = (async (input: RequestInfo | URL, init?: RequestInit) => {
    const url = String(input);
    if (!url.startsWith("/assets/") || !url.endsWith("/manifest.json")) {
      return before(input, init);
    }
    return manifest && url.startsWith("/assets/maps/practice/")
      ? new Response(JSON.stringify(manifest))
      : new Response("", { status: 404 });
  }) as typeof fetch;
  globalThis.fetch = serve;
  resetMaps();
  try {
    return await run();
  } finally {
    globalThis.fetch = before;
  }
}
