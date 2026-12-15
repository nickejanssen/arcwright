import {
  defineRenderer,
  formatRemaining,
  hostSays,
  phoneFx,
  showStandings,
  tvCue,
  useCountdown,
  type MiniGameContext,
  type MiniGameCue,
  type SurfaceLifecycle,
} from "@arcwright/mini-game-kit";

type Item = { id: string; label: string; glyph: string };
type Tile = { id: string; glyph: string };
type Floor = {
  items?: Item[];
  floor?: Tile[];
  claims?: Record<string, string>;
  racers?: string[];
  seats?: Record<string, string>;
  freeze_ms?: number;
  frozen_until?: Record<string, string>;
  opens_at?: string;
  misses?: Record<string, number>;
};
type Flash = { tone: string; line: string };
type Feedback = { kind: "" | "found" | "junk" | "slow"; text: string };
// The one thing to do, in eight words or fewer: the phone's, then the TV's.
const HINT = "Tap listed things first. Junk freezes you.";
const TV_VERB = "Find them first. Tap your phone!";

const GAME_ID = "search-and-find";
// How soon after the start a screen still says "go"; later is a reload.
const START_GRACE_MS = 5_000;
// How long "Go!" stays over the floor once the count-in ends.
const GO_MS = 700;
const HURRY_MS = 10_000;
// How long the TV holds a claim in big letters.
const FLASH_MS = 2_400;
// How long a junk tile shakes under the finger.
const SHAKE_MS = 450;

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
  hurry: ["Ten seconds, darlings. Grab something."],
  crowned: ["Sharp eyes. Pocket your prize."],
  level: ["Level pegging. I'll keep the sleuth, then."],
};
type Moment = keyof typeof VESPER;

