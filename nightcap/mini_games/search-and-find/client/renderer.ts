import {
  defineRenderer,
  formatRemaining,
  hostSays,
  seatOf,
  tvClock,
  tvScores,
  phoneFx,
  showStandings,
  tvCue,
  useCountdown,
  type MiniGameContext,
  type MiniGameCue,
  type SurfaceLifecycle,
} from "@arcwright/mini-game-kit";

import { OBJECT_ART } from "./art.js";

type Item = { id: string; label: string };
// The engine owns every position and every judgement: a phone sends where it
// tapped and this screen draws what the engine says happened.
type Board = {
  items?: Item[];
  wanted?: string[];
  claims?: Record<string, string[]>;
  points?: Record<string, number>;
  racers?: string[];
  seats?: Record<string, string>;
  freeze_ms?: number;
  frozen_until?: Record<string, string>;
  opens_at?: string;
  double_at?: string | null;
  misses?: Record<string, number>;
  // Where a thing was found, told to everybody only once somebody has it.
  found?: Record<string, [number, number]>;
};
type Flash = { tone: string; line: string };
type Feedback = { kind: "" | "found" | "junk" | "slow"; text: string };
// The one thing to do, in eight words or fewer: the phone's, then the TV's.
const HINT = "Spot the hidden objects and tap them before everyone else!";
const TV_VERB = "Race to find the most hidden objects!";
// The two looks on the TV's list that need a word. A plain name is still to come.
const LIST_KEY = [
  ["wanted", "Wanted now"],
  ["found", "Found"],
] as const;
// How many columns the TV's list can take: the stylesheet picks one by the
// screen's shape, and needs to know how many rows that makes.
const LIST_COLUMNS = [1, 2, 4];

const GAME_ID = "search-and-find";
// The picture is always widescreen; the server judges taps by the same shape.
const SCENE_ASPECT = 16 / 9;
// The search picture, with every object painted into it: a case's own is tried
// first, then the committed practice one. With neither, the board is a painted
// dark green and the game plays on. Where things are lives on the server.
const SCENE_FOLDERS = [
  "/assets/local-case/search-scene/",
  "/assets/search-scene/practice/",
];
const ICON_FOLDER = "/assets/local-case/search-scene/icons/";
// How soon after the start a screen still says "go"; later is a reload.
const START_GRACE_MS = 5_000;
// How long "Go!" stays over the board once the count-in ends.
const GO_MS = 700;
const HURRY_MS = 10_000;
const URGENT_SECONDS = 5;
// How long the TV holds a claim in big letters.
const FLASH_MS = 2_400;
// How long a wrong tap shakes the board.
const SHAKE_MS = 450;
// How far a finger may move and still count as a tap, not a drag.
const TAP_SLOP_PX = 10;
const MAX_ZOOM = 4;
const START_ZOOM = 1.9;

// Vesper on the TV, in her own box, reacting to what just happened. DRAFT lines for the
// founder's review. Each is said once a game and then never again; a pool that
// runs dry leaves the headline alone. She teases the agent, never the person
// (D-081). "{name}" is the agent's name.
const VESPER = {
  first: ["First in the bag. {name} is hungry tonight."],
  find: [
    "Grubby little fingers. Good.",
    "Pocket it. Quickly.",
    "One less thing on my floor.",
    "Fast. I almost approve.",
    "Keep digging, darlings.",
    "My things, your pockets. Charming.",
  ],
  comeback: [
    "{name} takes the lead. How very rude.",
    "Look who crept up the queue. {name}.",
    "A new leader. Don't get comfortable, {name}.",
  ],
  junk: [
    "Rubbish, {name}. Sit on your hands.",
    "{name}, I keep better things in my bin.",
    "{name} again? Those fingers need a chaperone.",
    "Frozen, {name}. Think about what you did.",
  ],
  deadheat: ["Dead heat. I'll allow both. Don't make a habit of it."],
  lights: ["Lights out, darlings. Every find is worth double."],
  hurry: ["Ten seconds, darlings. Grab something."],
  crowned: ["Sharp eyes. Pocket your prize."],
  level: ["Level pegging. I'll keep the sleuth, then."],
};
type Moment = keyof typeof VESPER;

// A find is never undone, so a late reply cannot take one back.
function mergeClaims(
  known: Record<string, string[]>,
  incoming: Record<string, string[]> | undefined,
): Record<string, string[]> {
  const merged: Record<string, string[]> = { ...known };
  for (const [id, owners] of Object.entries(incoming ?? {})) {
    merged[id] = [...new Set([...(merged[id] ?? []), ...owners])];
  }
  return merged;
}

