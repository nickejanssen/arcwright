/* global window, document, performance, requestAnimationFrame, setTimeout */
/* Phone screens for Search and Find, Alibi Hour and Lock Picking, plus the practice-mode
   "play again" button. Shows this seat's screen and sends taps; the server decides everything,
   including who tapped first and where the lock's marker was. */
(window.PhoneGames = window.PhoneGames || []).push(function (S, kit) {
  "use strict";
  const { esc, bar, lookup, ui, act, Art, Sfx, app } = kit;
  const NAMES = Art.A;

  /* ---- Search and Find ---- */
  const sfBar = (s, g) =>
    bar(s, "&middot; Search and Find", `Yours: ${g.mine || 0}`);

  S.r2_search = (s) => {
    const g = s.mg;
    const head = sfBar(s, g);
    const names = (claims) =>
      g.items
        .map(
          (i) =>
            `<span class="${claims && claims[i.id] ? "got" : ""}">${esc(i.n)}</span>`,
        )
        .join("");
    if (g.stage === "intro") {
      return `${head}<p class="ptitle">Before the Broom</p><div class="card paper">${esc(g.howto)}</div>
        <p class="note">Next screen the floor is live. A tap on empty floor freezes your phone for a moment.</p>
        <div class="list">${names(null)}</div>${lookup("Search and Find is about to start")}`;
    }
    if (g.stage === "play") {
      const frozen = g.frozen
        ? `<div class="freeze">Frozen<small>Wrong tap: 1.5 seconds</small></div>`
        : "";
      const hints = g.hints.length
        ? `<div class="card paper"><h4>Half-time hint, for everyone</h4>${g.hints.map((h) => `${esc(h.n)}: ${esc(h.where)}`).join(". ")}.</div>`
        : "";
      return `${head}${g.ten_left ? '<span class="chip hot">10 seconds left!</span>' : ""}
        <div class="list">${names(g.claims)}</div>
        <div class="sf ${g.frozen ? "wob" : ""}">${Art.floorScene(g.items, g.claims, { tap: true })}${frozen}</div>
        <p class="note">${esc(ui.sfMsg || "Tap a thing from the list. First tap claims it.")}</p>${hints}`;
    }
    const mine = g.mine || 0;
    const better = Object.values(g.counts).filter((n) => n > mine).length;
    return `${head}<p class="ptitle">Result</p><p class="res ${better === 0 && mine > 0 ? "ok" : ""}">${mine} of ${g.total}</p>
      <p class="note">${better === 0 && mine > 0 ? "Most claims: you win the prize look (ties share it)." : "Look at the TV."}</p>`;
  };

  async function tapItem(id) {
    const r = await act("tap", { item: id });
    if (!r.ok) {
      ui.sfMsg = r.error || "";
    } else if (r.result === "claimed") {
      ui.sfMsg = `Yours: ${r.item}.`;
      Sfx.play("right");
    } else if (r.result === "taken") {
      ui.sfMsg = `Too late: ${NAMES[r.by]} claimed it first.`;
    } else if (r.result === "freeze") {
      ui.sfMsg = "Not an item. Frozen for a moment.";
      Sfx.play("wrong");
    } else if (r.result === "late") {
      ui.sfMsg = "The broom has arrived.";
    }
    kit.draw();
  }

  /* A frozen phone refreshes itself when the freeze ends. */
  let freezeTimer = 0;
  kit.onState.push((s) => {
    if (s.mg && s.mg.frozen && !freezeTimer) {
      freezeTimer = setTimeout(
        () => {
          freezeTimer = 0;
          kit.refresh(true);
        },
        s.mg.frozen_left * 1000 + 80,
      );
    }
  });

  /* ---- Alibi Hour ---- */
  S.r3_alibi = (s) => {
    const g = s.mg;
    const me = s.me.agent;
    const head = bar(s, "&middot; Alibi Hour", `${g.points[me] || 0} pts`);
    if (g.stage === "intro") {
      return `${head}<p class="ptitle">Alibi Hour</p><div class="card paper">${esc(g.howto)}</div>${lookup("Look up at the TV")}`;
    }
    if (g.stage === "pick") {
      const picked = g.picked || {};
      const list = (slot, title) => {
        const done = slot in picked;
        return `<h4 class="ptitle" style="font-size:17px">${title}</h4><div class="pans">${g.lists[
          slot
        ]
          .map(
            (t, i) =>
              `<button type="button" class="pbtn c${i} ${picked[slot] === i ? "sel" : ""}" data-g="alibi" data-slot="${slot}" data-i="${i}" ${done ? "disabled" : ""}>${esc(t)}</button>`,
          )
          .join("")}</div>`;
      };
      const allDone = g.slots.every((x) => x in picked);
      if (g.two) {
        return `${head}<div class="timer"><i style="animation-duration:${Math.max(0.1, g.left)}s"></i></div>
          <p class="ptitle">Two alibis</p><p class="note">With two agents, give one true alibi and one lie. The other picks the lie.</p>
          ${list("true", "A TRUE thing about your evening")}${list("lie", "A LIE")}
          <p class="note">${allDone ? "Locked in. Waiting for the other agent." : "Tap one in each list. No changing your mind."}</p>`;
      }
      const dealt = g.card === "lie" ? "LIE" : "TRUTH";
      return `${head}<div class="timer"><i style="animation-duration:${Math.max(0.1, g.left)}s"></i></div>
        <div class="dealtwrap">${Art.alibiCard(dealt)}</div>
        <p class="note">${g.card === "lie" ? "Your card says LIE. Pick a lie and make it believable. Or don't." : "Your card says TRUTH. Pick the true alibi, and keep a straight face."}</p>
        ${list("main", "Where were you at ten?")}
        <p class="note">${allDone ? "Locked in. Waiting for the others." : "Tap one. No changing your mind."}</p>`;
    }
    if (g.stage === "vote") {
      const timer = `<div class="timer"><i style="animation-duration:${Math.max(0.1, g.left)}s"></i></div>`;
      if (g.is_teller) {
        return `${head}${timer}<p class="ptitle">Your alibi is being read</p><div class="card paper">${esc(g.statements.map((x) => x.text).join(" / "))}</div><p class="note">Keep a straight face. The others are voting.</p>`;
      }
      const who = `<p class="note">${esc(NAMES[g.teller])} says:</p>`;
      if (g.my_vote != null) {
        return `${head}${timer}${who}<p class="ptitle">Vote locked</p><p class="note">Waiting for the others.</p>`;
      }
      if (g.two) {
        return `${head}${timer}${who}<p class="ptitle">Which one is the lie?</p><div class="pans">${g.statements
          .map(
            (st, i) =>
              `<button type="button" class="pbtn c${i}" data-g="vote" data-v="${i}"><b>${"AB"[i]}.</b> ${esc(st.text)}</button>`,
          )
          .join("")}</div>`;
      }
      return `${head}${timer}${who}<div class="card paper">${esc(g.statements[0].text)}</div>
        <div class="pans"><button type="button" class="pbtn c1" data-g="vote" data-v="0">TRUE</button><button type="button" class="pbtn c3" data-g="vote" data-v="1">LIE</button></div>`;
    }
    if (g.stage === "reveal") {
      const r = g.reveal;
      const mine = r.points[me] || 0;
      let text;
      if (r.teller === me) {
        text = r.fooled.length
          ? `You fooled ${r.fooled.map((k) => NAMES[k]).join(" and ")}.`
          : "Nobody fell for it.";
      } else if (r.caught.includes(me)) {
        text = "You caught the lie.";
      } else if (r.fooled.includes(me)) {
        text = "You were fooled.";
      } else if (r.votes[me] == null) {
        text = "You did not vote.";
      } else {
        text = "Right, but a true alibi scores nothing.";
      }
      return `${head}<p class="res ${mine ? "ok" : ""}">${mine ? `+${mine}` : "No points"}</p><p class="note">${esc(text)}</p><p class="note">Look at the TV.</p>`;
    }
    const first =
      g.standing.length && g.standing[0].includes(me) && g.winners.includes(me);
    return `${head}<p class="ptitle">Result</p><p class="res ${first ? "ok" : ""}">${g.points[me] || 0} points</p><p class="note">${first ? "You win the prize look (ties share it)." : "Look at the TV."}</p>`;
  };

  function alibiPick(slot, i) {
    act("alibi", { slot, pick: i }).then(() => Sfx.play("lock"));
  }
  function alibiVote(v) {
    act("alibi_vote", { vote: v }).then(() => Sfx.play("lock"));
  }

  /* ---- Lock Picking ---- */
  /* The marker is drawn from the server's clock, not from this phone's frames: the page
     estimates the server's time from each poll (taking the quickest round trip it has seen)
     and draws where the marker will be when a tap sent now arrives. The server judges. */
  let sync = null;
  kit.onState.push((s, sent, got) => {
    if (!s.mg || s.mg.server_t == null) return;
    const rtt = got - sent;
    if (!sync || rtt <= sync.rtt || got - sync.at > 8000) {
      sync = { rtt, at: got, offset: s.mg.server_t - (sent + got) / 2000 };
    }
  });
  const TRACK = Art.lockTrack;
  function markerPos(g) {
    if (!sync) return 0;
    const since =
      performance.now() / 1000 + sync.offset + sync.rtt / 2000 - g.t0;
    const phase = (Math.max(0, since) % g.period) / g.period;
    return 1 - Math.abs(2 * phase - 1);
  }
  let raf = 0;
  function markerLoop() {
    const s = kit.getState();
    const g = s && s.mg;
    if (!g || s.phase !== "final_lock" || g.stage !== "play") {
      raf = 0;
      return;
    }
    const el = document.getElementById("lk-mark");
    if (el)
      el.setAttribute(
        "y",
        (TRACK.top + markerPos(g) * TRACK.len - 3.5).toFixed(1),
      );
    raf = requestAnimationFrame(markerLoop);
  }

  S.final_lock = (s) => {
    const g = s.mg;
    const me = s.me.agent;
    const n = g.pins[me] || 0;
    const head = bar(s, "&middot; Lock Picking", `${n}/${g.needed}`);
    const face = Art.lockFace(
      n,
      g.needed,
      g.band,
      g.stripe,
      TRACK.top + (g.stage === "play" ? markerPos(g) : 0) * TRACK.len - 3.5,
    );
    if (g.stage === "intro") {
      return `${head}<p class="ptitle">The Locked Hut</p><div class="card paper">${esc(g.howto)}</div>
        <p class="note">Next screen the lock is live. Same marker speed on every phone. Tap in the gold to set a pin; the thin stripe in the middle sets two. A miss drops a pin.</p>${lookup("Look up at the TV")}`;
    }
    if (g.stage === "ready") {
      return `${head}<p class="ptitle">Get ready</p>${face}<p class="note">The marker starts in a moment.</p>`;
    }
    if (g.stage === "play") {
      if (!raf) raf = requestAnimationFrame(markerLoop);
      return `${head}${face}<button type="button" class="pbtn big" data-g="lock">Set pin</button><p class="note">${esc(ui.lkMsg || "Tap when the red marker is in the gold. The cream stripe sets two pins.")}</p>`;
    }
    const won = g.winners.includes(me);
    return `${head}<p class="ptitle">${g.opened_by ? `${esc(NAMES[g.opened_by])} opened it` : "Time"}</p><p class="res ${won ? "ok" : ""}">${n} of ${g.needed} pins</p>
      <p class="note">${won ? "You take one look in the hut." : "Read your notes while the winner has the hut."}</p>`;
  };

  async function pickPin() {
    const r = await act("lock");
    if (!r.ok) {
      ui.lkMsg = r.error || "";
    } else if (r.result === "stripe") {
      ui.lkMsg = "Perfect: two pins.";
      Sfx.play("pin");
    } else if (r.result === "gold") {
      ui.lkMsg = "One pin set.";
      Sfx.play("pin");
    } else if (r.result === "miss") {
      ui.lkMsg = "Missed. A pin dropped.";
      Sfx.play("wrong");
    } else if (r.result === "ignored") {
      ui.lkMsg = "Too quick. Wait for the next pass.";
    } else if (r.result === "late") {
      ui.lkMsg = "The race is over.";
    }
    if (r.opened) Sfx.play("unlock");
    kit.draw();
  }

  /* ---- Practice mode ---- */
  S.practice_over = (s) => {
    const mine = s.standing.findIndex((t) => t.includes(s.me.agent)) + 1;
    return `${bar(s, "&middot; practice", "")}<p class="ptitle">That is the game</p>
      <p class="res">${mine ? mine + (["st", "nd", "rd"][mine - 1] || "th") : ""}</p>
      ${s.me.host ? '<button type="button" class="pbtn big" data-g="again">Play again</button>' : '<p class="note">The host can play it again.</p>'}`;
  };

  /* ---- taps: the fast ones act on pointer-down, so a tap is not held up by the click delay ---- */
  const fast = (g) => g === "tap" || g === "lock";
  function fire(el) {
    const g = el.dataset.g;
    if (g === "tap") tapItem(el.dataset.item || "");
    else if (g === "lock") pickPin();
    else if (g === "alibi") alibiPick(el.dataset.slot, +el.dataset.i);
    else if (g === "vote") alibiVote(+el.dataset.v);
    else if (g === "again") act("again");
  }
  app.addEventListener("pointerdown", (e) => {
    const el = e.target.closest("[data-g]");
    if (!el || !fast(el.dataset.g) || el.disabled) return;
    if (e.pointerType === "mouse" && e.button !== 0) return;
    e.preventDefault();
    fire(el);
  });
  app.addEventListener("click", (e) => {
    const el = e.target.closest("[data-g]");
    if (!el || el.disabled) return;
    if (fast(el.dataset.g) && e.detail !== 0) return; // already handled on pointer-down
    fire(el);
  });
  app.addEventListener("keydown", (e) => {
    const el = e.target.closest("[data-g='tap']");
    if (el && (e.key === "Enter" || e.key === " ")) {
      e.preventDefault();
      fire(el);
    }
  });
});
