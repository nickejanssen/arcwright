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

const gameId = "pin-precision";

function ids(value: unknown): string[] {
  return Array.isArray(value)
    ? value.filter((id) => typeof id === "string")
    : [];
}

function mount(root: HTMLElement, ctx: MiniGameContext): SurfaceLifecycle {
  const doc = root.ownerDocument;
  const view = doc.defaultView!;
  const tv = ctx.surface === "shared_display";
  const duration = ctx.definition.duration_seconds * 1000;
  const period = Number(ctx.definition.rules.period_ms);
  const width = Number(ctx.definition.rules.target_half_width_ms);
  const title = el(doc, "h2", { class: "precision-title" }, ["Sudden Death"]);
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
    { class: "precision-panel", "aria-label": "Sudden Death" },
    [...(tv ? [] : [title]), clock, gauge, status, button, roster],
  );
  root.append(panel);

  let state = ctx.state;
  let frame = 0;
  let pressedAt: number | undefined;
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
    for (const old of gauge.querySelectorAll(".precision-landing"))
      old.remove();
    roster.replaceChildren();

    if (result) {
      const leaders = result.standing[0] ?? [];
      setText(
        status,
        !tv
          ? "Eyes on the TV."
          : leaders.length > 1
            ? "This heat is tied."
            : `${name(leaders[0] ?? "")} wins the heat.`,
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
        ? "Duel paused."
        : tv
          ? "One tap each. Aim for gold."
          : !contender
            ? "Eyes on the TV. The tied detectives are playing."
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
    pressedAt ??= Math.floor(ms);
    button.disabled = true;
    try {
      const response = await guard.submit({ elapsed_ms: pressedAt });
      feedback = response?.isAccepted ? "" : "The tap did not go through.";
    } catch {
      feedback = "The tap did not go through. Retry to send the same tap.";
    }
    if (panel.isConnected) render();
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
      panel.remove();
    },
  };
}

export default defineRenderer({
  gameId,
  phone: { mount },
  sharedDisplay: { mount },
});
