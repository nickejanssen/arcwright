// Sound and touch for a mini-game screen. The TV is the speaker: a screen asks
// for a named cue and the TV shell plays it (src/tv/sfx.ts). A phone only
// clicks and buzzes, and can be muted.

export type MiniGameCue =
  | "tick"
  | "question"
  | "lock"
  | "right"
  | "wrong"
  | "urgent"
  | "reveal"
  | "winner"
  | "tension"
  | "hit"
  // A timed game: play opens after its count-in, and the clock runs out.
  | "go"
  | "time-up";

function send(root: HTMLElement, type: string, detail: string): void {
  const view = root.ownerDocument.defaultView;
  if (!view) return;
  root.dispatchEvent(new view.CustomEvent(type, { bubbles: true, detail }));
}

export function tvCue(root: HTMLElement, cue: MiniGameCue): void {
  send(root, "mini-game-cue", cue);
}

// A line for the host's box on the TV. An empty one restores the usual line.
export function hostSays(root: HTMLElement, line: string): void {
  send(root, "mini-game-say", line);
}

const MUTED_KEY = "mini-game-muted";

export interface PhoneFx {
  tap(): void;
  right(): void;
  wrong(): void;
  // The player's own switch, drawn wherever the screen puts it.
  muteButton(parent: HTMLElement): HTMLButtonElement;
}

export function phoneFx(view: (Window & typeof globalThis) | null): PhoneFx {
  let context: AudioContext | undefined;
  function muted(): boolean {
    try {
      return view?.localStorage.getItem(MUTED_KEY) === "1";
    } catch {
      return false;
    }
  }
  function beep(frequency: number, at: number, length: number): void {
    try {
      // Made on the first sound, which follows the player's tap.
      context ??= view?.AudioContext ? new view.AudioContext() : undefined;
      if (!context) return;
      const start = context.currentTime + at;
      const source = context.createOscillator();
      const gain = context.createGain();
      source.frequency.value = frequency;
      gain.gain.setValueAtTime(0.08, start);
      gain.gain.exponentialRampToValueAtTime(0.0008, start + length);
      source.connect(gain);
      gain.connect(context.destination);
      source.start(start);
      source.stop(start + length);
    } catch {
      // A phone that will not make a sound still plays the game.
    }
  }
  function buzz(pattern: number | number[]): void {
    view?.navigator.vibrate?.(pattern);
  }
  return {
    tap() {
      if (muted()) return;
      beep(660, 0, 0.06);
      buzz(15);
    },
    right() {
      if (muted()) return;
      beep(784, 0, 0.12);
      beep(1047, 0.12, 0.2);
      buzz([30, 60, 30]);
    },
    wrong() {
      if (muted()) return;
      beep(196, 0, 0.3);
      buzz(200);
    },
    muteButton(parent) {
      const button = parent.ownerDocument.createElement("button");
      button.type = "button";
      button.className = "mgk-mute";
      const label = () => {
        button.textContent = muted() ? "Sound off" : "Sound on";
        button.setAttribute("aria-pressed", String(!muted()));
      };
      button.addEventListener("click", () => {
        try {
          view?.localStorage.setItem(MUTED_KEY, muted() ? "0" : "1");
        } catch {
          // Storage is closed to this page; the switch does nothing.
        }
        label();
      });
      label();
      parent.append(button);
      return button;
    },
  };
}
