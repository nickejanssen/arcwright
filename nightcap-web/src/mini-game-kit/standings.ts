// The end of a mini-game, the same for every one: the standing counts up from
// last place, then the winner lands large with confetti and a fanfare.

import { prefersReducedMotion } from "./dom.js";
import { tvCue } from "./fx.js";

export const STANDING_STEP_MS = 450;
const CONFETTI = 60;
const COLOURS = ["var(--gold)", "var(--accent)", "var(--teal)", "var(--cream)"];

export interface StandingsOptions {
  // Best tier first; ties share a tier.
  standing: string[][];
  name: (id: string) => string;
  // The line that calls the winner, or says why there is none.
  headline: string;
  // Nobody takes the prize: no confetti, and a sorry sound.
  nobody: boolean;
  // How long this result has been on screen, so a redraw does not start again.
  elapsedMs: number;
  // Cleared by the caller when it redraws.
  timers: ReturnType<typeof setTimeout>[];
}

export function showStandings(
  parent: HTMLElement,
  options: StandingsOptions,
): void {
  const doc = parent.ownerDocument;
  const view = doc.defaultView;
  const reduced = prefersReducedMotion(view);
  const append = <K extends keyof HTMLElementTagNameMap>(
    into: HTMLElement,
    tag: K,
    className: string,
    text = "",
  ): HTMLElementTagNameMap[K] => {
    const element = doc.createElement(tag);
    element.className = className;
    element.textContent = text;
    into.append(element);
    return element;
  };
  function after(step: number, show: () => void, hide?: () => void): void {
    const wait = step * STANDING_STEP_MS - options.elapsedMs;
    if (wait <= 0 || reduced) return show();
    hide?.();
    options.timers.push(setTimeout(show, wait));
  }

  const box = append(parent, "div", "mgk-result");
  const ranking = append(box, "ul", "mgk-ranking");
  const tiers = options.standing;
  [...tiers].reverse().forEach((tier, index) => {
    const row = append(
      ranking,
      "li",
      "mgk-row",
      `${tiers.length - index}. ${tier.map(options.name).join(", ")}`,
    );
    // Built from last place up, shown from first place down.
    row.style.order = String(tiers.length - index);
    after(
      index,
      () => (row.hidden = false),
      () => (row.hidden = true),
    );
  });
  if (!tiers[0]?.length) return;
  const winner = append(
    box,
    "p",
    `mgk-winner${options.nobody ? " mgk-nobody" : ""}`,
    options.headline,
  );
  // The fanfare is for the moment it lands, not for a late redraw.
  const fresh = options.elapsedMs < tiers.length * STANDING_STEP_MS + 100;
  after(
    tiers.length,
    () => {
      winner.hidden = false;
      if (!fresh) return;
      tvCue(parent, options.nobody ? "wrong" : "winner");
      if (reduced) return;
      winner.animate?.(
        [{ transform: "scale(0.3)" }, { transform: "scale(1.12)" }, {}],
        { duration: 600, easing: "ease-out" },
      );
      if (!options.nobody) throwConfetti(box);
    },
    () => (winner.hidden = true),
  );
}

function throwConfetti(box: HTMLElement): void {
  const layer = box.ownerDocument.createElement("div");
  layer.className = "mgk-confetti";
  layer.setAttribute("aria-hidden", "true");
  box.append(layer);
  for (let i = 0; i < CONFETTI; i += 1) {
    const piece = box.ownerDocument.createElement("span");
    piece.style.insetInlineStart = `${(i * 37) % 100}%`;
    piece.style.background = COLOURS[i % COLOURS.length]!;
    layer.append(piece);
    piece.animate?.(
      [
        { transform: "translateY(0) rotate(0deg)" },
        {
          transform: `translateY(${45 + (i % 7) * 4}rem) rotate(${360 + i * 40}deg)`,
        },
      ],
      {
        duration: 1800 + (i % 9) * 220,
        delay: (i % 10) * 70,
        easing: "ease-in",
        fill: "forwards",
      },
    );
  }
  setTimeout(() => layer.remove(), 4500);
}
