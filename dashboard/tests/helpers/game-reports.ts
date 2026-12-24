// What a mini-game's TV screen has last told the shell: its scores and clock.

import type { TvScore } from "../../src/mini-game-kit/index.js";

export function gameReports(root: unknown) {
  const seen = { scores: [] as TvScore[], clock: "", hurry: false };
  const target = root as EventTarget;
  target.addEventListener("mini-game-scores", (event) => {
    seen.scores = (event as CustomEvent<TvScore[]>).detail;
  });
  target.addEventListener("mini-game-clock", (event) => {
    const { text, hurry } = (
      event as CustomEvent<{ text: string; hurry: boolean }>
    ).detail;
    seen.clock = text;
    seen.hurry = hurry;
  });
  return seen;
}
