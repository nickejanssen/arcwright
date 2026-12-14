// The lock: a needle sweeps a brass plate, and each player taps to drop their
// pin on the gold line. Steady Hands plays three pins after a 3-2-1, each
// faster with a narrower gold; the tie-break plays one. The engine judges every
// tap from the time the phone reports and ranks the players; this screen only
// draws the sweep and what the engine has said.

import {
  createSubmissionGuard,
  defineRenderer,
  el,
  on,
  prefersReducedMotion,
  setHidden,
  setText,
  type MiniGameContext,
  type SubmissionGuard,
  type SurfaceLifecycle,
} from "@arcwright/mini-game-kit";

interface Wording {
  gameId: string;
  title: string;
  // Who may not play this one, in the words their phone shows.
  watching: string;
  // A round of the evening, not a tie-break: the phone asks for "I'm ready".
  round: boolean;
}

// One pin: its live window in ms from the start, its sweep period, and its
// gold line and drawn half width in per mille of the track.
interface Pin {
  start: number;
  end: number;
  period: number;
  target: number;
  halfWidth: number;
}

interface Course {
  lead: number;
  pins: Pin[];
}

type Moment =
  | { kind: "count"; left: number }
  | { kind: "live"; pin: number; left: number }
  | { kind: "between"; pin: number; left: number }
  | { kind: "over" };

type Mark = number | (number | null)[];

const TRACK = 1000;
const CUE_EVENT = "mini-game-cue";
// The same switch every mini-game phone screen reads.
const MUTED_KEY = "mini-game-muted";
// Vesper's reactions on the TV. Draft lines for the founder's review.
const VESPER = {
  count: "Steady now. I've seen surgeons with worse hands. Not many.",
  live: "Gold line. Not near it. On it.",
  bullseye: "Dead centre. Show-off.",
  wide: "That pin is in another postcode.",
  between: "Next one's faster. Obviously.",
  reveal: "Let's see whose hands are steady and whose are merely present.",
};

function ids(value: unknown): string[] {
  return Array.isArray(value)
    ? value.filter((id) => typeof id === "string")
    : [];
}

function int(value: unknown, fallback: number): number {
  return typeof value === "number" && Number.isFinite(value) ? value : fallback;
}

export function course(
  rules: Record<string, unknown>,
  duration: number,
): Course {
  const pins = rules.pins;
  if (Array.isArray(pins) && pins.length > 0) {
    const lead = int(rules.lead_ms, 0);
    const pinMs = int(rules.pin_ms, duration);
    const live = int(rules.live_ms, pinMs);
    return {
      lead,
      pins: pins.map((entry, index) => {
        const pin = (entry ?? {}) as Record<string, unknown>;
        const start = lead + index * pinMs;
        return {
          start,
          end: start + live,
          period: int(pin.period_ms, 2000),
          target: int(pin.target, 500),
          halfWidth: int(pin.half_width, 100),
        };
      }),
    };
  }
  // One press: the gold is the middle and its width is set in ms.
  const period = int(rules.period_ms, 2000);
  return {
    lead: 0,
    pins: [
      {
        start: 0,
        end: duration,
        period,
        target: 500,
        halfWidth: (int(rules.target_half_width_ms, 100) * 2 * TRACK) / period,
      },
    ],
  };
}

// Where the needle is on a pin, in per mille: the left edge when the pin goes
// live, across and back once a period. The engine uses the same sweep.
export function needle(pin: Pin, at: number): number {
  const phase = (((at - pin.start) % pin.period) + pin.period) % pin.period;
  return TRACK - Math.abs((2 * TRACK * phase) / pin.period - TRACK);
}

export function moment(c: Course, ms: number): Moment {
  if (ms < c.lead) return { kind: "count", left: c.lead - ms };
  for (const [index, pin] of c.pins.entries()) {
    if (ms < pin.start)
      return { kind: "between", pin: index - 1, left: pin.start - ms };
    if (ms < pin.end) return { kind: "live", pin: index, left: pin.end - ms };
  }
  return { kind: "over" };
}

