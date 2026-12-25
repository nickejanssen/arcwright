// Spec 0095 Part L, read from the stylesheet for the round screens: TV text is
// at least 40 px, phone tap targets at least 44 px, and the ready marks do not
// rely on colour.

import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { join } from "node:path";
import test from "node:test";

const root = process.env.DASHBOARD_DIR ?? process.cwd();
const css = readFileSync(join(root, "src", "index.css"), "utf8");
const briefCss = readFileSync(
  join(root, "src", "styles", "case-file.css"),
  "utf8",
);

// The body of the rule whose selector list names `selector`.
function ruleBody(selector: string, stylesheet = css): string {
  for (const rule of stylesheet.matchAll(/([^{}]+)\{([^}]*)\}/g)) {
    const selectors = rule[1].split(",").map((part) => part.trim());
    if (selectors.includes(selector)) return rule[2];
  }
  assert.fail(`a rule for ${selector}`);
}

test("every round TV text rule is at least 40 px (2.5rem at the default size)", () => {
  for (const selector of [
    ".tv-round-title",
    ".tv-clock",
    ".tv-line",
    ".tv-speaker",
    ".tv-ready",
    ".tv-ready-item",
    ".tv-prompt",
    ".tv-verdict-winner",
    ".tv-mini-game-loading",
    ".tv-mini-game-idle",
    ".mg-award",
    ".mg-award-token .cf-token",
    ".tv-mini-game .mini-game-stage",
  ]) {
    // The stage's shared sizes have their own floor (stage-fit.test.tsx).
    if (/font-size:\s*var\(--tv-/.test(ruleBody(selector))) continue;
    const size = /font-size:\s*([\d.]+)rem/.exec(ruleBody(selector));
    assert.ok(size, `${selector} sets a size in rem`);
    assert.ok(Number(size[1]) >= 2.5, `${selector} is ${size[1]}rem`);
  }
});

test("the staged TV brief keeps all text at the 40 px floor", () => {
  for (const selector of [
    ".tv-brief-page .cf-folder-tab",
    ".tv-brief-page .cf-folder-body",
    ".tv-brief-page .cf-folder-title",
    ".tv-brief-page .cf-brief-page h4",
    ".tv-brief-page .cf-brief-people > div",
    ".tv-brief-page .cf-brief-lineup .cf-token",
  ]) {
    const size = /font-size:\s*([\d.]+)rem/.exec(ruleBody(selector, briefCss));
    assert.ok(size && Number(size[1]) >= 2.5, selector);
  }
});

test("every round phone control is at least 44 px tall", () => {
  for (const selector of [".rd-tab", ".rd-item", ".rd-summary", ".rd-note"]) {
    assert.match(ruleBody(selector), /min-height:\s*44px/, selector);
  }
  assert.match(ruleBody(".rd-reward-card button"), /min-height:\s*44px/);
  assert.match(ruleBody(".rd-mini-game button"), /min-height:\s*44px/);
});

test("a ready player is shown by a word and a mark, not by colour alone", () => {
  const source = readFileSync(
    join(root, "src", "screens", "round", "TvParts.tsx"),
    "utf8",
  );
  const words = readFileSync(join(root, "src", "shell", "copy.ts"), "utf8");
  assert.match(words, /readyWord:\s*"ready"/);
  assert.match(words, /notReadyWord:\s*"not yet"/);
  assert.match(source, /copy\.round\.readyWord/);
  assert.match(source, /copy\.round\.notReadyWord/);
  assert.match(source, /aria-hidden/, "the mark is drawn beside the word");
});

// Motion belongs to a mini-game's own screen (D-070) and, since the founder
// chose the living map (D-225, over spec 0095's still screen), to three parts of
// it: the beat arriving, the ring at the place it is about, and Last Call's last
// half minute. Everything else in thinking time and the story stays still.
const MAP_MOTION = [".tv-beat", ".sp-calling", ".sp-last-clock"];

test("nothing on the TV is animated but a mini-game and the living map", () => {
  const bare = css.replace(/\/\*[\s\S]*?\*\//g, "");
  let animated = 0;
  for (const rule of bare.matchAll(/([^{};]+)\{([^{}]*)\}/g)) {
    if (!/(?:^|;)\s*animation(?:-name)?\s*:/.test(rule[2])) continue;
    if (/animation(?:-name)?\s*:\s*none/.test(rule[2])) continue;
    animated += 1;
    for (const selector of rule[1].split(",").map((part) => part.trim())) {
      if (MAP_MOTION.includes(selector)) continue;
      assert.match(
        selector,
        /^(?:\.snf-|\.snf\b|\.tv-playing \.tv-play-score$|(?:\.tv-mini-game )?\.mini-game-stage \.)/,
        `${selector} animates outside a mini-game`,
      );
    }
  }
  assert.ok(animated > 0, "the check found the mini-game's motion");
  assert.ok(!/\.tv-clock[^{]*\{[^}]*animation/.test(css));
});

test("story lines keep their own height, so what does not fit can be paged", () => {
  assert.match(ruleBody(".tv-lines"), /min-height:\s*0/);
  assert.match(ruleBody(".tv-lines > .tv-line"), /flex:\s*none/);
  assert.match(ruleBody(".tv-ready"), /flex:\s*none/);
});

test("each Battle of Wits TV text keeps its own size over the mini-game floor", () => {
  // `.tv-mini-game .mini-game-stage *` sets one size for everything in a game
  // on the TV; a rule that is lost shrinks its text to that floor.
  assert.match(
    ruleBody(".tv-mini-game .mini-game-stage *"),
    /font-size:[^;]*!important/,
  );
  for (const [selector, least] of [
    [".tv-mini-game .mini-game-stage .bow-digit", 10],
    [".tv-mini-game .mini-game-stage .bow-count p", 3],
    [".tv-mini-game .mini-game-stage .bow-prompt", 2.5],
    [".tv-mini-game .mini-game-stage .bow-tv .bow-answer", 2.5],
    [".tv-mini-game .mini-game-stage .bow-result h3", 3],
  ] as const) {
    const size = /font-size:\s*([\d.]+)rem\s*!important/.exec(
      ruleBody(selector),
    );
    assert.ok(size, `${selector} sets its size over the floor`);
    assert.ok(Number(size[1]) >= least, `${selector} is ${size[1]}rem`);
  }
});
