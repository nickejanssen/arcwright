import assert from "node:assert/strict";
import { mkdtemp, mkdir, rm, writeFile } from "node:fs/promises";
import { tmpdir } from "node:os";
import { join } from "node:path";
import test from "node:test";
import { createServer } from "vite";

const configDir = process.env.DASHBOARD_DIR ?? process.cwd();

for (const extension of ["ts", "js"]) {
  test(`dashboard blocks invented case files with the ${extension} config`, async () => {
    const root = await mkdtemp(join(tmpdir(), "dashboard-privacy-"));
    // Even inside an allowed root, the deny rule must take precedence.
    const files = [
      "nightcap/cases/invented.txt",
      "nightcap/cases/local/invented.txt",
      "screen.txt",
    ];
    try {
      await mkdir(join(root, "nightcap", "cases", "local"), {
        recursive: true,
      });
      for (const file of files) await writeFile(join(root, file), "fixture");
      const server = await createServer({
        root,
        configFile: join(configDir, `vite.config.${extension}`),
        publicDir: false,
        logLevel: "silent",
        server: { host: "127.0.0.1", port: 0 },
      });
      try {
        await server.listen();
        const base = server.resolvedUrls!.local[0];
        for (const file of files) {
          const url = new URL(file, base);
          const response = await fetch(url);
          console.log(`privacy check (${extension}) ${url} ${response.status}`);
          assert.equal(response.status, file === "screen.txt" ? 200 : 403);
          await response.body?.cancel();
        }
      } finally {
        await server.close();
      }
    } finally {
      await rm(root, { recursive: true, force: true });
    }
  });
}