// The needle's position in whole per mille, rounded down exactly as the
// engine scores it; the drawn needle moves smoothly between these.
export function judged(pin: Pin, at: number): number {
  const phase = (((at - pin.start) % pin.period) + pin.period) % pin.period;
  return TRACK - Math.abs(Math.floor((2 * TRACK * phase) / pin.period) - TRACK);
}

// How far a tap was from the gold line, as the engine counts it: per mille of
// the track, the whole track for a missed pin.
export function miss(
  c: Course,
  index: number,
  mark: number | null | undefined,
): number {
  const pin = c.pins[index];
  if (mark === null || mark === undefined || !pin) return TRACK;
  return Math.abs(judged(pin, mark) - pin.target);
}

function marksOf(c: Course, mark: Mark | undefined): (number | null)[] {
  if (mark === undefined) return c.pins.map(() => null);
  return Array.isArray(mark) ? mark : [mark];
}

function verdict(pin: Pin, off: number): { word: string; tone: string } {
  if (off <= pin.halfWidth / 3) return { word: "Bullseye", tone: "best" };
  if (off <= pin.halfWidth) return { word: "Gold", tone: "gold-tap" };
  if (off <= pin.halfWidth * 2) return { word: "Close", tone: "close" };
  return { word: "Wide", tone: "wide" };
}

function percent(value: number): string {
  return `${(Math.max(0, Math.min(TRACK, value)) / 10).toFixed(2)}%`;
}

function seconds(ms: number): string {
  return String(Math.max(0, Math.ceil(ms / 1000)));
}