function mount(root: HTMLElement, ctx: MiniGameContext): SurfaceLifecycle {
  const doc = root.ownerDocument;
  const view = doc.defaultView;
  const phone = ctx.surface === "phone";
  let state = ctx.state;
  let floor: Floor = {};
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
  let lastCount = 0;
  let lastTick = 0;
  let whistled = false;
  // The kit's click and buzz on a phone, with the player's own mute switch.
  const fx = phoneFx(view);
  // When the result first showed, so a redraw does not count it up again.
  let resultStart: { phaseEntry: number; time: number } | undefined;
  const standingTimers: ReturnType<typeof setTimeout>[] = [];
  const sent = new Set<string>();
  const shaking = new Map<string, ReturnType<typeof setTimeout>>();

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
  const count = (id: string) =>
    Object.values(claims()).filter((owner) => owner === id).length;
  // The result's standing names seats; the floor's claims name racers.
  const racerOf = (seat: string) => floor.seats?.[seat] ?? seat;
  const label = (id: string) =>
    (floor.items ?? []).find((item) => item.id === id)?.label ?? "thing";

  // Which racer a claim belongs to, as a colour that stays the same all game.
  function colour(owner: string): string {
    return `snf-p${Math.max(0, (floor.racers ?? []).indexOf(owner)) % 4}`;
  }

  // A stamp's words: "You" on your own phone, otherwise the claimer's name.
  // A tile is small, so it takes the first letters: two on the TV, where the
  // letters are big and the whole tile also turns the claimer's colour.
  const stamp = (owner: string, short = false) =>
    phone && owner === ctx.characterId
      ? "You"
      : short
        ? name(owner).slice(0, phone ? 3 : 2)
        : name(owner);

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
    feedback = { kind: "junk", text: "Junk! Your fingers are frozen." };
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
      return;
    }
    thaw = setTimeout(() => {
      thawNow();
      render();
    }, left);
  }

  function thawIn(ms: number): void {
    thawAt = serverNow() + ms;
    armThaw();
  }

  // A tile shakes when junk is tapped. It moves in place, never in the flow.
  function shake(id: string): void {
    clearTimeout(shaking.get(id));
    shaking.set(
      id,
      setTimeout(() => {
        shaking.delete(id);
        render();
      }, SHAKE_MS),
    );
  }

  // The engine starts its freeze when the miss reaches it, so the phone counts
  // from the answer: it can never open the floor before the engine does.
  async function miss(id: string): Promise<void> {
    fx.wrong();
    shake(id);
    hold(freezeMs());
    render();
    await send({ action: "miss" });
    if (!live) return;
    // The engine's own end, if its refresh came first, is the one to keep.
    if (thawAt === undefined) thawIn(freezeMs());
  }

  async function claim(item: Item): Promise<void> {
    fx.tap();
    sent.add(item.id);
    feedback = { kind: "", text: "" };
    render();
    const got = await send({ action: "claim", object_id: item.id });
    if (!live) return;
    sent.delete(item.id);
    if (got) {
      floor = {
        ...floor,
        claims: { ...claims(), [item.id]: ctx.characterId },
      };
      fx.right();
      feedback = {
        kind: "found",
        text: `Got the ${item.label.toLowerCase()}!`,
      };
    } else {
      feedback = { kind: "slow", text: "Too slow. Somebody beat you to it." };
    }
    render();
  }

  // Which of Vesper's moments a find is: the very first, a racer taking the
  // lead alone from whoever last held it alone, or an ordinary find.
  function reaction(owner: string, before: Record<string, string>): Moment {
    const mark = count(owner);
    const alone = (floor.racers ?? []).every(
      (id) => id === owner || count(id) < mark,
    );
    const was = leading;
    if (alone) leading = owner;
    if (Object.keys(before).length === 0) return "first";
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

  // The TV ticks each of the last seconds and blows the whistle at nought.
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
      if (second !== lastTick) {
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
      if (number !== lastCount) {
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

  // The floor is built once and then repainted in place: rebuilding it when
  // somebody else claims would pull a tile from under a finger mid-tap.
  function buildBoard(panel: HTMLElement): () => void {
    const items = floor.items ?? [];
    const wanted = new Map(items.map((item) => [item.id, item]));
    const head = append(panel, "header", "snf-head");
    // The TV's head line: what to do, or for a moment what just happened.
    // It sits in the head, so a flash never covers the floor. The phone's
    // own frame already names the game.
    const shout = phone ? undefined : append(head, "div", "snf-flash");
    shout?.setAttribute("aria-live", "polite");
    const left = append(head, "p", "snf-left");
    const timer = clock(head);

    // On the phone the list sits above the floor, so the eye goes list, floor.
    const list = phone ? append(panel, "ul", "snf-wanted") : undefined;
    const status = append(panel, "p", "snf-feedback");
    status.setAttribute("role", "status");

    const stage = append(panel, "div", "snf-stage");
    const board = append(stage, "div", "snf-board");
    const grid = append(board, "div", "snf-floor");
    const cells = (floor.floor ?? []).map((tile) => {
      const cell = append(grid, phone ? "button" : "div", "snf-tile");
      append(cell, "span", "snf-glyph", tile.glyph);
      const tag = append(cell, "span", "snf-owner");
      const item = wanted.get(tile.id);
      if (phone) {
        const control = cell as HTMLButtonElement;
        control.type = "button";
        control.setAttribute("aria-label", item?.label ?? "Junk");
        control.dataset.tile = tile.id;
        control.addEventListener("click", () => {
          if (item) void claim(item);
          else void miss(tile.id);
        });
      }
      return { id: tile.id, cell, tag };
    });
    // The 3-2-1, over the floor until it opens, so nobody aims early.
    const go = append(board, "div", "snf-go");
    go.setAttribute("aria-live", "assertive");
    const goCount = append(go, "p", "snf-go-count");
    append(go, "p", "snf-go-verb", phone ? HINT : TV_VERB);
    // Laid over the floor, so showing it moves nothing.
    const ice = phone ? append(board, "div", "snf-ice") : undefined;
    if (ice) {
      ice.setAttribute("aria-hidden", "true");
      append(ice, "span", "snf-ice-word", "Frozen");
      append(ice, "span", "snf-ice-bar");
    }

    const tvList = phone ? undefined : append(stage, "div", "snf-list");
    if (tvList) append(tvList, "p", "snf-list-head", "Wanted");
    const cards = tvList ? append(tvList, "ul", "snf-wanted") : list;
    const rows = items.map((item) => {
      const row = append(cards as HTMLElement, "li", "snf-card");
      row.dataset.item = item.id;
      append(row, "span", "snf-card-glyph", item.glyph);
      append(row, "span", "snf-card-label", item.label);
      const tag = append(row, "span", "snf-owner");
      return { id: item.id, row, tag };
    });
    // Every racer's score, on the phone too: a frozen player, or one with
    // nothing left to find, still watches the race.
    // Three or four racers on the TV take two columns, so a long name fits.
    const race = append(
      panel,
      "ul",
      !phone && (floor.racers ?? []).length > 2
        ? "snf-race snf-race-grid"
        : "snf-race",
    );
    const chips = (floor.racers ?? []).map((id) => {
      const chip = append(race, "li", `snf-chip ${colour(id)}`);
      const racer = append(chip, "span", "snf-racer");
      const score = append(chip, "span", "snf-score");
      return { id, chip, racer, score };
    });
    // The phone's own mute switch, in the head where the count used to be.
    if (phone) fx.muteButton(head);
    // Start from "nothing shown", so the first paint writes the head line.
    let shown: Flash | undefined | null = null;
    let gate = "";

    // The count-in's words, and the floor locked until it is over.
    function opening(): void {
      const words = countIn();
      if (words === gate) return;
      gate = words;
      // A new number each second, so its slam plays again.
      goCount.replaceChildren();
      if (words) append(goCount, "span", "snf-go-num", words);
      panel.classList.toggle("snf-counting", words !== "");
      lockTiles();
    }

    function lockTiles(): void {
      if (!phone) return;
      for (const { id, cell } of cells) {
        (cell as HTMLButtonElement).disabled =
          frozen ||
          state.status !== "active" ||
          counting() ||
          claims()[id] !== undefined ||
          sent.has(id);
      }
    }

    const paintBoard = (): void => {
      panel.classList.toggle("snf-frozen", frozen);
      if (ice) ice.style.setProperty("--snf-freeze", `${frozenFor}ms`);
      const found = Object.keys(claims()).length;
      left.textContent = `${items.length - found} left to find`;
      const paused = state.status === "paused";
      const idle = !paused && !feedback.text;
      status.textContent = paused ? "Paused" : feedback.text || HINT;
      status.dataset.kind = paused ? "" : idle ? "hint" : feedback.kind;
      for (const { id, cell, tag } of cells) {
        const owner = claims()[id];
        if (owner) {
          cell.classList.add("snf-taken", colour(owner));
          cell.classList.toggle("snf-mine", owner === ctx.characterId);
          tag.textContent = stamp(owner, true);
        }
        cell.classList.toggle("snf-shake", shaking.has(id));
        cell.classList.toggle("snf-pending", sent.has(id));
      }
      lockTiles();
      for (const { id, row, tag } of rows) {
        const owner = claims()[id];
        row.classList.toggle("snf-found", owner !== undefined);
        if (owner) {
          row.classList.add(colour(owner));
          tag.textContent = stamp(owner, true);
        }
      }
      const leader = Math.max(0, ...(floor.racers ?? []).map(count));
      // The strip never reorders: a chip that jumps is a chip nobody can find.
      for (const entry of chips) {
        // Names can land after the floor, so each paint writes them again.
        entry.racer.textContent =
          phone && entry.id === ctx.characterId ? "You" : name(entry.id);
        const mark = count(entry.id);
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
            // The clock shows play time: it holds full through the 3-2-1.
            const play = Math.min(
              remaining,
              Date.parse(state.deadlineAt ?? "") - opensAt(),
            );
            timer.textContent = formatRemaining(
              Number.isFinite(play) ? Math.max(0, play) : remaining,
            );
            panel.classList.toggle("snf-hurry", remaining <= HURRY_MS);
            if (!phone) countDown(remaining);
          },
        });
      }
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
    const level = held.standing.length < 2;
    // The engine's final count, by seat. The last find can end the run in
    // the same move, so the floor this screen last saw may be one short.
    // Without it, a screen reloaded during the result has nothing to count.
    const finds = (seat: string, racer: string): number | undefined =>
      held.claimCounts?.[seat] ?? (floor.floor ? count(racer) : undefined);
    if (phone) {
      const mark = finds(ctx.participantId, ctx.characterId);
      if (mark !== undefined) {
        append(
          parent,
          "p",
          "snf-tally",
          `You found ${mark} ${mark === 1 ? "thing" : "things"}.`,
        );
      }
      append(
        parent,
        "p",
        "",
        level
          ? "A tie. Nobody gets the sleuth, so don't look at me."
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
      standing: held.standing,
      name: (id) => {
        const mark = finds(id, racerOf(id));
        return mark === undefined ? name(id) : `${name(id)}: ${mark}`;
      },
      headline: level
        ? "A tie. Nobody gets the sleuth, and I'm keeping it."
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
      : floor.floor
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
      else if (floor.floor) paint = buildBoard(panel);
      else
        append(
          panel,
          "p",
          "snf-wait",
          "Hold still. I am tipping out the junk.",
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
    const incoming = next.runtimeState as Floor | undefined;
    if (incoming?.floor) {
      const before = claims();
      const missesBefore = floor.misses ?? {};
      const known = floor.floor !== undefined;
      // A claim is never undone, so a late reply cannot take one back.
      floor = { ...incoming, claims: { ...before, ...incoming.claims } };
      // The engine's freeze end, while play runs: it picks up a freeze a
      // reloaded phone is still serving, and the end a pause moved on.
      const until = incoming.frozen_until?.[ctx.characterId];
      const left =
        until === undefined
          ? 0
          : Math.min(Date.parse(until) - serverNow(), freezeMs());
      if (phone && !known && state.status === "paused") {
        // Reloaded mid-pause: hold a freeze that is plainly still on, run no
        // clock, and take the engine's end when play resumes.
        if (left > 0) hold(left);
        resumeFreeze = until !== undefined;
      } else if (phone && state.status === "active") {
        if (left > 0 && (frozen || !known || resumeFreeze)) {
          if (!frozen) hold(left);
          thawAt = serverNow() + left;
        } else if (resumeFreeze && frozen) {
          thawNow();
        }
        resumeFreeze = false;
      }
      const fresh = Object.keys(claims()).filter((id) => !(id in before));
      if (!phone && known && fresh.length > 0) {
        const newest = fresh[fresh.length - 1];
        const owner = newest === undefined ? undefined : claims()[newest];
        if (newest !== undefined && owner !== undefined) {
          announce(
            colour(owner),
            `${name(owner)} got the ${label(newest).toLowerCase()}!`,
          );
          say(vesper(reaction(owner, before), name(owner)));
        }
        cue("right");
      }
      // A junk tap is teased on the TV, unless a find is already up there.
      const fumbler = (floor.racers ?? []).find(
        (id) => (incoming.misses?.[id] ?? 0) > (missesBefore[id] ?? 0),
      );
      if (!phone && known && fumbler) {
        cue("wrong");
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
      for (const timer of shaking.values()) clearTimeout(timer);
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
