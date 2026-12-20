import {
  createSubmissionGuard,
  defineRenderer,
  formatRemaining,
  hostSays,
  phoneFx,
  prefersReducedMotion,
  showStandings,
  tvCue,
  useCountdown,
  type MiniGameContext,
  type MiniGameCue,
  type SubmissionGuard,
  type SurfaceLifecycle,
} from "@arcwright/mini-game-kit";

type Option = { id: string; label: string };
type Stage = {
  phase: "question" | "reveal";
  index: number;
  total: number;
  kind: "choice" | "sort";
  prompt: string;
  options: Option[];
  answer?: string[];
  correct?: string[];
  scores?: Record<string, number>;
  standing?: string[][];
  lives?: Record<string, number>;
  // Who went out on the question just revealed.
  out?: string[];
  // Who has locked an answer to this question. Never what they answered.
  locked?: string[];
  // The answer time. A question counts down while more than this remains.
  answer_seconds?: number;
  // Whether the quiz ends when this reveal does.
  last?: boolean;
  // Scores of the players answering from the van, and who there was right.
  van?: Record<string, number>;
  van_correct?: string[];
  // Who kept a life on a partly right answer, and who paid one.
  half?: string[];
  lost?: string[];
  lifeline?: boolean;
};
type PlayerView = {
  locked: boolean;
  out?: boolean;
  disabled?: string[];
  pinned?: { id: string; position: number };
};

const GAME_ID = "battle-of-wits";
// The reveal drum plays first, then right or wrong.
const VERDICT_DELAY_MS = 800;
const URGENT_SECONDS = 5;
const STREAK = 3;

// The host's reactions, DRAFT for the founder. None is said twice in a session;
// when a kind runs out, the last line simply stays up.
const LINES = {
  van: [
    "To the van, {names}. Headphones on.",
    "{names}, into the van. Mind the crisps.",
    "Off the floor, {names}. The van is almost warm.",
    "The van has room for {names}. Barely.",
  ],
  streak: [
    "{names}: three in a row. Show-off.",
    "{names} again. I suspect revision.",
    "Somebody stop {names}.",
  ],
  none: [
    "Not one of you. I'm delighted.",
    "A clean sweep of wrong. Beautiful.",
    "I shall pretend I didn't see that.",
  ],
  fromTheVan: [
    "Only the van knew. {names}, stop gloating.",
    "{names} got it from a parked vehicle. Think about that.",
  ],
  silence: [
    "Silence. How brave.",
    "Nothing? I did ask nicely.",
    "Not a peep. I can wait. I won't.",
  ],
  spared: [
    "All wrong at once. Nobody pays. This time.",
    "A group failure. I'll let that one go.",
  ],
  near: [
    "{names}: half right. Heart kept, dignity less so.",
    "Close, {names}. Close is a word I use loosely.",
  ],
  lastHeart: [
    "{names}, one heart left. Do be careful.",
    "A single heart for {names}. How thrilling.",
    "{names}, I can see the van from here.",
  ],
  all: [
    "Everybody got it. Insufferable.",
    "All of you. My questions are too kind.",
  ],
  some: [
    "{names} got it. The rest of you, look ashamed.",
    "{names} knew. How unlike you.",
    "Credit to {names}. The others are noted.",
    "{names}, correct. I'm as surprised as you.",
    "Only {names}. Take the hint, everyone else.",
    "{names} read a book once.",
  ],
} as const;
const SPOKEN = new Map<string, Set<string>>();

function stageNumber(stage: Stage): number {
  return stage.index * 2 + Number(stage.phase === "reveal");
}

