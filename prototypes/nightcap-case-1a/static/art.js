/* global window */
/* Art module: every drawing lives here, so a new look is a change to this file and tokens.css only.
   Taken from the case 1a storyboard; the 3 December look (D-176) is a trial and will be swapped. */
window.Art = (function () {
  "use strict";
  const AG4 = ["w", "r", "a", "f"];

  /* ---------- small helpers ---------- */
  let U = 0;
  const uid = () => "u" + ++U;
  const A = { w: "Wren", r: "Rook", a: "Ashcombe", f: "Finch" };
  const ag = (k) => `<span class="ag ${k}">${agentHead(k)}${A[k]}</span>`;
  const VPOSE = {
    "": "delighted",
    dry: "withering",
    grave: "grave",
    scheme: "scheming",
  };
  /* Vesper: a compact badge for most lines; the full portrait slides in for his key lines (big). */
  const V = (line, mood, big) => {
    const pose = VPOSE[mood || ""] || "delighted";
    const who = big
      ? `<div class="v-port">${vesperSvg(pose)}<span class="v-name">Vesper</span></div>`
      : `<div class="v-badge"><div class="vb">${vesperSvg(pose, 1)}</div><span>Vesper</span></div>`;
    return `<div class="vesper ${mood || ""} ${big ? "big" : ""}">${who}<p class="v-line">${line}</p></div>`;
  };
  const VB = (line, mood) => V(line, mood, 1);
  const RD = (w) =>
    `<span class="rd" role="img" aria-label="redacted"${w ? ` style="--w:${w}"` : ""}></span>`;
  const head = (l, r, cls) =>
    `<div class="tvh"><span class="chip ${cls || ""}">${l}</span>${r ? `<span class="chip">${r}</span>` : ""}</div>`;
  const pbar = (l, r) =>
    `<div class="pbar"><span><b>Detective Wren</b> ${l || ""}</span><span>${r || ""}</span></div>`;
  const lookup = (t) =>
    `<div class="lookup">${EYE}<div><b>${t || "Look up at the TV"}</b></div></div>`;
  const EYE = `<svg viewBox="0 0 80 50" aria-hidden="true"><path d="M4 25 Q40 -8 76 25 Q40 58 4 25Z" class="f-none s-cream" stroke-width="3"/><circle cx="40" cy="25" r="11" class="f-amber"/><circle cx="40" cy="25" r="4.5" class="f-ink"/></svg>`;

  function festoon(lit) {
    let s = "";
    const spans = [
      [40, 230, 800, 214, 90],
      [800, 214, 1560, 230, 90],
    ];
    const cols = ["f-amber", "f-red", "f-tile2", "f-cream", "f-mus"];
    let n = 0;
    spans.forEach(([x0, y0, x1, y1, sag]) => {
      s += `<path d="M${x0} ${y0} Q${(x0 + x1) / 2} ${(y0 + y1) / 2 + sag * 2} ${x1} ${y1}" class="f-none s-grey" stroke-width="3"/>`;
      for (let k = 1; k < 16; k++) {
        const t = k / 16,
          x = x0 + (x1 - x0) * t,
          y = y0 + (y1 - y0) * t + sag * 4 * t * (1 - t);
        s += `<circle cx="${x.toFixed(0)}" cy="${(y + 9).toFixed(0)}" r="9" class="${lit ? cols[n % 5] + " glow" : "f-grey"}"/>`;
        n++;
      }
    });
    return `<g class="sway">${s}</g>`;
  }
  function lido(o) {
    o = o || {};
    const u = uid();
    let stars = "";
    for (let k = 0; k < 40; k++)
      stars += `<circle cx="${(k * 397) % 1600}" cy="${((k * 151) % 190) + 10}" r="${k % 3 ? 1.6 : 2.6}" class="f-cream" opacity=".7"/>`;
    let dancers = "";
    if (o.dance) {
      const spots = [
        [300, 640],
        [430, 720],
        [560, 610],
        [690, 760],
        [250, 800],
        [820, 680],
        [930, 800],
        [480, 840],
      ];
      dancers =
        "<g>" +
        spots
          .map(
            ([x, y], k) =>
              `<g class="bob"><ellipse cx="${x}" cy="${y}" rx="15" ry="38" class="${k % 2 ? "f-red" : "f-navy"}"/><circle cx="${x}" cy="${y - 48}" r="12" class="f-skin2"/><ellipse cx="${x + 30}" cy="${y + 4}" rx="16" ry="34" class="${k % 3 ? "f-amber" : "f-tile2"}"/><circle cx="${x + 30}" cy="${y - 38}" r="11" class="f-skin"/></g>`,
          )
          .join("") +
        "</g>";
    }
    const ball = o.ball
      ? `<g class="bounce"><circle cx="300" cy="760" r="34" class="f-cream"/><path d="M266 760 A34 34 0 0 1 334 760Z" class="f-red"/><path d="M300 726 A34 34 0 0 1 334 760 L300 760Z" class="f-amber"/></g>`
      : "";
    const chairs = o.chairs
      ? [0, 1, 2, 3]
          .map((k) => {
            const x = 330 + k * 250,
              c = ["f-amber", "f-tile2", "f-red", "f-mus"][k],
              filled = k < o.chairs,
              ak = AG4[k];
            return `<g class="${filled ? "enter d" + k : ""}" opacity="${filled ? 1 : 0.25}">${filled ? `<svg x="${x - 25}" y="408" width="140" height="175" viewBox="0 0 120 150" class="chr">${agentInner(ak)}</svg>` : ""}<path d="M${x} 560 L${x + 90} 560 L${x + 110} 640 L${x - 20} 640Z" class="${c} s-ink" stroke-width="5"/><path d="M${x - 20} 640 L${x - 30} 690 M${x + 110} 640 L${x + 120} 690" class="s-brown" stroke-width="8"/>${filled ? `<text x="${x + 45}" y="612" text-anchor="middle" class="t-ui f-ink" font-size="26">${A[ak]}</text>` : ""}</g>`;
          })
          .join("")
      : "";
    const torch = o.torch
      ? `<defs><linearGradient id="tg${u}" x1="0" y1="0" x2="1" y2="1"><stop offset="0" class="st-torch"/><stop offset="1" class="st-clear"/></linearGradient></defs>
    <polygon points="980,470 1180,800 1420,700" fill="url(#tg${u})" class="sweepbeam" opacity=".9"/>
    <g opacity=".95"><rect x="1215" y="726" width="90" height="26" rx="10" class="f-navy" transform="rotate(-8 1260 739)"/><rect x="1295" y="718" width="70" height="18" rx="8" class="f-cream" transform="rotate(-8 1330 727)"/><circle cx="1200" cy="745" r="14" class="f-skin2"/></g>
    <g><circle cx="975" cy="440" r="16" class="f-skin2"/><rect x="958" y="455" width="34" height="70" rx="8" class="f-brown"/><rect x="985" y="462" width="26" height="9" class="f-grey"/></g>`
      : "";
    const walk = o.walk
      ? ` style="animation-duration:${o.walk}s;animation-delay:-${o.walkAt || 0}s"`
      : "";
    const serg = o.serg
      ? `<g class="walk"${walk}><g class="chr"><g class="idle"><rect x="22" y="530" width="15" height="44" class="f-navy s-ink" stroke-width="3"/><rect x="43" y="530" width="15" height="44" class="f-navy s-ink" stroke-width="3"/><path d="M18 540 Q16 470 40 462 Q64 470 62 540Z" class="f-navy s-ink" stroke-width="3.5"/><g class="f-cream"><circle cx="40" cy="486" r="3"/><circle cx="40" cy="504" r="3"/><circle cx="40" cy="522" r="3"/></g><circle cx="40" cy="444" r="16" class="f-skin2 s-ink" stroke-width="3.5"/><path d="M30 450 Q40 456 50 450" class="f-none s-ink" stroke-width="3"/><path d="M22 438 Q22 396 40 392 Q58 396 58 438Z" class="f-navy s-ink" stroke-width="3.5"/><circle cx="40" cy="394" r="4" class="f-cream"/><path d="M34 422 l6 -8 l6 8 l-6 6z" class="f-cream"/></g></g></g>`
      : "";
    return `<svg viewBox="0 0 1600 900" preserveAspectRatio="xMidYMid slice" aria-hidden="true"><g class="${o.push ? "push" : ""}">
  <defs><linearGradient id="sk${u}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" class="st-top"/><stop offset="1" class="st-bot"/></linearGradient>
  <pattern id="tl${u}" width="46" height="46" patternUnits="userSpaceOnUse"><rect width="46" height="46" class="f-tile"/><path d="M46 0H0V46" class="f-none s-tile2" stroke-width="3" opacity=".45"/></pattern></defs>
  <rect width="1600" height="900" fill="url(#sk${u})"/>${stars}
  <g class="f-ink2"><rect x="0" y="330" width="1600" height="150"/><path d="M620 330 V215 H670 V170 H930 V215 H980 V330Z"/></g>
  <g class="f-none s-cream" stroke-width="3" opacity=".22"><path d="M0 360 H1600 M0 372 H1600 M690 190 H910 M640 230 H960"/></g>
  <text x="800" y="290" text-anchor="middle" class="t-disp f-cream" font-size="70" opacity=".92">Lido</text>
  <text x="800" y="318" text-anchor="middle" class="t-type f-cream" font-size="20" opacity=".6">TILVERTON 1934</text>
  <rect x="0" y="478" width="1600" height="422" class="f-concrete"/>
  <polygon points="190,505 1410,505 1660,900 -60,900" fill="url(#tl${u})"/>
  <polygon points="1040,505 1410,505 1560,770 1130,770" class="f-tile3"/>
  <path d="M190 505 H1410" class="s-cream" stroke-width="8"/>
  <text x="300" y="545" class="t-ui f-cream" font-size="24" opacity=".8">SHALLOW END 3 FT</text>
  <g class="f-grey"><rect x="1300" y="250" width="18" height="300"/><rect x="1410" y="250" width="18" height="300"/></g>
  <g class="f-cream"><rect x="1110" y="300" width="320" height="14"/><rect x="1150" y="385" width="280" height="12"/><rect x="1190" y="455" width="240" height="10"/></g>
  <g class="s-grey" stroke-width="4"><path d="M1440 300 V560 M1470 300 V560 M1440 330 H1470 M1440 370 H1470 M1440 410 H1470 M1440 450 H1470 M1440 490 H1470 M1440 530 H1470"/></g>
  ${festoon(!o.dark)}${dancers}${chairs}${ball}
  ${o.dark ? `<rect width="1600" height="900" class="f-ink" opacity="${o.torch ? 0.78 : 0.7}"/>` : ""}${torch}${serg}
  </g></svg>`;
  }

  /* ---------- art: the agency office ---------- */
  function office(o) {
    o = o || {};
    const u = uid();
    return `<svg viewBox="0 0 1600 900" preserveAspectRatio="xMidYMid slice" aria-hidden="true">
  <rect width="1600" height="900" class="f-wall"/>
  <rect x="0" y="620" width="1600" height="280" class="f-brown"/>
  <rect x="90" y="110" width="520" height="380" class="f-ink"/>
  <g class="f-cream" opacity=".25">${[0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10].map((k) => `<rect x="90" y="${118 + k * 34}" width="520" height="8"/>`).join("")}</g>
  <g>${[0, 1, 2, 3, 4, 5, 6, 7].map((k) => `<circle cx="${140 + k * 60}" cy="${360 + (k % 2) * 10}" r="6" class="${["f-amber", "f-red", "f-tile2", "f-mus"][k % 4]} glow"/>`).join("")}</g>
  <text x="350" y="530" text-anchor="middle" class="t-type f-cream" font-size="22" opacity=".6">(the Lido, across the rec)</text>
  <rect x="1150" y="90" width="300" height="530" class="f-ink2"/><rect x="1175" y="120" width="250" height="230" class="f-tile2" opacity=".35"/>
  <text x="1300" y="180" text-anchor="middle" class="t-disp f-cream" font-size="38">The</text>
  <g transform="rotate(-2 1300 222)"><rect x="1188" y="196" width="224" height="50" class="f-black"/><text x="1300" y="229" text-anchor="middle" class="t-type f-grey" font-size="20" letter-spacing="4">REDACTED</text></g>
  <text x="1300" y="294" text-anchor="middle" class="t-disp f-cream" font-size="38">Group</text>
  <text x="1300" y="332" text-anchor="middle" class="t-type f-cream" font-size="15" opacity=".8">DISCRETION ASSURED. MOSTLY.</text>
  <rect x="700" y="160" width="300" height="190" class="f-cork"/><rect x="720" y="180" width="110" height="70" class="f-paper" transform="rotate(-4 775 215)"/>
  <text x="775" y="222" text-anchor="middle" class="t-type f-ink" font-size="15" transform="rotate(-4 775 215)">WHO TOOK MY</text><text x="775" y="240" text-anchor="middle" class="t-type f-ink" font-size="15" transform="rotate(-4 775 215)">STAPLER</text>
  <g transform="rotate(5 910 240)"><rect x="850" y="200" width="120" height="80" class="f-manila"/><text x="910" y="230" text-anchor="middle" class="t-type f-ink" font-size="14">EMPLOYEE OF THE</text><text x="910" y="248" text-anchor="middle" class="t-type f-ink" font-size="14">MONTH:</text><rect x="868" y="256" width="84" height="15" class="f-black"/></g>
  <rect x="1018" y="148" width="112" height="128" rx="4" class="f-amber s-ink" stroke-width="4"/><rect x="1028" y="158" width="92" height="96" class="f-vdark"/>
  <svg x="1028" y="158" width="92" height="96" viewBox="58 22 104 108">${vesperInner("withering", u)}</svg>
  <rect x="1042" y="219" width="64" height="15" class="f-black" transform="rotate(-3 1074 226)"/>
  <text x="1074" y="270" text-anchor="middle" class="t-ui f-ink" font-size="11">OUR FOUNDER</text>
  <rect x="380" y="560" width="760" height="40" class="f-ink2"/><rect x="420" y="600" width="40" height="220" class="f-ink2"/><rect x="1060" y="600" width="40" height="220" class="f-ink2"/>
  <rect x="560" y="490" width="200" height="70" rx="8" class="f-grey"/><rect x="580" y="470" width="160" height="30" rx="4" class="f-ink"/><rect x="600" y="430" width="120" height="44" class="f-paper"/>
  <g class="${o.ring ? "ring" : ""}"><rect x="860" y="510" width="150" height="50" rx="16" class="f-red"/><path d="M850 505 Q935 455 1020 505" class="f-none s-ink" stroke-width="20" stroke-linecap="round"/><circle cx="935" cy="535" r="18" class="f-cream"/></g>
  <rect x="1480" y="420" width="110" height="280" class="f-grey"/><rect x="1490" y="440" width="90" height="70" class="f-ink2"/><text x="1535" y="480" text-anchor="middle" class="t-type f-cream" font-size="13">SOLVED</text><rect x="1494" y="464" width="82" height="22" class="f-black" transform="rotate(-4 1535 475)"/><rect x="1490" y="530" width="90" height="70" class="f-ink2"/><text x="1535" y="570" text-anchor="middle" class="t-type f-cream" font-size="13">OTHER</text>
  <path d="M220 560 q-30 -60 0 -120 q20 50 0 120 M240 560 q40 -40 30 -90 q-30 30 -30 90" class="f-none s-grey" stroke-width="6"/><rect x="200" y="555" width="60" height="45" class="f-red"/>
  </svg>`;
  }

  /* ---------- art: the case board (plan of the Lido) ---------- */
  const LOC = {
    terrace: [530, 130, "Sun terrace"],
    floor: [360, 430, "Pool floor"],
    pit: [780, 430, "Diving pit"],
    band: [130, 320, "Bandstand"],
    hatch: [130, 540, "Cafe hatch"],
    cubicles: [400, 715, "Cubicles"],
    committee: [760, 715, "Committee room"],
    gate: [935, 800, "Gate"],
  };
  function board(tok) {
    tok = tok || {};
    const places = Object.keys(LOC)
      .map((k) => {
        const [x, y, n] = LOC[k];
        return `<text x="${x}" y="${y}" text-anchor="middle" class="t-type f-ink" font-size="24">${n}</text>`;
      })
      .join("");
    const cols = { w: "f-amber", r: "f-tile2", a: "f-red", f: "f-mus" };
    const u = uid();
    const toks = Object.keys(tok)
      .map((k, i) => {
        const p = LOC[tok[k]];
        if (!p) return "";
        const x = p[0] - 44 + i * 30,
          y = p[1] + 38;
        return `<g class="dropin d${i % 4}"><clipPath id="bt${u}${k}"><circle cx="${x}" cy="${y}" r="21"/></clipPath><circle cx="${x}" cy="${y}" r="21" class="${cols[k]}"/><g clip-path="url(#bt${u}${k})"><svg x="${x - 22}" y="${y - 22}" width="44" height="44" viewBox="24 14 72 72" class="chr">${agentInner(k)}</svg></g><circle cx="${x}" cy="${y}" r="21" class="f-none s-ink" stroke-width="3.5"/></g>`;
      })
      .join("");
    return `<svg viewBox="0 0 1600 900" preserveAspectRatio="xMidYMid slice" aria-hidden="true">
  <rect width="1600" height="900" class="f-cork"/>
  <g class="f-brown" opacity=".35">${Array.from({ length: 60 }, (_, k) => `<circle cx="${(k * 263) % 1600}" cy="${(k * 137) % 900}" r="${3 + (k % 4)}"/>`).join("")}</g>
  <rect x="40" y="50" width="940" height="810" class="f-paper" transform="rotate(-1 510 455)"/>
  <g transform="rotate(-1 510 455)">
  <rect x="200" y="90" width="660" height="80" class="f-concrete" opacity=".6"/>
  <rect x="200" y="230" width="660" height="390" class="f-tile2" opacity=".55"/><rect x="700" y="230" width="160" height="390" class="f-tile" opacity=".75"/>
  <path d="M700 230 V620" class="s-paper f-none" stroke-width="3" stroke-dasharray="10 8"/>
  <rect x="80" y="260" width="100" height="120" class="f-manila"/><rect x="80" y="480" width="100" height="100" class="f-manila"/>
  <rect x="200" y="670" width="400" height="80" class="f-manila"/><rect x="640" y="670" width="220" height="80" class="f-manila"/>
  <g class="s-paper" stroke-width="2" opacity=".6">${[0, 1, 2, 3, 4, 5, 6, 7].map((k) => `<path d="M${250 + k * 50} 670 V750"/>`).join("")}</g>
  <rect x="890" y="760" width="90" height="70" class="f-manila"/>
  <text x="510" y="44" text-anchor="middle" class="t-disp f-cream" font-size="34">Tilverton Lido, site plan</text>
  ${places}${toks}</g>
  <circle cx="120" cy="80" r="12" class="f-red"/><circle cx="940" cy="70" r="12" class="f-red"/>
  </svg>`;
  }

  /* ---------- art: portraits ---------- */
  const PEOPLE = {
    gaunt: {
      n: "Miss Hilary Gaunt",
      r: "Games mistress. Coach of the Tilverton Otters",
      bg: "f-tile3",
    },
    rudge: {
      n: "Mr Clive Rudge",
      r: "From the District Council. Three-piece suit at eighty degrees",
      bg: "f-wall",
    },
    tolley: {
      n: "Bernard Tolley",
      r: "Baths Superintendent since 1947",
      bg: "f-cork",
    },
    wragg: {
      n: "Mr Dennis Wragg",
      r: "Tonight's MC. Has the microphone",
      bg: "f-navy",
    },
    peggy: {
      n: "Mrs Peggy Allsop",
      r: "Runs the cafe hatch. Counts cups",
      bg: "f-tile3",
    },
    len: { n: "Len Purkiss", r: "Chairman, since 1957", bg: "f-navy" },
  };
  const SW = (w, c) =>
    `class="f-none ${c || "s-ink"}" stroke-width="${w}" stroke-linecap="round" stroke-linejoin="round"`;
  /* Each suspect: bold flat shapes, one outline weight, a clear silhouette (bun, combover, cap, quiff, headscarf, bald). */
  const CAST = {
    gaunt: {
      skin: "f-skin",
      coat: "f-green",
      e: { y: 100, s: 13, my: 131 },
      idle: "frown",
      back: `<circle cx="100" cy="46" r="19" class="f-brown s-ink" stroke-width="3.5"/>`,
      body: `<path d="M34 240 Q38 172 100 162 Q162 172 166 240Z" class="f-green s-ink" stroke-width="4"/><path d="M48 202 Q62 178 88 167 M152 202 Q138 178 112 167" ${SW(5, "s-cream")}/><path d="M100 176 V240" class="s-ink" stroke-width="3"/><path d="M84 162 L100 177 L116 162" class="f-paper s-ink" stroke-width="3"/>`,
      neck: `<rect x="92" y="132" width="16" height="34" class="f-skin s-ink" stroke-width="3"/>`,
      head: `<ellipse cx="100" cy="100" rx="29" ry="41" class="f-skin s-ink" stroke-width="4"/>`,
      hair: `<path d="M70 98 Q66 56 100 56 Q134 56 130 98 Q126 72 100 70 Q74 72 70 98Z" class="f-brown s-ink" stroke-width="3.5"/>`,
      hf: `<path d="M100 103 L94 118 H102" ${SW(3)}/>`,
      bf: `<path d="M86 166 L100 200 L114 166" ${SW(3, "s-red")}/><rect x="91" y="197" width="18" height="11" rx="4" class="f-grey s-ink" stroke-width="2.5"/>`,
    },
    rudge: {
      skin: "f-skin",
      coat: "f-grey",
      e: { y: 100, s: 15, my: 128 },
      idle: "line",
      body: `<path d="M26 240 Q30 170 100 158 Q170 170 174 240Z" class="f-grey s-ink" stroke-width="4"/><path d="M82 160 L72 214 M118 160 L128 214" class="s-ink" stroke-width="3"/><path d="M82 160 L100 204 L118 160Z" class="f-paper s-ink" stroke-width="3"/><path d="M96 168 L104 168 L108 214 L100 224 L92 214Z" class="f-red s-ink" stroke-width="2.5"/><circle cx="116" cy="224" r="2.6" class="f-ink"/><circle cx="114" cy="236" r="2.6" class="f-ink"/>`,
      neck: `<rect x="90" y="134" width="20" height="28" class="f-skin s-ink" stroke-width="3"/>`,
      head: `<path d="M64 74 Q64 54 100 54 Q136 54 136 74 L136 116 Q136 144 100 144 Q64 144 64 116Z" class="f-skin s-ink" stroke-width="4"/>`,
      hair: `<path d="M64 86 Q60 56 100 56 Q132 56 136 78 Q118 64 84 72 Q72 76 64 86Z" class="f-ink2 s-ink" stroke-width="3"/><path d="M63 98 Q60 88 66 82 M137 98 Q140 88 134 82" class="s-ink" stroke-width="5"/>`,
      hf: `<g class="f-none s-ink" stroke-width="3"><rect x="73" y="90" width="24" height="20" rx="4"/><rect x="103" y="90" width="24" height="20" rx="4"/><path d="M97 98 H103"/></g><path d="M100 104 Q93 115 98 119 Q104 120 106 116" ${SW(3)}/><path d="M128 66 q4 7 0 10 q-4 -3 0 -10z" class="f-tile2 s-ink" stroke-width="1.5"/>`,
      bf: `<g transform="rotate(8 150 206)"><rect x="132" y="180" width="40" height="54" rx="3" class="f-brown s-ink" stroke-width="3"/><rect x="138" y="188" width="28" height="40" class="f-paper"/><path d="M142 198 H160 M142 206 H160 M142 214 H154" class="s-grey" stroke-width="2"/></g>`,
    },
    tolley: {
      skin: "f-skin2",
      coat: "f-navy",
      e: { y: 104, s: 14, my: 137 },
      idle: "line",
      bw: 5.5,
      body: `<path d="M18 240 Q24 162 100 150 Q176 162 182 240Z" class="f-navy s-ink" stroke-width="4"/><path d="M74 154 Q100 172 126 154" ${SW(5, "s-cream")} opacity=".45"/><rect x="128" y="190" width="30" height="16" rx="3" class="f-cream s-ink" stroke-width="2.5"/><path d="M134 198 H152" class="s-ink" stroke-width="2"/>`,
      neck: `<rect x="84" y="134" width="32" height="22" class="f-skin2 s-ink" stroke-width="3"/>`,
      head: `<path d="M62 100 Q62 62 100 62 Q138 62 138 100 Q140 128 128 142 Q100 156 72 142 Q60 128 62 100Z" class="f-skin2 s-ink" stroke-width="4"/>`,
      hair: `<path d="M60 92 Q60 52 102 54 Q140 56 140 90 Z" class="f-grey s-ink" stroke-width="3.5"/><path d="M58 92 Q100 78 152 92 Q150 100 140 98 Q100 90 60 100Z" class="f-ink2 s-ink" stroke-width="3"/>`,
      hf: `<ellipse cx="100" cy="117" rx="8" ry="7" class="f-skin2 s-ink" stroke-width="3"/><path d="M76 129 Q89 118 100 125 Q111 118 124 129 Q114 137 100 131 Q86 137 76 129Z" class="f-silver s-ink" stroke-width="2.5"/>`,
    },
    wragg: {
      skin: "f-skin",
      coat: "f-brown",
      e: { y: 100, s: 13, my: 127 },
      idle: "grin",
      body: `<path d="M32 240 Q36 168 100 158 Q164 168 168 240Z" class="f-brown s-ink" stroke-width="4"/><path d="M84 160 L100 200 L116 160Z" class="f-paper s-ink" stroke-width="3"/><path d="M84 160 L64 210 L88 196 Z M116 160 L136 210 L112 196 Z" class="f-amber s-ink" stroke-width="3"/><g class="f-cream s-ink" stroke-width="1.5"><circle cx="100" cy="176" r="4.5"/><circle cx="100" cy="187" r="4.5"/></g>`,
      neck: `<rect x="92" y="132" width="16" height="30" class="f-skin s-ink" stroke-width="3"/>`,
      head: `<ellipse cx="100" cy="100" rx="31" ry="40" class="f-skin s-ink" stroke-width="4"/>`,
      hair: `<path d="M68 96 Q56 38 102 38 Q152 36 133 94 Q128 70 104 66 Q80 66 68 96Z" class="f-ink2 s-ink" stroke-width="3.5"/><rect x="66" y="92" width="8" height="24" rx="3" class="f-ink2"/><rect x="126" y="92" width="8" height="24" rx="3" class="f-ink2"/>`,
      hf: `<path d="M100 101 Q109 113 98 117" ${SW(3)}/>`,
      bf: `<g transform="rotate(-14 150 190)"><rect x="144" y="172" width="12" height="52" rx="5" class="f-grey s-ink" stroke-width="2.5"/><circle cx="150" cy="164" r="12" class="f-ink2 s-ink" stroke-width="2.5"/></g><circle cx="148" cy="208" r="11" class="f-skin s-ink" stroke-width="2.5"/>`,
    },
    peggy: {
      skin: "f-skin",
      coat: "f-red",
      e: { y: 106, s: 13, my: 134 },
      idle: "line",
      body: `<path d="M26 240 Q28 174 100 162 Q172 174 174 240Z" class="f-red s-ink" stroke-width="4"/><path d="M70 178 Q100 190 130 178 L134 240 H66Z" class="f-paper s-ink" stroke-width="3"/><path d="M70 178 q6 6 12 0 t12 0 t12 0 t12 0 t12 0" ${SW(2)}/>`,
      neck: `<rect x="92" y="134" width="16" height="30" class="f-skin s-ink" stroke-width="3"/>`,
      head: `<ellipse cx="100" cy="106" rx="33" ry="35" class="f-skin s-ink" stroke-width="4"/>`,
      hair: `<path d="M64 108 Q58 58 100 56 Q142 58 136 108 Q130 80 100 78 Q70 80 64 108Z" class="f-mus s-ink" stroke-width="3.5"/><path d="M90 58 Q100 42 110 58 Q100 64 90 58Z" class="f-mus s-ink" stroke-width="3"/><g class="f-pink s-ink" stroke-width="2"><rect x="76" y="77" width="12" height="8" rx="4"/><rect x="94" y="75" width="12" height="8" rx="4"/><rect x="112" y="77" width="12" height="8" rx="4"/></g>`,
      hf: `<path d="M100 110 Q95 120 102 121" ${SW(3)}/><path d="M77 113 Q87 123 96 113 Z M104 113 Q113 123 123 113 Z" ${SW(2.5)}/>`,
      bf: `<circle cx="138" cy="216" r="9" class="f-skin s-ink" stroke-width="2.5"/><rect x="132" y="194" width="26" height="24" rx="4" class="f-cream s-ink" stroke-width="2.5"/><path d="M158 200 q10 5 0 12" ${SW(3)}/>`,
    },
    len: {
      skin: "f-skin",
      coat: "f-navy",
      e: { y: 104, s: 13, my: 132 },
      idle: "smile",
      body: `<path d="M30 240 Q34 170 100 160 Q166 170 170 240Z" class="f-navy s-ink" stroke-width="4"/><path d="M84 162 L100 198 L116 162Z" class="f-paper s-ink" stroke-width="3"/><path d="M96 170 L104 170 L106 206 L100 214 L94 206Z" class="f-tile s-ink" stroke-width="2"/><path d="M130 202 L126 222 M138 202 L142 222" ${SW(5, "s-amber")}/><circle cx="134" cy="194" r="10" class="f-amber s-ink" stroke-width="2.5"/>`,
      neck: `<rect x="92" y="134" width="16" height="28" class="f-skin s-ink" stroke-width="3"/>`,
      head: `<ellipse cx="100" cy="104" rx="32" ry="38" class="f-skin s-ink" stroke-width="4"/>`,
      hair: `<path d="M69 108 Q63 88 74 82 Q70 98 77 110Z M131 108 Q137 88 126 82 Q130 98 123 110Z" class="f-silver s-ink" stroke-width="2.5"/><ellipse cx="90" cy="80" rx="8" ry="4" class="f-cream" opacity=".45"/>`,
      hf: `<g class="f-none s-ink" stroke-width="2.5"><circle cx="87" cy="104" r="10"/><circle cx="113" cy="104" r="10"/><path d="M97 104 H103"/></g><path d="M100 108 Q95 118 102 120" ${SW(3)}/>`,
    },
  };
  function face(mood, c) {
    const e = c.e,
      L = 100 - e.s,
      R = 100 + e.s,
      y = e.y,
      my = e.my,
      bw = c.bw || 3.5;
    const eye = (x, dx, dy, ry, pr) =>
      `<g class="blink"><ellipse cx="${x}" cy="${y}" rx="7.5" ry="${ry || 8.5}" class="f-paper s-ink" stroke-width="2.5"/><circle cx="${x + dx}" cy="${y + dy}" r="${pr || 3.8}" class="f-ink"/></g>`;
    const lid = (x) =>
      `<rect x="${x - 8.5}" y="${y - 10}" width="17" height="10" class="${c.skin}"/><path d="M${x - 8} ${y} H${x + 8}" ${SW(2.5)}/>`;
    const brow = (x1, y1, x2, y2, q) =>
      `<path d="M${x1} ${y1} Q${(x1 + x2) / 2} ${q} ${x2} ${y2}" ${SW(bw)}/>`;
    const mouths = {
      line: `<path d="M${91} ${my} Q100 ${my + 2} ${109} ${my}" ${SW(3.5)}/>`,
      frown: `<path d="M${90} ${my + 2} Q100 ${my - 4} ${110} ${my + 2}" ${SW(3.5)}/>`,
      smile: `<path d="M${89} ${my - 2} Q100 ${my + 8} ${111} ${my - 2}" ${SW(3.5)}/>`,
      grin: `<path d="M86 ${my - 3} Q100 ${my + 16} 114 ${my - 3} Z" class="f-ink s-ink" stroke-width="2.5" stroke-linejoin="round"/><path d="M89 ${my - 2} H111 L109 ${my + 3} H91Z" class="f-paper"/>`,
    };
    if (mood === "listen")
      return (
        eye(L, 3, -1) +
        eye(R, 3, -1) +
        brow(L - 9, y - 16, L + 9, y - 18, y - 22) +
        brow(R - 9, y - 18, R + 9, y - 16, y - 22) +
        `<ellipse cx="100" cy="${my + 1}" rx="3.5" ry="4.5" class="f-ink"/>`
      );
    if (mood === "smug")
      return (
        eye(L, 2, 2) +
        eye(R, 2, 2) +
        lid(L) +
        lid(R) +
        brow(L - 9, y - 18, L + 9, y - 16, y - 26) +
        `<path d="M${R - 9} ${y - 12} L${R + 9} ${y - 13}" ${SW(bw)}/>` +
        `<path d="M90 ${my} Q102 ${my + 6} 112 ${my - 5}" ${SW(3.5)}/>`
      );
    if (mood === "squirm")
      return (
        eye(L, -3, 1, 9.5, 2.6) +
        eye(R, -3, 1, 9.5, 2.6) +
        `<path d="M${L - 9} ${y - 13} L${L + 8} ${y - 20}" ${SW(bw)}/><path d="M${R - 8} ${y - 20} L${R + 9} ${y - 13}" ${SW(bw)}/>` +
        `<path d="M88 ${my} q3 -4 6 0 t6 0 t6 0 t6 0" ${SW(3)}/>` +
        `<ellipse cx="${L - 6}" cy="${y + 16}" rx="7" ry="3.5" class="f-blush" opacity=".55"/><ellipse cx="${R + 6}" cy="${y + 16}" rx="7" ry="3.5" class="f-blush" opacity=".55"/><g class="sweat"><path d="M${R + 20} ${y - 22} q5 9 0 13 q-5 -4 0 -13z" class="f-tile2 s-ink" stroke-width="1.5"/></g>`
      );
    if (mood === "shut")
      return (
        `<path d="M${L - 8} ${y + 1} H${L + 8} M${R - 8} ${y + 1} H${R + 8}" ${SW(3.5)}/><path d="M${L - 10} ${y - 10} L${L + 9} ${y - 7} M${R - 9} ${y - 7} L${R + 10} ${y - 10}" ${SW(bw)}/>` +
        `<path d="M90 ${my} H110" ${SW(4.5)}/>`
      );
    return (
      eye(L, 0, 0) +
      eye(R, 0, 0) +
      brow(L - 9, y - 14, L + 9, y - 14, y - 19) +
      brow(R - 9, y - 14, R + 9, y - 14, y - 19) +
      mouths[c.idle || "line"]
    );
  }
  function cameo(k, big, mood, pop) {
    const p = PEOPLE[k],
      c = CAST[k],
      u = uid();
    mood = mood || "idle";
    const tilt = { smug: -6, listen: 5 }[mood] || 0;
    const arms =
      mood === "shut"
        ? `<path d="M42 186 Q100 166 158 186 L158 208 Q100 188 42 208Z" class="${c.coat} s-ink" stroke-width="3.5"/><circle cx="56" cy="197" r="9" class="${c.skin} s-ink" stroke-width="2.5"/><circle cx="144" cy="197" r="9" class="${c.skin} s-ink" stroke-width="2.5"/>`
        : "";
    return `<svg viewBox="0 0 200 240" class="chr ${mood}${pop ? " pose-in" : ""}" aria-hidden="true"><defs><clipPath id="cc${u}"><ellipse cx="100" cy="118" rx="92" ry="110"/></clipPath></defs>
  <ellipse cx="100" cy="118" rx="92" ry="110" class="${p.bg}"/>
  <g clip-path="url(#cc${u})"><circle cx="100" cy="96" r="60" class="f-cream" opacity=".1"/>
  <g class="idle"><g class="breathe">${c.body}</g>${c.neck}<g transform="rotate(${tilt} 100 140)">${c.back || ""}${c.head}${c.hair}${face(mood, c)}${c.hf || ""}</g>${c.bf || ""}${arms}</g></g>
  <ellipse cx="100" cy="118" rx="92" ry="110" class="f-none s-amber" stroke-width="5"/></svg>`;
  }

  /* ---------- art: the four agents (bust, 120 x 150, head at 60,52) ---------- */
  function agentInner(k) {
    const eyes = (x1, x2, y, r, pr, dx) =>
      [x1, x2]
        .map(
          (x) =>
            `<g class="blink"><circle cx="${x}" cy="${y}" r="${r}" class="f-paper s-ink" stroke-width="2"/><circle cx="${x + (dx || 0)}" cy="${y + 1}" r="${pr}" class="f-ink"/></g>`,
        )
        .join("");
    const body = (c) =>
      `<path d="M10 150 Q12 100 60 94 Q108 100 110 150Z" class="${c} s-ink" stroke-width="3.5"/>`;
    if (k === "w")
      return `${body("f-amber")}<path d="M40 98 L50 126 L60 102 L70 126 L80 98 L68 92 L60 100 L52 92Z" class="f-mus s-ink" stroke-width="3"/><rect x="54" y="72" width="12" height="22" class="f-skin s-ink" stroke-width="2.5"/>
    <ellipse cx="60" cy="52" rx="24" ry="26" class="f-skin s-ink" stroke-width="3.5"/><path d="M35 60 Q30 22 60 22 Q90 22 85 60 Q84 42 76 38 Q66 44 52 38 Q40 40 35 60Z" class="f-brown s-ink" stroke-width="3"/>
    ${eyes(50, 70, 54, 6.5, 3.2)}<path d="M44 44 Q50 41 56 44 M64 44 Q70 41 76 44" ${SW(2.5)}/><path d="M56 68 Q60 71 64 68" ${SW(2.5)}/><g class="f-skin2"><circle cx="44" cy="64" r="1.6"/><circle cx="48" cy="66" r="1.6"/><circle cx="76" cy="64" r="1.6"/><circle cx="72" cy="66" r="1.6"/></g>`;
    if (k === "r")
      return `${body("f-tile2")}<path d="M42 98 Q60 108 78 98 L76 84 Q60 92 44 84Z" class="f-tile s-ink" stroke-width="3"/><rect x="54" y="70" width="12" height="18" class="f-skin s-ink" stroke-width="2.5"/>
    <ellipse cx="60" cy="50" rx="21" ry="29" class="f-skin s-ink" stroke-width="3.5"/><path d="M38 52 Q32 12 62 14 Q94 14 84 46 Q80 30 64 30 Q48 30 42 40 L41 60Z" class="f-brown s-ink" stroke-width="3"/><rect x="38" y="46" width="6" height="22" rx="2" class="f-brown"/><rect x="77" y="46" width="6" height="20" rx="2" class="f-brown"/>
    ${eyes(51, 69, 52, 5, 2.5, 1)}<path d="M45 44 H56 M64 42 Q69 37 75 41" ${SW(2.8)}/><path d="M53 68 Q62 72 68 63" ${SW(2.8)}/>`;
    if (k === "a")
      return `${body("f-red")}<g class="f-cream s-ink" stroke-width="1"><circle cx="46" cy="101" r="3"/><circle cx="52" cy="105" r="3"/><circle cx="60" cy="107" r="3"/><circle cx="68" cy="105" r="3"/><circle cx="74" cy="101" r="3"/></g><rect x="54" y="72" width="12" height="22" class="f-skin2 s-ink" stroke-width="2.5"/>
    <ellipse cx="60" cy="54" rx="23" ry="25" class="f-skin2 s-ink" stroke-width="3.5"/><path d="M33 76 Q26 22 60 22 Q94 22 87 76 L80 76 Q83 52 78 42 L42 42 Q37 52 40 76Z" class="f-ink2 s-ink" stroke-width="3"/>
    ${eyes(50, 70, 56, 4.5, 2.4)}<g class="f-tile2 s-ink" stroke-width="3" fill-opacity=".3"><circle cx="50" cy="56" r="9.5"/><circle cx="70" cy="56" r="9.5"/></g><path d="M59.5 56 H60.5" ${SW(3)}/><path d="M54 71 H66" ${SW(3.5, "s-red")}/>`;
    return `${body("f-mus")}<path d="M48 96 L60 110 L72 96Z" class="f-paper s-ink" stroke-width="2.5"/><path d="M60 110 V150" class="s-ink" stroke-width="2.5"/><g class="f-cream s-ink" stroke-width="1.5"><circle cx="66" cy="120" r="3"/><circle cx="66" cy="134" r="3"/></g><rect x="54" y="72" width="12" height="22" class="f-skin3 s-ink" stroke-width="2.5"/>
    <circle cx="35" cy="56" r="5.5" class="f-skin3 s-ink" stroke-width="2.5"/><circle cx="85" cy="56" r="5.5" class="f-skin3 s-ink" stroke-width="2.5"/><ellipse cx="60" cy="54" rx="25" ry="25" class="f-skin3 s-ink" stroke-width="3.5"/><path d="M37 52 Q36 38 45 33 M83 52 Q84 38 75 33" ${SW(5, "s-amber")}/><ellipse cx="52" cy="38" rx="7" ry="3" class="f-cream" opacity=".35"/>
    <g class="blink"><circle cx="51" cy="52" r="3" class="f-ink"/></g><g class="blink"><circle cx="69" cy="52" r="3" class="f-ink"/></g><path d="M45 45 Q51 42 56 45 M64 45 Q69 42 75 45" ${SW(3, "s-amber")}/><g class="f-none s-ink" stroke-width="2.3"><path d="M44 60 H56 Q56 66 50 66 Q44 66 44 60Z M64 60 H76 Q76 66 70 66 Q64 66 64 60Z M56 61 H64"/></g><path d="M45 73 Q53 65 60 69 Q67 65 75 73 Q67 77 60 73 Q53 77 45 73Z" class="f-amber s-ink" stroke-width="2"/>`;
  }
  function agentHead(k) {
    return `<svg class="agh chr" viewBox="24 14 72 72" aria-hidden="true">${agentInner(k)}</svg>`;
  }

  /* ---------- art: Vesper, a fabulous old butler (220 x 340). Poses: delighted, grave, withering, scheming ---------- */
  function vesperInner(pose, u) {
    const SC = `url(#vs${u})`;
    const defs = `<defs><pattern id="vs${u}" width="16" height="12" patternUnits="userSpaceOnUse"><rect width="16" height="12" class="f-vgreen"/><path d="M0 12 A8 8 0 0 1 16 12 M-8 6 A8 8 0 0 1 8 6 M8 6 A8 8 0 0 1 24 6" ${SW(1.6, "s-vdark")}/></pattern></defs>`;
    const glove = (cx, cy, rx, ry) =>
      `<ellipse cx="${cx}" cy="${cy}" rx="${rx}" ry="${ry}" class="f-paper s-ink" stroke-width="3"/>`;
    const arm = {
      delighted: `<path d="M72 196 Q48 182 40 150 L56 143 Q64 168 84 182Z" fill="${SC}" class="s-ink" stroke-width="3.5" stroke-linejoin="round"/>${glove(46, 134, 11, 12)}<path d="M38 128 L33 117 M44 124 L42 111 M50 124 L52 112 M55 129 L61 121" ${SW(8)}/><path d="M38 128 L33 117 M44 124 L42 111 M50 124 L52 112 M55 129 L61 121" ${SW(4.5, "s-glove")}/>`,
      grave: `<path d="M72 196 Q72 232 98 230 L102 216 Q88 216 86 198Z" fill="${SC}" class="s-ink" stroke-width="3.5" stroke-linejoin="round"/>${glove(106, 220, 13, 10)}<path d="M100 216 L116 213 M100 222 L118 221 M100 227 L114 228" ${SW(1.5)}/>`,
      withering: `<path d="M72 196 Q58 214 60 232 L74 234 Q74 216 84 200Z" fill="${SC}" class="s-ink" stroke-width="3.5" stroke-linejoin="round"/>${glove(67, 236, 11, 8)}<ellipse cx="66" cy="228" rx="19" ry="5" class="f-paper s-ink" stroke-width="2.5"/><path d="M55 211 H77 L74 226 H58Z" class="f-paper s-ink" stroke-width="2.5"/><path d="M77 214 q8 3 0 9" ${SW(2.5)}/><path d="M63 205 q-4 -6 0 -10 q4 -4 0 -10" ${SW(2, "s-cream")} opacity=".7"/>`,
      scheming: `<path d="M72 196 Q68 232 92 238 L96 224 Q84 220 84 198Z" fill="${SC}" class="s-ink" stroke-width="3.5" stroke-linejoin="round"/><g transform="rotate(-10 102 224)"><rect x="80" y="204" width="46" height="36" rx="2" class="f-manila s-ink" stroke-width="3"/><rect x="86" y="214" width="34" height="9" class="f-black"/><rect x="86" y="228" width="22" height="5" class="f-black"/></g>${glove(94, 236, 11, 9)}`,
    }[pose];
    const yl = { delighted: 103.5, grave: 111, withering: 109, scheming: 110 }[
      pose
    ];
    const eyes = (dx, dy, ry) =>
      [97, 123]
        .map(
          (x) =>
            `<g class="blink"><ellipse cx="${x}" cy="110" rx="7.5" ry="${ry}" class="f-paper s-ink" stroke-width="2"/><circle cx="${x + dx}" cy="${110 + dy}" r="3" class="f-ink"/></g>`,
        )
        .join("");
    const lids = (h) =>
      [97, 123]
        .map(
          (x) =>
            `<rect x="${x - 8.5}" y="101" width="17" height="${9 + h}" class="f-skin"/>`,
        )
        .join("");
    const liner = `<path d="M89 ${yl} Q97 ${yl - 10} 106 ${yl} Q97 ${yl - 4} 89 ${yl}Z M114 ${yl} Q123 ${yl - 10} 131 ${yl} Q123 ${yl - 4} 114 ${yl}Z" class="f-vgreen" opacity=".9"/><path d="M106 ${yl + 1} Q97 ${yl - 3} 89 ${yl + 1} L80 ${yl - 7} M114 ${yl + 1} Q123 ${yl - 3} 131 ${yl + 1} L140 ${yl - 7}" ${SW(3, "s-black")}/>`;
    const F = {
      delighted:
        eyes(0, 0, 6.5) +
        liner +
        `<path d="M86 95 Q96 85 106 93 M114 93 Q124 85 134 95" ${SW(3.5)}/><path d="M97 146 Q110 163 123 146Z" class="f-ink s-ink" stroke-width="2" stroke-linejoin="round"/><path d="M99 147 H121 L119 151 H101Z" class="f-paper"/>`,
      grave:
        eyes(0, 2.5, 5.5) +
        lids(1) +
        liner +
        `<path d="M86 101 Q96 100 106 93 M114 93 Q124 100 134 101" ${SW(3.5)}/><path d="M102 150 Q110 148 118 150" ${SW(3)}/>`,
      withering:
        eyes(4, 1, 6) +
        lids(-1) +
        liner +
        `<path d="M86 93 Q96 81 106 91 M114 101 L134 99" ${SW(3.5)}/><path d="M106 150 Q114 146 121 149" ${SW(3)}/>`,
      scheming:
        eyes(-3, 1, 5) +
        lids(0) +
        liner +
        `<path d="M89 114 Q97 117 105 114 M115 114 Q123 117 131 114" ${SW(1.8)}/><path d="M86 97 L106 104 M114 104 L134 97" ${SW(3.5)}/><path d="M97 146 Q112 156 125 141" ${SW(3.5)}/>`,
    }[pose];
    const tilt = { delighted: -4, grave: 3, withering: -3, scheming: 4 }[pose];
    return `${defs}<ellipse cx="110" cy="334" rx="76" ry="8" class="f-ink" opacity=".45"/>
  <g class="idle"><g class="breathe">
  <path d="M178 214 L188 336" ${SW(7, "s-black")}/><circle cx="188" cy="335" r="4" class="f-venom"/>
  <path d="M84 258 L80 336 H106 L110 286 L114 336 H140 L136 258Z" class="f-black s-ink" stroke-width="3"/>
  <path d="M58 334 L64 212 Q68 184 110 176 Q152 184 156 212 L162 334 L140 326 L134 262 L86 262 L80 326 Z" fill="${SC}" class="s-ink" stroke-width="4" stroke-linejoin="round"/>
  <path d="M88 186 L110 180 L132 186 L134 264 L110 272 L86 264 Z" class="f-venom s-ink" stroke-width="3"/><g class="f-black"><circle cx="110" cy="236" r="2.6"/><circle cx="110" cy="248" r="2.6"/><circle cx="110" cy="260" r="2.6"/></g>
  <path d="M98 180 L110 216 L122 180Z" class="f-paper s-ink" stroke-width="2.5"/>
  <path d="M88 184 L110 228 L96 262 L82 214 Z M132 184 L110 228 L124 262 L138 214 Z" class="f-black s-vgreen" stroke-width="2.5" stroke-linejoin="round"/>
  <path d="M100 183 Q110 192 120 183 L116 206 Q110 212 104 206Z" class="f-vgreen s-ink" stroke-width="2.5"/><path d="M114 188 q-7 -2 -7 3 q0 4 6 4 q5 1 4 5 q-1 4 -7 3" ${SW(2.4, "s-venom")}/><circle cx="114" cy="188" r="2" class="f-venom"/>
  <path d="M134 214 L145 205 L147 217Z" class="f-venom s-ink" stroke-width="2"/>
  ${arm}
  <path d="M148 192 Q172 196 180 212 L170 222 Q160 210 146 212Z" fill="${SC}" class="s-ink" stroke-width="3.5" stroke-linejoin="round"/>${glove(176, 216, 10, 11)}
  <g transform="translate(178 200)"><path d="M-10 6 Q-13 -10 4 -12 Q18 -12 16 0 Q14 6 4 6 Z" class="f-vgreen s-ink" stroke-width="2.5"/><circle cx="8" cy="-5" r="2.6" class="f-venom"/><path d="M15 -1 l7 -2 m-7 2 l7 2" ${SW(1.5, "s-red")}/></g>
  </g>
  <rect x="100" y="146" width="20" height="36" class="f-skin s-ink" stroke-width="3"/>
  <path d="M95 177 L104 165 L110 179 L116 165 L125 177 L110 188Z" class="f-paper s-ink" stroke-width="2.5"/>
  <g transform="rotate(${tilt} 110 160) translate(110 160) scale(1.16) translate(-110 -160)">
  <ellipse cx="79" cy="116" rx="5.5" ry="9.5" class="f-skin s-ink" stroke-width="3"/><ellipse cx="141" cy="116" rx="5.5" ry="9.5" class="f-skin s-ink" stroke-width="3"/>
  <path d="M80 100 Q80 62 110 60 Q140 62 140 100 L138 128 Q134 158 110 162 Q86 158 82 128 Z" class="f-skin s-ink" stroke-width="4"/>
  <path d="M79 108 Q72 52 110 45 Q148 52 141 108 Q138 82 128 76 Q119 72 110 88 Q101 72 92 76 Q82 82 79 108Z" class="f-silver s-ink" stroke-width="3.5"/><path d="M95 60 Q110 54 125 60 M90 68 Q100 62 106 70 M114 70 Q120 62 130 68" ${SW(1.5, "s-grey")}/>
  ${F}
  <path d="M110 108 Q119 125 112 134 Q108 137 103 133" ${SW(3)}/>
  <ellipse cx="88" cy="131" rx="6.5" ry="3.5" class="f-blush" opacity=".5"/><ellipse cx="132" cy="131" rx="6.5" ry="3.5" class="f-blush" opacity=".5"/>
  <path d="M83 114 l-5 2 M83 118 l-5 1 M137 114 l5 2 M137 118 l5 1" ${SW(1.4)}/>
  <path d="M95 141 Q103 137 110 140 Q117 137 125 141" ${SW(3, "s-black")}/><path d="M95 141 q-4 0 -5 -4 M125 141 q4 0 5 -4" ${SW(2, "s-black")}/>
  </g></g>`;
  }
  function vesperSvg(pose, crop) {
    return `<svg viewBox="${crop ? "58 22 104 104" : "0 0 220 340"}" class="chr vsp" aria-hidden="true">${vesperInner(pose, uid())}</svg>`;
  }
  return {
    AG4,
    A,
    ag,
    V,
    VB,
    RD,
    head,
    pbar,
    lookup,
    EYE,
    lido,
    office,
    board,
    cameo,
    agentInner,
    agentHead,
    vesperSvg,
    PEOPLE,
    uid,
  };
})();
