// The phone's confirmation surface (AW-436) and the two Last Call confirmations
// that borrow its look until they are rebuilt on it (#677, AW-418).

import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { join } from "node:path";
import test from "node:test";

import { mount, settle } from "./helpers/dom.js";

import { act, createElement as h } from "react";
import type { TheoryForm } from "../src/api/endgame.js";
import ReportCards from "../src/screens/endgame/ReportCards.js";
import ConfirmDialog from "../src/shell/ConfirmDialog.js";
import Sheet from "../src/shell/Sheet.js";

const dashboard = process.env.DASHBOARD_DIR ?? process.cwd();

const escape = async () => {
  await act(async () => {
    document.dispatchEvent(
      new window.KeyboardEvent("keydown", { key: "Escape", bubbles: true }),
    );
  });
  await settle();
};

function sheet(over: Partial<Parameters<typeof Sheet>[0]> = {}) {
  return h(Sheet, {
    title: "Seal it?",
    text: "The room will see this.",
    actions: [
      { label: "Seal", onPress() {} },
      { label: "Not now", quiet: true, onPress() {} },
    ],
    ...over,
  });
}

test("Sheet is an alert dialog, named by its title and described by its text", async () => {
  const page = await mount(sheet());
  const dialog = page.container.querySelector('[role="alertdialog"]');
  assert.equal(dialog?.getAttribute("aria-modal"), "true");
  const named = document.getElementById(
    dialog!.getAttribute("aria-labelledby")!,
  );
  assert.equal(named?.textContent, "Seal it?");
  const described = document.getElementById(
    dialog!.getAttribute("aria-describedby")!,
  );
  assert.equal(described?.textContent, "The room will see this.");
  await page.unmount();
});

test("Sheet with no title is named by its text", async () => {
  const page = await mount(sheet({ title: undefined }));
  const dialog = page.container.querySelector('[role="alertdialog"]');
  const named = document.getElementById(
    dialog!.getAttribute("aria-labelledby")!,
  );
  assert.equal(named?.textContent, "The room will see this.");
  await page.unmount();
});

test("focus moves into the sheet and returns when it goes", async () => {
  const opener = document.createElement("button");
  document.body.appendChild(opener);
  opener.focus();
  const page = await mount(sheet());
  const dialog = page.container.querySelector('[role="alertdialog"]');
  assert.ok(dialog?.contains(document.activeElement));
  await page.unmount();
  assert.equal(document.activeElement, opener);
  opener.remove();
});

test("Escape dismisses once, and does nothing while the sheet is busy", async () => {
  let dismissed = 0;
  const onDismiss = () => void (dismissed += 1);
  const page = await mount(sheet({ onDismiss }));
  await escape();
  assert.equal(dismissed, 1);
  await page.rerender(
    sheet({
      onDismiss,
      actions: [{ label: "Seal", disabled: true, onPress() {} }],
    }),
  );
  await escape();
  assert.equal(dismissed, 1);
  await page.unmount();
  await escape();
  assert.equal(dismissed, 1);
});

test("a busy sheet's buttons are disabled and press nothing", async () => {
  let pressed = 0;
  const page = await mount(
    sheet({
      actions: [
        { label: "Seal", disabled: true, onPress: () => void (pressed += 1) },
      ],
    }),
  );
  assert.equal(page.button("Seal").disabled, true);
  await page.click("Seal");
  assert.equal(pressed, 0);
  await page.unmount();
});

test("long text scrolls inside the sheet, with the buttons outside the scroller", async () => {
  const page = await mount(sheet({ text: "A long warning. ".repeat(200) }));
  const body = page.container.querySelector(".cf-sheet-body");
  assert.ok(body);
  assert.ok(!body.querySelector("button"));
  const css = readFileSync(
    join(dashboard, "src", "styles", "case-file.css"),
    "utf8",
  );
  assert.match(css, /\.cf-sheet-body\s*\{[^}]*overflow-y:\s*auto/);
  await page.unmount();
});

test("ConfirmDialog keeps its labels and calls yes and no once each", async () => {
  const calls: string[] = [];
  const page = await mount(
    h(ConfirmDialog, {
      text: "End the game for everyone?",
      yesLabel: "End it",
      noLabel: "Keep playing",
      onYes: () => void calls.push("yes"),
      onNo: () => void calls.push("no"),
    }),
  );
  assert.ok(page.container.querySelector('.cf-sheet[role="alertdialog"]'));
  assert.deepEqual(
    page.buttons().map((b) => b.textContent),
    ["End it", "Keep playing"],
  );
  await page.click("End it");
  assert.deepEqual(calls, ["yes"]);
  await page.click("Keep playing");
  assert.deepEqual(calls, ["yes", "no"]);
  await escape();
  assert.deepEqual(calls, ["yes", "no", "no"]);
  await page.unmount();
});

// The two Last Call confirmations are another slice's markup, styled from
// index.css. Find the rule that matches each real block and check it gives the
// block an opaque ground of its own.
const css = readFileSync(join(dashboard, "src", "index.css"), "utf8").replace(
  /\/\*[\s\S]*?\*\//g,
  "",
);
const tokens = readFileSync(
  join(dashboard, "src", "styles", "tokens.css"),
  "utf8",
);

function surfaceOf(element: Element): { background: string; body: string } {
  for (const rule of css.matchAll(/([^{};]+)\{([^{}]*)\}/g)) {
    const background = /(?:^|;)\s*background:\s*var\((--[\w-]+)\)/.exec(
      rule[2],
    );
    if (!background || !/position:\s*fixed/.test(rule[2])) continue;
    if (element.matches(rule[1].trim())) {
      return { background: background[1], body: rule[2] };
    }
  }
  assert.fail("no fixed surface with its own background matches the block");
}

function assertOpaqueSurface(element: Element) {
  const { background, body } = surfaceOf(element);
  assert.match(
    tokens,
    new RegExp(`${background}:\\s*#[0-9a-fA-F]{6};`),
    `${background} is a solid colour`,
  );
  assert.match(body, /bottom:/);
  assert.match(body, /border:[^;]*var\(--/);
}

test("the Seal report confirmation resolves to an opaque surface (#677)", async () => {
  const form = {
    open: true,
    phase_entry: 7,
    deadline_at: null,
    seconds_left: 30,
    four_card_report: true,
    account: [],
    proof_options: [],
    theory: { state: "drafting", answers: {}, proof: null, revision: 1 },
    slots: [],
  } as unknown as TheoryForm;
  const page = await mount(
    h(ReportCards, {
      form,
      locked: false,
      busy: false,
      confirm: true,
      setConfirm() {},
      async save() {},
      async lock() {},
    }),
  );
  const block = page.container.querySelector('[role="dialog"]');
  assert.ok(block);
  assertOpaqueSurface(block);
  await page.unmount();
});

test("the older lock confirmation resolves to the same surface", () => {
  // TheoryPhone draws this block inside `.endgame-theory`.
  const source = readFileSync(
    join(dashboard, "src", "screens", "endgame", "TheoryPhone.tsx"),
    "utf8",
  );
  assert.match(
    source,
    /role="dialog" aria-label=\{copy\.endgame\.confirmLock\}/,
  );
  assert.match(source, /className="endgame-theory"/);
  const section = document.createElement("section");
  section.className = "endgame-theory";
  const block = document.createElement("div");
  block.setAttribute("role", "dialog");
  section.appendChild(block);
  document.body.appendChild(section);
  assertOpaqueSurface(block);
  section.remove();
});