function mount(root: HTMLElement, ctx: MiniGameContext): SurfaceLifecycle {
  const doc = root.ownerDocument;
  const view = doc.defaultView;
  const phone = ctx.surface === "phone";
  let state = ctx.state;
  let stage: Stage | undefined;
  let player: PlayerView | undefined;
  let order: string[] = [];
  let retryAnswer: (() => Promise<void>) | undefined;
  let pending = false;
  let feedback = "";
  let live = true;
  let dragId: string | undefined;
  let resultStart: { phaseEntry: number; time: number } | undefined;
  let chosenLabel = "";
  let drawn = "";
  const revealTimers: ReturnType<typeof setTimeout>[] = [];
  let readyRequested = false;
  // Cues and lines already given, so a redraw stays quiet.
  const done = new Set<string>();
  const fx = phoneFx(view);
  let counting = false;
  // The TV holds the answer back for a beat after a question it showed.
  let asked = -1;
  let revealed = -1;
  // Right answers in a row, from the reveals this screen has seen.
  const streaks: Record<string, number> = {};
  // Kept apart from the drawing timers: a redraw must not swallow the verdict.
  let verdictTimer: ReturnType<typeof setTimeout> | undefined;
  // What the last reveal left behind: the scores.
  let scores: Record<string, number> = {};
  let countdown: ReturnType<typeof useCountdown> | undefined;
  // The question as it stood before its reveal, shown until the answer lands.
  let earlier: Stage | undefined;

  function append<K extends keyof HTMLElementTagNameMap>(
    parent: HTMLElement,
    tag: K,
    text = "",
  ): HTMLElementTagNameMap[K] {
    const element = doc.createElement(tag);
    element.textContent = text;
    parent.append(element);
    return element;
  }

  function button(
    parent: HTMLElement,
    label: string,
    handle: () => void,
  ): HTMLButtonElement {
    const element = append(parent, "button", label);
    element.type = "button";
    element.style.minHeight = "44px";
    element.addEventListener("click", handle);
    return element;
  }

  function once(key: string, act: () => void): void {
    if (done.has(key)) return;
    done.add(key);
    act();
  }

  // The one thing to do, in a few words.
  function verb(current: Stage): string {
    if (holding(current)) return "And the answer is…";
    if (current.phase === "reveal") return "";
    if (current.kind === "sort") {
      return phone
        ? "Put them in order. Lock it."
        : "Order them on your phone.";
    }
    return phone ? "Tap the right answer." : "Answer on your phone.";
  }

  // The TV is the speaker: one cue for each moment.
  function cue(key: string, name: MiniGameCue): void {
    if (!phone) once(key, () => tvCue(root, name));
  }

  function say(key: string, words: string): void {
    if (!phone)
      once(`say ${key}`, () => {
        let spoken = SPOKEN.get(ctx.sessionId);
        if (!spoken) SPOKEN.set(ctx.sessionId, (spoken = new Set()));
        if (spoken.has(words)) return;
        spoken.add(words);
        hostSays(root, words);
      });
  }

  function now(): number {
    const sample = state.clock;
    return sample && view
      ? sample.serverMs + view.performance.now() - sample.localMs
      : Date.now();
  }

  // How long until the question on screen takes answers.
  function leadMs(): number {
    if (stage?.phase !== "question" || !stage.answer_seconds) return 0;
    if (!state.deadlineAt || state.resultHold) return 0;
    const left = Date.parse(state.deadlineAt) - now();
    return Math.max(0, left - stage.answer_seconds * 1000);
  }

  function names(ids: string[]): string {
    return ids.map((id) => state.playerNames?.[id] ?? "Player").join(", ");
  }

  // The first name and a count when more than two, so a line always fits.
  function fewNames(ids: string[]): string {
    if (ids.length <= 2) return names(ids).replace(", ", " and ");
    return `${names(ids.slice(0, 1))} and ${ids.length - 1} more`;
  }

  // Players still in who have not locked an answer to this question.
  function stillThinking(current: Stage): string[] {
    const locked = new Set(current.locked ?? []);
    return Object.entries(current.lives ?? {})
      .filter(([id, count]) => count > 0 && !locked.has(id))
      .map(([id]) => id);
  }

  // The gold tick and the words: an answer that is in never looks greyed out.
  function lockedIn(parent: HTMLElement, detail: string): void {
    const box = append(parent, "p");
    box.className = "locked-in";
    const tick = append(box, "span", "✓ ");
    tick.className = "locked-tick";
    tick.setAttribute("aria-hidden", "true");
    append(box, "strong", "Locked in");
    if (detail) append(box, "span", ` ${detail}`);
  }

  function addLocks(locked: string[] | undefined): void {
    if (!stage || !locked) return;
    const all = [...new Set([...(stage.locked ?? []), ...locked])];
    stage = { ...stage, locked: all };
  }

  function livesText(count: number): string {
    if (count <= 0) return "in the van";
    return count === 1 ? "1 heart" : `${count} hearts`;
  }

  function receiveStage(next: Stage): void {
    if (stage && stageNumber(next) <= stageNumber(stage)) return;
    scores = next.scores ?? stage?.scores ?? scores;
    earlier = stage;
    stage = next;
    order = next.options.map((option) => option.id);
    player = undefined;
    retryAnswer = undefined;
    pending = false;
    dragId = undefined;
    feedback = "";
    chosenLabel = "";
  }

  function receivePlayer(next: PlayerView): void {
    player = { ...next, locked: next.locked || player?.locked === true };
    const pin = next.pinned;
    if (pin && order[pin.position] !== pin.id) {
      order = order.filter((id) => id !== pin.id);
      order.splice(pin.position, 0, pin.id);
    }
  }

  function lockAnswer(
    answer: { option_id: string } | { order: string[] },
  ): void {
    if (!stage || !player || player.locked || retryAnswer) return;
    const index = stage.index;
    const payload = { action: stage.kind, question_index: index, ...answer };
    let submissionId: string | undefined;
    const guard = createSubmissionGuard({
      submit: (generatedId, input) =>
        ctx.submit(input, (submissionId ??= generatedId)),
    });
    retryAnswer = () => sendAnswer(index, () => guard.submit(payload));
    void retryAnswer();
  }

  async function sendAnswer(
    index: number,
    send: () => ReturnType<SubmissionGuard["submit"]>,
  ): Promise<void> {
    if (pending || state.status !== "active") return;
    pending = true;
    feedback = "";
    render();
    try {
      fx.tap();
      const result = await send();
      if (!live || stage?.index !== index || stage.phase !== "question") return;
      if (!result) return;
      retryAnswer = undefined;
      if (result.isAccepted) {
        receivePlayer({ ...player, locked: true });
      } else {
        feedback = "I refused that. Check your choice and try again.";
      }
    } catch {
      if (live && stage?.index === index && stage.phase === "question") {
        feedback = "That did not reach me. Try again.";
      }
    } finally {
      if (live && stage?.index === index && stage.phase === "question") {
        pending = false;
        render();
      }
    }
  }

  function move(from: number, to: number): boolean {
    if (from < 0 || to < 0 || to >= order.length || from === to) return false;
    const pin = player?.pinned?.position;
    if (
      pin !== undefined &&
      pin >= Math.min(from, to) &&
      pin <= Math.max(from, to)
    ) {
      return false;
    }
    const [id] = order.splice(from, 1);
    if (id === undefined) return false;
    order.splice(to, 0, id);
    render();
    return true;
  }

  function finishDrag(target: EventTarget | null): void {
    const source = dragId;
    dragId = undefined;
    if (!source || !(target instanceof (view?.Element ?? Element))) return;
    const row = target.closest<HTMLElement>("[data-sort-id]");
    if (row && root.contains(row))
      move(order.indexOf(source), order.indexOf(row.dataset.sortId ?? ""));
  }

  function renderSort(parent: HTMLElement, current: Stage): void {
    append(parent, "p", "Put them in order, then lock it.");
    const list = append(parent, "ol");
    list.className = "bow-sort";
    for (const [index, id] of order.entries()) {
      const label =
        current.options.find((option) => option.id === id)?.label ?? id;
      const row = append(list, "li");
      row.dataset.sortId = id;
      const pinned = player?.pinned?.position === index;
      const disabled = pending || state.status !== "active";
      append(row, "span", pinned ? `${label} (pre-placed)` : label);
      row.draggable = !disabled && !pinned;
      row.addEventListener("dragstart", (event) => {
        dragId = id;
        event.dataTransfer?.setData("text/plain", id);
      });
      row.addEventListener("dragover", (event) => event.preventDefault());
      row.addEventListener("drop", (event) => {
        event.preventDefault();
        finishDrag(row);
      });
      row.addEventListener("dragend", () => {
        dragId = undefined;
      });
      if (!pinned && !disabled) {
        const handle = append(row, "span", "↕");
        handle.setAttribute("aria-hidden", "true");
        handle.style.display = "inline-grid";
        handle.style.placeItems = "center";
        handle.style.minWidth = "44px";
        handle.style.minHeight = "44px";
        handle.style.touchAction = "none";
        handle.addEventListener("pointerdown", (event) => {
          if (event.pointerType === "mouse") return;
          dragId = id;
          handle.setPointerCapture(event.pointerId);
        });
        handle.addEventListener("pointerup", (event) => {
          finishDrag(doc.elementFromPoint(event.clientX, event.clientY));
        });
        handle.addEventListener("pointercancel", () => {
          dragId = undefined;
        });
      }
      for (const [word, offset] of [
        ["up", -1],
        ["down", 1],
      ] as const) {
        const dest = index + offset;
        const labelText = `Move ${label} ${word}`;
        const control = button(row, word === "up" ? "Up" : "Down", () => {
          if (!move(index, dest)) return;
          const controls = [
            ...root.querySelectorAll<HTMLButtonElement>("button"),
          ];
          const next =
            controls.find(
              (item) =>
                item.getAttribute("aria-label") === labelText && !item.disabled,
            ) ??
            controls.find(
              (item) =>
                item.closest("li")?.dataset.sortId === id && !item.disabled,
            );
          next?.focus();
        });
        control.setAttribute("aria-label", labelText);
        control.disabled =
          disabled ||
          pinned ||
          dest < 0 ||
          dest >= order.length ||
          dest === player?.pinned?.position;
      }
    }
    const lock = button(parent, "Lock this order", () => {
      chosenLabel = "Your order is in.";
      lockAnswer({ order: [...order] });
    });
    lock.disabled = pending || state.status !== "active";
  }

  // The four answers, lettered, shaped and coloured alike on every screen.
  function renderTiles(parent: HTMLElement, current: Stage): void {
    const list = append(parent, "ul");
    list.className = "bow-answers";
    const answer =
      current.phase === "reveal" && !holding(current)
        ? current.answer
        : undefined;
    const sorted = answer && current.kind === "sort";
    const ids = sorted ? answer : current.options.map((option) => option.id);
    for (const [place, id] of ids.entries()) {
      const index = current.options.findIndex((option) => option.id === id);
      const label = current.options[index]?.label ?? id;
      const item = append(
        list,
        "li",
        sorted ? `${place + 1}. ${label}` : label,
      );
      item.className = `bow-answer bow-c${index}`;
      if (!answer || sorted) continue;
      const right = answer.includes(id);
      item.classList.add(right ? "bow-right" : "bow-dim");
      if (right) item.textContent = `✓ ${label}`;
    }
  }

  function holding(current: Stage): boolean {
    return (
      current.phase === "reveal" &&
      asked === current.index &&
      revealed !== current.index &&
      !prefersReducedMotion(view)
    );
  }

  function card(
    list: HTMLElement,
    id: string,
    mood: string,
    word: string,
    meta: string,
    said: string,
  ): HTMLElement {
    const item = append(list, "li");
    item.className = "bow-player";
    item.dataset.state = mood;
    item.dataset.id = id;
    append(item, "strong", names([id])).className = "bow-name";
    append(item, "span", word).className = "bow-pill";
    const line = append(item, "span", meta);
    line.className = "bow-meta";
    line.setAttribute("aria-label", said);
    return item;
  }

  // Where the engine's standing puts a player; nobody is placed while all tie.
  function placeOf(current: Stage, id: string): number | undefined {
    const tiers = current.standing ?? [];
    if (tiers.length < 2) return undefined;
    let place = 1;
    for (const tier of tiers) {
      if (tier.includes(id)) return place;
      place += tier.length;
    }
    return undefined;
  }

  function ordinal(place: number): string {
    return `${place}${["st", "nd", "rd"][place - 1] ?? "th"}`;
  }

  // The floor: who is ahead, what each is doing, and the score.
  function renderPlayers(parent: HTMLElement, current: Stage): void {
    const lives = Object.entries(current.lives ?? {});
    if (!lives.length) return;
    const strip = append(parent, "div");
    strip.className = "bow-strip";
    const list = append(strip, "ul");
    list.className = "bow-players";
    const locked = new Set(current.locked ?? []);
    const open = current.phase === "question" || holding(current);
    // Until the answer lands, hearts, points and places are the old ones.
    const shown =
      holding(current) && earlier?.index === current.index ? earlier : current;
    const points = shown.scores ?? scores;
    const vanned = lives
      .map(([id]) => id)
      .filter((id) => (shown.lives?.[id] ?? 0) <= 0);
    const floor = lives
      .map(([id]) => id)
      .filter((id) => !vanned.includes(id))
      .sort((a, b) => (placeOf(shown, a) ?? 0) - (placeOf(shown, b) ?? 0));
    for (const id of floor) {
      const hearts = shown.lives?.[id] ?? 0;
      const place = placeOf(shown, id);
      const [mood, word] = open
        ? locked.has(id)
          ? ["locked", "✓ Locked in"]
          : ["thinking", "Thinking"]
        : current.correct?.includes(id)
          ? ["right", "✓ Right"]
          : ["wrong", "✗ Missed"];
      const item = card(
        list,
        id,
        mood,
        word,
        `${place ? `${ordinal(place)} ` : ""}${"♥".repeat(hearts)} ${points[id] ?? 0} pts`,
        `${place ? `${ordinal(place)}, ` : ""}${livesText(hearts)}, ${points[id] ?? 0} points`,
      );
      if (place === 1) item.classList.add("bow-leader");
    }
    if (!vanned.length) return;
    // Each side gets width in step with how many are on it.
    strip.style.gridTemplateColumns = `${lives.length - vanned.length}fr ${vanned.length}fr`;
    const van = append(strip, "ul");
    van.className = "bow-van";
    van.setAttribute("aria-label", "The van");
    for (const id of vanned) {
      const right = !open && current.van_correct?.includes(id) === true;
      const word = right
        ? "✓ Right"
        : !open && current.out?.includes(id)
          ? "To the van"
          : open && locked.has(id)
            ? "✓ Sent in"
            : "In the van";
      const total = current.van?.[id] ?? 0;
      const item = card(
        van,
        id,
        "van",
        word,
        `🎧 ${total} pts`,
        `van score ${total}`,
      );
      // A right answer crackles through on the radio.
      if (right) {
        once(`crackle ${current.index} ${id}`, () => {
          if (prefersReducedMotion(view)) return;
          item.animate?.(
            [0, -6, 6, -4, 4, 0].map((x) => ({
              transform: `translateX(${x}px)`,
            })),
            { duration: 420, iterations: 2 },
          );
        });
      }
    }
  }

  function renderRoom(parent: HTMLElement, current: Stage): void {
    renderTiles(parent, current);
    renderPlayers(parent, current);
  }

  function renderLocked(parent: HTMLElement, current: Stage): void {
    lockedIn(parent, chosenLabel);
    const waiting = stillThinking(current).filter(
      (id) => id !== ctx.characterId,
    );
    append(
      parent,
      "p",
      waiting.length
        ? `Waiting for ${fewNames(waiting)}`
        : "Now sit still and look smug.",
    ).setAttribute("role", "status");
  }

  // The phone's own place in the race.
  function renderPlace(parent: HTMLElement, current: Stage): void {
    const place = placeOf(current, ctx.characterId);
    const running = Object.values(current.lives ?? {}).filter((n) => n > 0);
    if (!place || (current.lives?.[ctx.characterId] ?? 0) <= 0) return;
    append(
      parent,
      "p",
      `You're ${ordinal(place)} of ${running.length}.`,
    ).className = "bow-place";
  }

  // Where each player's card sits now, so a change of place can be seen.
  function cardPlaces(): Map<string, number> {
    return new Map(
      Array.from(
        root.querySelectorAll<HTMLElement>(".bow-players .bow-player"),
        (item) => [item.dataset.id ?? "", item.getBoundingClientRect?.().left],
      ),
    );
  }

  function overtake(was: Map<string, number>): void {
    if (prefersReducedMotion(view)) return;
    for (const [id, left] of cardPlaces()) {
      const from = (was.get(id) ?? left) - left;
      if (!from) continue;
      root
        .querySelector<HTMLElement>(`.bow-player[data-id="${id}"]`)
        ?.animate?.(
          [{ transform: `translateX(${from}px)` }, { transform: "none" }],
          { duration: 500, easing: "ease-in-out" },
        );
    }
  }

  function renderQuestion(parent: HTMLElement, current: Stage): void {
    if (!phone) {
      renderRoom(parent, current);
      return;
    }
    const mine = current.lives?.[ctx.characterId];
    if (player?.out || mine === 0) {
      const van = append(parent, "div");
      van.className = "bow-van-note";
      append(van, "strong", "🎧 You're in the van.");
      append(van, "p", "Keep feeding us answers.");
      append(van, "p", `Van score: ${current.van?.[ctx.characterId] ?? 0}`);
    } else if (mine !== undefined) {
      append(parent, "p", `You have ${livesText(mine)}`);
    }
    if (player?.locked) {
      renderLocked(parent, current);
      return;
    }
    if (!player) {
      append(parent, "p", "Hold still. Your question is coming.");
      return;
    }
    if (retryAnswer) {
      if (pending) {
        append(parent, "p", "Sending your answer. Touch nothing.");
      } else {
        const retry = button(parent, "Retry answer", () => {
          void retryAnswer?.();
        });
        retry.disabled = state.status !== "active";
      }
      return;
    }
    if (current.kind === "sort") {
      if (player.pinned)
        append(parent, "p", "Lifeline: first card placed for you.");
      renderSort(parent, current);
      return;
    }
    if (player.disabled?.length)
      append(parent, "p", "Lifeline: two wrong answers ruled out.");
    const options = append(parent, "div");
    options.className = "bow-answers";
    for (const [index, option] of current.options.entries()) {
      const struck = player.disabled?.includes(option.id) === true;
      // A ruled-out answer says so in words; it is not struck through.
      const choice = button(
        options,
        struck ? `Ruled out: ${option.label}` : option.label,
        () => {
          chosenLabel = option.label;
          lockAnswer({ option_id: option.id });
        },
      );
      choice.setAttribute("aria-label", option.label);
      choice.className = `bow-answer bow-c${index}`;
      choice.disabled = struck || pending || state.status !== "active";
    }
  }

  // The phone's verdict, the moment the question closes.
  function verdict(current: Stage): ["right" | "kept" | "wrong", string] {
    const me = ctx.characterId;
    // No lives and not sent off by this question: answering from the van.
    if (current.lives?.[me] === 0 && !current.out?.includes(me)) {
      return current.van_correct?.includes(ctx.characterId)
        ? ["right", "Right. Radioed in."]
        : ["wrong", "Wrong. Just static."];
    }
    if (current.correct?.includes(me)) return ["right", "Right!"];
    if (current.half?.includes(me)) return ["kept", "Half right. Heart kept."];
    const missed = current.locked?.includes(me) ? "Wrong." : "No answer.";
    // Everyone on their last heart missed together, so nobody paid.
    const spared = current.lost !== undefined && !current.lost.includes(me);
    return ["wrong", spared ? `${missed} Nobody pays.` : missed];
  }

  function renderReveal(parent: HTMLElement, current: Stage): void {
    const labels = current.answer?.map(
      (id) => current.options.find((item) => item.id === id)?.label ?? id,
    );
    const correct = `Correct answer: ${labels?.join(" → ") ?? ""}`;
    if (!phone) {
      // The ringed tile, or the numbered order, is the answer.
      renderTiles(parent, current);
      renderPlayers(parent, current);
      return;
    }
    const mine = current.lives?.[ctx.characterId];
    if (mine !== undefined) {
      const [kind, word] = verdict(current);
      const flash = append(parent, "p", word);
      flash.className = `bow-flash bow-flash-${kind}`;
      flash.setAttribute("role", "status");
      once(`verdict ${current.index}`, () => {
        if (kind === "wrong") fx.wrong();
        else fx.right();
        if (prefersReducedMotion(view)) return;
        flash.animate?.([{ transform: "scale(0.4)" }, { transform: "none" }], {
          duration: 250,
          easing: "ease-out",
        });
      });
    }
    append(parent, "p", correct).className = "bow-correct";
    if (mine !== undefined) {
      append(
        parent,
        "p",
        mine > 0
          ? `You have ${livesText(mine)}`
          : current.out?.includes(ctx.characterId)
            ? "To the van. Headphones on."
            : `Van score: ${current.van?.[ctx.characterId] ?? 0}`,
      );
    }
    append(
      parent,
      "p",
      `Your score: ${current.scores?.[ctx.characterId] ?? 0} pts`,
    );
    renderPlace(parent, current);
  }

  function renderResult(
    parent: HTMLElement,
    hold: NonNullable<MiniGameContext["state"]["resultHold"]>,
  ): void {
    append(parent, "h3", phone ? "Quiz over" : "Final standing");
    const tie = hold.standing[0]?.length !== 1;
    if (phone) {
      append(
        parent,
        "p",
        tie
          ? "A tie. Nobody gets the sleuth, so don't look at me."
          : "Eyes on the TV for the standing.",
      );
    } else {
      if (resultStart?.phaseEntry !== hold.phaseEntry) {
        resultStart = { phaseEntry: hold.phaseEntry, time: Date.now() };
      }
      const firstTier = hold.standing[0] ?? [];
      const headline = tie
        ? "A tie. Nobody gets the sleuth, and I'm keeping it."
        : `Winner: ${names(firstTier)}. +1 sleuth`;
      showStandings(parent, {
        standing: hold.standing,
        name: (id) => names([id]),
        headline,
        nobody: tie,
        elapsedMs: Date.now() - resultStart.time,
        timers: revealTimers,
      });
      const [best] = Object.entries(stage?.van ?? {}).sort(
        (a, b) => b[1] - a[1],
      );
      if (best && best[1] > 0) {
        append(
          parent,
          "p",
          `Best in the van: ${names([best[0]])}, ${best[1]} pts. For pride.`,
        ).className = "bow-van-best";
      }
      say(
        "result",
        tie
          ? "A tie. How very unsatisfying for all of you."
          : "One sleuth for the final sweep. Take a bow, briefly.",
      );
    }
    append(
      parent,
      "p",
      phone
        ? "Tap I'm ready when you have finished gloating."
        : "Tap I'm ready on your phones, and I will carry on.",
    );
    const markReady = ctx.markReady;
    if (phone && (readyRequested || hold.myReady === true)) {
      lockedIn(parent, "You're ready.");
    } else if (phone && markReady) {
      const ready = button(parent, "I'm ready", () => {
        readyRequested = true;
        render();
        void markReady(hold.phaseEntry).catch(() => {
          readyRequested = false;
          feedback = "That did not reach me. Try again.";
          render();
        });
      });
      ready.disabled = hold.paused === true;
    }
  }

  // The first line of a kind not yet said in this session.
  function line(kind: keyof typeof LINES, ids: string[] = []): string {
    let spoken = SPOKEN.get(ctx.sessionId);
    if (!spoken) SPOKEN.set(ctx.sessionId, (spoken = new Set()));
    const who = fewNames(ids);
    const next = LINES[kind]
      .map((text) => text.replace("{names}", who))
      .find((text) => !spoken.has(text));
    if (!next) return "";
    spoken.add(next);
    return next;
  }

  // The host reacts to the thing most worth remarking on.
  function hostLine(current: Stage): string {
    const right = current.correct ?? [];
    const floor = Object.entries(current.lives ?? {}).filter(([, n]) => n > 0);
    for (const id of Object.keys(current.lives ?? {})) {
      streaks[id] = right.includes(id) ? (streaks[id] ?? 0) + 1 : 0;
    }
    // Who answered from the floor. The van is heard from, but not counted.
    const answered = (current.locked ?? []).filter(
      (id) => (current.lives?.[id] ?? 0) > 0 || current.out?.includes(id),
    );
    if (current.out?.length) return line("van", current.out);
    const running = right.filter((id) => streaks[id] === STREAK);
    if (running.length) return line("streak", running);
    const half = current.half ?? [];
    if (!right.length && current.van_correct?.length) {
      return line("fromTheVan", current.van_correct);
    }
    if (!answered.length) return line("silence");
    const down = floor
      .filter(([id, n]) => n === 1 && current.lost?.includes(id))
      .map(([id]) => id);
    if (down.length) return line("lastHeart", down);
    if (half.length) return line("near", half);
    if (!right.length) {
      return line(current.lost?.length === 0 ? "spared" : "none");
    }
    if (right.length === floor.length && floor.length > 1) return line("all");
    return line("some", right);
  }

  // The answer lands: right or wrong, and the host's word on it.
  function land(current: Stage): void {
    revealed = current.index;
    render();
    tvCue(root, current.correct?.length ? "right" : "wrong");
    const words = hostLine(current);
    if (words) hostSays(root, words);
  }

  // The sounds of the moment on screen, each given once.
  function announce(): void {
    if (phone || !stage || state.resultHold) return;
    const at = stage.index;
    // A new question drops the reaction to the last one.
    if (stage.phase === "question") {
      once(`clear ${at}`, () => hostSays(root, ""));
    }
    if (counting) return;
    if (stage.phase === "question") {
      asked = at;
      cue(`question ${at}`, "question");
      if (stage.lifeline) {
        const help =
          stage.kind === "sort"
            ? "your first card is placed"
            : "two wrong answers are gone";
        say(
          `lifeline ${at}`,
          `Question ${at + 1}. Lifeline for the lowest-scoring agents still in: ${help}.`,
        );
      }
      for (const id of stage.locked ?? []) {
        once(`lock ${at} ${id}`, () => {
          tvCue(root, "lock");
          if (prefersReducedMotion(view)) return;
          root
            .querySelector<HTMLElement>(`.bow-player[data-id="${id}"]`)
            ?.animate?.([{ transform: "scale(1.15)" }, { transform: "none" }], {
              duration: 250,
              easing: "ease-out",
            });
        });
      }
      return;
    }
    const current = stage;
    once(`reveal ${at}`, () => {
      // A build-up, a beat, then the answer.
      tvCue(root, "reveal");
      verdictTimer = setTimeout(() => land(current), VERDICT_DELAY_MS);
    });
  }

  // The last seconds: the screen changes, and anyone still thinking is told.
  function hurry(second: string): void {
    root.querySelector(".bow")?.classList.add("bow-urgent");
    for (const pill of root.querySelectorAll(
      '.bow-player[data-state="thinking"] .bow-pill',
    )) {
      pill.textContent = "Hurry!";
    }
    once(`pulse ${second}`, () => {
      if (prefersReducedMotion(view)) return;
      root
        .querySelector<HTMLElement>(".bow-timer")
        ?.animate?.([{ transform: "scale(1.5)" }, { transform: "none" }], {
          duration: 300,
          easing: "ease-out",
        });
    });
  }

  // Each second of the clock: the 3, 2, 1, then the last five.
  function onSecond(remaining: number): void {
    if (!stage || stage.phase !== "question") return;
    const lead = leadMs();
    if (lead > 0) {
      const digit = Math.ceil(lead / 1000);
      const shown = root.querySelector(".bow-digit");
      if (shown) shown.textContent = String(digit);
      cue(`tick ${stage.index} ${digit}`, "tick");
      return;
    }
    const seconds = Math.ceil(remaining / 1000);
    if (seconds > 0 && seconds <= URGENT_SECONDS) {
      cue(`urgent ${stage.index} ${seconds}`, "urgent");
      hurry(`${stage.index} ${seconds}`);
    }
  }

  // Everything this surface draws from. Rebuilding the page when none of it
  // changed would pull a button from under a finger mid-tap.
  function picture(): string {
    const hold = state.resultHold;
    const hidesLocks = phone && player?.locked !== true;
    return JSON.stringify([
      stage && { ...stage, locked: hidesLocks ? undefined : stage.locked },
      player,
      order,
      counting,
      revealed,
      state.status,
      state.deadlineAt,
      state.playerNames,
      hold && [hold.phaseEntry, hold.standing, hold.myReady, hold.paused],
      feedback,
      pending,
      Boolean(retryAnswer),
      readyRequested,
    ]);
  }

  function render(): void {
    if (!live) return;
    // A paused clock keeps what was on screen.
    if (state.status !== "paused") counting = leadMs() > 0;
    const next = picture();
    if (next === drawn) return;
    drawn = next;
    revealTimers.splice(0).forEach(clearTimeout);
    countdown?.cancel();
    const was = phone ? new Map<string, number>() : cardPlaces();
    root.replaceChildren();
    const panel = append(root, "section");
    panel.className = phone ? "bow bow-phone" : "bow bow-tv";
    if (state.resultHold) panel.classList.add("bow-result");
    else if (stage?.phase === "reveal") panel.classList.add("bow-reveal");
    const head = append(panel, "header");
    head.className = "bow-head";
    append(head, "h2", "Battle of Wits");
    if (stage && !state.resultHold) {
      append(head, "p", `Question ${stage.index + 1} of ${stage.total}`);
      const todo = verb(stage);
      if (todo) append(head, "p", todo).className = "bow-verb";
    }
    let timer: HTMLElement | undefined;
    if (state.status === "paused" || state.resultHold?.paused) {
      append(head, "p", "Paused");
    } else if (state.deadlineAt) {
      timer = append(head, "p");
      timer.className = "bow-timer";
      timer.setAttribute("aria-label", "Time remaining");
      // The clock starts with the answers.
      timer.hidden = counting;
    }
    if (state.resultHold) {
      renderResult(panel, state.resultHold);
    } else if (stage && counting) {
      const count = append(panel, "div");
      count.className = "bow-count";
      append(count, "p", `Question ${stage.index + 1}. Eyes up.`);
      append(count, "strong", String(Math.ceil(leadMs() / 1000))).className =
        "bow-digit";
    } else if (stage) {
      append(panel, "h3", stage.prompt).className = "bow-prompt";
      if (stage.phase === "reveal") renderReveal(panel, stage);
      else {
        // The time left, draining.
        const fuse = append(panel, "div");
        fuse.className = "bow-fuse";
        fuse.setAttribute("aria-hidden", "true");
        append(fuse, "span");
        if (phone) renderPlace(panel, stage);
        renderQuestion(panel, stage);
      }
    } else {
      append(panel, "p", "Hold still. The quiz is coming.");
    }
    if (feedback) append(panel, "p", feedback).setAttribute("role", "status");
    if (phone) fx.muteButton(panel);
    overtake(was);
    announce();
    if (timer) {
      const clock = timer;
      countdown = useCountdown({
        deadlineAt: state.deadlineAt,
        view,
        now,
        onTick: (remaining) => {
          clock.textContent = formatRemaining(remaining);
          const fuse = root.querySelector<HTMLElement>(".bow-fuse > span");
          if (fuse && stage?.answer_seconds) {
            const share = remaining / (stage.answer_seconds * 1000);
            fuse.style.inlineSize = `${Math.min(1, share) * 100}%`;
          }
          onSecond(remaining);
          // The countdown is over: draw the question.
          if (counting && leadMs() === 0) render();
        },
      });
    }
  }

  function update(next: MiniGameContext["state"]): void {
    const incoming = next.runtimeState?.stage as Stage | undefined;
    const stale =
      incoming && stage && stageNumber(incoming) < stageNumber(stage);
    state = stale ? { ...next, deadlineAt: state.deadlineAt } : next;
    if (incoming && !stale) {
      receiveStage(incoming);
      if (stage && stageNumber(incoming) === stageNumber(stage)) {
        addLocks(incoming.locked);
      }
      if (phone) {
        const own = (
          next.runtimeState?.player as Record<string, PlayerView> | undefined
        )?.[ctx.characterId];
        if (own) receivePlayer(own);
      }
    }
    render();
  }

  update(state);
  return {
    update,
    handleEvent(event) {
      if (event.payload.run_id !== state.runId || state.resultHold) return;
      if (event.event_type === "battle_of_wits_stage") {
        const next = event.payload.stage as Stage | undefined;
        if (!next || (stage && stageNumber(next) <= stageNumber(stage))) return;
        receiveStage(next);
        const deadline = event.payload.deadline_at;
        if (typeof deadline === "string")
          state = { ...state, deadlineAt: deadline };
        render();
      }
      if (
        event.event_type === "battle_of_wits_locked" &&
        stage?.phase === "question" &&
        event.payload.index === stage.index
      ) {
        addLocks(event.payload.locked as string[] | undefined);
        render();
      }
      if (
        event.event_type === "battle_of_wits_player" &&
        phone &&
        event.target_player_id === ctx.participantId &&
        stage?.phase === "question" &&
        event.payload.index === stage.index
      ) {
        const own = event.payload.player as PlayerView | undefined;
        if (own) {
          receivePlayer(own);
          render();
        }
      }
    },
    unmount() {
      live = false;
      revealTimers.splice(0).forEach(clearTimeout);
      countdown?.cancel();
      clearTimeout(verdictTimer);
      if (!phone) hostSays(root, "");
      drawn = "";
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
