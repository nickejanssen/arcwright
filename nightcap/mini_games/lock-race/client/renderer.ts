// The Lock Race: every agent works the same row of pins. A marker sweeps a
// brass track and a gold line drifts across it; tap while the marker is on the
// gold to set the pin. The engine judges every tap by the time it arrived and
// says where each racer stands. This screen only draws the sweep from the
// engine's clock and shows what it was told: it sends "tap" and nothing else.

import {
  defineRenderer,
  formatRemaining,
  hostSays,
  seatOf,
  tvClock,
  tvScores,
  phoneFx,
  prefersReducedMotion,
  showStandings,
  tvCue,
  useCountdown,
  type MiniGameContext,
  type MiniGameCue,
  type SurfaceLifecycle,
} from "@arcwright/mini-game-kit";

type PinRule = {
  period_ms: number;
  half_width: number;
  drift: number;
  drift_ms: number;
  phase: number;
};
type Lock = {
  racers?: string[];
  seats?: Record<string, string>;
  total?: number;
  seed?: number;
  opens_at?: string;
  pins?: Record<string, number>;
  since?: Record<string, number>;
  jam_until?: Record<string, number>;
  lock_until?: Record<string, number>;
  finish?: Record<string, number>;
  hits?: Record<string, number>;
  misses?: Record<string, number>;
  last?: Record<string, [number, string]>;
};

const GAME_ID = "lock-race";
// Gives each drawn padlock its own gradient names.
let lockSerial = 0;
const TRACK = 1000;
// The one thing to do, in eight words or fewer: the phone's, then the TV's.
const HINT = "Tap when the needle hits gold.";
const TV_VERB = "Set all four pins first!";
const HURRY_MS = 10_000;
const URGENT_SECONDS = 5;
const FLASH_MS = 2_400;

// Vesper on the TV, in her box. DRAFT lines for the founder's review. Each is
// said once a game. She teases the agent, never the person (D-081).
const VESPER = {
  count: ["Four pins. One lock. Try not to embarrass the agency."],
  first: [
    "First pin to {name}. Do carry on.",
    "{name} sets the first pin. The rest are still deciding.",
    "First pin to {name}. The others are watching.",
  ],
  drop: [
    "{name} dropped a pin. It rolled under my desk.",
    "Careless, {name}. Pins cost money.",
    "A miss. Down one pin, {name}.",
  ],
  jam: [
    "Jammed. {name}, count to two. Slowly.",
    "{name} snapped a pick. Two seconds to reflect.",
    "{name} is jammed. Two seconds. No fidgeting.",
  ],
  last: [
    "{name} has one pin left. Do be quiet, the rest of you.",
    "One pin to go for {name}. How tense.",
    "{name} is one pin from the lock. Nobody breathe on them.",
  ],
  open: ["{name} is through. I shall lock my desk."],
  hurry: ["Ten seconds. Most pins wins. Do try."],
  level: [
    "A tie. I'll keep the sleuth, then.",
    "Level. The sleuth stays in my drawer.",
    "A tie. Nobody earns the sleuth.",
  ],
  crowned: ["Nimble fingers. Take your prize and go."],
};
type Moment = keyof typeof VESPER;

function nameList(names: string[]): string {
  return names.length < 2
    ? (names[0] ?? "")
    : `${names.slice(0, -1).join(", ")} and ${names[names.length - 1]}`;
}

export function pinPosition(sinceLive: number, period: number): number {
  const phase = sinceLive % period;
  return TRACK - Math.abs(Math.floor((2 * TRACK * phase) / period) - TRACK);
}

export function goldCentre(pin: PinRule, seed: number, atMs: number): number {
  const cycle = atMs / pin.drift_ms + (pin.phase + seed) / 1000;
  const raw = TRACK / 2 + pin.drift * Math.sin(2 * Math.PI * cycle);
  const margin = pin.half_width + 40;
  return Math.round(Math.max(margin, Math.min(TRACK - margin, raw)));
}

