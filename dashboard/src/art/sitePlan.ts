// The site plan (AW-399 M2): the ground of a site, drawn once for every case: a
// grid and a path. It names nothing and holds no words, and has no buildings;
// each place a case puts on the plan is drawn as its own shape on top, by
// percent position. 4 wide by 3 tall, the same on phones and the TV.
// Colours are in styles/art.css.

const grid = Array.from({ length: 11 }, (_, i) => {
  const x = (i + 1) * 10;
  return `<path d="M${x} 0 V90"/>`;
}).join("");
const rows = Array.from({ length: 8 }, (_, i) => {
  const y = (i + 1) * 10;
  return `<path d="M0 ${y} H120"/>`;
}).join("");

export const SITE_PLAN_SVG =
  `<svg viewBox="0 0 120 90" preserveAspectRatio="none" aria-hidden="true">` +
  `<rect width="120" height="90" class="f-wall"/>` +
  `<g class="f-none s-grey" stroke-width="0.25">${grid}${rows}</g>` +
  `<path d="M0 62 H120 M60 62 V90" class="f-none s-brown" stroke-width="6"/>` +
  `<path d="M0 62 H120 M60 62 V90" class="f-none s-cork" stroke-width="1" stroke-dasharray="3 3"/>` +
  `<rect x="1" y="1" width="118" height="88" class="f-none s-cream" stroke-width="0.8"/>` +
  `</svg>`;
