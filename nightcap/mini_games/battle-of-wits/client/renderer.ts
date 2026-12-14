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
  // Kept apart from the drawing timers: a redraw must not swallow the verdict.
  let verdictTimer: ReturnType<typeof setTimeout> | undefined;
  // What the last reveal left behind: the scores, and hearts before this one.
  let scores: Record<string, number> = {};
  let before: Record<string, number> = {};
  let countdown: ReturnType<typeof useCountdown> | undefined;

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

  // The TV is the speaker: one cue for each moment.
  function cue(key: string, name: MiniGameCue): void {
    if (!phone) once(key, () => tvCue(root, name));
  }

  function say(key: string, line: string): void {
    if (!phone) once(`say ${key}`, () => hostSays(root, line));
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
    if (count <= 0) return "out";
    return count === 1 ? "1 heart" : `${count} hearts`;
  }

  function receiveStage(next: Stage): void {
    if (stage && stageNumber(next) <= stageNumber(stage)) return;
    before = stage?.lives ?? next.lives ?? {};
    scores = next.scores ?? stage?.scores ?? scores;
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
    const answer = current.phase === "reveal" ? current.answer : undefined;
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

  // One card for each player: who is in, what they are doing, and the score.
  function renderPlayers(parent: HTMLElement, current: Stage): void {
    const lives = Object.entries(current.lives ?? {});
    if (!lives.length) return;
    const list = append(parent, "ul");
    list.className = "bow-players";
    const locked = new Set(current.locked ?? []);
    const points = current.scores ?? scores;
    for (const [id, hearts] of lives) {
      const [mood, word] =
        hearts <= 0
          ? ["out", "Out"]
          : current.phase === "reveal"
            ? current.correct?.includes(id)
              ? ["right", "✓ Right"]
              : ["wrong", "✗ Missed"]
            : locked.has(id)
              ? ["locked", "✓ Locked in"]
              : ["thinking", "Thinking"];
      const card = append(list, "li");
      card.className = "bow-player";
      card.dataset.state = mood;
      append(card, "strong", names([id])).className = "bow-name";
      append(card, "span", word).className = "bow-pill";
      const meta = append(
        card,
        "span",
        `${"♥".repeat(Math.max(0, hearts))} ${points[id] ?? 0} pts`,
      );
      meta.className = "bow-meta";
      meta.setAttribute(
        "aria-label",
        `${livesText(hearts)}, ${points[id] ?? 0} points`,
      );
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

  function renderQuestion(parent: HTMLElement, current: Stage): void {
    if (!phone) {
      renderRoom(parent, current);
      return;
    }
    const mine = current.lives?.[ctx.characterId];
    if (player?.out || mine === 0) {
      append(parent, "p", "You're out. Watch the others suffer.");
      return;
    }
    if (mine !== undefined) append(parent, "p", `You have ${livesText(mine)}`);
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
      renderSort(parent, current);
      return;
    }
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
    const mine = current.lives?.[ctx.characterId] ?? 0;
    if (current.correct?.includes(ctx.characterId)) return ["right", "Right!"];
    if (current.kind === "sort" && mine > 0) {
      if (mine === before[ctx.characterId]) {
        return ["kept", "Half right. Heart kept."];
      }
    }
    return ["wrong", "Wrong."];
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
    const spectator = (before[ctx.characterId] ?? mine) === 0;
    if (mine !== undefined && !spectator) {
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
        mine > 0 ? `You have ${livesText(mine)}` : "You're out.",
      );
    }
    append(
      parent,
      "p",
      `Your score: ${current.scores?.[ctx.characterId] ?? 0} pts`,
    );
  }

  function renderResult(
    parent: HTMLElement,
    hold: NonNullable<MiniGameContext["state"]["resultHold"]>,
  ): void {
    append(parent, "h3", phone ? "Quiz over" : "Final standing");
    // A run that separated nobody is won by nobody: one tier holds everyone.
    const tie = hold.standing.length < 2;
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
        : `${firstTier.length === 1 ? "Winner" : "Winners"}: ${names(firstTier)}`;
      showStandings(parent, {
        standing: hold.standing,
        name: (id) => names([id]),
        headline,
        nobody: tie,
        elapsedMs: Date.now() - resultStart.time,
        timers: revealTimers,
      });
      say(
        "result",
        tie
          ? "A tie. How very unsatisfying for all of you."
          : "Take a bow. Briefly.",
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

  // The host has a word for what just happened.
  function hostLine(current: Stage): string {
    const right = current.correct ?? [];
    const alive = Object.values(current.lives ?? {}).filter((n) => n > 0);
    if (current.last && !current.locked?.length) {
      return "Nobody is even trying. We're stopping there.";
    }
    if (current.out?.length) {
      return `${names(current.out)}: out. Do sit down.`;
    }
    if (!right.length) return "Not one of you. I'm delighted.";
    if (right.length === alive.length && alive.length > 1) {
      return "Everybody got it. Insufferable.";
    }
    return `${fewNames(right)} got it. The rest of you, look ashamed.`;
  }

  // The sounds and lines of the moment on screen, each given once.
  function announce(): void {
    if (phone || !stage || state.resultHold || counting) return;
    const at = stage.index;
    if (stage.phase === "question") {
      cue(`question ${at}`, "question");
      say(`question ${at}`, "Answer on your telephone. Quietly.");
      const locked = stage.locked?.length ?? 0;
      for (let i = 1; i <= locked; i += 1) cue(`lock ${at} ${i}`, "lock");
      return;
    }
    const current = stage;
    say(`reveal ${at}`, hostLine(current));
    once(`reveal ${at}`, () => {
      tvCue(root, "reveal");
      verdictTimer = setTimeout(
        () => tvCue(root, current.correct?.length ? "right" : "wrong"),
        VERDICT_DELAY_MS,
      );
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
      say(`count ${stage.index}`, "Eyes up.");
    } else if (stage) {
      append(panel, "h3", stage.prompt).className = "bow-prompt";
      if (stage.phase === "reveal") renderReveal(panel, stage);
      else renderQuestion(panel, stage);
    } else {
      append(panel, "p", "Hold still. The quiz is coming.");
    }
    if (feedback) append(panel, "p", feedback).setAttribute("role", "status");
    if (phone) fx.muteButton(panel);
    announce();
    if (timer) {
      const clock = timer;
      countdown = useCountdown({
        deadlineAt: state.deadlineAt,
        view,
        now,
        onTick: (remaining) => {
          clock.textContent = formatRemaining(remaining);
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
