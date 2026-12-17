// The case-file design system (AW-436): each shared component draws each of its
// states from what it is given. The Sheet has its own file (sheet.test.tsx).

import assert from "node:assert/strict";
import { readdirSync, readFileSync } from "node:fs";
import { join, sep } from "node:path";
import test from "node:test";

import { mount } from "./helpers/dom.js";

import { createElement as h } from "react";
import AgencyLedger from "../src/shell/AgencyLedger.js";
import type { LedgerPlayer } from "../src/shell/AgencyLedger.js";
import Folder from "../src/shell/Folder.js";
import MapPlate from "../src/shell/MapPlate.js";
import RedactionBar from "../src/shell/RedactionBar.js";
import SleuthToken from "../src/shell/SleuthToken.js";
import Stamp from "../src/shell/Stamp.js";
import VesperBar from "../src/shell/VesperBar.js";

const dashboard = process.env.DASHBOARD_DIR ?? process.cwd();

for (const tone of ["manila", "plum"] as const) {
  test(`Folder, ${tone}: tab, title and contents`, async () => {
    const page = await mount(
      h(Folder, { tab: "Brief", title: "The trifle", tone }, h("p", null, "A")),
    );
    const folder = page.container.querySelector(`section.cf-folder-${tone}`);
    assert.ok(folder);
    assert.equal(folder.querySelector(".cf-folder-tab")?.textContent, "Brief");
    assert.equal(
      folder.querySelector(".cf-folder-title")?.textContent,
      "The trifle",
    );
    assert.ok(folder.textContent?.includes("A"));
    await page.unmount();
  });
}

test("Folder as a fieldset names itself with a legend", async () => {
  const page = await mount(h(Folder, { tab: "Who", as: "fieldset" }, "body"));
  const folder = page.container.querySelector("fieldset.cf-folder");
  assert.equal(folder?.querySelector("legend")?.textContent, "Who");
  assert.equal(page.container.querySelector(".cf-folder-title"), null);
  await page.unmount();
});

for (const tone of ["danger", "gold", "ink"] as const) {
  for (const size of ["s", "m", "l"] as const) {
    test(`Stamp, ${tone} ${size}`, async () => {
      const page = await mount(h(Stamp, { label: "Solved", tone, size }));
      const stamp = page.container.querySelector(".cf-stamp");
      assert.equal(stamp?.textContent, "Solved");
      assert.ok(stamp?.classList.contains(`cf-stamp-${tone}`));
      assert.ok(stamp?.classList.contains(`cf-stamp-${size}`));
      assert.ok(!stamp?.classList.contains("cf-stamp-landing"));
      await page.unmount();
    });
  }
}

