import type {
  MiniGameDefinition,
  MiniGameRenderer,
  SurfaceLifecycle,
} from "./mini-game-kit/index";
import { plainScores } from "./mini-game-kit/index";
import type { MiniGameState } from "./mini-game-kit/wire-types";

type PreviewSurface = "phone" | "shared_display";

interface Frame {
  label: string;
  remainingMs: number | null;
  surfaces: Record<PreviewSurface, Omit<MiniGameState, "deadlineAt">>;
}

interface Preview {
  definition: MiniGameDefinition;
  participantId: string;
  characterId: string;
  frames: Frame[];
}

export async function mountPreview(
  root: HTMLElement,
  renderer: MiniGameRenderer,
  fetcher = fetch,
): Promise<void> {
  const doc = root.ownerDocument;
  const setup = root.querySelector<HTMLElement>("#room-setup")!;
  setup.textContent =
    "Preview only. Pretend players and game state. This does not count as a playtest.";
  const message = root.querySelector<HTMLElement>("#message")!;
  message.textContent = "Loading preview…";
  try {
    const response = await fetcher("/api/preview");
    if (!response.ok) throw new Error("Preview state is unavailable.");
    const preview: Preview = await response.json();
    if (!preview.frames.length) throw new Error("Preview state is empty.");
    const surfacePicker = doc.createElement("select");
    surfacePicker.id = "preview-surface";
    const option = (text: string, value: string) => {
      const entry = doc.createElement("option");
      entry.textContent = text;
      entry.value = value;
      return entry;
    };
    surfacePicker.add(option("Phone", "phone"));
    surfacePicker.add(option("TV", "shared_display"));
    const framePicker = doc.createElement("select");
    framePicker.id = "preview-state";
    for (const [index, frame] of preview.frames.entries()) {
      framePicker.add(option(frame.label, String(index)));
    }
    const controls = doc.createElement("section");
    controls.setAttribute("aria-label", "Preview controls");
    for (const [name, picker] of [
      ["Screen", surfacePicker],
      ["Pretend state", framePicker],
    ] as const) {
      const label = doc.createElement("label");
      label.htmlFor = picker.id;
      label.textContent = name;
      controls.append(label, picker);
    }
    setup.after(controls);
    const stage = root.querySelector<HTMLElement>("#game")!;
    stage.hidden = false;
    let lifecycle: SurfaceLifecycle | undefined;
    let clearScores: (() => void) | undefined;
    function render(): void {
      lifecycle?.unmount();
      clearScores?.();
      clearScores = undefined;
      stage.replaceChildren();
      message.textContent = "";
      const surface = surfacePicker.value as PreviewSurface;
      stage.dataset.previewSurface = surface;
      const frame = preview.frames[Number(framePicker.value)];
      if (surface === "shared_display") {
        const names = frame.surfaces[surface].playerNames;
        clearScores = plainScores(
          stage,
          (id, index) => names?.[id] ?? `Player ${index + 1}`,
        );
      }
      lifecycle = renderer.mount(stage, {
        surface,
        sessionId: "preview",
        participantId: surface === "phone" ? preview.participantId : "",
        characterId: surface === "phone" ? preview.characterId : "",
        definition: preview.definition,
        state: {
          ...frame.surfaces[surface],
          deadlineAt:
            frame.remainingMs === null
              ? null
              : new Date(Date.now() + frame.remainingMs).toISOString(),
        },
        async submit() {
          message.textContent =
            "Answers are disabled in preview. Use minigame play to try the controls.";
          return { submissionId: "preview", isAccepted: false };
        },
        onEvent: () => () => {},
        reportPerf: () => {},
      });
      if (!stage.firstElementChild) {
        stage.textContent =
          "This mini-game has no renderer for the selected screen.";
      }
    }
    const show = () => {
      try {
        render();
      } catch {
        message.textContent =
          "This screen could not render. Try the other screen or state.";
      }
    };
    surfacePicker.addEventListener("change", show);
    framePicker.addEventListener("change", show);
    show();
  } catch {
    message.textContent =
      "Could not load the preview. Keep PowerShell open and reload this page.";
  }
}
