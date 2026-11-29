import { readdirSync, readFileSync, realpathSync } from "node:fs";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { defineConfig, normalizePath, type Plugin } from "vite";

const requested = process.env.ROOM_RENDERER;
if (!requested) {
  throw new Error("ROOM_RENDERER must name a package's client/renderer.ts");
}
const renderer = realpathSync.native(requested);
const packageDir = dirname(dirname(renderer));
// Windows paths differ only in letter case, so compare in lower case.
const key = (path: string) => normalizePath(path).toLowerCase();
const privateDirs = ["server", "definitions"].map(
  (name) => `${key(resolve(packageDir, name))}/`,
);
const isPrivate = (path: string) =>
  privateDirs.some((dir) => `${key(path)}/`.startsWith(dir));

function screenFiles(dir: string): string[] {
  return readdirSync(dir, { withFileTypes: true }).flatMap((entry) => {
    const path = resolve(dir, entry.name);
    if (isPrivate(path) || entry.name === "node_modules") return [];
    if (entry.isDirectory()) return screenFiles(path);
    return /\.([cm]?[jt]sx?|s?css|less|html|svg)$/.test(entry.name)
      ? [path]
      : [];
  });
}

function keepPrivateFilesOut(): Plugin {
  return {
    name: "keep-private-package-files-out",
    enforce: "pre",
    // Style sheets and new URL() read files without loading them as modules,
    // so every relative path written in a screen file is checked too.
    buildStart() {
      for (const file of screenFiles(packageDir)) {
        const text = readFileSync(file, "utf8");
        for (const [path] of text.matchAll(/\.\.?\/[\w@.\-/]*/g)) {
          if (isPrivate(resolve(dirname(file), path))) {
            this.error(
              `The phone screen points at a private package file: ${path} in ${file}`,
            );
          }
        }
      }
    },
    // Catches whatever was written another way, such as a glob or a full path.
    load(id) {
      const file = id.split("?")[0];
      if (isPrivate(file) || /\/mini_games\/[^/]+\/server\//.test(key(file))) {
        this.error(`The phone screen imports a private package file: ${file}`);
      }
      return null;
    },
  };
}

export default defineConfig({
  root: fileURLToPath(new URL(".", import.meta.url)),
  publicDir: false,
  plugins: [keepPrivateFilesOut()],
  resolve: {
    alias: {
      "@arcwright/mini-game-kit": fileURLToPath(
        new URL("../src/mini-game-kit/index.ts", import.meta.url),
      ),
      "@room-renderer": renderer,
    },
  },
});