function mount(
  wording: Wording,
  root: HTMLElement,
  ctx: MiniGameContext,
): SurfaceLifecycle {
  const doc = root.ownerDocument;
  const view = doc.defaultView!;
  const tv = ctx.surface === "shared_display";
  const duration = ctx.definition.duration_seconds * 1000;
  const plan = course(ctx.definition.rules, duration);
  const many = plan.pins.length > 1;

  // Shared parts: the plate, its gold band and its needle.
  const pinTitle = el(doc, "h2", { class: "lk-pin" });
  const pips = el(doc, "ol", { class: "lk-pips", "aria-hidden": "true" });
  const clock = el(doc, "p", { class: "lk-clock", "aria-hidden": "true" });
  const head = el(doc, "header", { class: "lk-head" }, [pinTitle, pips, clock]);
  const gold = el(doc, "div", { class: "lk-gold" }, [
    el(doc, "span", { class: "lk-line" }),
  ]);
  const hand = el(doc, "div", { class: "lk-needle" });
  const count = el(doc, "p", { class: "lk-count", "aria-hidden": "true" });
  const field = el(doc, "div", { class: "lk-field", "aria-hidden": "true" }, [
    gold,
    hand,
    count,
  ]);
  const board = el(doc, "div", { class: "lk-board" }, [field]);
  const status = el(doc, "p", { class: "lk-status", role: "status" });
  const vesper = el(doc, "p", { class: "lk-vesper" });
  const reveal = el(doc, "ol", { class: "lk-reveal" });
  const tap = el(doc, "button", { type: "button", class: "sh-button lk-tap" }, [
    "Tap",
  ]);
  const ready = el(doc, "button", { type: "button", class: "sh-button" }, [
    "I'm ready",
  ]);
  const panel = el(
    doc,
    "section",
    {
      class: `lk ${tv ? "lk-tv" : "lk-phone"}`,
      "aria-label": wording.title,
    },
    tv
      ? [head, board, reveal, status, vesper]
      : [
          el(doc, "h2", { class: "lk-title" }, [wording.title]),
          head,
          board,
          status,
          tap,
          ready,
        ],
  );
  root.append(panel);
  // The phone clicks and buzzes on a tap unless its player muted it; the TV
  // plays every other sound.
  const muteSwitch = el(doc, "button", { type: "button", class: "lk-mute" });
  if (!tv) panel.append(muteSwitch);
  const muted = () => {
    try {
      return view.localStorage.getItem(MUTED_KEY) === "1";
    } catch {
      return false;
    }
  };
  const labelMute = () => {
    setText(muteSwitch, muted() ? "Sound off" : "Sound on");
    muteSwitch.setAttribute("aria-pressed", String(!muted()));
  };
  labelMute();
  let audio: AudioContext | undefined;
  function click(): void {
    if (muted()) return;
    view.navigator.vibrate?.(15);
    try {
      // Made on the first tap, which the browser counts as the player's own.
      audio ??= view.AudioContext ? new view.AudioContext() : undefined;
      if (!audio) return;
      const start = audio.currentTime;
      const source = audio.createOscillator();
      const gain = audio.createGain();
      source.frequency.value = 660;
      gain.gain.setValueAtTime(0.08, start);
      gain.gain.exponentialRampToValueAtTime(0.0008, start + 0.06);
      source.connect(gain);
      gain.connect(audio.destination);
      source.start(start);
      source.stop(start + 0.06);
    } catch {
      // A phone that will not make a sound still plays the game.
    }
  }

  let state = ctx.state;
  let frame = 0;
  let readyFor: number | undefined;
  // The needle's time as last painted: what the player saw when they tapped.
  let shownMs: number | undefined;
  // This phone's taps, by pin: the time sent, its request and whether it failed.
  const mine: (number | undefined)[] = plan.pins.map(() => undefined);
  const failed: boolean[] = plan.pins.map(() => false);
  const refused: boolean[] = plan.pins.map(() => false);
  const retried: boolean[] = plan.pins.map(() => false);
  // An earlier pin's lost tap still counts if it arrives later: the engine
  // judges it at the time the phone saw. These are sent again, once on their
  // own when the next pin comes and again with each later tap.
  const carried: boolean[] = plan.pins.map(() => false);
  function resendEarlier(before: number, onlyOnce: boolean): void {
    for (let i = 0; i < before; i += 1) {
      if (!failed[i] || guardOf(i).isPending()) continue;
      if (onlyOnce && carried[i]) continue;
      carried[i] = true;
      void send(i);
    }
  }
  const guards: SubmissionGuard[] = plan.pins.map(() => {
    let sent: string | undefined;
    return createSubmissionGuard({
      submit: (id, payload) => ctx.submit(payload, (sent ??= id)),
    });
  });
  // A course always has at least one pin; an index past the end is the last.
  const last = plan.pins.length - 1;
  const pinOf = (index: number) =>
    plan.pins[Math.min(Math.max(index, 0), last)] as Pin;
  const guardOf = (index: number) =>
    guards[Math.min(Math.max(index, 0), last)] as SubmissionGuard;
  // Taps the TV has already landed, so each lands once, with one sound.
  const landed = new Set<string>();
  // The pins whose sweep the TV has already scored.
  const swept = new Set<number>();
  const drawn = new Map<string, string>();
  let revealedFor: number | undefined;
  let shownCount = "";
  let lastVesper = VESPER.count;
  const name = (id: string) => state.playerNames?.[id] ?? "Detective";

  function elapsed(): number {
    const sample = state.clock;
    const now = sample
      ? sample.serverMs + view.performance.now() - sample.localMs
      : view.Date.now();
    return Math.max(0, now - Date.parse(state.deadlineAt ?? "") + duration);
  }

  function eligible(): boolean {
    const seats = state.runtimeState?.eligible as
      | Record<string, boolean>
      | undefined;
    return !tv && seats?.[ctx.characterId] === true;
  }

  // Everyone's taps the engine has taken, by participant and pin.
  function taps(): Record<string, (number | null)[]> {
    const raw = state.runtimeState?.taps;
    return raw && typeof raw === "object"
      ? (raw as Record<string, (number | null)[]>)
      : {};
  }

  function tappedPin(index: number): boolean {
    if (mine[index] !== undefined) return true;
    if (!many)
      return (
        guardOf(0).hasSubmitted() ||
        state.mySubmissions.some((entry) => entry.isAccepted)
      );
    const row = taps()[ctx.participantId];
    return Array.isArray(row) && typeof row[index] === "number";
  }

  // Movement through the browser's own animations (the stylesheet has none),
  // and none at all for a player who asked for less motion.
  function motion(
    node: HTMLElement,
    frames: Keyframe[],
    options: KeyframeAnimationOptions,
  ): Animation | null {
    const still =
      prefersReducedMotion(view) ||
      doc.documentElement.dataset.reduceMotion === "always";
    return !still && typeof node.animate === "function"
      ? node.animate(frames, options)
      : null;
  }

  function cue(kind: string): void {
    root.dispatchEvent(
      new view.CustomEvent(CUE_EVENT, { bubbles: true, detail: kind }),
    );
  }

  const lanes = new Map<string, HTMLElement>();
  function lane(id: string, index: number): HTMLElement {
    let row = lanes.get(id);
    if (!row) {
      row = el(doc, "div", { class: `lk-lane lk-p${index % 4}` }, [
        el(doc, "p", { class: "lk-name" }, [name(id)]),
        el(doc, "div", { class: "lk-rail" }),
      ]);
      lanes.set(id, row);
      board.append(row);
    }
    // Names can arrive after the lane is drawn.
    setText(row.querySelector<HTMLElement>(".lk-name")!, name(id));
    return row;
  }

  function drawPips(index: number, rows: (number | null)[][]): void {
    pips.replaceChildren(
      ...plan.pins.map((_, i) => {
        const done = i < index || rows.some((row) => row[i] !== null);
        return el(doc, "li", {
          class: `lk-pip${i === index ? " lk-pip-now" : done ? " lk-pip-done" : ""}`,
        });
      }),
    );
  }

  function landing(pin: Pin, mark: number, labelled: boolean): HTMLElement {
    const at = needle(pin, mark);
    const off = Math.round(Math.abs(at - pin.target));
    const { word, tone } = verdict(pin, off);
    const drop = el(doc, "span", { class: `lk-drop lk-${tone}` });
    drop.style.insetInlineStart = percent(at);
    if (labelled) {
      const label = el(
        doc,
        "span",
        {
          class: `lk-drop-label ${at < 500 ? "lk-right" : "lk-left"}`,
        },
        [off === 0 ? word : `${word} ${off}`],
      );
      drop.append(label);
    }
    return drop;
  }

  // The TV during play: a lane per contender, each with its taps on this pin.
  function drawTv(ms: number): void {
    const now = moment(plan, ms);
    const index =
      now.kind === "live" || now.kind === "between"
        ? Math.max(0, now.pin)
        : now.kind === "count"
          ? 0
          : plan.pins.length - 1;
    const pin = pinOf(index);
    const contenders = ids(state.runtimeState?.contenders);
    const all = taps();
    const pressed = ids(state.runtimeState?.pressed);
    drawPips(
      index,
      contenders.map((id) => all[id] ?? []),
    );
    setText(
      pinTitle,
      many ? `Pin ${index + 1} of ${plan.pins.length}` : "One pin. One tap.",
    );
    setText(
      clock,
      now.kind === "live" ? seconds(now.left) : now.kind === "over" ? "0" : "",
    );
    gold.style.insetInlineStart = percent(pin.target - pin.halfWidth);
    gold.style.inlineSize = percent(2 * pin.halfWidth);
    const live = now.kind === "live";
    setHidden(hand, !live);
    if (live) hand.style.insetInlineStart = percent(needle(pin, ms));
    if (live && !swept.has(index)) {
      swept.add(index);
      cue("sweep");
    }
    countDown(now);

    let best: { id: string; off: number } | undefined;
    let wide = false;
    for (const [i, id] of contenders.entries()) {
      const row = lane(id, i);
      const rail = row.querySelector(".lk-rail")!;
      const mark = all[id]?.[index];
      const done = many ? typeof mark === "number" : pressed.includes(id);
      row.classList.toggle("lk-in", done);
      // A lane is drawn again only when what is on it changes.
      const shown = `${index}:${typeof mark === "number" ? mark : done}`;
      const fresh = drawn.get(id) !== shown;
      if (fresh) {
        drawn.set(id, shown);
        rail.replaceChildren();
      }
      if (typeof mark === "number") {
        const key = `${id}:${index}`;
        if (fresh) {
          const drop = landing(pin, mark, true);
          rail.append(drop);
          if (!landed.has(key))
            motion(
              drop,
              [
                { transform: "translate(-50%, -50%) scale(2.4)" },
                { transform: "translate(-50%, -50%) scale(1)" },
              ],
              { duration: 300, easing: "ease-out" },
            );
        }
        const off = miss(plan, index, mark);
        // Gold rings out; anything else is the dull click of a pin set.
        if (!landed.has(key)) {
          landed.add(key);
          cue(off <= pin.halfWidth ? "bullseye" : "lock");
        }
        if (!best || off < best.off) best = { id, off };
        if (off > pin.halfWidth * 2) wide = true;
      } else if (done && fresh) {
        rail.append(el(doc, "span", { class: "lk-waiting" }, ["Locked in"]));
      }
    }
    for (const [id, row] of lanes) {
      if (!contenders.includes(id)) {
        row.remove();
        drawn.delete(id);
        lanes.delete(id);
      }
    }

    if (now.kind === "count") {
      setText(status, "Get ready. Tap when the needle crosses the gold line.");
      lastVesper = VESPER.count;
    } else if (now.kind === "live") {
      const waiting = contenders.filter((id) =>
        many ? typeof all[id]?.[index] !== "number" : !pressed.includes(id),
      );
      setText(
        status,
        waiting.length === 0
          ? "Everyone's in."
          : `Waiting on ${waiting.map(name).join(", ")}.`,
      );
      if (best && best.off <= pin.halfWidth / 3) lastVesper = VESPER.bullseye;
      else if (wide) lastVesper = VESPER.wide;
      else if (!best) lastVesper = VESPER.live;
    } else if (now.kind === "between") {
      setText(
        status,
        best
          ? `Pin ${index + 1} to ${name(best.id)}. Next pin in ${seconds(now.left)}: faster, smaller gold.`
          : `Nobody tapped pin ${index + 1}. Next pin in ${seconds(now.left)}.`,
      );
      lastVesper = VESPER.between;
    } else {
      setText(status, "Time. Counting the pins.");
    }
    setText(vesper, `Vesper: ${lastVesper}`);
  }

  // The 3-2-1, with a beat on each number.
  function countDown(now: Moment): void {
    const shown = now.kind === "count" ? seconds(now.left) : "";
    setHidden(count, now.kind !== "count");
    if (shown === shownCount) return;
    shownCount = shown;
    setText(count, shown);
    if (shown && tv) cue("tick");
    if (shown)
      motion(
        count,
        [
          { transform: "translate(-50%, -50%) scale(1.4)" },
          { transform: "translate(-50%, -50%) scale(1)" },
        ],
        { duration: 450, easing: "ease-out" },
      );
  }

  function winnerLine(standing: string[][], everyone: number): string {
    const top = standing[0] ?? [];
    if (!wording.round) {
      return top.length > 1 ? "Dead level." : `${name(top[0] ?? "")} takes it.`;
    }
    // As the engine pays it: the top tier, unless it holds everyone.
    if (standing.length < 2 || top.length >= everyone) {
      return "Nobody pulled ahead. No extra sleuth this time.";
    }
    if (top.length === 1)
      return `${name(top[0] ?? "")} takes the extra sleuth.`;
    const names = top.map(name);
    return `${names.slice(0, -1).join(", ")} and ${names[names.length - 1]} share it.`;
  }

  // The result: worst first, one row at a time, the winner stamped last.
  function drawReveal(): void {
    const result = state.resultHold!;
    const marks = result.landingMarks ?? {};
    const order = result.standing.flat();
    const top = new Set(result.standing[0] ?? []);
    const shared =
      wording.round && (result.standing.length < 2 || top.size >= order.length);
    setText(pinTitle, many ? "The pins are in" : "The pin is in");
    pips.replaceChildren();
    setText(clock, "");
    setText(status, winnerLine(result.standing, order.length));
    setText(vesper, `Vesper: ${VESPER.reveal}`);
    // Drawn once, so a ready tap elsewhere never restarts the reveal.
    if (revealedFor === result.phaseEntry) {
      // Names that arrive late are written in without replaying the reveal.
      for (const row of reveal.querySelectorAll<HTMLElement>(".lk-row-name"))
        setText(row, name(row.dataset.id ?? ""));
      return;
    }
    revealedFor = result.phaseEntry;
    cue("reveal");
    const step = 900;
    const wipes: (Animation | null)[] = [];
    const wipe = (node: HTMLElement, delay: number) =>
      wipes.push(
        motion(
          node,
          [{ clipPath: "inset(0 100% 0 0)" }, { clipPath: "inset(0 0 0 0)" }],
          { duration: 500, delay, easing: "ease-out", fill: "backwards" },
        ),
      );
    reveal.replaceChildren(
      ...order.map((id, rank) => {
        // Players level with each other share a place.
        const tier = result.standing.findIndex((t) => t.includes(id));
        const place = result.standing
          .slice(0, tier)
          .reduce((sum, t) => sum + t.length, 0);
        const mark = marks[id];
        const row = marksOf(plan, mark);
        const total = row.reduce<number>(
          (sum, value, i) => sum + miss(plan, i, value),
          0,
        );
        const item = el(
          doc,
          "li",
          {
            class: `lk-row${top.has(id) && !shared ? " lk-winner" : ""}`,
          },
          [
            el(doc, "span", { class: "lk-place" }, [String(place + 1)]),
            el(doc, "span", { class: "lk-row-name", "data-id": id }, [
              name(id),
            ]),
            el(doc, "span", { class: "lk-row-pins" }, [
              mark === undefined
                ? "No tap"
                : row
                    .map((value, i) =>
                      value === null ? "miss" : String(miss(plan, i, value)),
                    )
                    .join(" · "),
            ]),
            el(doc, "span", { class: "lk-row-total" }, [
              mark === undefined ? "" : `${total} off`,
            ]),
          ],
        );
        // The last place shows first and the top of the table last.
        wipe(item, (order.length - 1 - rank) * step);
        return item;
      }),
    );
    wipe(status, order.length * step);
    // One winner springs the lock; a shared or empty top is only stamped.
    const opened = top.size === 1 && !shared;
    view.setTimeout(
      () => panel.isConnected && cue(opened ? "unlock" : "stamp"),
      order.length * step,
    );
    // A browser that holds animations back (a hidden tab) still shows the
    // whole table once the reveal's time is up.
    view.setTimeout(
      () => wipes.forEach((wipe) => wipe?.finish()),
      order.length * step + 1500,
    );
  }

  // The phone during play.
  function drawPhone(ms: number): void {
    const now = moment(plan, ms);
    const contender = eligible();
    const index =
      now.kind === "live" || now.kind === "between"
        ? Math.max(0, now.pin)
        : now.kind === "count"
          ? 0
          : plan.pins.length - 1;
    const pin = pinOf(index);
    if (contender && state.status === "active") resendEarlier(index, true);
    const lost = failed.findIndex((gone, i) => gone && i < index);
    setHidden(head, !contender);
    setHidden(board, !contender);
    setHidden(tap, !contender || state.status !== "active");
    drawPips(index, [plan.pins.map((_, i) => (tappedPin(i) ? 0 : null))]);
    setText(
      pinTitle,
      many ? `Pin ${index + 1} of ${plan.pins.length}` : "One tap",
    );
    setText(clock, now.kind === "live" ? seconds(now.left) : "");
    gold.style.insetInlineStart = percent(pin.target - pin.halfWidth);
    gold.style.inlineSize = percent(2 * pin.halfWidth);
    const live = now.kind === "live";
    const done = tappedPin(index);
    const sent = mine[index];
    setHidden(hand, !live && sent === undefined);
    if (live || sent !== undefined)
      hand.style.insetInlineStart = percent(needle(pin, sent ?? ms));
    hand.classList.toggle("lk-needle-set", sent !== undefined);
    countDown(now);
    tap.disabled =
      !live || done || guardOf(index).isPending() || state.status !== "active";
    setText(
      tap,
      failed[index] ? "Send again" : done ? "Locked in" : live ? "Tap" : "Wait",
    );
    if (failed[index])
      tap.disabled = guardOf(index).isPending() || state.status !== "active";
    tap.classList.toggle("lk-tap-locked", done && !failed[index]);

    let words: string;
    if (state.status === "paused") words = "Paused.";
    else if (!contender) words = wording.watching;
    else if (failed[index])
      words = "The tap did not go through. Send it again.";
    else if (refused[index]) words = "That tap did not count.";
    else if (lost >= 0)
      words = `Your pin ${lost + 1} tap has not gone through yet. It goes again with your next tap.`;
    else if (now.kind === "count") words = "Get ready. Thumb over the button.";
    else if (now.kind === "over") words = "All in. Eyes on the TV.";
    else if (done && sent !== undefined) {
      const off = Math.abs(judged(pin, sent) - pin.target);
      const { word } = verdict(pin, off);
      words =
        now.kind === "between"
          ? `${word}. Next pin in ${seconds(now.left)}: faster, smaller gold.`
          : `Locked in. ${word}.`;
    } else if (done) words = "Locked in.";
    else if (now.kind === "between")
      words = `Missed that one. Next pin in ${seconds(now.left)}.`;
    else words = "Tap when the needle crosses the gold line.";
    setText(status, words);
  }

  function tick(): void {
    const ms = elapsed();
    if (Number.isFinite(ms)) {
      shownMs = ms;
      if (tv) drawTv(ms);
      else drawPhone(ms);
    }
    if (state.status === "active" && ms < duration)
      frame = view.requestAnimationFrame(tick);
  }

  function render(): void {
    view.cancelAnimationFrame(frame);
    const result = state.resultHold;
    panel.classList.toggle("lk-result", Boolean(result));
    const mayReady = wording.round && !tv && Boolean(ctx.markReady);
    setHidden(ready, !result || !mayReady);
    setHidden(reveal, !result);
    setHidden(board, Boolean(result));
    if (result) {
      ready.disabled =
        result.paused === true ||
        result.myReady === true ||
        readyFor === result.phaseEntry;
      if (tv) {
        setHidden(head, false);
        drawReveal();
      } else {
        setHidden(head, true);
        setHidden(tap, true);
        setText(status, "Eyes on the TV.");
      }
      return;
    }
    tick();
  }

  const disconnect = on(tap, "click", async () => {
    const ms = shownMs ?? elapsed();
    const now = moment(plan, ms);
    if (state.status !== "active" || !eligible() || !Number.isFinite(ms))
      return;
    const index =
      now.kind === "live" || now.kind === "between" ? Math.max(0, now.pin) : -1;
    if (index < 0) return;
    resendEarlier(index, false);
    // A failed send is sent again as it was, whatever the needle does now.
    if (!failed[index] && (now.kind !== "live" || tappedPin(index))) return;
    mine[index] ??= Math.floor(ms);
    if (!failed[index]) click();
    await send(index);
  });

  async function send(index: number): Promise<void> {
    failed[index] = false;
    render();
    try {
      const response = await guardOf(index).submit({
        tap: true,
        offset_ms: mine[index]!,
      });
      // The engine refused it (it came too early): that is final.
      refused[index] = response !== null && response.isAccepted !== true;
    } catch {
      failed[index] = true;
      // One quiet second try, so a dropped packet does not cost the pin.
      if (!retried[index]) {
        retried[index] = true;
        view.setTimeout(() => {
          if (panel.isConnected && failed[index]) void send(index);
        }, 700);
      }
    }
    if (panel.isConnected) render();
  }

  const disconnectReady = on(ready, "click", async () => {
    const hold = state.resultHold;
    if (!hold || !ctx.markReady) return;
    readyFor = hold.phaseEntry;
    ready.disabled = true;
    try {
      await ctx.markReady(hold.phaseEntry);
    } catch {
      readyFor = undefined;
      if (panel.isConnected) render();
    }
  });

  const disconnectMute = on(muteSwitch, "click", () => {
    try {
      view.localStorage.setItem(MUTED_KEY, muted() ? "0" : "1");
    } catch {
      // Storage is closed to this page; the switch does nothing.
    }
    labelMute();
  });

  render();
  return {
    update(next) {
      state = next;
      render();
    },
    handleEvent() {},
    unmount() {
      view.cancelAnimationFrame(frame);
      disconnect();
      disconnectReady();
      disconnectMute();
      panel.remove();
    },
  };
}

export function precisionRenderer(wording: Wording) {
  const surface = {
    mount: (root: HTMLElement, ctx: MiniGameContext) =>
      mount(wording, root, ctx),
  };
  return defineRenderer({
    gameId: wording.gameId,
    phone: surface,
    sharedDisplay: surface,
    host: surface,
  });
}

export default precisionRenderer({
  gameId: "pin-precision",
  title: "Sudden Death",
  watching: "Eyes on the TV. The tied detectives are playing.",
  round: false,
});
