// The lock: a needle sweeps a brass plate, and each player taps to drop their
// pin on the gold line. Steady Hands plays three pins after a 3-2-1, each
// faster with a narrower gold; the tie-break plays one. The engine judges every
// tap from the time the phone reports and ranks the players; this screen only
// draws the sweep and what the engine has said.

import {
  createSubmissionGuard,
  defineRenderer,
  el,
  hostSays,
  on,
  phoneFx,
  prefersReducedMotion,
  setHidden,
  setText,
  tvCue,
  type MiniGameContext,
  type MiniGameCue,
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
  visualResultPins?: boolean;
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
// The one thing to do, on the TV and the phone alike.
const VERB = "Tap when the needle hits gold.";
// Vesper's reactions, said in the host's box on the TV. Each line is said at
// most once a game, so nothing repeats. DRAFT lines for the founder's review.
type Line = (who: string) => string;
const VESPER: Record<"count" | "bullseye" | "wide" | "lead", Line[]> & {
  pins: Line[];
  duel: Line[];
  reveal: Line[];
} = {
  count: [() => "Steady now. I've seen surgeons with worse hands. Not many."],
  pins: [
    () => "Pin one. Gold line. Not near it. On it.",
    () => "Pin two. Faster, and the gold got smaller. Sorry.",
    () => "Last pin. Breathe, agents. Or don't.",
  ],
  duel: [() => "One pin. One tap. No pressure. Well, some."],
  bullseye: [
    (who) => `Dead centre, ${who}. Show-off.`,
    (who) => `${who}, that's surgical. I'm almost proud.`,
    (who) => `Bullseye from ${who}. Somebody's been practising.`,
  ],
  wide: [
    (who) => `${who}, that pin is in another postcode.`,
    (who) => `Bold choice, ${who}. Wrong, but bold.`,
    (who) => `${who} found the one bit of lock that isn't gold.`,
  ],
  lead: [
    (who) => `${who} takes the lead. Hands like a safecracker.`,
    (who) => `New leader: ${who}. Don't get comfortable.`,
    (who) => `And ${who} slips ahead. Quietly. Professionally.`,
  ],
  reveal: [
    () => "Let's see whose hands are steady and whose are merely present.",
  ],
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
      ? [head, board, reveal, status]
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
  const fx = phoneFx(view);
  if (!tv) fx.muteButton(panel);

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
  let lowestCount = Infinity;
  // Vesper: what he last said, and which of his lines are used up.
  let saying = "";
  const used = new Set<string>();
  let leader: string | undefined;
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

  function cue(kind: MiniGameCue): void {
    tvCue(root, kind);
  }

  // The first of a kind's lines not yet said this game, about ``who``.
  function vesperSays(kind: keyof typeof VESPER, who = "", at = 0): void {
    if (!tv) return;
    const lines = VESPER[kind];
    for (let i = 0; i < lines.length; i += 1) {
      const n = (at + i) % lines.length;
      const key = `${kind}:${n}`;
      if (used.has(key)) continue;
      used.add(key);
      saying = lines[n]!(who);
      hostSays(root, saying);
      return;
    }
  }

  // Who leads on the pins already over: the lowest total, missed pins counted
  // as the whole track. Level at the top means nobody leads.
  function leaderAfter(pinsOver: number, contenders: string[]) {
    const all = taps();
    const totals = contenders.map((id) => {
      let sum = 0;
      for (let i = 0; i < pinsOver; i += 1) sum += miss(plan, i, all[id]?.[i]);
      return { id, sum };
    });
    totals.sort((a, b) => a.sum - b.sum);
    const [first, second] = totals;
    return first && (!second || first.sum < second.sum) ? first.id : undefined;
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
    // Drawn where the smooth needle was; labelled as the engine judged it.
    const at = needle(pin, mark);
    const off = Math.abs(judged(pin, mark) - pin.target);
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
      cue("tension");
      if (many) vesperSays("pins", "", index);
      else vesperSays("duel");
    }
    countDown(now);

    // The closest on this pin; everyone level with them shares it.
    let best: { ids: string[]; off: number } | undefined;
    // This frame's newest landing worth a remark from Vesper.
    let remark: { kind: "bullseye" | "wide"; id: string } | undefined;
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
          cue(off <= pin.halfWidth ? "hit" : "lock");
          if (off <= pin.halfWidth / 3) remark = { kind: "bullseye", id };
          else if (off > pin.halfWidth * 2) remark = { kind: "wide", id };
        }
        if (!best || off < best.off) best = { ids: [id], off };
        else if (off === best.off) best.ids.push(id);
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

    if (remark) vesperSays(remark.kind, name(remark.id));
    if (now.kind === "between" || now.kind === "over") {
      // A pin has just finished: a new leader gets a line of his own.
      const over = now.kind === "over" ? plan.pins.length : index + 1;
      const next = many ? leaderAfter(over, contenders) : undefined;
      if (next && leader && next !== leader) vesperSays("lead", name(next));
      if (next) leader = next;
    }

    if (now.kind === "count") {
      setText(status, VERB);
      if (!saying) vesperSays("count");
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
    } else if (now.kind === "between") {
      setText(
        status,
        !best
          ? `Nobody tapped pin ${index + 1}. Next pin in ${seconds(now.left)}.`
          : best.ids.length > 1
            ? `Pin ${index + 1}: dead heat, ${best.ids.map(name).join(" and ")}. Next pin in ${seconds(now.left)}.`
            : `Pin ${index + 1} to ${name(best.ids[0] ?? "")}. Next pin in ${seconds(now.left)}: faster, smaller gold.`,
      );
    } else {
      setText(status, "Time. Counting the pins.");
    }
    if (state.status === "paused") setText(status, "Paused.");
  }

  // The 3-2-1, with a beat on each number.
  function countDown(now: Moment): void {
    const shown = now.kind === "count" ? seconds(now.left) : "";
    setHidden(count, now.kind !== "count");
    if (shown === shownCount) return;
    // A clock corrected backwards does not sound a number twice.
    const lower = !shownCount || Number(shown) < lowestCount;
    shownCount = shown;
    if (lower) lowestCount = Number(shown);
    setText(count, shown);
    if (shown && tv && lower) cue("tick");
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

  // A sole first place earns the prize under D-213. Level duelists go again.
  function rewarded(standing: string[][]): string[] {
    const top = standing[0] ?? [];
    return top.length === 1 ? top : [];
  }

  function winnerLine(standing: string[][]): string {
    const paid = rewarded(standing);
    if (!wording.round) {
      return paid.length ? `${name(paid[0] ?? "")} takes it.` : "Dead level.";
    }
    if (!paid.length) return "Tied first. Nobody gets the extra sleuth.";
    return `${name(paid[0] ?? "")} takes the extra sleuth.`;
  }

  // The phone's own line: what this player won, or the room's result.
  function phoneResultLine(standing: string[][]): string {
    if (rewarded(standing).includes(ctx.participantId)) {
      return wording.round ? "You get an extra sleuth." : "You take it.";
    }
    return winnerLine(standing);
  }

  // The result: worst first, one row at a time, the winner stamped last.
  function drawReveal(): void {
    const result = state.resultHold!;
    const marks = result.landingMarks ?? {};
    const order = result.standing.flat();
    const paid = new Set(rewarded(result.standing));
    setText(pinTitle, many ? "The pins are in" : "The pin is in");
    pips.replaceChildren();
    setText(clock, "");
    setText(status, winnerLine(result.standing));
    // Drawn once, so a ready tap elsewhere never restarts the reveal.
    if (revealedFor === result.phaseEntry) {
      // Names that arrive late are written in without replaying the reveal.
      for (const row of reveal.querySelectorAll<HTMLElement>(".lk-row-name"))
        setText(row, name(row.dataset.id ?? ""));
      return;
    }
    revealedFor = result.phaseEntry;
    cue("reveal");
    vesperSays("reveal");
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
            class: `lk-row${paid.has(id) ? " lk-winner" : ""}`,
          },
          [
            el(doc, "span", { class: "lk-place" }, [String(place + 1)]),
            el(doc, "span", { class: "lk-row-name", "data-id": id }, [
              name(id),
            ]),
            wording.visualResultPins
              ? el(
                  doc,
                  "span",
                  { class: "lk-result-pins" },
                  plan.pins.map((pin, i) => {
                    const value = row[i];
                    const off = miss(plan, i, value);
                    const tone =
                      value == null
                        ? "miss"
                        : off <= pin.halfWidth
                          ? "hit"
                          : off <= pin.halfWidth * 2
                            ? "near"
                            : "miss";
                    return el(
                      doc,
                      "span",
                      {
                        class: "lk-result-pin",
                        "data-tone": tone,
                        role: "img",
                        "aria-label":
                          tone === "hit"
                            ? "Pin set"
                            : tone === "near"
                              ? "Close"
                              : "Missed pin",
                      },
                      [tone === "hit" ? "✓" : tone === "near" ? "~" : "×"],
                    );
                  }),
                )
              : el(doc, "span", { class: "lk-row-pins" }, [
                  mark === undefined
                    ? "No tap"
                    : row
                        .map((value, i) =>
                          value === null
                            ? "miss"
                            : String(miss(plan, i, value)),
                        )
                        .join(" · "),
                ]),
            el(doc, "span", { class: "lk-row-total" }, [
              wording.visualResultPins || mark === undefined
                ? ""
                : `${total} off`,
            ]),
          ],
        );
        // The last place shows first and the top of the table last.
        wipe(item, (order.length - 1 - rank) * step);
        return item;
      }),
    );
    wipe(status, order.length * step);
    // Anyone rewarded gets the fanfare; a result that pays nobody, the sorry
    // sound.
    const won = paid.size > 0;
    view.setTimeout(
      () => panel.isConnected && cue(won ? "winner" : "wrong"),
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
    else words = VERB;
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
        setText(status, phoneResultLine(result.standing));
      }
      return;
    }
    if (state.status === "paused") {
      // The deadline only moves on at resume, so the clock is not read while
      // paused: the screen holds where it was, or just says it is paused.
      if (shownMs !== undefined) {
        if (tv) drawTv(shownMs);
        else drawPhone(shownMs);
      } else {
        setHidden(hand, true);
        setHidden(count, true);
        setHidden(tap, true);
        setText(clock, "");
        setText(status, "Paused.");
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
    if (!failed[index]) fx.tap();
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
      // A tap in the gold chimes on the phone too.
      const pin = pinOf(index);
      if (
        response?.isAccepted === true &&
        Math.abs(judged(pin, mine[index]!) - pin.target) <= pin.halfWidth
      )
        fx.right();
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
