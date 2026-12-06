/* global window */
/* Phone screens for Last Call and after. Shows this seat's screen and sends taps; the server
   decides everything. Before the lock nothing here says whether anything is right. */
(window.PhoneGames = window.PhoneGames || []).push(function (S, kit) {
  "use strict";
  const { esc, bar, lookup, ui, act, notesOnly, Art, Sfx, app } = kit;

  const board = (s) =>
    (s.shared || []).length
      ? `<h3 class="ptitle" style="font-size:18px">On the board</h3>${s.shared.map((f) => `<div class="card"><h4>${esc(f.subject)}</h4>${esc(f.text)}</div>`).join("")}`
      : "";
  const mynotes = (s) =>
    (s.notes || []).length
      ? `<h3 class="ptitle" style="font-size:18px">Your notes</h3>${notesOnly(s)}`
      : "";
  const watch = (s, title, text) =>
    `${bar(s, "", title)}<p class="ptitle">${esc(title)}</p>${lookup(text || "Look up at the TV")}${mynotes(s)}`;

  S.lc_intro = (s) =>
    `${bar(s, "&middot; Last Call", "")}<p class="ptitle">Last Call</p>
    <div class="card paper">${esc(s.line)}</div>${mynotes(s)}${board(s)}`;

  S.lc_build = (s) => {
    const lc = s.lc;
    if (lc.locked)
      return `${bar(s, "&middot; Last Call", "Locked")}<p class="ptitle">Report locked</p>
        <div class="card paper">Sealed. Nobody sees it, and nobody can change it.  Waiting for the others.</div>${mynotes(s)}${board(s)}`;
    const slots = lc.slots;
    const first = slots.find((x) => !(x.id in lc.draft)) || slots[0];
    if (!slots.some((x) => x.id === ui.lcSlot)) ui.lcSlot = first.id;
    const cur = slots.find((x) => x.id === ui.lcSlot);
    const labelOf = (slot, v) => {
      const o = slot.options.find((x) => x.v === v);
      return o ? o.label : "";
    };
    const account = lc.account
      .map((p) => {
        if (p.t != null) return esc(p.t);
        const slot = slots.find((x) => x.id === p.slot);
        const v = lc.draft[p.slot];
        return `<button type="button" class="blank ${v ? "full" : ""} ${ui.lcSlot === p.slot ? "on" : ""}" data-e="slot" data-slot="${esc(p.slot)}">${v ? esc(labelOf(slot, v)) : `(${esc(slot.label)})`}</button>`;
      })
      .join("");
    const opts = cur.options.length
      ? cur.options
          .map(
            (o) =>
              `<button type="button" class="pbtn ${lc.draft[cur.id] === o.v ? "sel" : ""}" data-e="pick" data-slot="${esc(cur.id)}" data-v="${esc(o.v)}">${esc(o.label)}${o.text ? `<small>${esc(o.text)}</small>` : ""}</button>`,
          )
          .join("")
      : `<p class="note">Nothing in your notes fits this blank. You can still lock the rest, but the report will not be complete.</p>`;
    const clear = lc.draft[cur.id]
      ? `<button type="button" class="pbtn" data-e="clear" data-slot="${esc(cur.id)}">Clear this blank</button>`
      : "";
    const ex = lc.exhibits.length
      ? `<h3 class="ptitle" style="font-size:18px">Your Exhibit A</h3><p class="note">The one finding of yours that proves it.</p><div class="opts">${lc.exhibits.map((e) => `<button type="button" class="pbtn ${lc.exhibit === e.id ? "sel" : ""}" data-e="exhibit" data-id="${esc(e.id)}">${esc(e.subject)}: ${esc(e.label)}</button>`).join("")}</div>`
      : `<p class="note">You hold no findings, so there is no Exhibit A to name.</p>`;
    const ready = lc.complete && (lc.exhibit || !lc.exhibits.length);
    return `${bar(s, "&middot; Last Call", lc.ten ? "10 seconds!" : "Fill, then lock")}
      <div class="timer"><i style="animation-duration:${Math.max(0.1, s.t ? s.t.left : 0)}s"></i></div>
      <div class="card paper acct"><h4>Your report</h4>${account}</div>
      <p class="ptitle" style="font-size:18px">${esc(cur.label)}</p>
      <div class="opts">${opts}${clear}</div>
      ${ex}
      <button type="button" class="pbtn big" data-e="lock" ${ready ? "" : "disabled"}>Lock my report</button>
      <p class="note">${ready ? "Locking is final. Nobody sees it until every report is in." : "Fill every blank and pick an Exhibit A to lock. A finished draft locks itself when time is up."}</p>
      <div class="err">${esc(ui.err)}</div>${mynotes(s)}${board(s)}`;
  };

  S.lc_accused = (s) => watch(s, "Who you each named", s.line);
  S.truth = (s) =>
    watch(
      s,
      "The Truth",
      "Look up at the TV. This part is for the big screen.",
    );

  S.verdict = (s) => {
    const m = s.verdict.mine;
    const slots = m.slots
      .map(
        (x) =>
          `<div class="slotrow ${x.state}"><span>${esc(x.label)}${x.given ? `: ${esc(x.given)}` : ""}</span><b>${esc(x.word)}</b></div>`,
      )
      .join("");
    const word = m.won ? "You win" : m.solved ? "Solved" : "Not solved";
    return `${bar(s, "&middot; The Verdict", "")}<p class="res ${m.solved ? "ok" : "no"}">${word}</p>
      <div class="card paper">${slots}</div><div class="card paper">${esc(s.verdict.line)}</div>`;
  };

  S.post = (s) => {
    const mine = s.post.rows.find((r) => r.agent === s.me.agent);
    return `${bar(s, "&middot; Postmortem", "")}<p class="ptitle">The postmortem</p>
      ${mine ? `<div class="card paper">${esc(mine.line)}</div>` : lookup("Your line is coming. Look up at the TV.")}`;
  };

  S.survey = (s) => {
    const sv = s.survey;
    if (sv.done)
      return `${bar(s, "&middot; Survey", "Sent")}<p class="ptitle">Sent</p><div class="card paper">${esc(s.line)}</div>`;
    const a = sv.answers;
    const row = (q) => {
      const cur = a[q.id];
      let body;
      if (q.kind === "scale")
        body = `<div class="scale">${[1, 2, 3, 4, 5].map((n) => `<button type="button" class="pbtn ${cur === n ? "sel" : ""}" data-e="ans" data-q="${esc(q.id)}" data-v="${n}">${n}</button>`).join("")}</div><div class="endlow"><span>${esc(q.low || "")}</span><span>${esc(q.high || "")}</span></div>`;
      else
        body = `<div class="yn">${["No", "Yes"].map((w, n) => `<button type="button" class="pbtn ${cur === n ? "sel" : ""}" data-e="ans" data-q="${esc(q.id)}" data-v="${n}">${w}</button>`).join("")}</div>`;
      return `<div class="card paper"><h4>${esc(q.group || "The evening")}</h4>${esc(q.text)}${body}</div>`;
    };
    const ch = sv.change;
    const change = `<div class="card paper"><h4>Optional</h4>${esc(ch.text)}<div class="opts">${ch.options.map((o, n) => `<button type="button" class="pbtn ${a.change === n ? "sel" : ""}" data-e="ans" data-q="change" data-v="${n}">${esc(o)}</button>`).join("")}</div></div>`;
    const all = sv.questions.every((q) => q.id in a);
    return `${bar(s, "&middot; Survey", `${sv.questions.filter((q) => q.id in a).length} of ${sv.questions.length}`)}
      <p class="ptitle">Survey</p><p class="note">${esc(s.line)}</p>${sv.questions.map(row).join("")}${change}
      <button type="button" class="pbtn big" data-e="send" ${all ? "" : "disabled"}>Send my answers</button><div class="err">${esc(ui.err)}</div>`;
  };

  S.thanks = (s) =>
    `${bar(s, "", "Case closed")}<p class="ptitle">Case closed</p><div class="card paper">${esc(s.line)}</div>`;

  /* One listener for every endgame tap; the page's own listener only knows data-act. */
  app.addEventListener("click", (e) => {
    const b = e.target.closest("[data-e]");
    if (!b || b.disabled) return;
    const k = b.dataset.e;
    if (k === "slot") {
      ui.lcSlot = b.dataset.slot;
      kit.draw();
    } else if (k === "pick")
      act("theory", { slot: b.dataset.slot, value: b.dataset.v }).then(() => {
        const st = kit.getState();
        const next =
          st && st.lc && st.lc.slots
            ? st.lc.slots.find((x) => !(x.id in st.lc.draft))
            : null;
        if (next) ui.lcSlot = next.id;
        kit.draw();
      });
    else if (k === "clear") act("theory", { slot: b.dataset.slot, value: "" });
    else if (k === "exhibit") act("exhibit", { opportunity_id: b.dataset.id });
    else if (k === "lock") act("report").then(() => Sfx.play("lock"));
    else if (k === "ans") act("survey", { q: b.dataset.q, v: +b.dataset.v });
    else if (k === "send") act("survey_send");
  });
  void Art;
});
