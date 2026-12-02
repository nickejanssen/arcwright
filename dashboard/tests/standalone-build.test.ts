import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import {
  mkdirSync,
  mkdtempSync,
  readdirSync,
  readFileSync,
  rmSync,
  writeFileSync,
} from "node:fs";
import { tmpdir } from "node:os";
import { dirname, join, resolve } from "node:path";
import test from "node:test";

const dashboard = resolve(process.env.DASHBOARD_DIR ?? "dashboard");
const repo = resolve(dashboard, "..");

function build(renderer: string, out: string): void {
  execFileSync(
    process.execPath,
    [
      resolve(dashboard, "node_modules/vite/bin/vite.js"),
      "build",
      "--config",
      "dashboard/standalone/vite.config.ts",
      "--outDir",
      out,
      "--emptyOutDir",
    ],
    {
      cwd: repo,
      env: { ...process.env, ROOM_RENDERER: renderer },
      stdio: "pipe",
    },
  );
}

test("the room build holds the screen and none of the private questions", () => {
  const pkg = resolve(repo, "nightcap/mini_games/battle-of-wits");
  const out = mkdtempSync(join(tmpdir(), "room-build-"));
  try {
    build(join(pkg, "client/renderer.ts"), out);
    const text = readdirSync(out, { recursive: true })
      .map(String)
      .filter((name) => /\.(js|html|css)$/.test(name))
      .map((name) => readFileSync(join(out, name), "utf8"))
      .join("\n");
    const bank = JSON.parse(
      readFileSync(join(pkg, "server/questions-0.1.0.json"), "utf8"),
    );
    for (const question of bank.questions) {
      assert.ok(!text.includes(question.prompt), question.prompt);
    }
    assert.match(text, /<h1>Mini-game room<\/h1>/);
    assert.match(text, /Open on this PC/);
    assert.match(text, /<form hidden>/);
  } finally {
    rmSync(out, { recursive: true, force: true });
  }
});

const screen = (body: string) =>
  `export default { gameId: "x", mount: () => ${body} };\n`;

const leaks: [string, Record<string, string>][] = [
  [
    "imports a server file",
    {
      "client/renderer.ts": `import bank from "../server/bank.json";\n${screen("bank")}`,
    },
  ],
  [
    "imports a definition",
    {
      "client/renderer.ts": `import rules from "../definitions/0.1.0.json";\n${screen("rules")}`,
    },
  ],
  [
    "imports a server file as text",
    {
      "client/renderer.ts": `import bank from "../server/bank.json?raw";\n${screen("bank")}`,
    },
  ],
  [
    "imports server content from a saved version",
    {
      "client/renderer.ts": `import bank from "../versions/0.1.0/server/bank.json";\n${screen("bank")}`,
      "versions/0.1.0/server/bank.json": '{"marker":"private-version-content"}',
    },
  ],
  [
    "globs server files",
    {
      "client/renderer.ts": `const banks = import.meta.glob("../server/*.json", { eager: true });\n${screen("banks")}`,
    },
  ],
  [
    "links a server file",
    {
      "client/renderer.ts": screen(
        'new URL("../server/bank.json", import.meta.url).href',
      ),
    },
  ],
  [
    "links a server file from a subfolder",
    {
      "client/renderer.ts": `import link from "./parts/link";\n${screen("link")}`,
      "client/parts/link.ts":
        'export default new URL("../../server/bank.json", import.meta.url).href;\n',
    },
  ],
  // The case files below are invented and live in a temporary folder.
  [
    "imports a case file",
    {
      "client/renderer.ts": `import story from "../../../cases/invented.json";
${screen("story")}`,
      "../../cases/invented.json": '{"secret": "marker"}',
    },
  ],
  [
    "globs case files",
    {
      "client/renderer.ts": `const all = import.meta.glob("../../../cases/*.json", { eager: true });
${screen("all")}`,
      "../../cases/invented.json": '{"secret": "marker"}',
    },
  ],
  [
    "links a case file",
    {
      "client/renderer.ts": screen(
        'new URL("../../../cases/invented.json", import.meta.url).href',
      ),
      "../../cases/invented.json": '{"secret": "marker"}',
    },
  ],
  [
    "styles itself with a case file",
    {
      "client/renderer.ts": `import "./look.css";
${screen("null")}`,
      "client/look.css":
        'body { background: url("../../../cases/invented.json"); }\n',
      "../../cases/invented.json": '{"secret": "marker"}',
    },
  ],
  [
    "imports a case file from another game's folder",
    {
      "client/renderer.ts": `import story from "../../../../other/cases/local/invented.json";
${screen("story")}`,
      "../../../other/cases/local/invented.json": '{"secret": "marker"}',
    },
  ],
  [
    "styles itself with a server file",
    {
      "client/renderer.ts": `import "./look.css";\n${screen("null")}`,
      "client/look.css": 'body { background: url("../server/bank.json"); }\n',
    },
  ],
];

for (const [how, files] of leaks) {
  test(`the room build refuses a screen that ${how}`, () => {
    // <root>/game/mini_games/demo is the package, as in the repository.
    const root = mkdtempSync(join(tmpdir(), "room-package-"));
    const pkg = join(root, "game", "mini_games", "demo");
    const all = {
      "server/bank.json": '{"secret": "marker"}',
      "definitions/0.1.0.json": '{"secret": "marker"}',
      ...files,
    };
    try {
      for (const [name, content] of Object.entries(all)) {
        mkdirSync(dirname(join(pkg, name)), { recursive: true });
        writeFileSync(join(pkg, name), content);
      }
      assert.throws(
        () => build(join(pkg, "client/renderer.ts"), join(pkg, "out")),
        (error: { stderr: Buffer }) =>
          /private (package|case) file/.test(String(error.stderr)),
      );
    } finally {
      rmSync(root, { recursive: true, force: true });
    }
  });
}
