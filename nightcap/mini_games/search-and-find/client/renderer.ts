import {
  defineRenderer,
  formatRemaining,
  useCountdown,
  type MiniGameContext,
  type SurfaceLifecycle,
} from "@arcwright/mini-game-kit";

type Item = { id: string; label: string; glyph: string };
type Tile = { id: string; glyph: string };
type Floor = {
  items?: Item[];
  floor?: Tile[];
  claims?: Record<string, string>;
  racers?: string[];
  freeze_ms?: number;
  frozen_until?: Record<string, string>;
};

const GAME_ID = "search-and-find";
// The TV listens for this and plays its sound.
const CUE_EVENT = "mini-game-cue";
const HURRY_MS = 10_000;

function mount(root: HTMLElement, ctx: MiniGameContext): SurfaceLifecycle {
  const doc = root.ownerDocument;
  const view = doc.defaultView;
  const phone = ctx.surface === "phone";
  let state = ctx.state;
  let floor: Floor = {};
  let feedback = "";
  let frozen = false;
  let thaw: ReturnType<typeof setTimeout> | undefined;
  let countdown: ReturnType<typeof useCountdown> | undefined;
  let readyRequested = false;
  let live = true;
  let drawn = "";
  let paint: (() => void) | undefined;
  const sent = new Set<string>();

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

  // Which racer a claim belongs to, as a colour that stays the same all game.
  function colour(owner: string): string {
    return `snf-p${Math.max(0, (floor.racers ?? []).indexOf(owner)) % 4}`;
  }

  async function send(payload: Record<string, unknown>): Promise<boolean> {
    try {
      return (await ctx.submit(payload)).isAccepted;
    } catch {
      return false;
    }
  }

  const freezeMs = () => floor.freeze_ms ?? 1500;

  function hold(): void {
    frozen = true;
    feedback = "That is junk. Your fingers are frozen.";
    clearTimeout(thaw);
  }

  function thawIn(ms: number): void {
    thaw = setTimeout(() => {
      frozen = false;
      feedback = "";
      render();
    }, ms);
  }

  // The engine starts its freeze when the miss reaches it, so the phone counts
  // from the answer: it can never open the floor before the engine does.
  async function miss(): Promise<void> {
    hold();
    render();
    await send({ action: "miss" });
    if (!live) return;
    thawIn(freezeMs());
  }

  async function claim(item: Item): Promise<void> {
    sent.add(item.id);
    feedback = "";
    render();
    const got = await send({ action: "claim", object_id: item.id });
    if (!live) return;
    sent.delete(item.id);
    if (got) {
      floor = {
        ...floor,
        claims: { ...claims(), [item.id]: ctx.characterId },
      };
      feedback = `Got the ${item.label.toLowerCase()}!`;
    } else {
      feedback = "Too slow.";
    }
    render();
  }

  // The floor is built once and then repainted in place: rebuilding it when
  // somebody else claims would pull a tile from under a finger mid-tap.
  function buildBoard(panel: HTMLElement): () => void {
    const items = floor.items ?? [];
    const wanted = new Map(items.map((item) => [item.id, item]));
    const head = append(panel, "header", "snf-head");
    if (phone) append(head, "h2", "", "Search and Find");
    const left = append(head, "p", "snf-left");
    const timer = append(head, "p", "snf-timer");
    timer.setAttribute("aria-label", "Time remaining");
    const status = append(panel, "p", "snf-feedback");
    status.setAttribute("role", "status");
    const race = phone ? undefined : append(panel, "ul", "snf-race");
    const grid = append(panel, "div", "snf-floor");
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
          else void miss();
        });
      }
      return { id: tile.id, cell, tag };
    });
    const mine = phone ? append(panel, "p", "snf-mine") : undefined;
    const list = phone ? append(panel, "ul", "snf-wanted") : undefined;
    const rows = items.map((item) => ({
      id: item.id,
      row: list && append(list, "li", "", `${item.glyph} ${item.label}`),
    }));

    return () => {
      panel.classList.toggle("snf-frozen", frozen);
      const found = Object.keys(claims()).length;
      left.textContent = `${items.length - found} left to find`;
      status.textContent = state.status === "paused" ? "Paused" : feedback;
      for (const { id, cell, tag } of cells) {
        const owner = claims()[id];
        if (owner) {
          cell.classList.add("snf-taken", colour(owner));
          tag.textContent = name(owner).slice(0, 3);
        }
        if (phone) {
          (cell as HTMLButtonElement).disabled =
            frozen ||
            state.status !== "active" ||
            owner !== undefined ||
            sent.has(id);
        }
      }
      for (const { id, row } of rows) {
        row?.classList.toggle("snf-found", claims()[id] !== undefined);
      }
      if (mine) mine.textContent = `You have ${count(ctx.characterId)}`;
      if (race) {
        race.replaceChildren();
        const racers = [...(floor.racers ?? [])].sort(
          (a, b) => count(b) - count(a),
        );
        for (const id of racers) {
          const row = append(race, "li", colour(id));
          append(row, "span", "snf-racer", `${name(id)}: ${count(id)}`);
          const bar = append(row, "span", "snf-bar");
          const share = items.length ? count(id) / items.length : 0;
          bar.style.inlineSize = `${100 * share}%`;
        }
      }
      countdown?.cancel();
      if (state.status === "active" && state.deadlineAt) {
        countdown = useCountdown({
          deadlineAt: state.deadlineAt,
          view,
          now: serverNow,
          onTick: (remaining) => {
            timer.textContent = formatRemaining(remaining);
            panel.classList.toggle("snf-hurry", remaining <= HURRY_MS);
          },
        });
      }
    };
  }

  function renderResult(
    parent: HTMLElement,
    hold: NonNullable<MiniGameContext["state"]["resultHold"]>,
  ): void {
    append(parent, "h3", "", "Time. Hands off.");
    const top = hold.standing[0] ?? [];
    const level = hold.standing.length < 2;
    if (phone) {
      append(
        parent,
        "p",
        "",
        level
          ? "A tie. Nobody gets the sleuth, so don't look at me."
          : "Eyes on the TV for the standing.",
      );
      if (readyRequested || hold.myReady === true) {
        append(parent, "p", "locked-in", "✓ You're ready.");
      } else if (ctx.markReady) {
        const ready = append(parent, "button", "", "I'm ready");
        ready.type = "button";
        ready.disabled = hold.paused === true;
        ready.addEventListener("click", () => {
          readyRequested = true;
          render();
          void ctx.markReady?.(hold.phaseEntry).catch(() => {
            readyRequested = false;
            render();
          });
        });
      }
      return;
    }
    append(
      parent,
      "p",
      "snf-winner",
      level
        ? "A tie. Nobody gets the sleuth, and I'm keeping it."
        : `${top.map(name).join(" and ")} found the most.`,
    );
    const ranking = append(parent, "ol", "snf-ranking");
    for (const tier of hold.standing) {
      append(ranking, "li", "", tier.map(name).join(", "));
    }
  }

  function render(): void {
    if (!live) return;
    const hold = state.resultHold;
    const next = hold
      ? JSON.stringify([
          "result",
          hold.standing,
          hold.myReady,
          hold.paused,
          state.playerNames,
          readyRequested,
        ])
      : floor.floor
        ? "board"
        : "wait";
    if (next !== drawn) {
      drawn = next;
      countdown?.cancel();
      paint = undefined;
      root.replaceChildren();
      const panel = append(
        root,
        "section",
        `snf ${phone ? "snf-phone" : "snf-tv"}${hold ? " snf-result" : ""}`,
      );
      if (hold) renderResult(panel, hold);
      else if (floor.floor) paint = buildBoard(panel);
      else append(panel, "p", "", "Hold still. I am tipping out the junk.");
    }
    paint?.();
  }

  function update(next: MiniGameContext["state"]): void {
    state = next;
    const incoming = next.runtimeState as Floor | undefined;
    if (incoming?.floor) {
      const before = Object.keys(claims()).length;
      const known = floor.floor !== undefined;
      // A claim is never undone, so a late reply cannot take one back.
      floor = { ...incoming, claims: { ...claims(), ...incoming.claims } };
      // A reloaded phone picks up a freeze it is still serving.
      const until = incoming.frozen_until?.[ctx.characterId];
      if (phone && !known && until) {
        const left = Math.min(Date.parse(until) - serverNow(), freezeMs());
        if (left > 0) {
          hold();
          thawIn(left);
        }
      }
      if (!phone && known && Object.keys(claims()).length > before) {
        root.dispatchEvent(
          new (view ?? window).CustomEvent(CUE_EVENT, {
            bubbles: true,
            detail: "found",
          }),
        );
      }
    }
    render();
  }

  update(state);
  return {
    update,
    handleEvent() {},
    unmount() {
      live = false;
      clearTimeout(thaw);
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
