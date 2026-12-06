/* global window */
/* TV screens for Last Call and after. Shows what the server says and decides nothing. Before every
   report is locked the TV holds no answers; the accepted answers arrive with the Truth. */
(window.TvGames = window.TvGames || []).push(function (R, kit) {
  "use strict";
  const { esc, who, head, V, secs, roster, NAMES, Art, personCameo } = kit;
  const slotChips = (labels) =>
    `<div class="lcslots">${labels.map((l) => `<span class="chip gold">${esc(l)}</span>`).join("")}</div>`;
  const names = (list) => list.map((k) => NAMES[k]).join(" and ");

  R.lc_intro = (s) => ({
    art: Art.lido({ serg: true, walk: s.lc.total }),
    sfx: "ring",
    html: `${head("Last Call", "The sergeant is on his way")}<div class="grow"></div>
      <p class="big dropin">Last Call</p><p class="sub fadein d1">Fill in the blanks from your own notes. Name your Exhibit A. Lock it.</p>
      ${slotChips(s.lc.slots)}${V(s.line, "scheme", 1)}`,
  });

  R.lc_build = (s) => {
    const lc = s.lc,
      left = s.t ? s.t.left : 0;
    return {
      art: Art.lido({
        serg: true,
        walk: lc.total,
        walkAt: Math.max(0, lc.total - left),
      }),
      html: `${head("Last Call", `Locked: ${lc.locked.length} of ${s.players.length}`, lc.ten ? "hot" : "")}
        <span class="chip hot sergeant">Sergeant arrives in <b id="lccount">${secs(left)}</b></span>
        <div class="grow"></div>
        <p class="sub">On your phones: fill every blank, pick an Exhibit A, lock your report.</p>${slotChips(lc.slots)}
        <div class="locks">${roster(s)}</div>${V(s.line, lc.ten ? "scheme" : "dry")}`,
    };
  };

  R.lc_accused = (s) => {
    const rows = s.acc.rows;
    const now = rows.length ? rows[rows.length - 1] : null;
    const row = (r, i) =>
      `<div class="accrow ${i === rows.length - 1 ? "now fadein" : ""}">${who(r.agent)} names <b>${esc(r.accused || "nobody")}</b>${r.reply ? `<span class="reply">&ldquo;${esc(r.reply)}&rdquo;</span>` : ""}<span class="ex">${r.exhibit ? `Exhibit A: ${esc(r.exhibit.subject)}, ${esc(r.exhibit.label)}` : "No Exhibit A"}</span></div>`;
    const cam =
      now && now.accused
        ? `<div class="accwho enter">${personCameo(now.accused, "shut")}</div>`
        : "";
    return {
      art: Art.office({}),
      sfx: now ? "stamp" : "clunk",
      html: `${head("Who each of you named", `${rows.length} of ${s.players.length}`)}
        <div class="grow"></div><div class="accrows">${rows.map(row).join("")}</div>${cam}${V(s.line, "dry", 1)}`,
    };
  };

  R.truth = (s) => {
    const t = s.truth;
    let body = "";
    if (t.kind === "open") body = `<p class="big dropin">The Truth</p>`;
    else if (t.kind === "account")
      body = `<div class="truthcard fadein">${(t.account || []).map((p) => (p.filled != null ? `<b>${esc(p.filled)}</b>` : esc(p.t))).join("")}</div>`;
    else if (t.kind === "close")
      body = `<div class="truthcard fadein">${esc(t.text || "")}</div><p class="sub">${t.n} of ${t.of}</p>`;
    return {
      art: Art.lido({ dark: t.kind !== "outro", torch: t.kind === "close" }),
      sfx: t.kind === "close" ? "type" : "sting",
      html: `${head("The Truth", "On the TV only")}<div class="grow"></div>${body}<div class="grow"></div>${s.line ? V(s.line, "scheme", 1) : ""}`,
    };
  };

  R.verdict = (s) => {
    const v = s.verdict;
    const rows = v.rows
      .map(
        (r) =>
          `<div class="vrow fadein ${v.winners.includes(r.agent) ? "win" : ""}">${who(r.agent)}<span class="st ${r.solved ? "ok" : "no"}">${r.solved ? "Solved" : `${r.right} of ${r.of} right`}</span></div>`,
      )
      .join("");
    const stamp = v.winners.length
      ? `<p class="big dropin">${esc(names(v.winners))} wins</p>`
      : `<p class="big dropin">The case wins</p>`;
    return {
      art: Art.office({}),
      sfx: v.winners.length ? "chime" : "clunk",
      html: `${head("The Verdict", "Rules, not Vesper, decide")}${stamp}<div class="vrows">${rows}</div><div class="grow"></div>${V(s.line, "scheme", 1)}`,
    };
  };

  R.post = (s) => {
    const rows = s.post.rows
      .map(
        (r, i) =>
          `<div class="accrow ${i === s.post.rows.length - 1 ? "now fadein" : ""}">${who(r.agent)}<span class="reply">${esc(r.line)}</span></div>`,
      )
      .join("");
    return {
      art: Art.office({}),
      sfx: "type",
      html: `${head("The postmortem", "One line each")}<div class="grow"></div><div class="accrows">${rows}</div>${V(s.line || "", "dry", 1)}`,
    };
  };

  R.survey = (s) => ({
    art: Art.office({}),
    html: `${head("The survey", `Sent: ${s.survey.sent.length} of ${s.players.length}`)}<div class="grow"></div>
      <p class="big dropin">Survey time</p><p class="sub fadein d1">Answer on your phone, then tap Send. Only the host reads these.</p>
      <div class="locks">${roster(s)}</div>${V(s.line, "", 1)}`,
  });

  R.thanks = (s) => ({
    art: Art.lido({}),
    sfx: "chime",
    html: `${head("Case closed", "Case 1a")}<div class="grow"></div><p class="big dropin">${s.verdict && s.verdict.winners.length ? esc(names(s.verdict.winners)) + " takes the fee" : "The case wins"}</p>${V(s.line, "", 1)}`,
  });
});
