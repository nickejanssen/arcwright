// Small generic drawings of found objects (AW-399 M2), keyed by the art key a
// case gives a finding. Each is a plain picture of an everyday thing (a letter,
// a key) and never carries a finding's words, so a drawing can be shown on the
// TV without telling the room what a finding says. A key with no picture here
// draws the plain tag. Colours are in styles/art.css.

const frame = (inner: string) =>
  `<svg viewBox="0 0 48 48" aria-hidden="true">${inner}</svg>`;

const line =
  'class="f-none s-ink" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"';

export const OBJECT_DRAWINGS: Readonly<Record<string, string>> = {
  tag: frame(
    `<path d="M8 8 H27 L41 22 L27 40 L8 26 Z" class="f-manila s-ink" stroke-width="2.5" stroke-linejoin="round"/><circle cx="16" cy="16" r="3" class="f-ink"/><path d="M22 22 L30 30" ${line}/>`,
  ),
  letter: frame(
    `<rect x="5" y="11" width="38" height="26" rx="2" class="f-paper s-ink" stroke-width="2.5"/><path d="M5 13 L24 27 L43 13" ${line}/><circle cx="35" cy="31" r="3.5" class="f-red"/>`,
  ),
  key: frame(
    `<circle cx="15" cy="18" r="9" class="f-amber s-ink" stroke-width="2.5"/><circle cx="15" cy="18" r="3" class="f-ink"/><path d="M22 24 L41 41 M33 35 L38 30 M38 40 L42 36" ${line}/>`,
  ),
  glass: frame(
    `<circle cx="20" cy="20" r="12" class="f-tile2 s-ink" stroke-width="3"/><path d="M29 29 L42 42" class="f-none s-ink" stroke-width="5" stroke-linecap="round"/><path d="M13 17 Q15 12 20 11" class="f-none s-cream" stroke-width="2" stroke-linecap="round"/>`,
  ),
  ledger: frame(
    `<path d="M8 6 H36 Q40 6 40 10 V40 H12 Q8 40 8 36 Z" class="f-brown s-ink" stroke-width="2.5" stroke-linejoin="round"/><rect x="14" y="12" width="20" height="8" class="f-manila"/><path d="M14 27 H34 M14 33 H30" ${line}/>`,
  ),
  receipt: frame(
    `<path d="M12 5 H36 V43 L32 40 L28 43 L24 40 L20 43 L16 40 L12 43 Z" class="f-paper s-ink" stroke-width="2.5" stroke-linejoin="round"/><path d="M17 14 H31 M17 21 H31 M17 28 H25" ${line}/>`,
  ),
  photo: frame(
    `<rect x="6" y="9" width="36" height="30" rx="2" class="f-paper s-ink" stroke-width="2.5"/><rect x="10" y="13" width="28" height="19" class="f-grey"/><circle cx="19" cy="20" r="3" class="f-cream"/><path d="M10 32 L21 24 L28 29 L33 25 L38 29 V32 Z" class="f-ink2"/>`,
  ),
  tool: frame(
    `<path d="M36 7 A9 9 0 0 0 26 18 L8 36 Q6 40 10 42 Q14 44 18 40 L34 24 A9 9 0 0 0 43 14 L37 20 L31 18 L29 12 Z" class="f-silver s-ink" stroke-width="2.5" stroke-linejoin="round"/>`,
  ),
  cloth: frame(
    `<path d="M7 12 Q18 6 24 12 T41 12 L39 38 Q30 42 24 38 T9 38 Z" class="f-tile2 s-ink" stroke-width="2.5" stroke-linejoin="round"/><path d="M13 20 H35 M13 28 H35" class="f-none s-ink" stroke-width="2" stroke-linecap="round"/>`,
  ),
  shoe: frame(
    `<path d="M6 14 H20 L22 22 Q32 24 40 30 Q43 33 41 37 H6 Z" class="f-brown s-ink" stroke-width="2.5" stroke-linejoin="round"/><path d="M6 37 H41" class="f-none s-ink" stroke-width="4" stroke-linecap="round"/><path d="M14 22 L18 22 M13 27 L19 27" ${line}/>`,
  ),
  watch: frame(
    `<rect x="18" y="4" width="12" height="9" class="f-grey s-ink" stroke-width="2.5"/><rect x="18" y="35" width="12" height="9" class="f-grey s-ink" stroke-width="2.5"/><circle cx="24" cy="24" r="12" class="f-cream s-ink" stroke-width="3"/><path d="M24 17 V24 L29 27" ${line}/>`,
  ),
  bottle: frame(
    `<path d="M20 4 H28 V14 Q36 18 36 26 V40 Q36 44 32 44 H16 Q12 44 12 40 V26 Q12 18 20 14 Z" class="f-vgreen s-ink" stroke-width="2.5" stroke-linejoin="round"/><rect x="14" y="26" width="20" height="10" class="f-paper"/>`,
  ),
  ticket: frame(
    `<path d="M5 14 H43 V21 A3.5 3.5 0 0 0 43 28 V35 H5 V28 A3.5 3.5 0 0 0 5 21 Z" class="f-mus s-ink" stroke-width="2.5" stroke-linejoin="round"/><path d="M32 14 V35" class="f-none s-ink" stroke-width="2" stroke-dasharray="3 3"/>`,
  ),
  cup: frame(
    `<path d="M8 14 H34 V30 Q34 40 21 40 Q8 40 8 30 Z" class="f-paper s-ink" stroke-width="2.5" stroke-linejoin="round"/><path d="M34 18 H38 Q43 18 43 24 Q43 30 36 30" ${line}/><path d="M14 6 q-3 3 0 6 M22 6 q-3 3 0 6" class="f-none s-grey" stroke-width="2" stroke-linecap="round"/>`,
  ),
  clipboard: frame(
    `<rect x="9" y="7" width="30" height="37" rx="2" class="f-brown s-ink" stroke-width="2.5"/><rect x="13" y="13" width="22" height="27" class="f-paper"/><rect x="18" y="4" width="12" height="7" rx="1.5" class="f-silver s-ink" stroke-width="2.5"/><path d="M17 21 H31 M17 27 H31 M17 33 H25" ${line}/>`,
  ),
  rope: frame(
    `<path d="M7 36 Q7 14 20 14 Q30 14 28 24 Q26 34 36 34 Q42 34 42 28" class="f-none s-ink" stroke-width="7" stroke-linecap="round"/><path d="M7 36 Q7 14 20 14 Q30 14 28 24 Q26 34 36 34 Q42 34 42 28" class="f-none s-red" stroke-width="3.5" stroke-linecap="round"/>`,
  ),
  booklet: frame(
    `<path d="M10 6 H38 V42 H10 Z" class="f-red s-ink" stroke-width="2.5" stroke-linejoin="round"/><rect x="15" y="12" width="18" height="12" class="f-cream"/><path d="M15 31 H33 M15 36 H27" class="f-none s-cream" stroke-width="2.5" stroke-linecap="round"/>`,
  ),
  streamers: frame(
    `<path d="M4 10 Q24 22 44 10" ${line}/><path d="M12 15 L8 30 L14 27 L12 40 M24 18 L24 32 L30 30 L28 42 M36 15 L40 28 L34 27 L38 40" class="f-none s-ink" stroke-width="4.5" stroke-linecap="round" stroke-linejoin="round"/><path d="M12 15 L8 30 L14 27 L12 40 M24 18 L24 32 L30 30 L28 42 M36 15 L40 28 L34 27 L38 40" class="f-none s-red" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>`,
  ),
  towel: frame(
    `<path d="M9 8 H39 V40 H9 Z" class="f-cream s-ink" stroke-width="2.5" stroke-linejoin="round"/><path d="M9 15 H39 M9 33 H39" class="f-none s-red" stroke-width="3.5"/><path d="M9 8 H39 V40 H9 Z" class="f-none s-ink" stroke-width="2.5" stroke-linejoin="round"/><path d="M15 40 V45 M21 40 V45 M27 40 V45 M33 40 V45" ${line}/>`,
  ),
  tin: frame(
    `<ellipse cx="24" cy="14" rx="16" ry="6" class="f-silver s-ink" stroke-width="2.5"/><path d="M8 14 V36 Q8 42 24 42 Q40 42 40 36 V14" class="f-amber s-ink" stroke-width="2.5" stroke-linejoin="round"/><ellipse cx="24" cy="14" rx="16" ry="6" class="f-silver s-ink" stroke-width="2.5"/><path d="M8 25 Q24 31 40 25" ${line}/>`,
  ),
  valve: frame(
    `<path d="M20 30 H28 V44 H20 Z" class="f-grey s-ink" stroke-width="2.5" stroke-linejoin="round"/><circle cx="24" cy="18" r="13" class="f-none s-ink" stroke-width="5"/><circle cx="24" cy="18" r="13" class="f-none s-red" stroke-width="2"/><path d="M24 5 V31 M11 18 H37" ${line}/><circle cx="24" cy="18" r="3.5" class="f-ink"/>`,
  ),
  hose: frame(
    `<path d="M6 12 H14 Q42 12 42 24 Q42 36 24 36 Q12 36 12 28" class="f-none s-ink" stroke-width="8" stroke-linecap="round"/><path d="M6 12 H14 Q42 12 42 24 Q42 36 24 36 Q12 36 12 28" class="f-none s-vgreen" stroke-width="4.5" stroke-linecap="round"/><rect x="3" y="7" width="7" height="10" rx="1.5" class="f-silver s-ink" stroke-width="2.5"/>`,
  ),
  swimsuit: frame(
    `<path d="M14 6 V15 Q14 24 20 28 L16 42 H32 L28 28 Q34 24 34 15 V6 L29 6 V14 Q24 18 19 14 V6 Z" class="f-ink2 s-ink" stroke-width="2.5" stroke-linejoin="round"/><path d="M17 36 H31" class="f-none s-cream" stroke-width="2" stroke-linecap="round"/>`,
  ),
  frames: frame(
    `<rect x="4" y="8" width="18" height="15" class="f-brown s-ink" stroke-width="2.5"/><rect x="8" y="12" width="10" height="7" class="f-grey"/><rect x="26" y="8" width="18" height="15" class="f-brown s-ink" stroke-width="2.5"/><rect x="30" y="12" width="10" height="7" class="f-grey"/><rect x="4" y="27" width="18" height="15" class="f-brown s-ink" stroke-width="2.5"/><rect x="8" y="31" width="10" height="7" class="f-grey"/><rect x="26" y="27" width="18" height="15" class="f-brown s-ink" stroke-width="2.5"/><rect x="30" y="31" width="10" height="7" class="f-grey"/>`,
  ),
  deed: frame(
    `<path d="M9 5 H39 V43 H9 Z" class="f-manila s-ink" stroke-width="2.5" stroke-linejoin="round"/><path d="M15 13 H33 M15 19 H33 M15 25 H27" ${line}/><circle cx="31" cy="35" r="6" class="f-red s-ink" stroke-width="2.5"/><path d="M28 39 L26 45 L31 42 L36 45 L34 39" class="f-red s-ink" stroke-width="2" stroke-linejoin="round"/>`,
  ),
  lid: frame(
    `<ellipse cx="24" cy="27" rx="19" ry="10" class="f-ink2 s-ink" stroke-width="2.5"/><path d="M5 27 V31 Q5 41 24 41 Q43 41 43 31 V27" class="f-ink2 s-ink" stroke-width="2.5"/><ellipse cx="24" cy="25" rx="19" ry="10" class="f-grey s-ink" stroke-width="2.5"/><path d="M12 25 H36 M16 21 H32 M16 29 H32" ${line}/>`,
  ),
  turnstile: frame(
    `<path d="M24 6 V42" class="f-none s-ink" stroke-width="5" stroke-linecap="round"/><path d="M24 24 L9 14 M24 24 L39 14 M24 24 V38" class="f-none s-ink" stroke-width="5" stroke-linecap="round"/><path d="M24 24 L9 14 M24 24 L39 14 M24 24 V38" class="f-none s-red" stroke-width="2.5" stroke-linecap="round"/><circle cx="24" cy="24" r="5" class="f-silver s-ink" stroke-width="2.5"/><path d="M6 44 H42" ${line}/>`,
  ),
  slip: frame(
    `<path d="M10 8 H38 V40 H10 Z" class="f-cream s-ink" stroke-width="2.5" stroke-linejoin="round" transform="rotate(-5 24 24)"/><path d="M16 16 H32 M16 23 H32 M16 30 H25" ${line} transform="rotate(-5 24 24)"/>`,
  ),
  marker: frame(
    `<path d="M24 5 L40 41 H8 Z" class="f-amber s-ink" stroke-width="2.5" stroke-linejoin="round"/><path d="M4 41 H44" ${line}/><path d="M20 24 H28 M24 24 V34" class="f-none s-ink" stroke-width="3" stroke-linecap="round"/>`,
  ),
  box: frame(
    `<path d="M6 18 H42 V40 H6 Z" class="f-silver s-ink" stroke-width="2.5" stroke-linejoin="round"/><path d="M6 18 L10 8 H38 L42 18" class="f-grey s-ink" stroke-width="2.5" stroke-linejoin="round"/><rect x="20" y="24" width="8" height="9" rx="1.5" class="f-amber s-ink" stroke-width="2.5"/>`,
  ),
  speech: frame(
    `<path d="M6 8 H42 V30 H24 L14 41 V30 H6 Z" class="f-cream s-ink" stroke-width="2.5" stroke-linejoin="round"/><path d="M13 16 H35 M13 23 H28" ${line}/>`,
  ),
};

export function drawingFor(key: string | null | undefined): string {
  return (key && OBJECT_DRAWINGS[key]) || OBJECT_DRAWINGS.tag;
}
