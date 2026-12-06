/* global window */
/* Art for the three newer mini-games, skinned to The Lido and The Redacted Group:
   Search and Find (the pool floor after the dance), Alibi Hour (the Group's rehearsal room,
   a rubber stamp and redaction bars) and Lock Picking (the padlocked first-aid hut).
   Art only. Trial look from the 3 December direction (D-176): lineless shapes, high contrast,
   rubber-hose bounce. Replace or edit this file to re-skin them; no game rule lives here. */
(function () {
  "use strict";
  const A = window.Art;
  const STAMP = { w: "f-amber", r: "f-tile2", a: "f-red", f: "f-mus" };

  /* One small drawing per item on the pool floor. Centred on 0,0. */
  A.itemArt = function (id) {
    switch (id) {
      case "gnome":
        return `<path d="M-10 -6 L0 -30 L10 -6Z" class="f-red"/><circle cx="0" cy="0" r="8" class="f-skin"/><path d="M-8 4 Q0 18 8 4Z" class="f-cream"/><rect x="-9" y="8" width="18" height="16" rx="4" class="f-tile3"/>`;
      case "teeth":
        return `<path d="M-16 0 Q0 -14 16 0 Q0 8 -16 0Z" class="f-pink"/><rect x="-12" y="-6" width="24" height="5" class="f-cream"/>`;
      case "sweets":
        return `<path d="M-14 -9 L14 -9 L11 10 L-11 10Z" class="f-mus"/><rect x="-14" y="-2" width="28" height="4" class="f-red"/><circle cx="-4" cy="-14" r="3" class="f-red"/><circle cx="4" cy="-13" r="3" class="f-tile2"/>`;
      case "harmonica":
        return `<rect x="-16" y="-6" width="32" height="12" rx="2" class="f-grey"/><g class="f-ink">${[-11, -5, 1, 7].map((x) => `<rect x="${x}" y="-2" width="3" height="4"/>`).join("")}</g>`;
      case "sun":
        return `<circle cx="-8" cy="0" r="7" class="f-ink"/><circle cx="8" cy="0" r="7" class="f-ink"/><path d="M-1 -2 Q0 -5 1 -2 M-15 -2 L-19 -6 M15 -2 L19 -6" class="f-none s-ink" stroke-width="2"/>`;
      case "goggles":
        return `<ellipse cx="-8" cy="0" rx="7" ry="5" class="f-tile2 s-ink" stroke-width="2"/><ellipse cx="8" cy="0" rx="7" ry="5" class="f-tile2 s-ink" stroke-width="2"/><path d="M-15 0 Q-22 10 0 12 Q22 10 15 0" class="f-none s-ink" stroke-width="2"/>`;
      case "duck":
        return `<ellipse cx="0" cy="5" rx="14" ry="9" class="f-mus"/><circle cx="7" cy="-6" r="7" class="f-mus"/><path d="M13 -6 L20 -4 L13 -2Z" class="f-amber"/><circle cx="8" cy="-8" r="1.5" class="f-ink"/>`;
      case "flip":
        return `<ellipse cx="0" cy="0" rx="8" ry="17" class="f-red"/><path d="M-6 -4 L0 -12 L6 -4" class="f-none s-cream" stroke-width="2.5"/>`;
      case "cap":
        return `<path d="M-15 6 Q-15 -14 0 -14 Q15 -14 15 6Z" class="f-cream"/><circle cx="-6" cy="-5" r="3.5" class="f-red"/><circle cx="5" cy="-8" r="3.5" class="f-amber"/><circle cx="7" cy="1" r="3" class="f-tile2"/>`;
      case "bowtie":
        return `<path d="M-15 -8 L-2 0 L-15 8Z M15 -8 L2 0 L15 8Z" class="f-navy"/><rect x="-3" y="-3" width="6" height="6" class="f-red"/>`;
      default:
        return "";
    }
  };

  /* A name stamped onto an item, in that agent's colour. */
  A.itemStamp = function (item, agent) {
    return `<g transform="translate(${item.x} ${item.y + 14}) rotate(-8)"><g class="sfstamp"><rect x="-30" y="-10" width="60" height="20" rx="3" class="${STAMP[agent]} s-ink" stroke-width="2"/><text x="0" y="5" text-anchor="middle" class="t-ui f-ink" font-size="13">${A.A[agent]}</text></g></g>`;
  };

  /* The pool floor: the same scene on every phone and on the TV. o.tap makes it tappable
     (phones); o.sweep draws Peggy's broom clearing the floor top to bottom over o.sweep.d
     seconds, o.sweep.at seconds in (TV). */
  A.floorScene = function (items, claims, o) {
    o = o || {};
    const u = A.uid();
    let seed = 20761976;
    const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
    let clutter = "";
    for (let k = 0; k < 70; k++) {
      const x = (rnd() * 340 + 10).toFixed(0),
        y = (rnd() * 540 + 10).toFixed(0),
        r = (rnd() * 360).toFixed(0),
        t = k % 6;
      if (t === 0)
        clutter += `<path d="M${x} ${y} l10 0 l-2 14 l-6 0z" class="f-cream" transform="rotate(${r} ${x} ${y})"/>`;
      else if (t === 1)
        clutter += `<rect x="${x}" y="${y}" width="22" height="15" class="f-manila" transform="rotate(${r} ${x} ${y})"/>`;
      else if (t === 2)
        clutter += `<rect x="${x}" y="${y}" width="10" height="3" class="f-cream" transform="rotate(${r} ${x} ${y})"/>`;
      else if (t === 3)
        clutter += `<circle cx="${x}" cy="${y}" r="4" class="${["f-amber", "f-red", "f-tile2", "f-mus"][k % 4]}"/>`;
      else if (t === 4)
        clutter += `<circle cx="${x}" cy="${y}" r="6" class="f-grey"/>`;
      else
        clutter += `<rect x="${x}" y="${y}" width="14" height="9" rx="3" class="f-ink2" transform="rotate(${r} ${x} ${y})"/>`;
    }
    const hits = items
      .map((it) => {
        const owner = claims[it.id];
        const art = `<g class="it">${A.itemArt(it.id)}</g>`;
        if (!o.tap)
          return `<g transform="translate(${it.x} ${it.y})" class="${owner ? "taken" : ""}">${art}</g>`;
        return `<g class="hit ${owner ? "taken" : ""}" data-g="tap" data-item="${it.id}" tabindex="0" transform="translate(${it.x} ${it.y})" role="button" aria-label="${it.n}"><rect x="-26" y="-34" width="52" height="64" class="f-none" pointer-events="all"/>${art}</g>`;
      })
      .join("");
    const stamps = items
      .filter((it) => claims[it.id])
      .map((it) => A.itemStamp(it, claims[it.id]))
      .join("");
    const sweep = o.sweep
      ? `<rect class="sweepzone" x="0" y="0" width="360" height="560" style="animation-duration:${o.sweep.d}s;animation-delay:-${o.sweep.at}s"/>`
      : "";
    return `<svg viewBox="0 0 360 560" ${o.tap ? 'aria-label="The pool floor after the dance"' : 'aria-hidden="true"'}><defs><pattern id="sft${u}" width="30" height="30" patternUnits="userSpaceOnUse"><rect width="30" height="30" class="f-tile2"/><path d="M30 0H0V30" class="f-none s-cream" stroke-width="2" opacity=".6"/></pattern></defs>
      <g ${o.tap ? 'data-g="tap" data-item=""' : ""}><rect width="360" height="560" fill="url(#sft${u})"/>${clutter}</g>${hits}${stamps}${sweep}</svg>`;
  };

  /* A rubber stamp on the Group's paperwork: TRUE or LIE, slammed down. */
  A.alibiStamp = function (kind) {
    const lie = kind === "lie";
    return `<svg viewBox="0 0 260 110" class="slam ${lie ? "lie" : "true"}" aria-label="${lie ? "LIE" : "TRUE"}"><g transform="rotate(-7 130 55)"><rect x="8" y="8" width="244" height="94" rx="10" class="f-none ${lie ? "s-red" : "s-ok"}" stroke-width="9"/><text x="130" y="82" text-anchor="middle" class="t-disp ${lie ? "f-red" : "f-ok"}" font-size="76">${lie ? "LIE" : "TRUE"}</text></g></svg>`;
  };

  /* The card Vesper deals: a manila folder with a redaction bar over the verdict. */
  A.alibiCard = function (dealt) {
    return `<svg viewBox="0 0 200 120" class="dealt" aria-hidden="true"><rect x="6" y="14" width="188" height="100" rx="8" class="f-manila"/><path d="M6 30 Q6 14 22 14 H70 L84 4 H178 Q194 4 194 20 V30Z" class="f-mus"/><text x="100" y="70" text-anchor="middle" class="t-type f-ink" font-size="14" letter-spacing="2">YOUR CARD</text><g transform="rotate(-3 100 90)"><rect x="40" y="78" width="120" height="26" class="f-black"/><text x="100" y="97" text-anchor="middle" class="t-disp f-cream" font-size="20">${dealt}</text></g></svg>`;
  };

  /* The phone's lock face. Marker position is set by the page each frame (id lk-mark);
     the band shrinks with each pin set. Nothing here moves by itself. */
  const TRACK = { top: 44, len: 152 };
  A.lockTrack = TRACK;
  A.lockFace = function (pins, needed, band, stripe, markerY) {
    const mid = TRACK.top + TRACK.len / 2;
    const bh = band * TRACK.len,
      sh = stripe * TRACK.len;
    const pinRects = Array.from({ length: needed }, (_, i) => {
      const set = i < pins;
      return `<rect x="${54 + i * 26}" y="${set ? 214 : 224}" width="14" height="${set ? 22 : 12}" rx="5" class="${set ? "f-amber" : "f-cream"}" opacity="${set ? 1 : 0.35}"/>`;
    }).join("");
    return `<svg viewBox="0 0 200 250" class="lockface" aria-hidden="true">
      <rect x="20" y="14" width="160" height="196" rx="22" class="f-grey"/>
      <rect x="38" y="30" width="124" height="180" rx="12" class="f-ink2"/>
      <rect x="62" y="${TRACK.top}" width="76" height="${TRACK.len}" rx="6" class="f-ink"/>
      <rect id="lk-band" x="62" y="${(mid - bh / 2).toFixed(1)}" width="76" height="${bh.toFixed(1)}" class="f-amber" opacity=".7"/>
      <rect id="lk-stripe" x="62" y="${(mid - sh / 2).toFixed(1)}" width="76" height="${sh.toFixed(1)}" class="f-cream"/>
      <rect id="lk-mark" x="52" y="${markerY.toFixed(1)}" width="96" height="7" rx="3.5" class="f-red"/>
      <g class="f-none">${pinRects}</g>
      <circle cx="100" cy="14" r="22" class="f-none s-grey" stroke-width="9"/>
    </svg>`;
  };
})();
