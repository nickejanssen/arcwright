/* global window */
/* TV screens for Search and Find, Alibi Hour and Lock Picking, plus practice mode.
   Shows what the server says and decides nothing. Drawings come from Art (art-games.js). */
(window.TvGames = window.TvGames || []).push(function (R, kit) {
  "use strict";
  const { esc, who, head, V, NAMES, Art } = kit;
  const ord = (n) => n + (["st", "nd", "rd"][n - 1] || "th");

  /* Standings rows, last to first; equal values share a rank. */
  function standRows(tiers, valueOf, valueHtml) {
    const rows = [];
    let rank = 1;
    tiers.forEach((t) => {
      t.forEach((k) => rows.push({ k, rank, shared: t.length > 1 }));
      rank += t.length;
    });
    const max = Math.max(1, ...rows.map((r) => valueOf(r.k)));
    return `<div class="stand">${rows
      .slice()
      .reverse()
      .map(
        (r, i) =>
          `<div class="row ${r.rank === 1 ? "win" : ""} fadein" style="animation-delay:${(i * 0.8).toFixed(1)}s"><span class="pl">${ord(r.rank)}${r.shared ? "=" : ""}</span>${who(r.k)}<span class="bar" style="color:var(--a-${r.k});transform:scaleX(${Math.max(0.04, valueOf(r.k) / max).toFixed(2)});transform-origin:left"></span><span class="pts">${valueHtml(r.k)}</span></div>`,
      )
      .join("")}</div>`;
  }
  const strip = (a, b, c) =>
    `<div class="strip"><div class="fadein"><h3>${a[0]}</h3><p>${a[1]}</p></div><div class="fadein d1"><h3>${b[0]}</h3><p>${b[1]}</p></div><div class="fadein d2"><h3>${c[0]}</h3><p>${c[1]}</p></div></div>`;
  const agentsOf = (obj) => Art.AG4.filter((k) => k in obj);

  /* ---- Search and Find: "Before the Broom" ---- */
  R.r2_search = (s) => {
    const g = s.mg;
    if (g.stage === "intro") {
      return {
        art: Art.lido({}),
        sfx: "broom",
        html: `${head("Peggy has reached the shallow end", "Round 2 mini-game")}
          <div class="grow"></div><p class="big dropin">Before the Broom</p>
          <p class="sub fadein d1">Search and Find. ${g.total} things on the floor. Each one goes to whoever taps it first. Most claims wins an extra look.</p>
          ${strip(["Look", "Same floor on every phone."], ["Tap", "First tap claims it."], ["Beat the broom", "Most claims wins."])}
          <div class="howcard fadein d3">${esc(g.howto)}</div>
          ${V(s.line, "scheme", 1)}`,
      };
    }
    if (g.stage === "play") {
      const elapsed = Math.max(0, g.broom - g.left);
      const chips = agentsOf(g.counts)
        .map((k) => `<span class="chip">${who(k)} <b>${g.counts[k]}</b></span>`)
        .join("");
      const list = g.items
        .map(
          (i) =>
            `<span class="${g.claims[i.id] ? "got" : ""}">${esc(i.n)}</span>`,
        )
        .join("");
      const hints = g.hints.length
        ? `<div class="fact"><small>Half-time hint, for everyone</small>${g.hints.map((h) => `${esc(h.n)}: ${esc(h.where)}`).join(". ")}.</div>`
        : "";
      const ten = g.ten_left
        ? '<span class="chip hot" style="align-self:flex-start">10 seconds left!</span>'
        : "";
      return {
        art: Art.lido({}),
        sfx: g.ten_left ? "siren" : "pin",
        html: `${head("Before the Broom", "Peggy is sweeping")}
          <div class="broom"><i style="animation-duration:${g.broom}s;animation-delay:-${elapsed.toFixed(2)}s"></i></div>
          <div class="sfgrid"><div class="sf">${Art.floorScene(g.items, g.claims, { sweep: { d: g.broom, at: elapsed.toFixed(2) } })}</div>
          <div class="sfside"><div class="locks">${chips}</div><div class="list">${list}</div>${ten}${hints}${V(s.line, "dry")}</div></div>`,
      };
    }
    const c = g.closest;
    const replay = c
      ? `<div class="replay fadein d3"><svg viewBox="-40 -40 80 80" aria-hidden="true">${Art.itemArt(c.item_id)}<g transform="translate(0 24) rotate(-8)"><rect x="-30" y="-10" width="60" height="20" rx="3" class="${{ w: "f-amber", r: "f-tile2", a: "f-red", f: "f-mus" }[c.winner]}"/><text y="5" text-anchor="middle" class="t-ui f-ink" font-size="13">${esc(NAMES[c.winner])}</text></g></svg>
          <span><b>Closest claim, replayed:</b> the ${esc(c.item.toLowerCase())}. ${esc(NAMES[c.winner])} at ${c.win_t.toFixed(1)} s, ${esc(NAMES[c.loser])} at ${c.lose_t.toFixed(1)} s. ${c.gap < 0.05 ? "Less than a tenth of a second in it." : `${c.gap.toFixed(1)} seconds in it.`}</span></div>`
      : "";
    return {
      art: Art.lido({}),
      sfx: "reveal",
      html: `${head("Before the Broom", "Results")}
        ${standRows(
          g.standing,
          (k) => g.counts[k],
          (k) => `${g.counts[k]} claimed`,
        )}
        <p class="sub">Swept up by Peggy: ${g.swept}. ${agentsOf(g.counts).reduce((n, k) => n + g.counts[k], 0)} claimed + ${g.swept} swept = ${g.total} things.</p>
        ${replay}<div class="grow"></div>${V(s.line, "dry", 1)}`,
    };
  };

  /* ---- Alibi Hour ---- */
  const voteWord = (g, v) =>
    g.two ? `picked ${"AB"[v]}` : v === 1 ? "says LIE" : "says TRUE";
  R.r3_alibi = (s) => {
    const g = s.mg;
    const art = Art.office({});
    if (g.stage === "intro") {
      return {
        art,
        sfx: "whoosh",
        html: `${head("Group rehearsal", "Round 3 mini-game")}
          <div class="grow"></div><p class="big dropin">Alibi Hour</p>
          <p class="sub fadein d1">Tell Me Something True. Everyone gives an alibi for ten o'clock at once; some are lies. A point for each agent you fool, a point for each lie you catch. Most points wins an extra look.</p>
          ${strip(["Your card", "Phone says TRUTH or LIE."], ["Your alibi", "Everyone picks at once."], ["Vote", "A point per agent fooled, per lie caught."])}
          <div class="howcard fadein d3">${esc(g.howto)}</div>
          ${V(s.line, "scheme", 1)}`,
      };
    }
    if (g.stage === "pick") {
      const votes = agentsOf(
        s.players.reduce((o, p) => ((o[p.agent] = 1), o), {}),
      )
        .map(
          (k) =>
            `<span class="vote">${who(k)} ${g.locked.includes(k) ? "ready" : "choosing..."}</span>`,
        )
        .join("");
      return {
        art,
        sfx: "tap",
        html: `${head("Alibi Hour", "Everyone is choosing")}
          <div class="timer"><i style="animation-duration:${Math.max(0.1, g.left)}s"></i></div>
          <div class="spot"><p class="mid">Where were you at ten?</p><div class="votes">${votes}</div></div>
          ${V(s.line, "dry")}`,
      };
    }
    if (g.stage === "vote" || g.stage === "reveal") {
      const rev = g.stage === "reveal" ? g.reveal : null;
      const cards = g.statements
        .map((st, i) => {
          const full = rev ? rev.statements[i] : null;
          const mark = full ? Art.alibiStamp(full.lie ? "lie" : "true") : "";
          const label = g.two ? `<small>${"AB"[i]}</small> ` : "";
          return `<div class="alibi ${full && full.lie ? "isLie" : ""}">${label}"${esc(st.text)}"${full ? `<div class="aNote">${esc(full.note)}</div>` : ""}${mark}</div>`;
        })
        .join("");
      const voteChips = g.voters
        .map((k) => {
          if (rev) {
            const v = rev.votes[k];
            const pts = rev.points[k] ? ` +${rev.points[k]}` : "";
            return `<span class="vote">${who(k)} ${v == null ? "did not vote" : voteWord(g, v)}${pts}</span>`;
          }
          return `<span class="vote">${who(k)} ${g.voted.includes(k) ? "voted" : "thinking..."}</span>`;
        })
        .join("");
      const tell =
        rev && rev.points[g.teller] ? ` +${rev.points[g.teller]}` : "";
      return {
        art,
        sfx: rev ? "reveal" : "drum",
        html: `${head(`Alibi Hour · ${g.turn + 1} of ${g.of}`, rev ? "The card flips" : `First up: ${NAMES[g.teller]}`)}
          ${rev ? "" : `<div class="timer"><i style="animation-duration:${Math.max(0.1, g.left)}s"></i></div>`}
          <div class="spot"><div class="teller">${who(g.teller)}${tell ? `<b class="plus">${tell}</b>` : ""}</div>${cards}
          <div class="votes">${voteChips}</div></div>
          ${V(s.line, rev ? "" : "dry")}`,
      };
    }
    const ptsOf = (k) => g.points[k] || 0;
    return {
      art,
      sfx: "chime",
      html: `${head("Alibi Hour", "All the alibis are in")}
        ${standRows(g.standing, ptsOf, (k) => `${ptsOf(k)} pts`)}
        <div class="grow"></div>${V(s.line, g.winners.length ? "" : "dry", 1)}`,
    };
  };

  /* ---- Lock Picking: "The Locked Hut" ---- */
  R.final_lock = (s) => {
    const g = s.mg;
    if (g.stage === "intro") {
      return {
        art: Art.lido({ serg: true, walk: 150 }),
        sfx: "siren",
        html: `${head("Final race", "Headlights on the Tilverton road", "hot")}
          <div class="grow"></div><p class="big dropin">The Locked Hut</p>
          <p class="sub fadein d1">Lock Picking, everyone at once. First to open it gets one look in the hut before Last Call.</p>
          ${strip(["Four pins", "The lock is on your phone."], ["Tap the gold", "Centre stripe sets two."], ["First open wins", "A miss drops a pin."])}
          <p class="sub fadein d3">Nobody open after ${g.cap} seconds? Most pins wins. Same marker speed on every phone.</p>
          ${V(s.line, "scheme", 1)}`,
      };
    }
    const lanes = agentsOf(g.pins)
      .map((k) => {
        const n = g.pins[k];
        return `<div class="lk ${n >= g.needed ? "open" : ""}" style="color:var(--a-${k})">${who(k)}<div class="pins">${Array.from({ length: g.needed }, (_, i) => `<i class="${i < n ? "set" : ""}"></i>`).join("")}</div><span class="note" style="color:var(--cream-dim)">${n >= g.needed ? "OPEN" : `${n} of ${g.needed}`}</span></div>`;
      })
      .join("");
    if (g.stage === "ready") {
      return {
        art: Art.lido({ serg: true, walk: 150 }),
        sfx: "tap",
        html: `${head("The Locked Hut", "Hairpins out")}
          <div class="grow"></div><p class="big dropin">Get ready</p><div class="lockrow">${lanes}</div>${V(s.line, "dry")}`,
      };
    }
    if (g.stage === "play") {
      const elapsed = Math.max(0, g.cap - g.left);
      return {
        art: Art.lido({ serg: true, walk: g.cap, walkAt: elapsed.toFixed(2) }),
        sfx: "pin",
        html: `${head("The Locked Hut", `Cap ${g.cap} seconds, most pins wins`)}
          <div class="broom"><i style="animation-duration:${g.cap}s;animation-delay:-${elapsed.toFixed(2)}s"></i></div>
          <div class="lockrow">${lanes}</div><div class="grow"></div>${V(s.line, "dry")}`,
      };
    }
    const top = g.winners.length
      ? g.winners.map((k) => NAMES[k]).join(" and ")
      : "";
    return {
      art: Art.lido({ serg: true, walk: 150 }),
      sfx: g.opened_by ? "unlock" : "reveal",
      html: `${head("The Locked Hut", g.opened_by ? `${NAMES[g.opened_by]} opened it first` : "Time")}
        <div class="grow"></div><p class="big dropin">${top ? `${esc(top)}!` : "Still shut"}</p>
        <div class="lockrow">${lanes}</div>
        <p class="sub fadein d1">One look in the hut for the winner. Everyone else: read your notes.</p>
        ${V(s.line, "", 1)}`,
    };
  };

  /* ---- Practice mode: one mini-game, then again ---- */
  R.practice_over = (s) => {
    const rows = s.standing.length
      ? standRows(
          s.standing,
          (k) => s.standing.length - s.standing.findIndex((t) => t.includes(k)),
          (k) =>
            ord(
              1 +
                s.standing
                  .slice(
                    0,
                    s.standing.findIndex((t) => t.includes(k)),
                  )
                  .reduce((n, t) => n + t.length, 0),
            ),
        )
      : "";
    return {
      art: Art.office({}),
      sfx: "chime",
      html: `${head("Practice game", "That is the game")}<div class="grow"></div>${rows}<p class="sub">The host phone has a Play again button.</p>${V(s.line, "dry")}`,
    };
  };
});
