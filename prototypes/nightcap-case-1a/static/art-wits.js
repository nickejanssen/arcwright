/* global window */
/* Battle of Wits skin: the Redacted Group's closing-night quiz, run from a biscuit tin.
   Art only. Trial look from the 3 December direction (D-176): rubber-hose slapstick,
   lineless shapes, painterly high-contrast gothic stage, pose-driven bounce.
   Replace or edit this file to re-skin the quiz; no game rule lives here. */
(function () {
  "use strict";
  const A = window.Art;

  /* The stage behind the quiz: velvet curtains, a hard spotlight, a lectern and the biscuit tin. */
  A.witsStage = function (mood) {
    const u = A.uid();
    const heat = mood === "hot" ? "f-red" : "f-vgreen";
    return `<svg viewBox="0 0 1600 900" preserveAspectRatio="xMidYMid slice" aria-hidden="true">
      <defs>
        <radialGradient id="ws${u}" cx="50%" cy="38%" r="70%"><stop offset="0" class="st-torch" stop-opacity=".55"/><stop offset=".55" class="st-bot" stop-opacity=".35"/><stop offset="1" class="st-top"/></radialGradient>
        <linearGradient id="wc${u}" x1="0" x2="1"><stop offset="0" class="st-vdark"/><stop offset=".5" class="st-vgreen"/><stop offset="1" class="st-vdark"/></linearGradient>
      </defs>
      <rect width="1600" height="900" class="f-ink"/>
      <rect width="1600" height="900" fill="url(#ws${u})"/>
      <g class="wcurtain">
        <path d="M0 0 H330 Q250 200 290 430 Q330 700 250 900 H0Z" fill="url(#wc${u})"/>
        <path d="M1600 0 H1270 Q1350 200 1310 430 Q1270 700 1350 900 H1600Z" fill="url(#wc${u})"/>
        <path d="M0 0 H1600 V90 Q1200 150 800 100 Q400 150 0 90Z" class="${heat}"/>
      </g>
      <g class="f-venom" opacity=".9">${[0, 1, 2, 3, 4, 5, 6, 7, 8].map((k) => `<circle class="glow" cx="${180 + k * 155}" cy="${112 + Math.sin(k * 0.9) * 10}" r="9"/>`).join("")}</g>
      <polygon points="800,120 330,900 1270,900" class="f-cream" opacity=".07"/>
      <ellipse cx="800" cy="860" rx="520" ry="46" class="f-black" opacity=".55"/>
      <g class="bob">
        <rect x="690" y="640" width="220" height="220" rx="16" class="f-brown"/>
        <rect x="690" y="640" width="220" height="40" rx="14" class="f-mus"/>
        <circle cx="800" cy="750" r="46" class="f-cream"/>
        <path d="M770 750 Q800 720 830 750" class="f-none s-red" stroke-width="12" stroke-linecap="round"/>
      </g>
    </svg>`;
  };

  /* A rubber-hose heart: round, lineless, bouncy. Full or hollow. */
  A.heart = function (full) {
    return `<svg class="hh ${full ? "full" : "lost"}" viewBox="0 0 40 36" aria-hidden="true"><path d="M20 34 C4 22 0 12 6 6 C12 0 19 4 20 9 C21 4 28 0 34 6 C40 12 36 22 20 34Z" class="${full ? "f-red" : "f-grey"}"/>${full ? '<ellipse cx="12" cy="10" rx="4" ry="2.4" class="f-cream" opacity=".75" transform="rotate(-30 12 10)"/>' : ""}</svg>`;
  };
  A.hearts = (n, total) =>
    Array.from({ length: total }, (_, i) => A.heart(i < n)).join("");
})();
