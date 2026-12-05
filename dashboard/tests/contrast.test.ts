// AW-399: every screen reads from the sofa. The token file names each text
// colour and background used together; each pair must reach WCAG AA (4.5 to 1),
// no colour may be written outside the token file and the art, and no rule may
// put text on a background that has no pair.

import assert from "node:assert/strict";
import { readdirSync, readFileSync } from "node:fs";
import { join } from "node:path";
import test from "node:test";

const dashboard = process.env.DASHBOARD_DIR ?? process.cwd();
const read = (...path: string[]) =>
  readFileSync(join(dashboard, ...path), "utf8").replace(/\r\n/g, "\n");

const tokens = read("src", "styles", "tokens.css");
const css = read("src", "index.css");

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
