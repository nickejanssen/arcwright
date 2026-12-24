import {
  defineRenderer,
  hostSays,
  phoneFx,
  seatOf,
  tvClock,
  tvCue,
  tvScores,
  type MiniGameContext,
  type MiniGameCue,
  type SurfaceLifecycle,
} from "@arcwright/mini-game-kit";
import "./styles.css";

type State = MiniGameContext["state"];
const URGENT_SECONDS = 5;
interface Card {
  id: number;
  text: string;
}
interface Reveal extends Card {
  author: string | null;
  truth: boolean;
  voters: string[];
}
interface Board {
  players: string[];
  seats: Record<string, string>;
  subject: string;
  question: string;
  phase: string;
  turn: number;
  ready: string[];
  scores: Record<string, number>;
  private?: Record<string, { choices?: Card[]; replaced?: boolean }>;
  revealed: Reveal[];
  winners?: string[];
}

function mount(root: HTMLElement, ctx: MiniGameContext): SurfaceLifecycle {
  const doc = root.ownerDocument,
    view = doc.defaultView!;
  const phone = ctx.surface === "phone",
    me = ctx.characterId,
    fx = phoneFx(view);
  let state = ctx.state,
    draft = "",
    lastTurn = -1,
    scene = "",
    lastSecond = -1,
    lowest = Infinity;
  let pending = "",
    accepted = "",
    error = "",
    disposed = false;
  const comments = new Map<string, string>();
  let retry: { action: string; id: string } | undefined;
  let liveControls = "";
  let previousReady = new Set<string>();
  let shownSubject = "";
  const frame = doc.createElement("section");
  frame.className = "ah " + (phone ? "ah-phone" : "ah-tv");
  root.replaceChildren(frame);
  function add(parent: HTMLElement, tag: string, cls: string, text = "") {
    const node = doc.createElement(tag);
    node.className = cls;
    node.textContent = text;
    parent.append(node);
    return node;
  }
  // Whether this moment has a clock. The phone draws it; the TV's band does.
  let timed = false;
  let timer: HTMLElement | undefined;
  function tick() {
    if (!timed || !state.deadlineAt || state.status === "paused") return;
    // The engine's clock: its time at the last read, and how long ago that was.
    const now = state.clock
      ? state.clock.serverMs + view.performance.now() - state.clock.localMs
      : Date.now();
    const seconds = Math.max(
      0,
      Math.ceil((Date.parse(state.deadlineAt) - now) / 1000),
    );
    if (seconds === lastSecond) return;
    lastSecond = seconds;
    if (timer) timer.textContent = String(seconds);
    if (!phone) tvClock(root, String(seconds), seconds <= 3);
    // A clock corrected backwards, or a redraw, does not sound a second twice.
    if (phone || !seconds || seconds >= lowest) return;
    lowest = seconds;
    if (scene.split("/")[1] === "countdown") tvCue(root, "tick");
    else if (seconds <= URGENT_SECONDS) tvCue(root, "urgent");
  }
  function draw(next: State) {
    if (disposed) return;
    state = next;
    const s = state.runtimeState as unknown as Board | undefined;
    const hold = state.resultHold;
    const name = (id: string) =>
      state.playerNames?.[s?.seats?.[id] ?? id] ??
      state.playerNames?.[id] ??
      "Agent " +
        ((s?.players ?? hold?.standing.flat() ?? []).findIndex(
          (x) => x === id || s?.seats?.[x] === id,
        ) +
          1);
    const controls =
      phone &&
      !hold &&
      state.status === "active" &&
      s?.players &&
      !s.ready.includes(me) &&
      (s.phase === "write" || s.phase === "vote")
        ? s.turn + "/" + s.phase
        : "";
    if (
      controls &&
      controls === liveControls &&
      s &&
      frame.querySelector(".ah-rail")
    ) {
      const current = name(s.subject);
      if (shownSubject && current !== shownSubject) {
        for (const selector of [
          ".ah-stamp",
          ".ah-verb",
          ".ah-foot span:last-child",
        ]) {
          const label = frame.querySelector(selector);
          if (label?.textContent)
            label.textContent = label.textContent.replace(
              shownSubject,
              () => current,
            );
        }
        const field = frame.querySelector("input");
        const verb = frame.querySelector(".ah-verb")?.textContent;
        if (field && verb) field.setAttribute("aria-label", verb);
        shownSubject = current;
      }
      frame.querySelector(".ah-rail")?.remove();
      drawRail(s, name);
      tick();
      return;
    }
    liveControls = controls;
    const active = doc.activeElement === frame.querySelector("input");
    const cursor = frame.querySelector("input")?.selectionStart;
    delete frame.dataset.card;
    delete frame.dataset.len;
    delete frame.dataset.q;
    frame.classList.remove("ah-finale", "ah-arrival");
    frame.replaceChildren();
    timer = undefined;
    timed = false;
    const head = add(frame, "header", "ah-head");
    // On the TV the host's title band already names the game.
    if (phone) add(head, "span", "", "Alibi Hour");
    const body = add(frame, "div", "ah-body");
    const stamp = (text: string) => add(body, "div", "ah-stamp", text);
    const title = (text: string) => {
      // Only picks how big a TV draws the line.
      frame.dataset.q = text.length <= 40 ? "s" : text.length <= 70 ? "m" : "l";
      return add(body, "div", "ah-title", text);
    };
    const line = (text: string) => {
      if (comments.has(text) && comments.get(text) !== scene) return;
      comments.set(text, scene);
      // The TV has one Vesper, in the host's box; the phone draws her here.
      if (!phone) {
        hostSays(root, text);
        return;
      }
      const foot = add(frame, "footer", "ah-foot");
      const face = add(foot, "span", "ah-face");
      face.setAttribute("aria-hidden", "true");
      face.style.backgroundImage =
        "url(" +
        new URL(
          "../../../../dashboard/public/assets/images/vesper-head.jpg",
          import.meta.url,
        ).href +
        ")";
      add(foot, "span", "", text);
    };
    if (hold) {
      stamp("Final standings");
      title(
        hold.standing[0]?.length === 1
          ? `${name(hold.standing[0][0]!)} wins one sleuth.`
          : "A tie. Nobody gets the sleuth.",
      );
      hold.standing.forEach((tier, i) =>
        add(
          body,
          "strong",
          "ah-standing",
          i + 1 + " · " + tier.map(name).join(" & "),
        ),
      );
      if (phone && ctx.markReady && !hold.myReady && !hold.paused) {
        const btn = add(
          body,
          "button",
          "ah-pick",
          "Ready",
        ) as HTMLButtonElement;
        btn.onclick = async () => {
          fx.tap();
          btn.disabled = true;
          try {
            await ctx.markReady!(hold.phaseEntry);
          } catch {
            btn.disabled = false;
          }
        };
      }
      return;
    }
    if (!s?.players || state.status === "paused") {
      title(state.status === "paused" ? "Paused" : "Getting ready…");
      return;
    }
    if (s.turn !== lastTurn) {
      draft = "";
      lastTurn = s.turn;
    }
    const key = s.turn + "/" + s.phase + "/" + s.revealed.length;
    const changed = scene !== key;
    const lastCard = s.revealed[s.revealed.length - 1];
    if (s.phase === "reveal" && lastCard) {
      frame.dataset.card = lastCard.truth
        ? "truth"
        : lastCard.author
          ? "lie"
          : "decoy";
    }
    frame.classList.toggle("ah-arrival", changed);
    if (changed) {
      previousReady.clear();
      scene = key;
      lastSecond = -1;
      lowest = Infinity;
      error = "";
      // The pause before a card is left quiet, so the reveal has room.
      const picked = Boolean(lastCard?.voters.length);
      const cue: MiniGameCue | undefined =
        s.phase === "result"
          ? s.winners?.length
            ? "winner"
            : "wrong"
          : s.phase === "write"
            ? "go"
            : s.phase === "vote"
              ? "question"
              : s.phase !== "reveal"
                ? undefined
                : lastCard?.truth
                  ? picked
                    ? "right"
                    : "wrong"
                  : picked
                    ? "fooled"
                    : "reveal";
      if (!phone && cue) tvCue(root, cue);
    }
    const subject = name(s.subject),
      mine = s.private?.[me],
      isSubject = s.subject === me;
    shownSubject = subject;
    const locked = s.ready.includes(me) || accepted === key;
    timed = ["write", "vote", "countdown"].includes(s.phase);
    add(
      head,
      "span",
      "ah-index",
      "Turn " + (s.turn + 1) + " / " + s.players.length,
    );
    if (timed) {
      if (phone) timer = add(head, "strong", "ah-clock", String(lastSecond));
      lastSecond = -1;
      tick();
    } else if (!phone) tvClock(root, "");
    function button(text: string, data: () => Record<string, unknown>) {
      const btn = add(body, "button", "ah-pick", text) as HTMLButtonElement;
      btn.type = "button";
      btn.disabled = pending === key;
      btn.onclick = async () => {
        if (pending === key || scene !== key) return;
        fx.tap();
        pending = key;
        frame.querySelectorAll("button").forEach((x) => (x.disabled = true));
        btn.textContent = "Sending…";
        try {
          const payload = { turn: s!.turn, ...data() };
          const action = JSON.stringify(payload);
          if (retry?.action !== action) {
            retry = {
              action,
              id: view.crypto.getRandomValues(new Uint32Array(4)).join("-"),
            };
          }
          const response = await ctx.submit(payload, retry.id);
          if (!response.isAccepted) throw Error();
          accepted = key;
        } catch {
          if (scene === key) error = "Didn’t send. Try again.";
        } finally {
          if (pending === key) pending = "";
          if (scene === key) {
            liveControls = "";
            draw(state);
          }
        }
      };
      return btn;
    }
    if (s.phase === "result") {
      const winner = s.winners?.[0];
      frame.classList.add("ah-finale");
      stamp(winner ? "Solo win · +1 sleuth" : "Dead heat");
      title(winner ? name(winner) + " wins!" : "Tie. Nobody wins.");
      line(
        winner
          ? "I’d ask for that in writing. I have it."
          : "The sleuth stays with me.",
      );
    } else if (timed) {
      stamp("About " + subject);
      title(s.question);
      const verb =
        s.phase === "vote"
          ? phone && isSubject
            ? "Keep a straight face."
            : "Pick the truth."
          : phone
            ? isSubject
              ? "Type the truth."
              : "Type a believable lie about " + subject + "."
            : "Type your answer on your phone.";
      const newest = s.ready.some((id) => !previousReady.has(id));
      if (!phone && newest && s.phase === "write") tvCue(root, "filed");
      if (!phone && newest && s.phase === "vote") tvCue(root, "vote");
      if (!phone && s.phase === "write") {
        const files = add(body, "div", "ah-files");
        files.setAttribute("aria-live", "polite");
        for (const id of s.players) {
          const ready = s.ready.includes(id);
          const file = add(files, "div", "ah-file");
          add(file, "b", "", name(id));
          add(file, "span", "", ready ? "✓ Locked in" : "Writing…");
          file.classList.toggle("ah-filed", ready);
          file.classList.toggle("ah-arrival", ready && !previousReady.has(id));
        }
      }
      previousReady = new Set(s.ready);
      if (phone && locked) {
        add(
          body,
          "strong",
          "ah-verb",
          mine?.replaced ? "Vesper supplied a decoy." : "Locked in ✓",
        );
      } else {
        add(body, "strong", "ah-verb", verb);
        if (phone && s.phase === "write") {
          const field = add(body, "input", "ah-answer") as HTMLInputElement;
          field.maxLength = 40;
          field.placeholder = "40 characters max";
          field.value = draft;
          field.setAttribute("aria-label", verb);
          const send = button("Lock in", () => ({ text: draft }));
          send.disabled ||= !draft.trim();
          field.oninput = () => {
            draft = field.value;
            send.disabled = !draft.trim() || pending === key;
          };
          field.onkeydown = (e) => {
            if (e.key === "Enter" && !e.isComposing) send.click();
          };
          if (active) {
            field.focus();
            field.setSelectionRange(
              cursor ?? draft.length,
              cursor ?? draft.length,
            );
          }
        }
        if (phone && s.phase === "vote")
          mine?.choices?.forEach((c) => button(c.text, () => ({ card: c.id })));
        if (error) add(body, "strong", "ah-error", error);
      }
      line(
        s.phase === "countdown"
          ? ["Pens ready.", "Next witness.", "Third statement.", "Last round."][
              s.turn
            ]!
          : s.phase === "vote"
            ? [
                "Watch the agent. Especially the eyebrows.",
                "Keep your eyes on " + subject + ".",
                "Votes in, please. No conferring with the witness.",
                "Last ballot. Trust the face you know.",
              ][s.turn]!
            : [
                "An honest answer from " +
                  subject +
                  ". The rest of you, improvise.",
                "Make it sound like " + subject + ". Spelling optional.",
                "Let’s see who knows " + subject + " best.",
                "One final statement from " + subject + ".",
              ][s.turn]!,
      );
    } else if (s.phase === "suspense") {
      stamp("Statement " + (s.revealed.length + 1));
      title("Who wrote it?");
    } else {
      const card = s.revealed[s.revealed.length - 1]!;
      stamp(card.truth ? "Truth" : card.author ? "Lie" : "Vesper’s decoy");
      title("“" + card.text + "”");
      // Only picks how big the answer is drawn.
      const size = card.text.length;
      frame.dataset.len =
        size <= 16 ? "s" : size <= 26 ? "m" : size <= 34 ? "l" : "xl";
      add(
        body,
        "strong",
        "ah-verb",
        card.author ? name(card.author) : "No points",
      );
      const votes = add(body, "div", "ah-votes");
      if (!card.voters.length) votes.textContent = "No votes";
      else if (phone)
        votes.textContent = "Picked by " + card.voters.map(name).join(", ");
      else {
        add(votes, "span", "", card.truth ? "Saw through it" : "Fooled");
        for (const voter of card.voters) add(votes, "b", "", name(voter));
      }
      const who = card.author ? name(card.author) : "I";
      line(
        card.truth
          ? card.voters.length
            ? subject +
              " told the truth. " +
              card.voters.map(name).join(" & ") +
              " spotted it."
            : "Nobody believed " + subject + ". That was the truth."
          : card.voters.length
            ? who + " fooled " + card.voters.map(name).join(" & ") + "."
            : card.author
              ? who + " got no takers."
              : "Nobody bought my story about “" + card.text + "”.",
      );
    }
    drawRail(s, name);
  }
  function drawRail(s: Board, name: (id: string) => string) {
    if (!phone) {
      const best = Math.max(0, ...s.players.map((p) => s.scores[p] ?? 0));
      tvScores(
        root,
        s.seats,
        s.players.map((id) => ({
          id,
          score: s.scores[id] ?? 0,
          // While they write, the files on the stage say who has filed.
          note:
            s.phase === "vote" && s.ready.includes(id)
              ? "✓ Locked in"
              : undefined,
          lead: best > 0 && s.scores[id] === best,
        })),
      );
      return;
    }
    const rail = add(frame, "div", "ah-rail");
    s.players.forEach((p) => {
      const cell = add(
        rail,
        "div",
        "ah-seat" + (s.ready.includes(p) ? " ah-done" : ""),
      );
      // Seats here are in the engine's order; the colour is the strip's.
      cell.dataset.seat = String(seatOf(root, s.seats, p, s.players) + 1);
      add(cell, "span", "", (s.ready.includes(p) ? "✓ " : "") + name(p));
      add(cell, "b", "", String(s.scores[p]));
    });
  }
  draw(state);
  const interval = view.setInterval(tick, 150);
  return {
    update: draw,
    handleEvent() {},
    unmount() {
      disposed = true;
      view.clearInterval(interval);
      frame.remove();
    },
  };
}
export default defineRenderer({
  gameId: "alibi-hour",
  phone: { mount },
  sharedDisplay: { mount },
  host: { mount },
});