test("Stamp lands only when asked to, and not under reduced motion", async () => {
  const page = await mount(h(Stamp, { label: "Solved", animate: true }));
  assert.ok(page.container.querySelector(".cf-stamp-landing"));
  await page.unmount();
  const css = readFileSync(
    join(dashboard, "src", "styles", "case-file.css"),
    "utf8",
  );
  const reduced = css.slice(
    css.indexOf("@media (prefers-reduced-motion: reduce)"),
  );
  assert.match(reduced, /\.cf-stamp-landing[^{]*\{[^}]*animation:\s*none/);
});

test("RedactionBar draws none of its children while it has none to show", async () => {
  const page = await mount(h(RedactionBar, { label: "Not known yet" }));
  const bar = page.container.querySelector(".cf-redacted");
  assert.equal(bar?.getAttribute("role"), "img");
  assert.equal(bar?.getAttribute("aria-label"), "Not known yet");
  assert.equal(page.text(), "");
  await page.unmount();
});

test("RedactionBar does not render its children while redacted", async () => {
  const page = await mount(
    h(RedactionBar, { label: "Not known yet", redacted: true }, "Secret"),
  );
  assert.ok(page.container.querySelector(".cf-redacted"));
  assert.ok(!page.container.innerHTML.includes("Secret"));
  await page.unmount();
});

test("RedactionBar, revealed, shows its children", async () => {
  const page = await mount(h(RedactionBar, { label: "Where" }, "The pantry"));
  assert.equal(page.container.querySelector(".cf-redacted"), null);
  assert.equal(page.text(), "The pantry");
  await page.unmount();
});

for (const [kind, shown] of [
  ["price", "2"],
  ["prize", "+2"],
  ["balance", "2"],
] as const) {
  for (const size of ["s", "m", "l"] as const) {
    test(`SleuthToken, ${kind} ${size}: its shape and its sign`, async () => {
      const page = await mount(
        h(SleuthToken, { count: 2, kind, size, label: "sleuths" }),
      );
      const token = page.container.querySelector(".cf-token");
      assert.ok(token?.classList.contains(`cf-token-${kind}`));
      assert.ok(token?.classList.contains(`cf-token-${size}`));
      assert.equal(token?.querySelector(".cf-token-coin")?.textContent, shown);
      assert.equal(
        token?.querySelector(".cf-token-label")?.textContent,
        "sleuths",
      );
      assert.ok(!token?.hasAttribute("data-disabled"));
      await page.unmount();
    });
  }
}

test("SleuthToken, disabled", async () => {
  const page = await mount(
    h(SleuthToken, {
      count: 1,
      kind: "price",
      label: "sleuth",
      disabled: true,
    }),
  );
  assert.ok(page.container.querySelector(".cf-token[data-disabled]"));
  await page.unmount();
});

test("MapPlate, empty: a title and a frame of the given shape", async () => {
  const page = await mount(h(MapPlate, { title: "The house", aspect: 1.5 }));
  const frame = page.container.querySelector<HTMLElement>(".cf-map-frame");
  assert.ok(frame);
  assert.equal(frame.style.getPropertyValue("--cf-aspect"), "1.5");
  assert.equal(frame.children.length, 0);
  assert.equal(page.container.querySelector(".cf-map-legend"), null);
  assert.ok(page.text().includes("The house"));
  await page.unmount();
});

test("MapPlate, with content and a key", async () => {
  const page = await mount(
    h(
      MapPlate,
      { title: "The house", aspect: 4 / 3, legend: "A key" },
      h("i", { id: "pin" }),
    ),
  );
  assert.ok(page.container.querySelector(".cf-map-frame #pin"));
  assert.equal(
    page.container.querySelector(".cf-map-legend")?.textContent,
    "A key",
  );
  await page.unmount();
});

test("VesperBar with no portrait has an empty slot and no image", async () => {
  const page = await mount(h(VesperBar, { name: "Vesper", line: "Hello." }));
  assert.ok(page.container.querySelector(".cf-vesper-face"));
  assert.equal(page.container.querySelector("img"), null);
  await page.unmount();
});

test("VesperBar with a portrait draws it, unlabelled beside his name", async () => {
  const page = await mount(
    h(VesperBar, {
      name: "Vesper",
      role: "Agency Director",
      line: "Hello.",
      portraitSrc: "/face.jpg",
    }),
  );
  const img = page.container.querySelector(".cf-vesper-face img");
  assert.equal(img?.getAttribute("src"), "/face.jpg");
  assert.equal(img?.getAttribute("alt"), "");
  assert.ok(page.text().includes("Agency Director"));
  await page.unmount();
});

test("VesperBar has one polite live caption, with a line, a long line or none", async () => {
  const long = "Pets, ".repeat(60).trim();
  const page = await mount(h(VesperBar, { name: "Vesper", line: "Hello." }));
  for (const line of ["Hello.", long, null]) {
    await page.rerender(h(VesperBar, { name: "Vesper", line }));
    const live = page.container.querySelectorAll('[aria-live="polite"]');
    assert.equal(live.length, 1);
    assert.equal(live[0].textContent, line ?? "");
  }
  await page.unmount();
});

const NAMES = ["Ada", "Ben", "Cy", "Dot"];
const players = (count: number): LedgerPlayer[] =>
  NAMES.slice(0, count).map((name, i) => ({
    id: `p${i}`,
    name,
    seat: (i + 1) as LedgerPlayer["seat"],
    sleuths: i + 2,
    wins: i,
  }));
const labels = {
  sleuths: (n: number) => (n === 1 ? "sleuth" : "sleuths"),
  wins: (n: number) => (n === 1 ? "win" : "wins"),
};

for (const [count, sleuths, wins] of [
  [0, "0 sleuths", "0 wins"],
  [1, "1 sleuth", "1 win"],
  [2, "2 sleuths", "2 wins"],
] as const) {
  test(`AgencyLedger says "${sleuths}" and "${wins}"`, async () => {
    const page = await mount(
      h(AgencyLedger, {
        players: [
          { id: "a", name: "Ada", seat: 1, sleuths: count, wins: count },
        ],
        labels,
      }),
    );
    const counts = [
      ...page.container.querySelectorAll(".cf-ledger-counts > span"),
    ].map((span) => span.textContent);
    assert.deepEqual(counts, [sleuths, wins]);
    await page.unmount();
  });
}

for (const count of [2, 3, 4]) {
  test(`AgencyLedger, ${count} players: each shows seat, name and counts`, async () => {
    const page = await mount(
      h(AgencyLedger, { players: players(count), labels }),
    );
    const cards = page.container.querySelectorAll(".cf-ledger-player");
    assert.equal(cards.length, count);
    cards.forEach((card, i) => {
      assert.equal(card.getAttribute("data-seat"), String(i + 1));
      assert.equal(
        card.querySelector(".cf-ledger-seat")?.textContent,
        String(i + 1),
      );
      assert.equal(
        card.querySelector(".cf-ledger-name")?.textContent,
        NAMES[i],
      );
      assert.ok(card.textContent?.includes(`${i + 2} sleuths`));
      assert.ok(card.textContent?.includes(`${i} ${labels.wins(i)}`));
    });
    await page.unmount();
  });
}

test("AgencyLedger keeps a long name whole and shows a leader note", async () => {
  const name = "Bartholomew Featherstonehaugh";
  const page = await mount(
    h(AgencyLedger, {
      players: [
        { id: "a", name, seat: 1, sleuths: 5, wins: 2, note: "In front" },
        ...players(2).slice(1),
      ],
      labels,
    }),
  );
  const first = page.container.querySelector(".cf-ledger-player");
  assert.equal(first?.querySelector(".cf-ledger-name")?.textContent, name);
  assert.equal(
    first?.querySelector(".cf-ledger-note")?.textContent,
    "In front",
  );
  assert.equal(page.container.querySelectorAll(".cf-ledger-note").length, 1);
  await page.unmount();
});

test("nothing that ships imports the gallery", () => {
  const found: string[] = [];
  const walk = (dir: string) => {
    for (const entry of readdirSync(dir, { withFileTypes: true })) {
      const path = join(dir, entry.name);
      if (entry.isDirectory()) {
        if (!path.endsWith(`src${sep}gallery`)) walk(path);
      } else if (/\.(tsx?|css)$/.test(entry.name)) {
        if (/["'][^"']*gallery[^"']*["']/.test(readFileSync(path, "utf8"))) {
          found.push(path);
        }
      }
    }
  };
  walk(join(dashboard, "src"));
  assert.deepEqual(found, []);
});
