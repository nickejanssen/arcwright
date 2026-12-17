// Runs in a real browser (gallery-fit.test.ts starts one): draws the gallery as
// a television or as a 375px phone and reports anything that overflows, sits on
// other words, is printed too small or is drawn without its typeface.

import "../../src/gallery/main";

const tv = window.location.hash.startsWith("#tv");
const PHONE = 375;
if (!tv) document.documentElement.style.width = `${PHONE}px`;

const sleep = (ms: number) => new Promise((done) => setTimeout(done, ms));

function words(): Array<{ node: Text; el: Element; rects: DOMRect[] }> {
  const found = [];
  const walker = document.createTreeWalker(
    document.getElementById("root")!,
    NodeFilter.SHOW_TEXT,
  );
  while (walker.nextNode()) {
    const node = walker.currentNode as Text;
    if (!node.textContent?.trim()) continue;
    const range = document.createRange();
    range.selectNodeContents(node);
    const rects = [...range.getClientRects()].filter((r) => r.width > 0);
    if (rects.length) found.push({ node, el: node.parentElement!, rects });
  }
  return found;
}

async function run() {
  await sleep(1500);
  await document.fonts.ready;
  const problems: string[] = [];
  for (const face of [
    "700 16px Cinzel",
    'italic 600 16px "Cormorant Garamond"',
    '16px "DM Sans"',
  ]) {
    const family = /"?(Cinzel|Cormorant Garamond|DM Sans)"?$/.exec(face)![1];
    const loaded = [...document.fonts].some(
      (f) => f.family.replace(/"/g, "") === family && f.status === "loaded",
    );
    if (!loaded) problems.push(`${family} did not load`);
  }
  const rem = parseFloat(getComputedStyle(document.documentElement).fontSize);
  const width = tv ? window.innerWidth : PHONE;
  // TV sizes are in rem of a 67.5th of the height; 1.375rem is 22px at 1080.
  const smallest = tv ? 1.375 * rem - 0.1 : 15.9;
  const all = words();
  if (all.length < 15) problems.push(`only ${all.length} pieces of text drew`);
  for (const { node, el, rects } of all) {
    const what = `"${node.textContent!.trim().slice(0, 40)}"`;
    const size = parseFloat(getComputedStyle(el).fontSize);
    if (size < smallest) problems.push(`${what} is printed at ${size}px`);
    for (const r of rects) {
      if (r.left < -1 || r.right > width + 1) {
        problems.push(`${what} runs off the side`);
      }
      const zone = el.closest("[data-zone]");
      if (zone) {
        const box = zone.getBoundingClientRect();
        if (r.top < box.top - 2 || r.bottom > box.bottom + 2) {
          problems.push(`${what} is cut off by its zone`);
        }
      }
    }
  }
  // Words from different elements must not sit on each other.
  for (const [i, a] of all.entries()) {
    for (const b of all.slice(i + 1)) {
      if (a.el === b.el || a.el.contains(b.el) || b.el.contains(a.el)) continue;
      if (a.el.closest(".cf-sheet") || b.el.closest(".cf-sheet")) continue;
      const hit = a.rects.some((p) =>
        b.rects.some(
          (q) =>
            Math.min(p.right, q.right) - Math.max(p.left, q.left) > 3 &&
            Math.min(p.bottom, q.bottom) - Math.max(p.top, q.top) >
              p.height / 3,
        ),
      );
      if (hit) {
        problems.push(
          `"${a.node.textContent!.trim().slice(0, 30)}" sits on "${b.node.textContent!.trim().slice(0, 30)}"`,
        );
      }
    }
  }
  const out = document.createElement("pre");
  out.id = "fit-report";
  out.textContent = encodeURIComponent(JSON.stringify([...new Set(problems)]));
  document.body.appendChild(out);
}

window.addEventListener("load", () => {
  const root = document.getElementById("root");
  if (root) void run();
});