function mount(root: HTMLElement, ctx: MiniGameContext): SurfaceLifecycle {
  const doc = root.ownerDocument;
  const view = doc.defaultView;
  const phone = ctx.surface === "phone";
  let state = ctx.state;
  let floor: Board = {};
  let feedback: Feedback = { kind: "", text: "" };
  let frozen = false;
  let frozenFor = 0;
  let thaw: ReturnType<typeof setTimeout> | undefined;
  // When the freeze ends, on the server's clock, and when a pause began: a
  // paused phone runs no clock of its own.
  let thawAt: number | undefined;
  let pausedAt: number | undefined;
  // Set when a phone mounts during a pause: the engine moves its freeze end
  // only on resume, so the first end it sends after that is the one to keep.
  let resumeFreeze = false;
  let countdown: ReturnType<typeof useCountdown> | undefined;
  let readyRequested = false;
  let live = true;
  let drawn = "";
  let paint: (() => void) | undefined;
  let flash: Flash | undefined;
  const said = new Map<Moment, number>();
  let hurried = false;
  // Whoever last led on their own, for Vesper to notice a new leader.
  let leading: string | undefined;
  let redrawFlash: (() => void) | undefined;
  let flashTimer: ReturnType<typeof setTimeout> | undefined;
  let started = false;
  // The lowest second sounded: a clock corrected backwards repeats none.
  let lastCount = Infinity;
  let lastTick = Infinity;
  let whistled = false;
  // The kit's click and buzz on a phone, with the player's own mute switch.
  const fx = phoneFx(view);
  // When the result first showed, so a redraw does not count it up again.
  let resultStart: { phaseEntry: number; time: number } | undefined;
  const standingTimers: ReturnType<typeof setTimeout>[] = [];
  // The board's own view on a phone: how far it is zoomed and where.
  let zoom = START_ZOOM;
  let panX = 0;
  let panY = 0;
  let shaking = false;
  let shakeTimer: ReturnType<typeof setTimeout> | undefined;
  let resized: ResizeObserver | undefined;
  let lit = false;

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

  // The TV is the speaker; a phone makes its own small sounds through fx.
  function cue(name: MiniGameCue): void {
    if (!phone) tvCue(root, name);
  }

  // Vesper says it in her own box on the TV.
  function say(line: string): void {
    if (!phone && line) hostSays(root, line);
  }

  // Deadlines are the server's, so never compare them with the device's clock.
  function serverNow(): number {
    const sample = state.clock;
    return sample
      ? sample.serverMs + (view ?? window).performance.now() - sample.localMs
      : Date.now();
  }

  const name = (id: string) => state.playerNames?.[id] ?? "Detective";
  const claims = () => floor.claims ?? {};
  const points = (id: string) => floor.points?.[id] ?? 0;
  // The result's standing names seats; the board's claims name racers.
  const racerOf = (seat: string) => floor.seats?.[seat] ?? seat;
  const item = (id: string) => (floor.items ?? []).find((it) => it.id === id);
  const label = (id: string) => item(id)?.label ?? "thing";
  const taker = (id: string) => claims()[id]?.[0];
  const lightsOut = () =>
    floor.double_at != null && serverNow() >= Date.parse(floor.double_at);

  // Which racer a claim belongs to, in the colour the score strip gives them.
  function colour(owner: string): string {
    return `snf-p${seatOf(root, state.participantIds, owner, floor.racers ?? [])}`;
  }

  // The TV's score strip. A wrong tap freezes a player, and every screen can
  // see the wrong tap, so the TV works out the freeze for itself.
  const icedUntil = new Map<string, number>();
  function report(): void {
    if (phone || state.resultHold) return;
    const racers = floor.racers ?? [];
    const best = Math.max(0, ...racers.map(points));
    tvScores(
      root,
      state.participantIds,
      racers.map((id) => ({
        id,
        score: points(id),
        note: serverNow() < (icedUntil.get(id) ?? 0) ? "Frozen" : undefined,
        lead: best > 0 && points(id) === best,
      })),
    );
  }

  // A stamp's words: "You" on your own phone, otherwise the claimer's name.
  async function send(payload: Record<string, unknown>): Promise<boolean> {
    try {
      return (await ctx.submit(payload)).isAccepted;
    } catch {
      return false;
    }
  }

  const freezeMs = () => floor.freeze_ms ?? 1500;

  function hold(ms: number): void {
    frozen = true;
    frozenFor = ms;
    feedback = { kind: "junk", text: "Wrong tap. Your fingers are frozen." };
    clearTimeout(thaw);
    thawAt = undefined;
  }

  function thawNow(): void {
    clearTimeout(thaw);
    thawAt = undefined;
    frozen = false;
    feedback = { kind: "", text: "" };
  }

  // Runs the thaw timer, never while paused: a pause stops the freeze.
  function armThaw(): void {
    clearTimeout(thaw);
    if (!frozen || thawAt === undefined || state.status === "paused") return;
    const left = thawAt - serverNow();
    if (left <= 0) {
      thawNow();
      render();
      return;
    }
    thaw = setTimeout(() => {
      thawNow();
      render();
    }, left);
  }

  // The board shakes when your own tap finds nothing. It moves in place.
  function shake(): void {
    shaking = true;
    clearTimeout(shakeTimer);
    shakeTimer = setTimeout(() => {
      shaking = false;
      render();
    }, SHAKE_MS);
  }

  // The phone sends only where it tapped. The engine says whether that was a
  // find or a miss, and the answer comes back in the next state.
  async function tap(x: number, y: number): Promise<void> {
    fx.tap();
    feedback = { kind: "", text: "" };
    render();
    const taken = await send({ action: "tap", x, y });
    if (!live) return;
    if (!taken) {
      feedback = { kind: "slow", text: "Too slow. Somebody beat you to it." };
      render();
    }
  }

  // Which of Vesper's moments a find is: the very first, a dead heat, a racer
  // taking the lead alone from whoever last held it alone, or an ordinary find.
  function reaction(
    owner: string,
    nobodyYet: boolean,
    deadHeat: boolean,
  ): Moment {
    const mark = points(owner);
    const alone = (floor.racers ?? []).every(
      (id) => id === owner || points(id) < mark,
    );
    const was = leading;
    if (alone) leading = owner;
    if (nobodyYet) return "first";
    if (deadHeat) return "deadheat";
    return alone && was !== undefined && was !== owner ? "comeback" : "find";
  }

  // Vesper's next unsaid line for a moment, or nothing once they are used up.
  function vesper(moment: Moment, who = ""): string {
    const index = said.get(moment) ?? 0;
    said.set(moment, index + 1);
    return (VESPER[moment][index] ?? "").replace("{name}", who);
  }

  // The TV holds the moment in big letters for a while.
  function announce(tone: string, line: string): void {
    flash = { tone, line };
    redrawFlash?.();
    clearTimeout(flashTimer);
    flashTimer = setTimeout(() => {
      flash = undefined;
      render();
    }, FLASH_MS);
  }

  function clock(head: HTMLElement): HTMLElement {
    const timer = append(head, "p", "snf-timer");
    timer.setAttribute("aria-label", "Time remaining");
    return timer;
  }

  // The TV ticks each of the last five seconds and blows the whistle at nought.
  function countDown(remaining: number): void {
    const second = Math.ceil(remaining / 1000);
    if (remaining > 0 && remaining <= HURRY_MS) {
      // Said once, as the last ten seconds start, not to a TV reloaded later.
      if (!hurried) {
        hurried = true;
        if (remaining > HURRY_MS - 2_000) {
          announce("snf-hurry-flash", "Ten seconds!");
          say(vesper("hurry"));
        }
      }
      if (second <= URGENT_SECONDS && second < lastTick) {
        lastTick = second;
        cue("urgent");
      }
    } else if (remaining <= 0 && !whistled) {
      whistled = true;
      cue("time-up");
    }
  }

  // When the floor opens: the engine's count-in end, or for a run saved
  // before there was one, the start of the clock.
  function opensAt(): number {
    if (floor.opens_at) return Date.parse(floor.opens_at);
    const total = ctx.definition.duration_seconds * 1000;
    return state.deadlineAt ? Date.parse(state.deadlineAt) - total : 0;
  }
  const counting = () =>
    state.status === "active" && opensAt() - serverNow() > 0;

  // The 3-2-1, each number ticked on the TV, then "Go" sounds once: not when
  // a screen reloads mid-game. Returns what the overlay says, if anything.
  function countIn(): string {
    const lead = opensAt() - serverNow();
    if (lead > 0) {
      const number = Math.ceil(lead / 1000);
      if (number < lastCount) {
        lastCount = number;
        cue("tick");
      }
      return String(number);
    }
    if (!started) {
      started = true;
      if (-lead < START_GRACE_MS) cue("go");
    }
    return -lead < GO_MS ? "Go!" : "";
  }

  // Paints the map behind the objects: a case's own picture first, then the
  // practice house. A picture that fails to load leaves the painted green.
  function paintMap(target: HTMLElement): void {
    let next = 0;
    const win = view ?? window;
    const probe = (): void => {
      const folder = SCENE_FOLDERS[next++];
      if (folder === undefined) return;
      const url = `${folder}scene.jpg`;
      const image = new win.Image();
      image.onload = () => {
        if (live) target.style.backgroundImage = `url("${url}")`;
      };
      image.onerror = probe;
      image.src = url;
    };
    probe();
  }

  // The board is built once and then repainted in place: rebuilding it when
  // somebody else finds something would pull an object from under a finger.
  function buildBoard(panel: HTMLElement): () => void {
    const head = append(panel, "header", "snf-head");
    // The TV's line: what to do, or for a moment what just happened. It sits
    // beside the board, so a flash never covers it. The phone's
    // own frame already names the game.
    const shout = phone ? undefined : append(head, "div", "snf-flash");
    shout?.setAttribute("aria-live", "polite");
    append(head, "p", "snf-double-badge", "Double");
    // The TV's clock is in its top band.
    const timer = phone ? clock(head) : undefined;

    const cardList = append(
      phone ? panel : append(panel, "div", "snf-list"),
      "ul",
      "snf-wanted",
    );
    if (!phone) {
      const key = append(head, "p", "snf-key");
      for (const [is, words] of LIST_KEY)
        append(key, "span", "snf-key-mark", words).dataset.is = is;
    }
    const status = append(panel, "p", "snf-feedback");
    status.setAttribute("role", "status");

    const stage = append(panel, "div", "snf-stage");
    const frame = append(stage, "div", "snf-board");
    // The phone looks at the map through a window it can drag and pinch.
    const viewport = append(frame, "div", "snf-viewport");
    const map = append(viewport, "div", "snf-map");
    paintMap(map);
    // Nothing is drawn over the picture until somebody finds a thing: then a
    // ring in the finder's colour goes where the server says it was.
    const things = new Map<string, { box: HTMLElement; tag: HTMLElement }>();
    const marker = (id: string, at: [number, number]) => {
      let entry = things.get(id);
      if (!entry) {
        const box = append(map, "span", "snf-obj");
        box.dataset.item = id;
        box.style.left = `${at[0] * 100}%`;
        box.style.top = `${at[1] * 100}%`;
        entry = { box, tag: append(box, "span", "snf-owner") };
        things.set(id, entry);
      }
      return entry;
    };
    // The 3-2-1, over the board until it opens, so nobody aims early.
    const go = append(frame, "div", "snf-go");
    go.setAttribute("aria-live", "assertive");
    const goCount = append(go, "p", "snf-go-count");
    append(go, "p", "snf-go-verb", phone ? HINT : TV_VERB);
    // Laid over the board, so showing it moves nothing.
    const ice = phone ? append(frame, "div", "snf-ice") : undefined;
    if (ice) {
      ice.setAttribute("aria-hidden", "true");
      append(ice, "span", "snf-ice-word", "Frozen");
      append(ice, "span", "snf-ice-bar");
    }
    if (phone) {
      const zoomBar = append(frame, "div", "snf-zoom");
      for (const [text, step, aria] of [
        ["+", 1.5, "Zoom in"],
        ["\u2212", 1 / 1.5, "Zoom out"],
      ] as const) {
        const button = append(zoomBar, "button", "snf-zoom-btn", text);
        button.type = "button";
        button.setAttribute("aria-label", aria);
        button.addEventListener("click", () => {
          zoomAt(0.5, 0.5, zoom * step);
          drawView();
        });
      }
    }

    // Every racer's score on the phone: a frozen player, or one with nothing
    // left to find, still watches the race. The TV has its own strip.
    const race = phone ? append(panel, "ul", "snf-race") : undefined;
    const chips = (race ? (floor.racers ?? []) : []).map((id) => {
      const chip = append(race!, "li", `snf-chip ${colour(id)}`);
      const racer = append(chip, "span", "snf-racer");
      const score = append(chip, "span", "snf-score");
      return { id, chip, racer, score };
    });
    // The phone's own mute switch, in the head where the count used to be.
    if (phone) fx.muteButton(head);

    // ---- the phone's view: pan and pinch, and a tap that is not a drag
    function bounds(): { w: number; h: number } {
      const box = viewport.getBoundingClientRect();
      return { w: box.width, h: box.height };
    }
    function clampView(): void {
      const { w, h } = bounds();
      if (!w || !h) return;
      const mapW = w * zoom;
      const mapH = (w / SCENE_ASPECT) * zoom;
      panX = mapW <= w ? (w - mapW) / 2 : Math.min(0, Math.max(w - mapW, panX));
      panY = mapH <= h ? (h - mapH) / 2 : Math.min(0, Math.max(h - mapH, panY));
    }
    // The picture fills its window edge to edge, and still does when the phone
    // turns, unless the player has zoomed out.
    let fill = 0;
    function drawView(): void {
      const { w, h } = bounds();
      const next = w && h ? (h * SCENE_ASPECT) / w : fill;
      if (next !== fill) {
        if (zoom >= fill) zoom = Math.min(MAX_ZOOM, Math.max(zoom, next));
        fill = next;
      }
      clampView();
      map.style.transform = `translate(${panX}px, ${panY}px) scale(${zoom})`;
    }
    // Zooms about a point given as a fraction of the window.
    function zoomAt(fx0: number, fy0: number, to: number): void {
      const { w, h } = bounds();
      const next = Math.min(MAX_ZOOM, Math.max(1, to));
      const ax = (fx0 * w - panX) / zoom;
      const ay = (fy0 * h - panY) / zoom;
      zoom = next;
      panX = fx0 * w - ax * zoom;
      panY = fy0 * h - ay * zoom;
    }
    if (phone) {
      const Watcher = root.ownerDocument.defaultView?.ResizeObserver;
      resized = Watcher && new Watcher(drawView);
      resized?.observe(viewport);
      const pointers = new Map<number, { x: number; y: number }>();
      let moved = 0;
      let pinch = 0;
      viewport.addEventListener("pointerdown", (event: PointerEvent) => {
        pointers.set(event.pointerId, { x: event.clientX, y: event.clientY });
        if (pointers.size === 1) moved = 0;
        pinch = 0;
        viewport.setPointerCapture?.(event.pointerId);
      });
      viewport.addEventListener("pointermove", (event: PointerEvent) => {
        const last = pointers.get(event.pointerId);
        if (!last) return;
        const now = { x: event.clientX, y: event.clientY };
        pointers.set(event.pointerId, now);
        if (pointers.size === 2) {
          const [a, b] = [...pointers.values()] as [
            { x: number; y: number },
            { x: number; y: number },
          ];
          const gap = Math.hypot(a.x - b.x, a.y - b.y);
          const box = viewport.getBoundingClientRect();
          if (pinch && box.width) {
            zoomAt(
              ((a.x + b.x) / 2 - box.left) / box.width,
              ((a.y + b.y) / 2 - box.top) / box.height,
              (zoom * gap) / pinch,
            );
          }
          pinch = gap;
          moved = Infinity;
          drawView();
          return;
        }
        moved += Math.abs(now.x - last.x) + Math.abs(now.y - last.y);
        if (moved > TAP_SLOP_PX) {
          panX += now.x - last.x;
          panY += now.y - last.y;
          drawView();
        }
      });
      const lift = (event: PointerEvent): void => {
        if (!pointers.delete(event.pointerId)) return;
        pinch = 0;
        if (event.type !== "pointerup" || pointers.size > 0) return;
        if (moved > TAP_SLOP_PX || !canTap()) return;
        const box = map.getBoundingClientRect();
        if (!box.width || !box.height) return;
        const x = (event.clientX - box.left) / box.width;
        const y = (event.clientY - box.top) / box.height;
        if (x < 0 || x > 1 || y < 0 || y > 1) return;
        ripple(x, y);
        void tap(x, y);
      };
      viewport.addEventListener("pointerup", lift);
      viewport.addEventListener("pointercancel", lift);
    }
    const canTap = (): boolean =>
      !frozen && state.status === "active" && !counting();

    // A ring at the finger, at once: the screen answers before the engine does.
    function ripple(x: number, y: number): void {
      const ring = append(map, "span", "snf-ripple");
      ring.style.left = `${x * 100}%`;
      ring.style.top = `${y * 100}%`;
      setTimeout(() => ring.remove(), 600);
    }

    // Start from "nothing shown", so the first paint writes the head line.
    let shown: Flash | undefined | null = null;
    let gate = "";
    let cards = "";

    // The count-in's words, and the board locked until it is over.
    function opening(): void {
      const words = countIn();
      if (words === gate) return;
      gate = words;
      // A new number each second, so its slam plays again.
      goCount.replaceChildren();
      if (words) append(goCount, "span", "snf-go-num", words);
      panel.classList.toggle("snf-counting", words !== "");
    }

    function card(id: string): HTMLElement {
      const row = append(cardList, "li", "snf-card");
      row.dataset.item = id;
      const picture = append(row, "img", "snf-card-art");
      picture.alt = "";
      // A case's own painted icon first; the committed prop when it has none.
      const own = `${ICON_FOLDER}${id}.png`;
      picture.onerror = () => {
        picture.onerror = null;
        picture.src = OBJECT_ART[id] ?? "";
      };
      picture.src = own;
      append(row, "span", "snf-card-label", label(id));
      return row;
    }

    // The TV lists everything hidden in the picture. Each thing keeps its place
    // from start to finish: only its look says wanted, coming up or found.
    const rows = new Map<string, HTMLElement>();
    function paintList(): void {
      const all = [...(floor.items ?? [])].sort((a, b) =>
        a.label.localeCompare(b.label, "en"),
      );
      const key = all.map((it) => it.id).join(",");
      if (key !== cards) {
        cards = key;
        cardList.replaceChildren();
        rows.clear();
        for (const columns of LIST_COLUMNS)
          cardList.style.setProperty(
            `--snf-rows-${columns}`,
            String(Math.max(1, Math.ceil(all.length / columns))),
          );
        for (const it of all) rows.set(it.id, card(it.id));
      }
      for (const [id, row] of rows) {
        const owner = taker(id);
        row.dataset.is =
          owner !== undefined
            ? "found"
            : floor.wanted?.includes(id)
              ? "wanted"
              : "later";
        row.classList.remove("snf-p0", "snf-p1", "snf-p2", "snf-p3");
        if (owner !== undefined) row.classList.add(colour(owner));
      }
    }

    // The phone's three wanted things, redrawn only when the engine changes
    // them.
    function paintCards(): void {
      if (!phone) return paintList();
      const ids = floor.wanted ?? [];
      const key = ids.join(",");
      if (key === cards) return;
      cards = key;
      cardList.replaceChildren();
      for (const id of ids) card(id);
    }

    const paintBoard = (): void => {
      panel.classList.toggle("snf-frozen", frozen);
      panel.classList.toggle("snf-shake", shaking);
      const dark = lightsOut();
      panel.classList.toggle("snf-lights-out", dark);
      if (ice) ice.style.setProperty("--snf-freeze", `${frozenFor}ms`);
      const paused = state.status === "paused";
      const idle = !paused && !feedback.text;
      status.textContent = paused ? "Paused" : feedback.text || HINT;
      status.dataset.kind = paused ? "" : idle ? "hint" : feedback.kind;
      paintCards();
      for (const [id, at] of Object.entries(floor.found ?? {})) {
        const owner = taker(id);
        if (owner === undefined) continue;
        const { box, tag } = marker(id, at);
        box.classList.add("snf-taken");
        for (const cls of ["snf-p0", "snf-p1", "snf-p2", "snf-p3"])
          box.classList.remove(cls);
        box.classList.add(colour(owner));
        box.classList.toggle("snf-mine", owner === ctx.characterId);
        // The ring colour matches the finder's name chip; no words on the picture.
        tag.textContent = "";
      }
      const leader = Math.max(0, ...(floor.racers ?? []).map(points));
      // The strip never reorders: a chip that jumps is a chip nobody can find.
      for (const entry of chips) {
        // Names can land after the board, so each paint writes them again.
        entry.racer.textContent =
          entry.id === ctx.characterId ? "You" : name(entry.id);
        // So can the seats its colour comes from.
        entry.chip.classList.remove("snf-p0", "snf-p1", "snf-p2", "snf-p3");
        entry.chip.classList.add(colour(entry.id));
        const mark = points(entry.id);
        entry.score.textContent = String(mark);
        entry.chip.classList.toggle("snf-lead", mark > 0 && mark === leader);
      }
      countdown?.cancel();
      if (state.status === "active" && state.deadlineAt) {
        countdown = useCountdown({
          deadlineAt: state.deadlineAt,
          view,
          now: serverNow,
          onTick: (remaining) => {
            opening();
            const dim = lightsOut();
            if (dim !== lit) {
              lit = dim;
              panel.classList.toggle("snf-lights-out", dim);
              if (dim && !phone) {
                announce("snf-hurry-flash", "Lights out! Double points!");
                say(vesper("lights"));
              }
            }
            // The clock shows play time: it holds full through the 3-2-1.
            const play = Math.min(
              remaining,
              Date.parse(state.deadlineAt ?? "") - opensAt(),
            );
            const time = formatRemaining(
              Number.isFinite(play) ? Math.max(0, play) : remaining,
            );
            if (timer) timer.textContent = time;
            else tvClock(root, time, remaining <= HURRY_MS);
            report();
            panel.classList.toggle("snf-hurry", remaining <= HURRY_MS);
            if (!phone) countDown(remaining);
          },
        });
      }
      report();
      if (phone) drawView();
      showFlash();
    };

    // Vesper's moment over the board, drawn when it changes. The clock can
    // call it too, between repaints.
    function showFlash(): void {
      if (shout && flash !== shown) {
        shown = flash;
        // A new element each time, so the slam plays again.
        shout.replaceChildren();
        shout.classList.toggle("snf-flash-on", flash !== undefined);
        if (flash) {
          append(
            shout,
            "p",
            `snf-flash-card snf-flash-line ${flash.tone}`,
            flash.line,
          );
        } else append(shout, "p", "snf-kicker", TV_VERB);
      }
    }
    redrawFlash = showFlash;
    return paintBoard;
  }

  function renderResult(
    parent: HTMLElement,
    held: NonNullable<MiniGameContext["state"]["resultHold"]>,
  ): void {
    append(parent, "p", "snf-kicker", "Time. Hands off.");
    const top = held.standing[0] ?? [];
    const level = top.length !== 1;
    // The engine's final count, by seat. The last find can end the run in
    // the same move, so the floor this screen last saw may be one short.
    // Without it, a screen reloaded during the result has nothing to count.
    const finds = (seat: string, racer: string): number | undefined =>
      held.claimCounts?.[seat] ?? (floor.items ? points(racer) : undefined);
    if (phone) {
      // What this player found, as the same cards the wanted list uses.
      const mine = Object.keys(claims()).filter(
        (id) => taker(id) === ctx.characterId,
      );
      if (mine.length > 0) {
        const haul = append(parent, "ul", "snf-haul");
        for (const id of mine) {
          const row = append(haul, "li", "snf-card");
          const picture = append(row, "img", "snf-card-art");
          picture.alt = "";
          picture.onerror = () => {
            picture.onerror = null;
            picture.src = OBJECT_ART[id] ?? "";
          };
          picture.src = `${ICON_FOLDER}${id}.png`;
          append(row, "span", "snf-card-label", label(id));
        }
      }
      const mark = finds(ctx.participantId, ctx.characterId);
      if (mark !== undefined) {
        append(parent, "p", "snf-tally", `You scored ${mark}.`);
      }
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
    // The whistle, if the clock did not blow it; the kit plays the verdict.
    if (!whistled) {
      whistled = true;
      cue("time-up");
    }
    if (resultStart?.phaseEntry !== held.phaseEntry) {
      resultStart = { phaseEntry: held.phaseEntry, time: Date.now() };
      say(vesper(level ? "level" : "crowned"));
    }
    showStandings(parent, {
      // No places means a shared lead: list everyone together under the tie.
      standing:
        held.standing.length > 0 || !floor.racers?.length
          ? held.standing
          : [floor.racers],
      name: (id) => {
        const mark = finds(id, racerOf(id));
        return mark === undefined ? name(id) : `${name(id)}: ${mark}`;
      },
      headline: level
        ? "A tie. Nobody gets the sleuth."
        : `${top.map(name).join(" and ")} found the most! +1 sleuth`,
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
        ])
      : floor.items
        ? "board"
        : "wait";
    if (next !== drawn) {
      drawn = next;
      countdown?.cancel();
      standingTimers.splice(0).forEach(clearTimeout);
      paint = undefined;
      redrawFlash = undefined;
      root.replaceChildren();
      const panel = append(
        root,
        "section",
        `snf ${phone ? "snf-phone" : "snf-tv"}`,
      );
      if (held) renderResult(panel, held);
      else if (floor.items) paint = buildBoard(panel);
      else
        append(
          panel,
          "p",
          "snf-wait",
          "Hold still. I am laying out the lost property.",
        );
    }
    paint?.();
  }

  function update(next: MiniGameContext["state"]): void {
    const wasPaused = state.status === "paused";
    state = next;
    // A pause holds the freeze where it stood; the engine moves its own end
    // on by the pause, and the phone does the same until it hears that end.
    if (!wasPaused && state.status === "paused") pausedAt = serverNow();
    if (wasPaused && state.status !== "paused") {
      if (thawAt !== undefined && pausedAt !== undefined)
        thawAt += serverNow() - pausedAt;
      pausedAt = undefined;
    }
    const incoming = next.runtimeState as Board | undefined;
    if (incoming?.items) {
      const before = claims();
      const pointsBefore = floor.points ?? {};
      const missesBefore = floor.misses ?? {};
      const known = floor.items !== undefined;
      // A claim is never undone, so a late reply cannot take one back.
      floor = { ...incoming, claims: mergeClaims(before, incoming.claims) };
      // The engine's freeze end, while play runs: it starts a freeze when a
      // wrong tap reaches it, picks up one a reloaded phone is still serving,
      // and carries the end a pause moved on.
      const until = incoming.frozen_until?.[ctx.characterId];
      const left =
        until === undefined
          ? 0
          : Math.min(Date.parse(until) - serverNow(), freezeMs());
      const missed =
        (incoming.misses?.[ctx.characterId] ?? 0) >
        (missesBefore[ctx.characterId] ?? 0);
      if (phone && !known && state.status === "paused") {
        // Reloaded mid-pause: hold a freeze that is plainly still on, run no
        // clock, and take the engine's end when play resumes.
        if (left > 0) hold(left);
        resumeFreeze = until !== undefined;
      } else if (phone && state.status === "active") {
        if (left > 0) {
          if (!frozen) hold(left);
          thawAt = serverNow() + left;
          if (missed && known) {
            fx.wrong();
            shake();
          }
        } else if (resumeFreeze && frozen) {
          thawNow();
        }
        resumeFreeze = false;
      }
      // Every find the engine has just recorded, oldest first, with who made it.
      const fresh: Array<{ id: string; owner: string; again: boolean }> = [];
      for (const [id, owners] of Object.entries(claims())) {
        const had = before[id] ?? [];
        for (const owner of owners) {
          if (!had.includes(owner))
            fresh.push({ id, owner, again: had.length > 0 });
        }
      }
      if (known && phone) {
        const mine = fresh.find((entry) => entry.owner === ctx.characterId);
        if (mine) {
          fx.right();
          const worth =
            points(ctx.characterId) - (pointsBefore[ctx.characterId] ?? 0);
          feedback = {
            kind: "found",
            text: `Got the ${label(mine.id).toLowerCase()}!${worth > 1 ? " Double!" : ""}`,
          };
        }
      }
      if (!phone && known && fresh.length > 0) {
        const newest = fresh[fresh.length - 1];
        if (newest !== undefined) {
          const nobodyYet = Object.keys(before).length === 0;
          announce(
            colour(newest.owner),
            newest.again
              ? `Dead heat! ${name(newest.owner)} too!`
              : `${name(newest.owner)} got the ${label(newest.id).toLowerCase()}!`,
          );
          say(
            vesper(
              reaction(newest.owner, nobodyYet, newest.again),
              name(newest.owner),
            ),
          );
        }
        cue("claim");
      }
      // A wrong tap is teased on the TV, unless a find is already up there.
      const fumbler = (floor.racers ?? []).find(
        (id) => (incoming.misses?.[id] ?? 0) > (missesBefore[id] ?? 0),
      );
      if (!phone && known && fumbler) {
        for (const id of floor.racers ?? []) {
          if ((incoming.misses?.[id] ?? 0) > (missesBefore[id] ?? 0))
            icedUntil.set(id, serverNow() + freezeMs());
        }
        cue("freeze");
        // A find already up there keeps the board; Vesper still says it.
        if (!flash) announce("snf-junk", `${name(fumbler)} grabbed junk!`);
        say(vesper("junk", name(fumbler)));
      }
    }
    if (phone) armThaw();
    render();
  }

  update(state);
  return {
    update,
    handleEvent() {},
    unmount() {
      live = false;
      clearTimeout(thaw);
      clearTimeout(flashTimer);
      standingTimers.splice(0).forEach(clearTimeout);
      if (!phone) hostSays(root, "");
      clearTimeout(shakeTimer);
      resized?.disconnect();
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
