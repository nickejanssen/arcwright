// The site plan (AW-399 M2): a plain top-down plan of a site, drawn once for
// every case. It names nothing and holds no words; a case pins its own places
// on it by percent position. 4 wide by 3 tall, the same on phones and the TV.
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
  `<rect x="6" y="6" width="34" height="26" rx="1.5" class="f-ink2 s-cream" stroke-width="0.8"/>` +
  `<rect x="10" y="10" width="12" height="9" class="f-ink"/>` +
  `<rect x="26" y="10" width="10" height="9" class="f-ink"/>` +
  `<rect x="48" y="6" width="26" height="30" rx="1.5" class="f-tile2 s-cream" stroke-width="0.8"/>` +
  `<rect x="52" y="10" width="18" height="22" rx="1" class="f-vgreen"/>` +
  `<rect x="82" y="6" width="32" height="24" rx="1.5" class="f-ink2 s-cream" stroke-width="0.8"/>` +
  `<rect x="86" y="10" width="10" height="16" class="f-ink"/>` +
  `<rect x="100" y="10" width="10" height="16" class="f-ink"/>` +
  `<rect x="6" y="40" width="26" height="16" rx="1.5" class="f-ink2 s-cream" stroke-width="0.8"/>` +
  `<rect x="82" y="38" width="32" height="18" rx="1.5" class="f-ink2 s-cream" stroke-width="0.8"/>` +
  `<circle cx="52" cy="48" r="7" class="f-vgreen s-cream" stroke-width="0.6"/>` +
  `<rect x="6" y="68" width="40" height="16" rx="1.5" class="f-ink2 s-cream" stroke-width="0.8"/>` +
  `<rect x="72" y="68" width="42" height="16" rx="1.5" class="f-ink2 s-cream" stroke-width="0.8"/>` +
  `<rect x="1" y="1" width="118" height="88" class="f-none s-cream" stroke-width="0.8"/>` +
  `</svg>`;
