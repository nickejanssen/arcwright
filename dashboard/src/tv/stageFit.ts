// Text that sizes itself. The large sizes on the TV's stage are multiplied by
// --tv-fit (index.css), and this lowers it until what is on the stage fits its
// box. A screen asks for the size it would like; a long name, a fourth player
// or an odd-shaped screen then brings it down by itself. The stylesheet stops
// every size at the smallest one a room can read, so past that point a screen
// must show less: a page at a time, or a count of the rest.

import { useLayoutEffect, useRef } from "react";

// Every size has reached the floor by here.
const SMALLEST = 0.3;
const STEP = 0.1;

const spills = (box: Element) =>
  box.scrollHeight > box.clientHeight + 1 ||
  box.scrollWidth > box.clientWidth + 1;

export function fitStage(stage: HTMLElement): void {
  const boxes = [stage, ...stage.querySelectorAll(".tv-panel")];
  let fit = 1;
  stage.style.setProperty("--tv-fit", "1");
  while (fit > SMALLEST && boxes.some(spills)) {
    fit = Math.round((fit - STEP) * 10) / 10;
    stage.style.setProperty("--tv-fit", String(fit));
  }
}

// `off` where a mini-game draws the stage: it sizes its own board.
export function useStageFit(off: boolean) {
  const ref = useRef<HTMLDivElement>(null);
  useLayoutEffect(() => {
    const stage = ref.current;
    if (!stage || off) return undefined;
    let live = true;
    const again = () => {
      if (live) fitStage(stage);
    };
    again();
    // Words arriving, the window changing shape, and a font landing late.
    const words = new MutationObserver(again);
    words.observe(stage, {
      childList: true,
      characterData: true,
      subtree: true,
    });
    const shape =
      typeof ResizeObserver === "undefined" ? null : new ResizeObserver(again);
    shape?.observe(stage);
    void document.fonts?.ready.then(again);
    return () => {
      live = false;
      words.disconnect();
      shape?.disconnect();
      stage.style.removeProperty("--tv-fit");
    };
  }, [off]);
  return ref;
}
