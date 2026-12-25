// AW-399: every screen reads from the sofa. Text must reach WCAG AA (4.5 to 1)
// against the background it really sits on: every rule that colours text is
// checked against its own background, or against each background listed for it
// here, and any light colour must also read on any dark ground (and any dark
// ink on any light one), so no nesting can pair two that fail. No colour may be
// written outside the token file and the art.

import assert from "node:assert/strict";
import { readdirSync, readFileSync } from "node:fs";
import { join } from "node:path";
import test from "node:test";

const dashboard = process.env.DASHBOARD_DIR ?? process.cwd();
const read = (...path: string[]) =>
  readFileSync(join(dashboard, ...path), "utf8").replace(/\r\n/g, "\n");

const tokens = read("src", "styles", "tokens.css");
// The screens' stylesheet and the shared design system's.
const css = read("src", "index.css") + read("src", "styles", "case-file.css");

const colours = new Map(
  [...tokens.matchAll(/(--[\w-]+):\s*(#[0-9a-fA-F]{6})\s*;/g)].map(
    (match) => [match[1], match[2]] as const,
  ),
);
const pairs = [...tokens.matchAll(/pair: (--[\w-]+) on (--[\w-]+)/g)].map(
  (match) => ({ text: match[1], background: match[2] }),
);
const declared = new Set(pairs.map((p) => `${p.text} on ${p.background}`));

function luminance(hex: string): number {
  const [r, g, b] = [1, 3, 5].map((at) => {
    const value = parseInt(hex.slice(at, at + 2), 16) / 255;
    return value <= 0.03928 ? value / 12.92 : ((value + 0.055) / 1.055) ** 2.4;
  });
  return 0.2126 * r + 0.7152 * g + 0.0722 * b;
}

function ratio(first: string, second: string): number {
  const [high, low] = [luminance(first), luminance(second)].sort(
    (a, b) => b - a,
  );
  return (high + 0.05) / (low + 0.05);
}

interface Rule {
  selector: string;
  body: string;
}

// Every innermost rule, including those inside a media query.
function rules(source: string): Rule[] {
  const bare = source.replace(/\/\*[\s\S]*?\*\//g, "");
  return [...bare.matchAll(/([^{};]+)\{([^{}]*)\}/g)].map((match) => ({
    selector: match[1].trim(),
    body: match[2],
  }));
}

function declaration(body: string, property: string): string | null {
  const found = new RegExp(`(?:^|;)\\s*${property}\\s*:\\s*([^;]+)`).exec(body);
  return found ? found[1].trim() : null;
}

const token = (value: string | null) =>
  value ? (/^var\((--[\w-]+)\)/.exec(value)?.[1] ?? null) : null;

test("the contrast sum itself is right", () => {
  assert.equal(Math.round(ratio("#000000", "#ffffff")), 21);
  assert.equal(ratio("#777777", "#777777"), 1);
});

test("every declared text and background pair reaches 4.5 to 1", () => {
  assert.ok(pairs.length >= 30, `only ${pairs.length} pairs declared`);
  for (const { text, background } of pairs) {
    const fore = colours.get(text);
    const back = colours.get(background);
    assert.ok(fore, `${text} is a colour in the token file`);
    assert.ok(back, `${background} is a colour in the token file`);
    const found = ratio(fore, back);
    assert.ok(
      found >= 4.5,
      `${text} on ${background} is ${found.toFixed(2)} to 1`,
    );
  }
});

test("no colour is written outside the token file and the art", () => {
  const written = /#[0-9a-fA-F]{3,8}\b|\b(?:rgb|rgba|hsl|hsla)\(/;
  const named =
    /(?:^|;)\s*(?:color|background|background-color|fill)\s*:\s*(?:white|black|gray|grey|silver|red|green|blue|yellow|orange|purple)\b/;
  for (const rule of rules(css)) {
    assert.doesNotMatch(rule.body, written, rule.selector);
    assert.doesNotMatch(rule.body, named, rule.selector);
  }
  // The screens set no colours of their own. The one older screen outside the
  // game flow (the TMST page) is not one of this game's screens.
  const sources = (folder: string): string[] =>
    readdirSync(join(dashboard, folder), { withFileTypes: true }).flatMap(
      (entry) => {
        const path = join(folder, entry.name);
        if (entry.isDirectory()) {
          return entry.name === "art" || entry.name === "tmst"
            ? []
            : sources(path);
        }
        return /\.tsx?$/.test(entry.name) ? [path] : [];
      },
    );
  for (const path of [
    ...sources("src"),
    join(
      "..",
      "nightcap",
      "mini_games",
      "battle-of-wits",
      "client",
      "renderer.ts",
    ),
  ]) {
    assert.doesNotMatch(
      read(path),
      /(?:color|background)\w*\s*[:=]\s*["'`](?:#|rgb|hsl)/i,
      path,
    );
  }
});

test("every rule that puts text on a background uses a declared pair", () => {
  let checked = 0;
  for (const rule of rules(css)) {
    const text = token(declaration(rule.body, "color"));
    const background = token(declaration(rule.body, "background(?:-color)?"));
    if (text && background) {
      checked += 1;
      assert.ok(
        declared.has(`${text} on ${background}`),
        `${rule.selector}: ${text} on ${background} has no pair`,
      );
    } else if (background) {
      // Text inside inherits the page's text colour.
      assert.ok(
        declared.has(`--text on ${background}`),
        `${rule.selector}: plain text on ${background} has no pair`,
      );
    } else if (text) {
      assert.ok(
        pairs.some((p) => p.text === text),
        `${rule.selector}: ${text} is never checked as a text colour`,
      );
    }
  }
  assert.ok(checked >= 20, `only ${checked} rules set both`);
});

// Where each rule that colours text, and sets no background of its own, puts
// its words. A new such rule has to be listed here.
const GROUNDS: Record<string, string[]> = {
  ".sh-brand": ["--bg"],
  ".report-chosen-name": ["--bg"],
  '.rd-star[aria-pressed="true"]': ["--surface"],
  ".sh-heading": ["--bg", "--bg-2"],
  ".sh-line": ["--bg", "--surface"],
  ".sh-error": ["--bg", "--surface"],
  ".sh-label": ["--bg", "--surface"],
  ".sh-button-quiet": ["--bg", "--surface"],
  ".tv-waiting": ["--bg-2"],
  ".tv-brand": ["--bg-2"],
  ".tv-agency": ["--bg-2"],
  ".tv-label": ["--bg-2"],
  ".tv-code": ["--bg-2"],
  ".tv-title": ["--bg-2"],
  ".tv-notice": ["--bg-2"],
  ".tv-round-title": ["--bg-2"],
  ".tv-clock": ["--bg-2"],
  ".tv-page": ["--bg-2"],
  ".tv-speaker": ["--bg-2"],
  ".tv-ready-label": ["--bg-2"],
  ".tv-hall": ["--bg-2"],
  ".tv-room-here": ["--bg-2"],
  ".tv-mark": ["--bg-2"],
  ".tv-ready-word": ["--bg-2"],
  ".tv-ready-in, .tv-ready-in .tv-mark, .tv-ready-in .tv-ready-word": [
    "--bg-2",
  ],
  ".tv-count": ["--bg-2"],
  ".tv-subhead": ["--bg-2"],
  ".tv-demo-step": ["--bg-2"],
  ".rd-shot-sleuths": ["--bg"],
  ".rd-shot-action": ["--surface"],
  ".rd-name": ["--bg"],
  ".rd-title": ["--bg"],
  ".rd-tab": ["--bg"],
  ".rd-subject": ["--bg", "--surface"],
  ".rd-kind": ["--bg", "--surface"],
  ".rd-item-state, .rd-note-round": ["--surface", "--surface-2"],
  ".rd-item-cost": ["--surface", "--surface-2"],
  ".rd-note-new": ["--surface"],
  ".rd-count": ["--bg"],
  ".rd-legend-tag": ["--bg", "--surface"],
  ".rd-pin-lock": ["--bg-2"],
  ".tv-verdict-winner": ["--bg-2"],
  ".tv-report-counts strong, .tv-m4-winner-name": ["--bg-2"],
  ".report-card legend": ["--bg"],
  ".report-filed": ["--bg"],
  ".endgame-mark": ["--bg", "--bg-2"],
  ".rd-finding .sh-heading, .rd-finding .sh-line": ["--paper"],
  ".rd-card .sh-title": ["--manila"],
  ".lk-pin": ["--plum"],
  ".bow-head h2": ["--bg", "--bg-2"],
  ".bow-timer": ["--bg", "--bg-2"],
  ".bow-count p": ["--bg", "--bg-2"],
  ".bow-digit": ["--bg", "--bg-2"],
  ".bow-verb": ["--bg", "--bg-2"],
  ".bow-place": ["--bg", "--bg-2"],
  ".bow-van-best": ["--bg", "--bg-2"],
  ".snf-kicker": ["--bg", "--bg-2"],
  '.snf-feedback[data-kind="hint"]': ["--bg"],
  '.snf-tv .snf-card[data-is="found"] .snf-card-label': ["--bg-2"],
  ".snf-obj .snf-owner": [
    "--player-1",
    "--player-2",
    "--player-3",
    "--player-4",
  ],
  ".lr-kicker": ["--bg", "--bg-2"],
  ".lr-go-num": ["--bg"],
  ".lr-kicker-flash": ["--bg", "--bg-2"],
  ".lr-feedback": ["--bg", "--bg-2"],
  '.lr-feedback[data-kind="good"]': ["--bg", "--bg-2"],
  '.lr-feedback[data-kind="bad"]': ["--bg", "--bg-2"],
  ".mg-intro-kicker": ["--bg", "--bg-2"],
  ".cf-token[data-disabled]": ["--bg", "--bg-2", "--surface"],
  ".cf-map-title": ["--surface"],
  ".tv-beat-place": ["--bg-2"],
  ".tv-move-place": ["--bg-2"],
  ".cf-map-legend": ["--surface"],
  ".cf-vesper-label": ["--bg-2"],
  ".cf-ledger-counts": ["--surface-2"],
  ".cf-ledger-counts strong": ["--surface-2"],
  ".cf-sheet-title": ["--surface"],
};

const squash = (selector: string) => selector.replace(/\s+/g, " ");

function reads(text: string, background: string, where: string): void {
  const found = ratio(colours.get(text)!, colours.get(background)!);
  assert.ok(
    found >= 4.5,
    `${where}: ${text} on ${background} is ${found.toFixed(2)} to 1`,
  );
}

// Each colour rule with the grounds its words sit on, and the ground itself.
function coloured() {
  return rules(css).map((rule) => ({
    selector: squash(rule.selector),
    text: token(declaration(rule.body, "color")),
    background: token(declaration(rule.body, "background(?:-color)?")),
  }));
}

test("every rule's text reads against the background it really sits on", () => {
  const listed = new Set<string>();
  for (const { selector, text, background } of coloured()) {
    if (text && background) reads(text, background, selector);
    else if (background) reads("--text", background, selector);
    else if (text) {
      const grounds = GROUNDS[selector];
      assert.ok(grounds, `${selector}: say which backgrounds it sits on`);
      listed.add(selector);
      for (const ground of grounds) reads(text, ground, selector);
    }
  }
  assert.deepEqual(
    Object.keys(GROUNDS).filter((selector) => !listed.has(selector)),
    [],
    "no listed rule has gone",
  );
});

test("a player's colour as a ground only ever carries the dark ink made for it", () => {
  for (const { selector, text, background } of coloured()) {
    if (background?.startsWith("--player-"))
      assert.equal(text, "--on-accent", selector);
  }
});

test("no light text colour and dark ground in use can fail together", () => {
  const light = (name: string) => luminance(colours.get(name)!) > 0.18;
  const all = coloured();
  const inks = new Set(all.flatMap((r) => (r.text ? [r.text] : [])));
  const grounds = new Set(
    // Player colours take one ink only: the test above.
    all.flatMap((r) =>
      r.background && !r.background.startsWith("--player-")
        ? [r.background]
        : [],
    ),
  );
  for (const ink of inks) {
    for (const ground of grounds) {
      if (light(ink) !== light(ground)) reads(ink, ground, "palette");
    }
  }
});

test("words drawn into the art read against what is behind them", () => {
  const art = read("src", "styles", "art.css");
  const fills = new Map(
    [
      ...art.matchAll(/\.art \.(f-[\w-]+)\s*\{\s*fill:\s*(#[0-9a-fA-F]{6})/g),
    ].map((match) => [match[1], match[2]] as const),
  );
  // The office door sign: its name plate is black, the door around it dark.
  const behind: Record<string, string> = {
    The: "f-ink2",
    REDACTED: "f-black",
    Group: "f-ink2",
  };
  const words = [
    ...read("src", "art", "office.ts").matchAll(
      /<text [^>]*class="(?:[^"]* )?(f-[\w-]+)[^"]*"[^>]*>([^<]+)</g,
    ),
  ];
  assert.equal(
    words.length,
    Object.keys(behind).length,
    "every word is listed",
  );
  for (const [, fill, word] of words) {
    const found = ratio(fills.get(fill)!, fills.get(behind[word])!);
    assert.ok(found >= 4.5, `art "${word}" is ${found.toFixed(2)} to 1`);
  }
});

test("nothing is faded out, so a disabled control stays readable", () => {
  for (const rule of rules(css)) {
    const opacity = declaration(rule.body, "opacity");
    assert.ok(
      opacity === null || Number(opacity) === 1,
      `${rule.selector} fades to ${opacity}`,
    );
    assert.equal(
      declaration(rule.body, "text-decoration(?:-line)?")?.includes(
        "line-through",
      ) ?? false,
      false,
      `${rule.selector} strikes text through`,
    );
  }
});

// The mini-game card is a paper card on the phone, so it must not keep the
// paper's dark ink on its own dark ground.
test("the mini-game card brings its own text colour with its own ground", () => {
  const own = rules(css).filter((rule) => rule.selector === ".mg-intro");
  const last = (property: string) =>
    token(
      own.map((rule) => declaration(rule.body, property)).findLast(Boolean) ??
        null,
    );
  const text = last("color");
  const ground = last("background");
  assert.ok(text && ground, "it sets both");
  assert.ok(ratio(colours.get(text)!, colours.get(ground)!) >= 4.5);
});
