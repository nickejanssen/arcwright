// AW-414: one Vesper voice at a time on the TV. Where the story or the recap is
// narrating, his box at the bottom stays away rather than say something else.

import { mount } from "./helpers/dom.js";

import assert from "node:assert/strict";
import { existsSync } from "node:fs";
import { join } from "node:path";
import test from "node:test";

import { createElement } from "react";
import PostmortemTv from "../src/screens/endgame/PostmortemTv.js";
import StoryTv from "../src/screens/round/StoryTv.js";
import { copy } from "../src/shell/copy.js";
import { lobby, round } from "./helpers/round-fixtures.js";

const dashboard = process.env.DASHBOARD_DIR ?? process.cwd();
const NARRATION = "The gulls held their meeting on the jetty.";
const told = [{ text: NARRATION, speaker: "Vesper", hints: {} }];
const staged = [
  {
    text: NARRATION,
    speaker: "Vesper",
    hints: { scene_id: "door", duration_ms: 60_000 },
  },
];
const recap = {
  lines: [{ participant_id: "p1", text: NARRATION, hints: {} }],
};

const show = (screen: typeof StoryTv, over: Parameters<typeof round>[0]) =>
  mount(
    createElement(screen, {
      sessionId: "g",
      lobby: lobby(),
      round: round({ secondsLeft: 60, ...over }),
    }),
  );

for (const [name, screen, over] of [
  [
    "the host's ending page",
    StoryTv,
    { phase: "scene", hostPaced: true, lines: told },
  ],
  ["the recap", PostmortemTv, { phase: "recap", closing: { recap } }],
  [
    "the host's recap page",
    PostmortemTv,
    { phase: "recap", hostPaced: true, closing: { recap } },
  ],
] as const) {
  test(`${name} is the only voice on the TV`, async () => {
    const tv = await show(screen, over);
    try {
      assert.ok(tv.text().includes(NARRATION));
      // Not assert.equal: printing a whole DOM node on failure takes minutes.
      assert.ok(!tv.container.querySelector('[data-zone="host"]'));
    } finally {
      await tv.unmount();
    }
  });
}

for (const [name, over] of [
  ["between rounds", { phase: "bridge", lines: told }],
  ["over a staged scene", { phase: "scene", lines: staged }],
] as const) {
  test(`${name} he speaks once, from his own box`, async () => {
    const tv = await show(StoryTv, over);
    try {
      assert.equal(
        tv.container.querySelector(".tv-host .cf-vesper-line")?.textContent,
        NARRATION,
      );
      assert.equal(tv.text().split(NARRATION).length, 2);
    } finally {
      await tv.unmount();
    }
  });
}

test("his name makes way for a line that needs the whole box", async () => {
  for (const [line, long] of [
    ["Pens down.", false],
    ["Pens down. ".repeat(30).trim(), true],
  ] as const) {
    const tv = await show(StoryTv, {
      phase: "bridge",
      lines: [{ text: line, speaker: "Vesper", hints: {} }],
    });
    try {
      const box = tv.container.querySelector(".cf-vesper-box")!;
      assert.equal(box.hasAttribute("data-long"), long);
    } finally {
      await tv.unmount();
    }
  }
});

test("the host is still told to turn the page", async () => {
  const tv = await show(PostmortemTv, {
    phase: "recap",
    hostPaced: true,
    closing: { recap },
  });
  try {
    assert.match(tv.text(), /to tap Next/);
  } finally {
    await tv.unmount();
  }
});

test("with nothing narrated, his box speaks, under his approved face", async () => {
  const tv = await show(StoryTv, { phase: "scene", lines: [] });
  try {
    assert.equal(
      tv.container.querySelector(".tv-host .cf-vesper-line")?.textContent,
      copy.vesper.story,
    );
    const face = tv.container.querySelector(".tv-host .cf-vesper-face img");
    const source = face?.getAttribute("src") ?? "";
    assert.equal(source, "/assets/images/vesper-head.jpg");
    assert.ok(existsSync(join(dashboard, "public", source)), source);
  } finally {
    await tv.unmount();
  }
});
