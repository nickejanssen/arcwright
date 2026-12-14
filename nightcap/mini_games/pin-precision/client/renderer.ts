import {
  createSubmissionGuard,
  defineRenderer,
  el,
  formatRemaining,
  on,
  setHidden,
  setText,
  type MiniGameContext,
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

function ids(value: unknown): string[] {
  return Array.isArray(value)
    ? value.filter((id) => typeof id === "string")
    : [];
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
  const period = Number(ctx.definition.rules.period_ms);
  const width = Number(ctx.definition.rules.target_half_width_ms);
  const title = el(doc, "h2", { class: "precision-title" }, [wording.title]);
  const ready = el(doc, "button", { type: "button", class: "sh-button" }, [
    "I'm ready",
  ]);
  let readyFor: number | undefined;
  const centre = el(doc, "div", { class: "precision-centre" });
  centre.style.inlineSize = `${(400 * width) / period}%`;
  const marker = el(doc, "div", { class: "precision-marker" });
  const gauge = el(
    doc,
    "div",
    { class: "precision-gauge", "aria-hidden": "true" },
    [centre, marker],
  );
  const clock = el(doc, "p", {
    class: "precision-clock",
    "aria-hidden": "true",
  });
  const status = el(doc, "p", { role: "status" });
  const button = el(
    doc,
    "button",
    { type: "button", class: "sh-button precision-tap" },
    ["Tap the pin"],
  );
  const roster = el(doc, "ul", { class: "precision-roster" });
  const panel = el(
    doc,
    "section",
    { class: "precision-panel", "aria-label": wording.title },
    [...(tv ? [] : [title]), clock, gauge, status, button, ready, roster],
  );
  root.append(panel);

  let state = ctx.state;
  let frame = 0;
  let pressedAt: number | undefined;
  // The marker's time as last painted: what the player saw when they tapped.
  let shownMs: number | undefined;
  let submissionId: string | undefined;
  let feedback = "";
  const guard = createSubmissionGuard({
    submit: (id, payload) => ctx.submit(payload, (submissionId ??= id)),
  });
  const name = (id: string) => state.playerNames?.[id] ?? "Detective";
  const position = (elapsed: number) =>
    100 * (1 - Math.abs((2 * (elapsed % period)) / period - 1));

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

  function locked(): boolean {
    return (
      guard.hasSubmitted() ||
      state.mySubmissions.some((entry) => entry.isAccepted)
    );
  }

  function tick(): void {
    const ms = elapsed();
    if (Number.isFinite(ms)) {
      setText(clock, formatRemaining(Math.max(0, duration - ms)));
      shownMs = ms;
      marker.style.insetInlineStart = `${position(pressedAt ?? ms)}%`;
      button.disabled = guard.isPending() || locked() || ms >= duration;
    }
    if (state.status === "active" && ms < duration)
      frame = view.requestAnimationFrame(tick);
  }

  function render(): void {
    view.cancelAnimationFrame(frame);
    const result = state.resultHold;
    const active = state.status === "active";
    const contender = eligible();
    setHidden(button, !active || !contender);
    setHidden(clock, !active || (!contender && !tv));
    setHidden(gauge, (!tv && !contender) || (!active && !result));
    setHidden(marker, Boolean(result));
    panel.classList.toggle("precision-result", Boolean(result));
    for (const old of gauge.querySelectorAll(".precision-landing"))
      old.remove();
    roster.replaceChildren();
    const mayReady = wording.round && !tv && Boolean(ctx.markReady);
    setHidden(ready, !result || !mayReady);
    if (result) {
      ready.disabled =
        result.paused === true ||
        result.myReady === true ||
        readyFor === result.phaseEntry;
    }

    if (result) {
      const leaders = result.standing[0] ?? [];
      // As a round, a run that separated nobody is won by nobody. The
      // tie-break has its own way of settling a level result.
      const nobody = wording.round && result.standing.length < 2;
      const verdict = nobody
        ? leaders.length > 1
          ? "A tie. Nobody gets the sleuth"
          : "No contest. Nobody gets the sleuth"
        : leaders.length > 1
          ? "Dead level."
          : `${name(leaders[0] ?? "")} takes it.`;
      setText(
        status,
        nobody
          ? tv
            ? `${verdict}, and I'm keeping it.`
            : `${verdict}, so don't look at me.`
          : tv
            ? verdict
            : "Eyes on the TV.",
      );
      if (tv) {
        for (const id of result.standing.flat()) {
          const mark = result.landingMarks?.[id];
          roster.append(
            el(doc, "li", {}, [
              `${name(id)} · ${mark === undefined ? "No tap" : "Tap recorded"}`,
            ]),
          );
          if (mark === undefined) continue;
          const landing = el(doc, "span", {
            class: "precision-marker precision-landing",
          });
          landing.style.insetInlineStart = `${position(mark)}%`;
          gauge.append(landing);
        }
      }
      return;
    }
    const pressed = ids(state.runtimeState?.pressed);
    if (tv) {
      for (const id of ids(state.runtimeState?.contenders)) {
        roster.append(
          el(doc, "li", {}, [
            `${name(id)} · ${pressed.includes(id) ? "Tapped" : "Waiting"}`,
          ]),
        );
      }
    }
    setText(
      status,
      state.status === "paused"
        ? "Paused."
        : tv
          ? "One tap each. Aim for gold."
          : !contender
            ? wording.watching
            : locked()
              ? "Tap locked. Eyes on the TV."
              : feedback || "Tap when the marker reaches gold.",
    );
    setText(button, feedback ? "Retry tap" : "Tap the pin");
    if (active) tick();
  }

  const disconnect = on(button, "click", async () => {
    const ms = elapsed();
    if (
      state.status !== "active" ||
      !eligible() ||
      locked() ||
      !Number.isFinite(ms) ||
      ms >= duration
    )
      return;
    pressedAt ??= Math.floor(shownMs ?? ms);
    button.disabled = true;
    try {
      const response = await guard.submit({
        tap: true,
        offset_ms: pressedAt,
      });
      feedback = response?.isAccepted ? "" : "The tap did not go through.";
    } catch {
      feedback = "The tap did not go through. Retry to send the same tap.";
    }
    if (panel.isConnected) render();
  });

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