function mount(root: HTMLElement, ctx: MiniGameContext): SurfaceLifecycle {
  const doc = root.ownerDocument;
  const view = doc.defaultView;
  const phone = ctx.surface === "phone";
  const rules = ctx.definition.rules as {
    lead_ms?: number;
    jam_ms?: number;
    pins?: PinRule[];
  };
  const pinRules: PinRule[] = rules.pins ?? [];
  let state = ctx.state;
  let lock: Lock = {};
  let live = true;
  let drawn = "";
  let paint: (() => void) | undefined;
  let countdown: ReturnType<typeof useCountdown> | undefined;
  let frame: number | undefined;
  let feedback = "";
  let feedbackKind = "";
  let flash = "";
  let flashTimer: ReturnType<typeof setTimeout> | undefined;
  let hurried = false;
  let whistled = false;
  let lastUrgent = Infinity;
  // The lowest second sounded: a clock corrected backwards repeats none.
  let lastCount = Infinity;
  let started = false;
  let readyRequested = false;
  let resultStart: { phaseEntry: number; time: number } | undefined;
  const standingTimers: ReturnType<typeof setTimeout>[] = [];
  const said = new Map<Moment, number>();
  const fx = phoneFx(view);

  function append<K extends keyof HTMLElementTagNameMap>(
    parent: HTMLElement,
    tag: K,
    className = "",
    text = "",
  ): HTMLElementTagNameMap[K] {
    const element = doc.createElement(tag);
    if (className) element.className = className;
    element.textContent = text;
    parent.append(element);
    return element;
  }

  const cue = (name: MiniGameCue): void => {
    if (!phone) tvCue(root, name);
  };

  function say(moment: Moment, who = ""): void {
    const index = said.get(moment) ?? 0;
    said.set(moment, index + 1);
    const line = (VESPER[moment][index] ?? "").replace("{name}", who);
    if (!phone && line) hostSays(root, line);
  }

  // Deadlines are the server's, so never compare them with the device's clock.
  function serverNow(): number {
    const sample = state.clock;
    return sample
      ? sample.serverMs + (view ?? window).performance.now() - sample.localMs
      : Date.now();
  }

  const name = (id: string) => state.playerNames?.[id] ?? "Agent";
  const racerOf = (seat: string) => lock.seats?.[seat] ?? seat;
  const lead = () => rules.lead_ms ?? 3000;
  const startMs = () =>
    lock.opens_at ? Date.parse(lock.opens_at) - lead() : serverNow();
  // A paused run holds its clock where it stood. The engine moves its own
  // start forward by the pause, so the clock carries on from here.
  let frozenAt: number | undefined;
  // This phone's last tap, waiting for the engine to say what it was. The lane
  // holds still at the moment of the tap until then (never an old pin).
  let pending: { at: number; seq: number; since: number } | undefined;
  const clockMs = () => frozenAt ?? serverNow() - startMs();
  const pinsOf = (id: string) => lock.pins?.[id] ?? 0;
  const total = () => lock.total ?? pinRules.length;
  // The seat a racer has on the score strip: their colour, and on the TV their
  // place, so each lock stands over its player's card.
  const seat = (id: string) =>
    seatOf(root, state.participantIds, id, lock.racers ?? []);
  const colour = (id: string) => `lr-p${seat(id)}`;
  const counting = () => state.status === "active" && clockMs() < lead();

  // Where a racer's marker and the gold line are now, per mille of the track.
  function sweep(id: string): { marker: number; gold: number; pin: number } {
    const pin = Math.min(pinsOf(id), pinRules.length - 1);
    const rule = pinRules[pin];
    if (pending && Date.now() - pending.since > 1500) pending = undefined;
    const held = phone && id === ctx.characterId ? pending : undefined;
    const now = held ? held.at : clockMs();
    if (!rule) return { marker: 0, gold: 500, pin };
    const since = lock.since?.[id] ?? lead();
    return {
      marker: pinPosition(Math.max(0, now - since), rule.period_ms),
      gold: goldCentre(rule, lock.seed ?? 0, now),
      pin,
    };
  }

  function blocked(id: string): boolean {
    const now = clockMs();
    return (
      now < (lock.jam_until?.[id] ?? 0) ||
      now < (lock.lock_until?.[id] ?? 0) ||
      lock.finish?.[id] !== undefined
    );
  }

  function report(): void {
    if (phone || state.resultHold) return;
    const racers = lock.racers ?? [];
    const best = Math.max(0, ...racers.map(pinsOf));
    tvScores(
      root,
      state.participantIds,
      racers.map((id) => ({
        id,
        score: pinsOf(id),
        of: total(),
        note:
          lock.finish?.[id] !== undefined
            ? "Lock open!"
            : jammed(id)
              ? "Jammed"
              : undefined,
        lead: best > 0 && pinsOf(id) === best,
      })),
    );
  }

  const jammed = (id: string) => clockMs() < (lock.jam_until?.[id] ?? 0);

  function announce(line: string): void {
    flash = line;
    paint?.();
    clearTimeout(flashTimer);
    flashTimer = setTimeout(() => {
      flash = "";
      paint?.();
    }, FLASH_MS);
  }

  async function tap(): Promise<void> {
    if (!phone || state.status !== "active" || counting()) return;
    const me = ctx.characterId;
    if (blocked(me)) return;
    // When it was tapped, on the clock the needle is drawn by. The engine
    // judges by this, limited by when the tap arrived, and only its state
    // says hit or miss.
    const at = Math.max(0, Math.round(clockMs()));
    pending ??= {
      at,
      seq: lock.last?.[me]?.[0] ?? 0,
      since: Date.now(),
    };
    paint?.();
    try {
      const sent = ctx.submit({ tap: true, at_ms: at });
      // Last, because the first sound can hold the phone up.
      fx.tap();
      await sent;
    } catch {
      // A refused tap (jammed, early) simply does nothing.
      pending = undefined;
    }
  }

  // One padlock, cut away to show its tumblers. Drawn once; every frame only
  // changes classes and one custom property, so it is cheap on a phone.
  function lockArt(parent: HTMLElement): {
    paint: (set: number, open: boolean, jam: boolean, mine: boolean) => void;
    wrap: HTMLElement;
    stamp: HTMLElement;
    open: HTMLElement;
  } {
    const wrap = append(parent, "div", "lr-lockwrap");
    lockSerial += 1;
    const id = `lr-g${lockSerial}`;
    const pins = [0, 1, 2, 3]
      .map((i) => {
        const x = 60 + i * 64;
        return (
          `<rect class="lr-shaft" x="${x}" y="190" width="48" height="112" rx="10"/>` +
          `<path class="lr-spring" d="M${x + 24} 300l-10-7 20-7-20-7 20-7"/>` +
          `<g class="lr-pin"><rect class="lr-pinbody" x="${x + 5}" y="244" width="38" height="52" rx="8"/>` +
          `<rect class="lr-pincap" x="${x + 11}" y="249" width="26" height="9" rx="4"/></g>`
        );
      })
      .join("");
    wrap.insertAdjacentHTML(
      "beforeend",
      `<svg class="lr-art" viewBox="0 0 360 400" aria-hidden="true" focusable="false">` +
        `<defs><linearGradient id="${id}-b" x1="0" y1="0" x2="0" y2="1"><stop class="lr-s-hi" offset="0"/><stop class="lr-s-mid" offset="0.45"/><stop class="lr-s-lo" offset="1"/></linearGradient>` +
        `<linearGradient id="${id}-s" x1="0" y1="0" x2="1" y2="0"><stop class="lr-t-lo" offset="0"/><stop class="lr-t-hi" offset="0.4"/><stop class="lr-t-lo" offset="1"/></linearGradient></defs>` +
        `<g class="lr-shackle"><path class="lr-steel" stroke="url(#${id}-s)" d="M96 180V130A84 84 0 0 1 264 130V180"/>` +
        `<path class="lr-steel-line" d="M110 180V130A70 70 0 0 1 250 130V180"/></g>` +
        `<rect class="lr-body" fill="url(#${id}-b)" x="24" y="158" width="312" height="226" rx="34"/>` +
        `<rect class="lr-body-shine" x="40" y="166" width="280" height="10" rx="5"/>` +
        `<rect class="lr-window" x="46" y="186" width="268" height="120" rx="18"/>` +
        `<line class="lr-shear" x1="52" y1="234" x2="308" y2="234"/>${pins}` +
        `<g class="lr-plug"><circle class="lr-plug-rim" cx="180" cy="348" r="32"/>` +
        `<circle class="lr-plug-face" cx="180" cy="348" r="23"/>` +
        `<circle class="lr-keyhole" cx="180" cy="342" r="7"/><rect class="lr-keyhole" x="176" y="342" width="8" height="22" rx="3"/></g>` +
        `</svg>`,
    );
    const art = wrap.querySelector<SVGElement>(".lr-art")!;
    const pinEls = [...wrap.querySelectorAll<SVGElement>(".lr-pin")];
    const stamp = append(
      wrap,
      "span",
      "cf-stamp cf-stamp-danger cf-stamp-m lr-stamp",
      "Jammed.",
    );
    const open = append(
      wrap,
      "span",
      "cf-stamp cf-stamp-gold cf-stamp-m lr-stamp",
      "Lock open!",
    );
    stamp.hidden = true;
    open.hidden = true;
    let turn = -1;
    return {
      wrap,
      stamp,
      open,
      paint(set, isOpen, jam, mine) {
        pinEls.forEach((el, i) => el.classList.toggle("lr-set", i < set));
        art.classList.toggle("lr-open", isOpen);
        art.classList.toggle("lr-jam", jam);
        wrap.classList.toggle("lr-mine", mine);
        const next = isOpen ? 90 : set * 22;
        if (next !== turn) {
          turn = next;
          art.style.setProperty("--turn", `${next}deg`);
        }
        stamp.hidden = !jam || isOpen;
        open.hidden = !isOpen;
      },
    };
  }

  // A racer's lock with the sweep under it: the TV draws one per racer, the
  // phone only its owner's.
  function buildLane(
    parent: HTMLElement,
    id: string,
    big: boolean,
  ): { paint: () => void } {
    const lane = append(parent, "div", `lr-lane ${colour(id)}`);
    // The TV's strip has the name and the count, right under the lane.
    const who = phone
      ? append(append(lane, "div", "lr-plate"), "span", "lr-name")
      : undefined;
    const art = lockArt(lane);
    const count = phone ? append(art.wrap, "span", "lr-count") : undefined;
    const track = append(
      lane,
      "div",
      big ? "lr-track lr-track-big" : "lr-track",
    );
    const gold = append(track, "div", "lr-gold");
    const needle = append(track, "div", "lr-needle");
    return {
      paint() {
        const mine = phone && id === ctx.characterId;
        // The seats and names can land after the board is built.
        lane.classList.remove("lr-p0", "lr-p1", "lr-p2", "lr-p3");
        lane.classList.add(colour(id));
        if (!phone) lane.style.order = String(seat(id));
        if (who) who.textContent = mine ? "You" : name(id);
        const set = pinsOf(id);
        if (count) count.textContent = `${set}/${total()}`;
        const { marker, gold: centre, pin } = sweep(id);
        const rule = pinRules[pin];
        const half = rule ? rule.half_width : 80;
        gold.style.insetInlineStart = `${(centre - half) / 10}%`;
        gold.style.inlineSize = `${(half * 2) / 10}%`;
        needle.style.insetInlineStart = `${marker / 10}%`;
        const done = lock.finish?.[id] !== undefined;
        const jam = jammed(id);
        art.paint(set, done, jam, mine);
        lane.classList.toggle("lr-jam", jam);
        lane.classList.toggle("lr-done", done);
        lane.classList.toggle("lr-wait", counting());
      },
    };
  }

  function buildBoard(panel: HTMLElement): () => void {
    const racers = lock.racers ?? [];
    const shown = phone
      ? [ctx.characterId]
      : [...racers].sort((a, b) => seat(a) - seat(b));
    const head = append(
      phone
        ? panel
        : append(panel, "div", "cf-folder cf-folder-plum lr-folder"),
      "header",
      "lr-head",
    );
    const kicker = append(
      head,
      "p",
      phone ? "lr-kicker" : "cf-folder-tab lr-kicker",
      phone ? HINT : TV_VERB,
    );
    // The TV's clock is in its top band.
    const timer = phone ? append(head, "p", "lr-timer") : undefined;
    timer?.setAttribute("aria-label", "Time remaining");
    const body = phone
      ? panel
      : append(head.parentElement!, "div", "cf-folder-body lr-cells");
    let strip: HTMLElement | undefined;
    if (phone) strip = append(panel, "div", "lr-strip");
    const lanes = append(body, "div", "lr-lanes");
    lanes.dataset.count = String(shown.length);
    const built = shown
      .filter((id) => racers.includes(id) || phone)
      .map((id) => buildLane(lanes, id, phone));
    let button: HTMLButtonElement | undefined;
    let line: HTMLElement | undefined;
    if (phone) {
      line = append(panel, "p", "lr-feedback");
      line.setAttribute("aria-live", "polite");
      button = append(panel, "button", "lr-tap", "TAP");
      button.type = "button";
      button.addEventListener("pointerdown", (event) => {
        event.preventDefault();
        void tap();
      });
      // Keyboard and switch users: a click with no pointer (detail 0).
      button.addEventListener("click", (event) => {
        if (event.detail === 0) void tap();
      });
    }
    const go = append(body, "div", "lr-go");
    const goNum = append(go, "p", "lr-go-num");
    const banner = phone ? undefined : append(panel, "p", "lr-flash");

    built.forEach((entry) => entry.paint());
    const loop = (): void => {
      if (!live) return;
      built.forEach((entry) => entry.paint());
      report();
      const left = Math.max(0, lead() - clockMs());
      const number = Math.ceil(left / 1000);
      if (left > 0 && state.status === "active") {
        goNum.textContent = String(number);
        if (number < lastCount) {
          lastCount = number;
          cue("tick");
        }
        go.classList.add("lr-counting");
      } else {
        if (go.classList.contains("lr-counting") && !started) {
          started = true;
          cue("go");
        }
        go.classList.remove("lr-counting");
      }
      if (button) {
        const stuck = blocked(ctx.characterId) || counting();
        button.disabled = state.status !== "active" || stuck;
        button.classList.toggle("lr-jammed", jammed(ctx.characterId));
        button.textContent = jammed(ctx.characterId)
          ? "JAMMED"
          : counting()
            ? "GET READY"
            : "TAP";
      }
      frame = (view ?? window).requestAnimationFrame(loop);
    };
    if (frame !== undefined) (view ?? window).cancelAnimationFrame(frame);
    loop();

    return () => {
      kicker.textContent = flash || (phone ? HINT : TV_VERB);
      kicker.classList.toggle("lr-kicker-flash", flash !== "");
      if (banner) banner.textContent = "";
      if (line) {
        line.textContent = feedback;
        line.dataset.kind = feedbackKind;
      }
      if (strip) {
        strip.replaceChildren();
        for (const id of racers) {
          if (id === ctx.characterId) continue;
          const chip = append(strip, "span", `lr-chip ${colour(id)}`);
          append(chip, "span", "lr-chip-name", name(id));
          append(chip, "span", "lr-chip-pins", `${pinsOf(id)}/${total()}`);
        }
      }
      countdown?.cancel();
      if (state.status === "active" && state.deadlineAt) {
        countdown = useCountdown({
          deadlineAt: state.deadlineAt,
          view,
          now: serverNow,
          onTick: (remaining) => {
            const play = Math.min(
              remaining,
              Date.parse(state.deadlineAt ?? "") -
                (lock.opens_at ? Date.parse(lock.opens_at) : 0),
            );
            const time = formatRemaining(
              Number.isFinite(play) ? Math.max(0, play) : remaining,
            );
            if (timer) timer.textContent = time;
            else tvClock(root, time, remaining <= HURRY_MS);
            panel.classList.toggle("lr-hurry", remaining <= HURRY_MS);
            if (!phone) countDown(remaining);
          },
        });
      }
    };
  }

  function countDown(remaining: number): void {
    if (remaining > 0 && remaining <= HURRY_MS && !hurried) {
      hurried = true;
      if (remaining > HURRY_MS - 2_000) say("hurry");
    }
    const second = Math.ceil(remaining / 1000);
    if (second > 0 && second <= URGENT_SECONDS && second < lastUrgent) {
      lastUrgent = second;
      cue("urgent");
    }
    if (remaining <= 0 && !whistled) {
      whistled = true;
      cue("time-up");
    }
  }

  // The result, by pins: "4 pins in 31.2 s" for a lock opened, else "3 pins".
  function summary(seat: string): string {
    const id = racerOf(seat);
    const done = lock.finish?.[id];
    const set = pinsOf(id);
    const pins = `${set} ${set === 1 ? "pin" : "pins"}`;
    return done === undefined
      ? pins
      : `${pins} in ${((done - lead()) / 1000).toFixed(1)} s`;
  }

  function renderResult(
    parent: HTMLElement,
    held: NonNullable<MiniGameContext["state"]["resultHold"]>,
  ): void {
    append(parent, "p", "lr-kicker lr-result-kicker", "Time. Hands off.");
    const top = held.standing[0] ?? [];
    const level = top.length !== 1;
    const mine = held.claimCounts?.[ctx.participantId];
    if (phone) {
      const me = ctx.characterId;
      const cell = append(parent, "div", `lr-lane ${colour(me)}`);
      const count = mine ?? pinsOf(me);
      lockArt(cell).paint(count, count === total(), false, true);
      append(
        parent,
        "p",
        "lr-tally",
        mine === undefined
          ? ""
          : `You set ${mine} ${mine === 1 ? "pin" : "pins"}.`,
      );
      append(
        parent,
        "p",
        "",
        level
          ? "A tie. Nobody gets the sleuth."
          : "Eyes on the TV for the standing.",
      );
      if (readyRequested || held.myReady === true) {
        append(parent, "p", "locked-in", "✓ You're ready.");
      } else if (ctx.markReady) {
        const ready = append(parent, "button", "", "I'm ready");
        ready.type = "button";
        ready.disabled = held.paused === true;
        ready.addEventListener("click", () => {
          readyRequested = true;
          render();
          void ctx.markReady?.(held.phaseEntry).catch(() => {
            readyRequested = false;
            render();
          });
        });
      }
      return;
    }
    if (!whistled) {
      whistled = true;
      cue("time-up");
    }
    if (resultStart?.phaseEntry !== held.phaseEntry) {
      resultStart = { phaseEntry: held.phaseEntry, time: Date.now() };
      say(level ? "level" : "crowned");
    }
    const payoff = append(parent, "div", "lr-payoff");
    const stage = append(payoff, "div", "lr-payoff-art");
    append(stage, "div", "lr-flood");
    append(stage, "div", "lr-rays");
    const winners = top;
    stage.dataset.count = String(winners.length);
    payoff.dataset.tie = level ? "1" : "0";
    const locks = winners.map((seat) => {
      const id = racerOf(seat);
      const cell = append(stage, "div", `lr-lane ${colour(id)}`);
      // A tie names nobody here: the standing under it carries the names.
      if (!level) {
        const plate = append(cell, "div", "lr-plate");
        append(plate, "span", "lr-name", name(id));
      }
      const art = lockArt(cell);
      const count = held.claimCounts?.[seat] ?? pinsOf(id);
      append(art.wrap, "span", "lr-count", `${count}/${total()}`);
      art.paint(count, false, false, false);
      return { art, count };
    });
    // The lock swings open once the room has had a look at it closed.
    const swing = (): void =>
      locks.forEach(({ art, count }) =>
        art.paint(count, count === total(), false, false),
      );
    if (view && prefersReducedMotion(view)) swing();
    else standingTimers.push(setTimeout(swing, 600));
    const board = append(payoff, "div", "lr-payoff-board");
    showStandings(board, {
      standing:
        held.standing.length > 0 || !lock.racers?.length
          ? held.standing
          : [lock.racers],
      name: (seat) => {
        const counts = held.claimCounts?.[seat];
        const text = summary(seat);
        // The engine's count, if the screen missed the last tap.
        const pins =
          counts !== undefined && counts !== pinsOf(racerOf(seat))
            ? `${counts} ${counts === 1 ? "pin" : "pins"}`
            : text;
        return `${name(racerOf(seat))}: ${pins}`;
      },
      headline: level
        ? "A tie. Nobody gets the sleuth."
        : `${nameList(top.map((seat) => name(racerOf(seat))))} ${top.length > 1 ? "win" : "wins"}. +1 sleuth`,
      nobody: level,
      elapsedMs: Date.now() - resultStart.time,
      timers: standingTimers,
    });
  }

  function render(): void {
    if (!live) return;
    const held = state.resultHold;
    const next = held
      ? JSON.stringify([
          "result",
          held.standing,
          held.claimCounts,
          held.myReady,
          held.paused,
          state.playerNames,
          readyRequested,
          lock.finish,
        ])
      : lock.racers
        ? ["board", lock.racers.join(",")].join(":")
        : "wait";
    if (next !== drawn) {
      drawn = next;
      countdown?.cancel();
      standingTimers.splice(0).forEach(clearTimeout);
      if (frame !== undefined) (view ?? window).cancelAnimationFrame(frame);
      frame = undefined;
      paint = undefined;
      root.replaceChildren();
      const panel = append(
        root,
        "section",
        `lr ${phone ? "lr-phone" : "lr-tv"}${held ? " lr-result" : ""}`,
      );
      if (held) renderResult(panel, held);
      else if (lock.racers) paint = buildBoard(panel);
      else
        append(panel, "p", "lr-wait-line", "Hold still. I am oiling the lock.");
    }
    paint?.();
  }

  function update(next: MiniGameContext["state"]): void {
    if (next.status === "paused") frozenAt ??= clockMs();
    else frozenAt = undefined;
    state = next;
    const incoming = next.runtimeState as Lock | undefined;
    if (incoming?.racers) {
      const before = lock;
      const known = before.racers !== undefined;
      lock = incoming;
      if (known) react(before, incoming);
      const mine = incoming.last?.[ctx.characterId]?.[0] ?? 0;
      if (pending && mine !== pending.seq) pending = undefined;
    }
    render();
  }

  // What changed since the last state: feedback for the player, cues and
  // Vesper for the room.
  function react(before: Lock, now: Lock): void {
    for (const id of now.racers ?? []) {
      const was = before.last?.[id]?.[0] ?? 0;
      const [seq, kind] = now.last?.[id] ?? [0, ""];
      if (seq === was || !kind) continue;
      const mine = id === ctx.characterId;
      if (phone && mine) {
        if (kind === "hit") {
          fx.right();
          feedback = `Pin ${pinsOf(id)} set!`;
          feedbackKind = "good";
        } else if (kind === "open") {
          fx.right();
          feedback = "Lock open!";
          feedbackKind = "good";
        } else if (kind === "jam") {
          fx.wrong();
          feedback = "Two misses in a row. Jammed for two seconds.";
          feedbackKind = "bad";
        } else {
          fx.wrong();
          feedback =
            kind === "drop" ? "Missed. You dropped a pin." : "Missed the gold.";
          feedbackKind = "bad";
        }
      }
      if (!phone) {
        const who = name(id);
        if (kind === "open") {
          announce(`${who} opened the lock!`);
          cue("open");
          say("open", who);
        } else if (kind === "hit") {
          cue("hit");
          const first =
            Object.values(now.hits ?? {}).reduce((a, b) => a + b, 0) === 1;
          if (first) say("first", who);
          else if (pinsOf(id) === total() - 1) {
            announce(`${who}: one pin left!`);
            say("last", who);
          }
        } else if (kind === "jam") {
          cue("slip");
          announce(`${who} is jammed!`);
          say("jam", who);
        } else {
          cue("slip");
          say("drop", who);
        }
      }
    }
  }

  update(state);
  if (!phone && !state.resultHold && !said.has("count")) say("count");
  return {
    update,
    handleEvent() {},
    unmount() {
      live = false;
      clearTimeout(flashTimer);
      standingTimers.splice(0).forEach(clearTimeout);
      if (frame !== undefined) (view ?? window).cancelAnimationFrame(frame);
      if (!phone) hostSays(root, "");
      countdown?.cancel();
      root.replaceChildren();
    },
  };
}

export default defineRenderer({
  gameId: GAME_ID,
  phone: { mount },
  sharedDisplay: { mount },
  host: { mount },
});
