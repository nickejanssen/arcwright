/* global window, document, localStorage, fetch, location, URLSearchParams, setTimeout, performance */
/* The phone page. Shows this seat's screen and sends taps; the server decides everything. */
(function () {
  "use strict";
  const { Art, Sfx } = window;
  const app = document.getElementById("app");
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
  const KEY = "case1a-seat";
  let token = "";
  try {
    token = localStorage.getItem(KEY) || "";
  } catch {
    token = "";
  }
  const ui = {
    order: [],
    sortN: 0,
    tab: "places",
    subject: null,
    showing: null,
    err: "",
    joinErr: "",
  };
  let state = null,
    lastKey = "",
    lastPhase = "";

  const bar = (s, left, right) =>
    `<div class="pbar"><span><b>${esc(s.me.label)}</b> ${left || ""}</span><span>${right || ""}</span></div>`;
  const lookup = (t) => Art.lookup(esc(t));
  const hostBar = (s) =>
    s.me.host
      ? `<button type="button" class="pbtn" data-act="next">Host: move the TV on</button>`
      : "";

  async function post(path, body) {
    const r = await fetch(path, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
    return r.json();
  }
  async function act(action, data) {
    Sfx.play("tap");
    const r = await post("/api/act", { token, action, data: data || {} });
    ui.err = r.ok ? "" : r.error || "";
    await refresh(true);
    return r;
  }

  /* ---- join ---- */
  function joinScreen() {
    const code = (
      new URLSearchParams(location.search).get("c") || ""
    ).toUpperCase();
    app.innerHTML = `<h1 class="ptitle">The Redacted Group</h1>
      <p class="note">Case 1a. Type the four letters on the TV, and your first name.</p>
      <input class="code" id="code" maxlength="4" autocomplete="off" autocapitalize="characters" placeholder="CODE" value="${esc(code)}">
      <input id="name" maxlength="14" autocomplete="given-name" placeholder="Your first name">
      <button type="button" class="pbtn big" id="join">Join</button>
      <div class="err" id="joinerr">${esc(ui.joinErr)}</div>`;
    document.getElementById("join").onclick = async () => {
      Sfx.init();
      const r = await post("/api/join", {
        code: document.getElementById("code").value,
        name: document.getElementById("name").value,
      });
      if (!r.ok) {
        ui.joinErr = r.error;
        joinScreen();
        return;
      }
      token = r.token;
      try {
        localStorage.setItem(KEY, token);
      } catch {
        /* private mode: reload will ask again */
      }
      lastKey = "";
      refresh(true).then(pollLoop);
    };
  }

  /* ---- screens ---- */
  const S = {};
  S.lobby = (s) => `${bar(s, "", "Lobby")}
    <div class="me"><div class="ag ${s.me.agent}" style="font-size:20px">${Art.agentHead(s.me.agent)}</div><div><p class="ptitle">${esc(s.me.label)}</p><p class="note">Hello, ${esc(s.me.name)}. That is you for the evening.</p></div></div>
    <div class="rosterrow">${s.players.map((p) => `<span class="ag ${p.agent}">${Art.agentHead(p.agent)}${esc(p.name)}</span>`).join("")}</div>
    ${s.me.host ? `<button type="button" class="pbtn big" data-act="start" ${s.can_start ? "" : "disabled"}>Start the case</button><p class="note">${s.can_start ? "Everyone in? Tap it." : "Waiting for at least one more detective."}</p>` : '<p class="note">The first phone to join starts the case.</p>'}`;

  S.opening = (
    s,
  ) => `${bar(s, "&middot; look up", `${s.beat + 1} of ${s.beats}`)}
    ${s.prop ? `<div class="card paper"><h4>Case file</h4>${esc(s.prop)}</div>` : lookup("Look up at the TV. The story is starting.")}
    ${hostBar(s)}`;

  S.howto = (
    s,
  ) => `${bar(s, "", "How to play")}<p class="ptitle">Try one look</p><p class="note">Tap a place. It is free, and it does not count.</p>
    ${s.practice_places.map((p, i) => `<button type="button" class="pbtn" data-act="practice" data-index="${i}">${esc(p)}</button>`).join("")}
    ${s.practice ? `<div class="card fadein">${esc(s.practice)}</div>` : ""}
    <button type="button" class="pbtn big" data-act="ready" ${s.me.ready ? "disabled" : ""}>${s.me.ready ? "Ready" : "I'm ready"}</button>
    ${s.me.host ? `<button type="button" class="pbtn" data-act="next">We have played before: skip</button>` : ""}`;

  const BEATS = {
    1: [
      "The gate is shut",
      "Two looks this round. Use them, or tap <b>Done</b>. If the round runs long, the sergeant's car appears as a one-minute clock.",
    ],
    2: [
      "Peggy is sweeping",
      "Two looks this round. Peggy is working her way along the poolside; if the round runs long, she becomes the clock.",
    ],
    3: [
      "Last round",
      "Two looks. The train has gone and the sergeant is driving again; if the round runs long, his car is the one-minute clock.",
    ],
  };
  [1, 2, 3].forEach((n) => {
    S[`r${n}_beat`] = (s) =>
      `${bar(s, `&middot; round ${n}`, "2 looks")}<p class="ptitle">${BEATS[n][0]}</p>
      <div class="card paper">${BEATS[n][1]}</div>${lookup("Look up at the TV")}${notesOnly(s)}`;
  });

  function investigate(s) {
    const title = s.prize ? "Your prize look" : "Where next?";
    const menu = s.menu || [];
    const places = menu.filter((m) => !m.person),
      people = menu.filter((m) => m.person);
    const list = ui.tab === "people" ? people : places;
    const subj = ui.subject ? menu.find((m) => m.id === ui.subject) : null;
    let body;
    if (s.done) {
      body = `<div class="card paper">${s.looks_left === 0 ? "No looks left." : "You tapped Done."} Waiting for the others.</div>`;
    } else if (subj) {
      body = `<button type="button" class="pbtn" data-act="back">&larr; Back</button><p class="ptitle">${esc(subj.label)}</p>
        ${subj.opps.map((o) => `<button type="button" class="pbtn" data-act="look" data-id="${esc(o.id)}" ${o.state !== "open" ? "disabled" : ""}>${esc(o.label)}<span class="look-cost">${o.state === "taken" ? "done" : o.cost ? "1 look" : "free"}</span></button>`).join("")}
        ${subj.person ? `<button type="button" class="pbtn" data-act="show-open" data-id="${esc(subj.id)}">Show a finding</button>` : ""}`;
      if (ui.showing === subj.id) {
        body += `<div class="card paper"><h4>Show which finding?</h4>${(s.notes || []).map((n) => `<button type="button" class="pbtn" data-act="show" data-subject="${esc(subj.id)}" data-id="${esc(n.id)}">${esc(n.subject)}: ${esc(n.label)}</button>`).join("") || "You hold nothing to show yet."}</div>`;
      }
    } else {
      body = `<div class="tabs"><button type="button" class="pbtn ${ui.tab === "places" ? "sel" : ""}" data-act="tab" data-tab="places">Places</button><button type="button" class="pbtn ${ui.tab === "people" ? "sel" : ""}" data-act="tab" data-tab="people">People</button></div>
        ${list.map((m) => `<button type="button" class="pbtn" data-act="subject" data-id="${esc(m.id)}">${esc(m.label)}</button>`).join("") || '<p class="note">Nothing here for this round.</p>'}`;
    }
    const notes = (s.notes || []).length
      ? `<h3 class="ptitle" style="font-size:18px">Your notes</h3>${s.notes.map((n) => `<div class="card"><h4>${esc(n.subject)}</h4><b>${esc(n.label)}</b><br>${esc(n.text)}${n.shared ? '<br><span class="stamp">SHARED</span>' : `<br><button type="button" class="pbtn sharebtn" data-act="share" data-id="${esc(n.id)}">Share with the table</button>`}</div>`).join("")}`
      : "";
    const doneBtn = s.done
      ? ""
      : `<button type="button" class="pbtn" data-act="done">Done: I have seen enough</button>`;
    return `${bar(s, `&middot; ${s.prize ? "prize" : "round " + s.round}`, `${s.looks_left} look${s.looks_left === 1 ? "" : "s"} left`)}
      <p class="ptitle">${title}</p>${body}${doneBtn}<div class="err">${esc(ui.err)}</div>${notes}`;
  }
  const prizeScreen = (s) =>
    s.winners.includes(s.me.agent)
      ? investigate(s)
      : `${bar(s, "&middot; prize", "")}<p class="ptitle">The prize look</p>${lookup("Watch the TV. Somebody else is taking the prize look.")}${notesOnly(s)}`;
  const readScreen = (s) =>
    s.winners.includes(s.me.agent)
      ? investigate(s)
      : `${bar(s, "&middot; final race", "")}<p class="ptitle">Read your notes</p><div class="timer"><i style="animation-duration:${Math.max(0.1, s.t ? s.t.left : 30)}s"></i></div>
        <div class="card paper">Last Call starts when the sergeant reaches the gate. Whatever you hold is all you have.</div>${notesOnly(s)}`;
  [1, 2, 3].forEach((n) => {
    S[`r${n}_invest`] = investigate;
    S[`r${n}_prize`] = prizeScreen;
  });
  S.final_prize = readScreen;
  const notesOnly = (s) =>
    (s.notes || [])
      .map(
        (n) =>
          `<div class="card"><h4>${esc(n.subject)}</h4><b>${esc(n.label)}</b><br>${esc(n.text)}</div>`,
      )
      .join("");

  S.r1_wits = (s) => {
    const w = s.wits,
      me = s.me.agent,
      lives = w.lives[me];
    const head = bar(s, "&middot; Battle of Wits", Art.hearts(lives, 2));
    if (w.stage !== "asking") {
      ui.sortN = 0; // a new game must not inherit the last game's half-made order
      ui.order = [];
    }
    if (w.stage === "intro")
      return `${head}<p class="ptitle">Battle of Wits</p><div class="card paper">${esc(w.howto)}</div>${lookup("Look up at the TV")}`;
    if (w.out && w.stage !== "standings")
      return `${head}<p class="ptitle">You are out</p><div class="card paper">You lost your last heart. Watch the TV and heckle quietly.</div>`;
    if (w.stage === "asking") {
      const q = w.question;
      const locked = w.pick != null;
      if (q.type === "sort") {
        if (ui.sortN !== w.n) {
          ui.sortN = w.n;
          ui.order = [];
        }
        const chosen = ui.order;
        return `${head}<div class="timer"><i style="animation-duration:${Math.max(0.1, w.left)}s"></i></div><div class="card paper">${esc(q.q)}</div>
        <div class="pans">${q.a.map((x, i) => `<button type="button" class="pbtn c${i} ${chosen.includes(i) ? "sel" : ""}" data-act="sortpick" data-i="${i}" ${locked || chosen.includes(i) ? "disabled" : ""}>${chosen.includes(i) ? chosen.indexOf(i) + 1 + ". " : ""}${esc(x)}</button>`).join("")}</div>
        ${locked ? "" : `<button type="button" class="pbtn" data-act="sortreset">Start again</button><button type="button" class="pbtn big" data-act="sortlock" ${chosen.length === q.a.length ? "" : "disabled"}>Lock my order</button>`}
        <p class="note">${locked ? "Locked in. Nobody may change their mind." : "Tap the items in order. Two in the right place keeps your heart."}</p>`;
      }
      return `${head}<div class="timer"><i style="animation-duration:${Math.max(0.1, w.left)}s"></i></div><div class="card paper">${esc(q.q)}</div>
        <div class="pans">${q.a.map((x, i) => `<button type="button" class="pbtn c${i} ${w.pick === i ? "sel" : ""} ${w.struck.includes(i) ? "struck" : ""}" data-act="answer" data-i="${i}" ${locked || w.struck.includes(i) ? "disabled" : ""}>${"ABCD"[i]}. ${esc(x)}</button>`).join("")}</div>
        <p class="note">${locked ? "Locked in. Nobody may change their mind." : w.struck.length ? "Two wrong answers are crossed out for you." : "Tap once to lock your answer. No bonus for speed."}</p>`;
    }
    if (w.stage === "reveal") {
      const r = w.reveal,
        mine = r.picks[me];
      const sort = w.question.type === "sort";
      const right = sort ? r.points[me] >= 2 : mine === r.right;
      const label = sort
        ? `${r.points[me] || 0} of 4 in place`
        : right
          ? "Right"
          : mine == null
            ? "No answer"
            : "Wrong";
      const shownAnswer = sort
        ? r.right.map((i) => w.question.a[i]).join(", ")
        : w.question.a[r.right];
      return `${head}<p class="res ${right ? "ok" : "no"}">${label}</p><div class="card paper">${esc(shownAnswer)}<br><span class="note">${esc(r.why)}</span></div>
        <p class="note">${r.protected ? "Nobody loses a heart: everyone left would have gone out." : r.lost.includes(me) ? "You lost a heart." : "No heart lost."}</p>`;
    }
    const standing = w.standing || [];
    let rank = 0,
      mine = 0;
    standing.forEach((t) => {
      if (t.includes(me)) mine = rank + 1;
      rank += t.length;
    });
    const ord = (n) => n + (["st", "nd", "rd"][n - 1] || "th");
    return `${head}<p class="ptitle">Result</p><p class="res">${mine ? ord(mine) : ""}</p><p class="note">${mine === 1 ? "You win the prize look." : "Look at the TV."}</p>`;
  };

  S.tbc = (s) =>
    `${bar(s, "", "End of this build")}<p class="ptitle">Last Call is coming in M3</p><div class="card paper">${esc(s.line)}</div>${notesOnly(s)}`;

  /* ---- draw and poll ---- */
  function draw(s) {
    if (s.phase === "unknown") {
      token = "";
      try {
        localStorage.removeItem(KEY);
      } catch {
        /* ignore */
      }
      joinScreen();
      return;
    }
    const fn = S[s.phase];
    app.innerHTML = fn ? fn(s) : "";
    if (s.phase !== lastPhase) {
      lastPhase = s.phase;
      window.scrollTo(0, 0);
    }
  }

  async function refresh(force) {
    if (!token) return;
    try {
      const sent = performance.now();
      const r = await fetch("/api/me?token=" + encodeURIComponent(token), {
        cache: "no-store",
      });
      const s = await r.json();
      kit.onState.forEach((f) => f(s, sent, performance.now()));
      state = s;
      const key =
        JSON.stringify(s, (k, v) =>
          k === "t" || k === "left" || k === "server_t" || k === "frozen_left"
            ? undefined
            : k === "clock"
              ? v == null
                ? 0
                : Math.floor(v)
              : v,
        ) + JSON.stringify(ui);
      if (force || key !== lastKey) {
        lastKey = key;
        draw(s);
      }
    } catch {
      /* PC restarting: try again */
    }
  }

  app.addEventListener("click", (e) => {
    const b = e.target.closest("[data-act]");
    if (!b || b.disabled) return;
    const a = b.dataset.act;
    if (a === "tab") {
      ui.tab = b.dataset.tab;
      ui.subject = null;
      ui.showing = null;
      draw(state);
    } else if (a === "subject") {
      ui.subject = b.dataset.id;
      ui.showing = null;
      draw(state);
    } else if (a === "back") {
      ui.subject = null;
      ui.showing = null;
      draw(state);
    } else if (a === "show-open") {
      ui.showing = b.dataset.id;
      draw(state);
    } else if (a === "show")
      act("show", {
        subject_id: b.dataset.subject,
        opportunity_id: b.dataset.id,
      }).then((r) => {
        ui.showing = null;
        if (r.ok)
          ui.err =
            r.result === "catch"
              ? "That landed. Look at the TV."
              : "No reaction. Look at the TV.";
        draw(state);
      });
    else if (a === "look")
      act("look", { opportunity_id: b.dataset.id }).then((r) => {
        if (r.ok) Sfx.play("chime");
      });
    else if (a === "share") act("share", { opportunity_id: b.dataset.id });
    else if (a === "sortpick") {
      if (!ui.order.includes(+b.dataset.i)) ui.order.push(+b.dataset.i);
      draw(state);
    } else if (a === "sortreset") {
      ui.order = [];
      draw(state);
    } else if (a === "sortlock")
      act("answer", { choice: ui.order.slice() }).then(() => Sfx.play("lock"));
    else if (a === "answer")
      act("answer", { choice: +b.dataset.i }).then(() => Sfx.play("lock"));
    else if (a === "practice") act("practice", { index: +b.dataset.index });
    else act(a);
  });

  /* What the newer mini-game screens (phone-games.js) need from this page. */
  const kit = {
    esc,
    bar,
    lookup,
    ui,
    act,
    post,
    investigate,
    notesOnly,
    Art,
    Sfx,
    app,
    onState: [],
    draw: () => draw(state),
    getState: () => state,
    refresh,
  };
  (window.PhoneGames || []).forEach((register) => register(S, kit));

  /* A mini-game in play is polled faster, so other agents' claims and pins show quickly. */
  let polling = false;
  async function pollLoop() {
    if (polling) return;
    polling = true;
    for (;;) {
      await refresh();
      const live =
        state && state.mg && ["play", "vote", "pick"].includes(state.mg.stage);
      await new Promise((done) => setTimeout(done, live ? 220 : 450));
    }
  }

  if (token) pollLoop();
  else joinScreen();
})();
