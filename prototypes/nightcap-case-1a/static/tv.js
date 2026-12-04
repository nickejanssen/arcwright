/* global window, document, fetch, setTimeout */
/* The TV page. Shows what the server says; decides nothing. Drawings come from Art (art.js, art-wits.js). */
(function () {
  "use strict";
  const { Art, Sfx } = window;
  const $ = (id) => document.getElementById(id);
  const esc = (s) =>
    String(s == null ? "" : s).replace(
      /[&<>"']/g,
      (c) =>
        ({
          "&": "&amp;",
          "<": "&lt;",
          ">": "&gt;",
          '"': "&quot;",
          "'": "&#39;",
        })[c],
    );
  const NAMES = Art.A;
  let last = "",
    lastPhase = "",
    lastStage = "",
    state = null;

  const who = (k) => Art.ag(k);
  const MUSIC = {
    lobby: "lobby",
    opening: "band",
    howto: "lobby",
    r1_beat: "lobby",
    r1_invest: null,
    r1_wits: "quiz",
    r1_prize: "lobby",
    r2_beat: "lobby",
    r2_invest: null,
    r2_search: "chase",
    r2_prize: "lobby",
    r3_beat: "lobby",
    r3_invest: null,
    r3_alibi: "bluff",
    r3_prize: "lobby",
    final_lock: "tension",
    final_prize: "tension",
    lc_intro: "tension",
    lc_build: "tension",
    lc_accused: "tension",
    truth: "band",
    verdict: "lobby",
    post: "lobby",
    survey: "lobby",
    thanks: "lobby",
    practice_over: "lobby",
  };

  /* The cameo for a case person, matched by surname; a plain badge when there is no portrait. */
  function personCameo(label, mood) {
    const l = String(label).toLowerCase();
    const key = Object.keys(Art.PEOPLE).find(
      (k) =>
        l.includes(k) ||
        l.includes(Art.PEOPLE[k].n.split(" ").pop().toLowerCase()),
    );
    if (key) return Art.cameo(key, 1, mood || "idle", 1);
    const initial = esc(String(label).trim().charAt(0).toUpperCase());
    return `<svg viewBox="0 0 200 240" class="chr" aria-hidden="true"><ellipse cx="100" cy="118" rx="92" ry="110" class="f-tile3"/><circle cx="100" cy="100" r="46" class="f-skin2"/><path d="M30 230 Q40 160 100 156 Q160 160 170 230Z" class="f-navy"/><text x="100" y="116" text-anchor="middle" font-size="52" class="f-ink t-disp">${initial}</text><ellipse cx="100" cy="118" rx="92" ry="110" class="f-none s-amber" stroke-width="5"/></svg>`;
  }

  const head = (l, r, cls) => Art.head(esc(l), r ? esc(r) : "", cls);
  const V = (line, mood, big) => Art.V(esc(line), mood, big);
  const roster = (s) =>
    s.players
      .map(
        (p) =>
          `<span class="chip ${p.away ? "out" : ""}">${who(p.agent)} <small>${esc(p.name)}</small>${p.ready ? " ready" : ""}${p.done ? " done" : ""}${p.locked ? " locked in" : ""}</span>`,
      )
      .join("");

  /* ---- one function per phase: returns { art, html, sfx } ---- */
  const R = {};

  R.lobby = (s) => {
    const n = s.players.length;
    return {
      art: Art.lido({ chairs: n, ball: true }),
      html: `${head("The Redacted Group", "Case 1a: The Lido, 1976")}
        <div class="codeblock"><span class="sub">On your phone, open</span><span class="joinurl">${esc(s.join_url || "")}</span><span class="sub">and type the room code</span><span class="roomcode">${esc(s.room)}</span></div>
        <div class="grow"></div>
        <div class="locks">${roster(s) || '<span class="chip">Waiting for the first detective</span>'}</div>
        ${V(s.line, s.can_start ? "scheme" : "", 1)}`,
    };
  };

  R.opening = (s) => {
    const o = s.opening,
      sc = o.scene;
    let art,
      extra = "";
    if (sc === "office_ring") art = Art.office({ ring: true });
    else if (sc === "lido_dance") art = Art.lido({ dance: true, push: true });
    else if (sc === "cast") {
      art = Art.lido({ dance: true });
      extra = `<div class="cast">${["gaunt", "rudge", "tolley", "wragg"].map((k, i) => `<div class="c enter d${i}">${Art.cameo(k)}<p class="name" style="font-size:clamp(11px,1.7cqw,22px)">${esc(Art.PEOPLE[k].n)}</p><p>${esc(Art.PEOPLE[k].r)}</p></div>`).join("")}</div>`;
    } else if (sc === "lido_dark") art = Art.lido({ dark: true });
    else if (sc === "lido_torch") art = Art.lido({ dark: true, torch: true });
    else {
      art = Art.office({});
      extra = `<div class="beatrow" style="justify-content:flex-end"><p class="mid fadein d4" style="flex:1;min-width:30%">Name the killer, win the fee.<br><span class="sub">Mini-games win looks, never answers.</span></p><div class="crew">${Art.AG4.map((k, i) => `<div class="cm enter d${i + 1}"><svg viewBox="0 0 120 150" class="chr" aria-hidden="true">${Art.agentInner(k)}</svg><b style="color:var(--a-${k})">${esc(NAMES[k])}</b></div>`).join("")}</div></div>`;
    }
    const sfx = {
      office_ring: "ring",
      lido_dance: null,
      lido_dark: "clunk",
      lido_torch: "sting",
      frame: "type",
    }[sc];
    return {
      art,
      sfx,
      html: `${head(o.head[0], o.head[1], sc === "lido_torch" ? "hot" : "")}${extra ? "" : '<div class="grow"></div>'}${extra || ""}${V(o.line, o.mood, 1)}`,
    };
  };

  R.howto = (s) => ({
    art: Art.board({}),
    html: `${head("How a round works", "Practice look: free")}
      <div class="strip"><div class="fadein"><h3>1. Scene</h3><p>Watch the TV.</p></div><div class="fadein d1"><h3>2. Investigate</h3><p>Tap places and people. Two looks.</p></div><div class="fadein d2"><h3>3. Mini-game</h3><p>Win it: one extra look.</p></div></div>
      <div class="prog fadein d3"><span class="now">Round 1: Battle of Wits</span><span>Round 2: Before the Broom</span><span>Round 3: Alibi Hour</span><span>Final race: The Locked Hut</span><span>Last Call</span></div>
      <div class="grow"></div>
      <div class="feed" style="align-self:flex-end;max-width:46%">${(s.practising || []).map((p) => `<span>${who(p.agent)} looked at the ${esc(p.place.toLowerCase())}. Practice only.</span>`).join("") || "<span>Nobody has tried a practice look yet.</span>"}</div>
      <div class="locks">${roster(s)}</div>
      ${V(s.line, "dry")}`,
  });

  const BEAT = {
    1: {
      big: "Round one",
      sub: "The round ends when everyone has used their looks or tapped Done.",
      cams: [
        ["rudge", "squirm"],
        ["tolley", "shut"],
      ],
      art: () => Art.lido({}),
      sfx: "whoosh",
    },
    2: {
      big: "Round two",
      sub: "Two looks each. Whatever has been shared is on the board.",
      cams: [["peggy", "smug"]],
      art: () => Art.lido({}),
      sfx: "clunk",
    },
    3: {
      big: "Round three",
      sub: "Round 3 of 3. Then the final race. Then Last Call.",
      cams: [["tolley", "shut"]],
      art: () => Art.lido({ serg: true, walk: 240 }),
      sfx: "ring",
    },
  };
  [1, 2, 3].forEach((n) => {
    R[`r${n}_beat`] = (s) => {
      const b = BEAT[n];
      return {
        art: b.art(),
        sfx: b.sfx,
        html: `${head(`Round ${n} of 3`, "Two looks each")}
      <div class="grow"></div><div class="beatrow"><div style="flex:1;min-width:40%"><p class="big dropin">${b.big}</p><p class="sub fadein d1">${b.sub}</p></div>${b.cams.map((c, k) => `<div class="beatcam enter d${k + 1}">${Art.cameo(c[0], 1, c[1])}</div>`).join("")}</div>
      ${V(s.line, n === 3 ? "scheme" : "")}`,
      };
    };
  });

  const feedLine = (f) => {
    const a = who(f.agent);
    if (f.kind === "look")
      return `<span>${a} looked at the ${esc(f.subject)}. <b>Found something.</b></span>`;
    if (f.kind === "question")
      return `<span>${a} is questioning ${esc(f.subject)}.</span>`;
    if (f.kind === "shared")
      return `<span>${a} shared a finding about ${esc(f.subject)}.</span>`;
    if (f.kind === "catch")
      return `<span>${a} showed ${esc(f.subject)} a finding. <b>It landed.</b></span>`;
    return `<span>${a} showed ${esc(f.subject)} a finding. No reaction.</span>`;
  };

  function sceneHtml(sc) {
    if (!sc) return "";
    const mood =
      sc.kind === "show"
        ? sc.result === "catch"
          ? "squirm"
          : "smug"
        : "listen";
    const q =
      sc.kind === "ask"
        ? `<div class="iq">${who(sc.agent)} questions ${esc(sc.subject)}.</div><div class="ia">${esc(sc.subject)} considers it. What was said stays with the detective.</div>`
        : `<div class="iq">${who(sc.agent)} shows ${esc(sc.subject)} a finding.</div><div class="ia ${sc.result === "catch" ? "squirm" : ""}">${esc(sc.line)}</div>`;
    return `<div class="scene"><div class="int"><div class="cameo">${personCameo(sc.subject, mood)}<p class="name">${esc(sc.subject)}</p></div><div class="say">${q}</div></div></div>`;
  }

  const secs = (n) =>
    `${Math.floor(n / 60)}:${String(Math.ceil(n % 60)).padStart(2, "0")}`;

  function investHtml(s, title, extra) {
    const facts =
      s.shared
        .map(
          (f) =>
            `<div class="fact"><small>${f.new && s.round > 1 ? `New since round ${s.round - 1}` : "Shared"} by ${esc(NAMES[f.agent])}: ${esc(f.subject)}</small>${esc(f.text)}</div>`,
        )
        .join("") ||
      '<div class="fact"><small>The board</small>Nothing shared yet. Findings stay private until a detective chooses to share one.</div>';
    const clock =
      s.clock != null
        ? `<span class="chip hot sergeant">Sergeant's car: ${secs(s.clock)}</span>`
        : "";
    return `${head(title, `Done: ${s.done_count} of ${s.total}`, s.prize ? "gold" : "")}${clock}${extra || ""}
      <div class="cols"><div></div><div class="wall">${facts}<div class="feed">${s.feed.slice(-5).map(feedLine).join("") || "<span>Nobody has looked yet.</span>"}</div></div></div>
      <div class="locks">${roster(s)}</div>
      ${V(s.line, s.clock != null ? "scheme" : "dry")}${sceneHtml(s.scene)}`;
  }

  [1, 2, 3].forEach((n) => {
    R[`r${n}_invest`] = (s) => ({
      art: Art.board({}),
      html: investHtml(s, "Investigate"),
    });
    R[`r${n}_prize`] = (s) => ({
      art: Art.board({}),
      sfx: "stamp",
      html: investHtml(
        s,
        `Prize look: ${s.winners.map((k) => NAMES[k]).join(" and ")}`,
      ),
    });
  });
  R.final_prize = (s) => {
    const left = s.t ? s.t.left : 0;
    const total = s.read_total || 30;
    const who2 = s.winners.length
      ? `${s.winners.map((k) => NAMES[k]).join(" and ")} in the hut`
      : "The hut stays shut";
    return {
      art: Art.lido({
        serg: true,
        walk: total,
        walkAt: Math.max(0, total - left),
      }),
      sfx: "stamp",
      html: investHtml(
        s,
        `Final race: ${who2}`,
        `<span class="chip hot">Last Call in <b id="finalcount">${secs(left)}</b>: everyone else, read your notes</span>`,
      ),
    };
  };

  R.r1_wits = (s) => {
    const w = s.wits,
      lives = w.lives;
    const hearts = (k) => Art.hearts(lives[k], 2);
    const chips = (cls) =>
      Art.AG4.filter((k) => k in lives)
        .map(
          (k) =>
            `<span class="chip ${lives[k] === 0 ? "out" : ""} ${cls && w.reveal && w.reveal.lost.includes(k) ? "break" : ""}">${who(k)} ${hearts(k)}</span>`,
        )
        .join("");
    if (w.stage === "intro") {
      return {
        art: Art.witsStage(),
        sfx: "ring",
        html: `${head("Telephone for the Group", "Round 1 mini-game")}
          <div class="grow"></div><p class="big dropin">Battle of Wits</p><p class="sub fadein d1">The closing-night quiz that never happened.</p>
          <div class="howcard fadein d2">${esc(w.howto)}</div>
          <div class="locks">${chips()}</div>
          ${V(s.line, "scheme", 1)}`,
      };
    }
    if (w.stage === "standings" || w.stage === "done") {
      const tiers = w.standing || [];
      const rows = [];
      let rank = 1;
      tiers.forEach((t) => {
        t.forEach((k) => rows.push({ k, rank, shared: t.length > 1 }));
        rank += t.length;
      });
      const ord = (n) => n + (["st", "nd", "rd"][n - 1] || "th");
      const total = rows.length;
      return {
        art: Art.witsStage(),
        sfx: "reveal",
        html: `${head("Battle of Wits", "Final standings")}
          <div class="stand">${rows
            .slice()
            .reverse()
            .map(
              (r, i) =>
                `<div class="row ${r.rank === 1 ? "win" : ""} fadein" style="animation-delay:${(total - 1 - i) * 0.0 + i * 0.8}s"><span class="pl">${ord(r.rank)}${r.shared ? "=" : ""}</span>${who(r.k)}<span class="bar" style="color:var(--a-${r.k});transform:scaleX(${(lives[r.k] > 0 ? 0.6 + 0.2 * lives[r.k] : 0.2).toFixed(2)})"></span><span class="pts">${Art.hearts(lives[r.k], 2)}</span></div>`,
            )
            .join("")}</div>
          <div class="grow"></div>${V(s.line, "dry", 1)}`,
      };
    }
    const q = w.question;
    const sudden = q.sudden
      ? '<span class="stamp dbl">SUDDEN DEATH</span>'
      : "";
    const dur = Math.max(0.1, w.left);
    if (w.stage === "asking") {
      return {
        art: Art.witsStage(q.sudden ? "hot" : ""),
        html: `${head(`Battle of Wits · Question ${w.n}`, q.kind, q.sudden ? "hot" : "")}
          <div class="timer"><i style="animation-duration:${dur}s"></i></div>
          <div class="qcard">${sudden}${esc(q.q)}</div>
          <div class="answers witsans">${q.a.map((x, i) => `<div class="ans c${i}"><i>${q.type === "sort" ? "\u2022" : "ABCD"[i]}</i>${esc(x)}</div>`).join("")}</div>
          ${q.type === "sort" ? '<p class="sub">Sort question: put all four in order on your phone. Two in the right place keeps your heart.</p>' : ""}
          <div class="locks">${chips()}${w.locked.map((k) => `<span class="chip lockchip">${who(k)} locked in</span>`).join("")}</div>
          ${V(s.line, q.sudden ? "scheme" : "")}`,
      };
    }
    const r = w.reveal;
    const dots = (i) =>
      Object.keys(r.picks)
        .filter((k) => r.picks[k] === i)
        .map((k) => `<span style="background:var(--a-${k})"></span>`)
        .join("");
    return {
      art: Art.witsStage(),
      sfx: r.protected ? "clunk" : r.lost.length ? "wrong" : "right",
      html: `${head(`Battle of Wits · Question ${w.n}`, q.kind)}
        <div class="timer stop"><i style="animation-duration:1s;animation-play-state:paused"></i></div>
        <div class="qcard">${esc(q.q)}</div>
        <div class="answers rev">${q.type === "sort" ? r.right.map((shown, k) => `<div class="ans c${k} right"><i>${k + 1}</i>${esc(q.a[shown])}</div>`).join("") : q.a.map((x, i) => `<div class="ans c${i} ${i === r.right ? "right" : ""}"><i>${"ABCD"[i]}</i>${esc(x)}<span class="who">${dots(i)}</span></div>`).join("")}</div>
        <div class="locks">${chips(1)}${
          q.type === "sort"
            ? Object.keys(r.points)
                .map(
                  (k) =>
                    `<span class="chip">${who(k)} ${r.points[k]} in place</span>`,
                )
                .join("")
            : ""
        }${r.helped.map((k) => `<span class="chip">${who(k)} had two wrong answers struck</span>`).join("")}</div>
        ${V(s.line, r.out.length ? "grave" : "dry")}`,
    };
  };

  R.unknown = () => ({ art: "", html: "" });

  const kit = {
    esc,
    who,
    head,
    V,
    secs,
    roster,
    NAMES,
    Art,
    investHtml,
    personCameo,
  };
  (window.TvGames || []).forEach((register) => register(R, kit));

  /* ---- polling and drawing ---- */
  function render(s) {
    const count = $("finalcount"); // the read-your-notes countdown ticks without a redraw
    if (count && s.phase === "final_prize" && s.t)
      count.textContent = secs(s.t.left);
    const lcCount = $("lccount"); // so does the Last Call countdown
    if (lcCount && s.phase === "lc_build" && s.t)
      lcCount.textContent = secs(s.t.left);
    const key = JSON.stringify(s, (k, v) =>
      k === "t" || k === "left" || k === "server_t"
        ? undefined
        : k === "clock"
          ? v == null
            ? 0
            : Math.floor(v)
          : v,
    );
    if (key === last) return;
    last = key;
    const fn = R[s.phase] || R.unknown;
    const out = fn(s);
    $("art").innerHTML = out.art || "";
    $("ov").innerHTML = out.html || "";
    const stage =
      s.phase +
      ((s.wits && s.wits.stage) || "") +
      (s.beat != null ? s.beat : "") +
      ((s.wits && s.wits.n) || "") +
      (s.mg
        ? `${s.mg.stage}${s.mg.turn == null ? "" : s.mg.turn}${s.mg.ten_left ? "t" : ""}${s.mg.claims ? Object.keys(s.mg.claims).length : ""}${s.mg.opened_by || ""}${s.mg.pins ? Object.values(s.mg.pins).join("") : ""}`
        : "");
    if (stage !== lastStage) {
      lastStage = stage;
      if (out.sfx) Sfx.play(out.sfx);
    }
    if (s.phase !== lastPhase) {
      lastPhase = s.phase;
      const m = MUSIC[s.phase];
      Sfx.music(m || null);
    }
  }

  async function poll() {
    try {
      const r = await fetch("/api/tv", { cache: "no-store" });
      state = await r.json();
      render(state);
    } catch {
      /* the PC program may be restarting; keep trying */
    }
    const live =
      state && state.mg && ["play", "vote", "pick"].includes(state.mg.stage);
    setTimeout(poll, live ? 220 : 400);
  }
  poll();

  $("btn-sound").addEventListener("click", () => {
    if (!Sfx.ready()) {
      Sfx.init();
      Sfx.play("chime");
      $("btn-sound").textContent = "Sound: on (click to mute)";
      lastPhase = "";
      if (state) render(state);
      return;
    }
    const on = $("btn-sound").dataset.muted !== "1";
    $("btn-sound").dataset.muted = on ? "1" : "0";
    Sfx.mute(on);
    $("btn-sound").textContent = on
      ? "Sound: off (click to turn on)"
      : "Sound: on (click to mute)";
    if (!on) {
      lastPhase = "";
      if (state) {
        last = "";
        render(state);
      }
    }
  });
  $("btn-full").addEventListener("click", () => {
    if (document.fullscreenElement) document.exitFullscreen();
    else document.documentElement.requestFullscreen().catch(() => {});
  });
  document.addEventListener("keydown", (e) => {
    if (e.key === "n" || e.key === "N")
      fetch("/api/tv/skip", { method: "POST" });
  });
})();
