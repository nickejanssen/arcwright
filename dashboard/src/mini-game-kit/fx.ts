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
  | "time-up"
  // A quiz: a life lost, a player out, two wrong answers struck off.
  | "heart"
  | "van"
  | "lifeline"
  // A bluffing game: an answer handed in, a vote, a lie that worked.
  | "filed"
  | "vote"
  | "fooled"
  // A race: an object taken, a player frozen, a miss, a finish.
  | "claim"
  | "freeze"
  | "slip"
  | "open";

function send(root: HTMLElement, type: string, detail: unknown): void {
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

// One player's line on the TV's score strip. The strip belongs to the TV, which
// puts it in the same place for every game, so a game draws no list of its own.
export interface TvScore {
  // A participant or character id.
  id: string;
  score: number;
  // What the score is out of, for a race to a fixed number.
  of?: number | undefined;
  // What the player is doing right now, in a word or two.
  note?: string | undefined;
  lead?: boolean | undefined;
}

export function tvScores(
  root: HTMLElement,
  participantIds: Record<string, string> | undefined,
  scores: TvScore[],
): void {
  send(
    root,
    "mini-game-scores",
    scores.map((entry) => ({
      ...entry,
      id: participantIds?.[entry.id] ?? entry.id,
    })),
  );
}

// The game's clock, for the TV's top band. Empty while nothing is timed.
export function tvClock(root: HTMLElement, text: string, hurry = false): void {
  send(root, "mini-game-clock", { text, hurry });
}

// Scores and the clock as one plain line above the game, for a shared screen
// without the TV's player strip: the author's preview and nightcap-web.
// Returns what takes it away again.
export function plainScores(
  stage: HTMLElement,
  nameOf: (id: string, index: number) => string,
): () => void {
  const line = stage.ownerDocument.createElement("p");
  line.className = "mgk-plain-scores";
  let clock = "";
  let scores: TvScore[] = [];
  const draw = () => {
    const parts = scores.map((entry, index) => {
      const of = entry.of === undefined ? "" : `/${entry.of}`;
      const note = entry.note ? ` ${entry.note}` : "";
      const star = entry.lead ? "★ " : "";
      return `${star}${nameOf(entry.id, index)}: ${entry.score}${of}${note}`;
    });
    line.textContent = [...(clock ? [clock] : []), ...parts].join(" · ");
  };
  const onScores = (event: Event) => {
    scores = (event as CustomEvent<TvScore[]>).detail;
    draw();
  };
  const onClock = (event: Event) => {
    clock = (event as CustomEvent<{ text: string }>).detail.text;
    draw();
  };
  stage.addEventListener("mini-game-scores", onScores);
  stage.addEventListener("mini-game-clock", onClock);
  stage.before(line);
  return () => {
    stage.removeEventListener("mini-game-scores", onScores);
    stage.removeEventListener("mini-game-clock", onClock);
    line.remove();
  };
}

type Seated = Element & { miniGameSeats?: string[] };

// The shell names the players in the order it draws them. A property and not an
// attribute, so no player's id is written into the page.
export function holdSeats(
  element: Element | null,
  participantIds: string[],
): void {
  if (element) (element as Seated).miniGameSeats = participantIds;
}

// Which seat (0 to 3) a player has on this screen, so a game paints them in the
// colour the score strip does. Without the shell's seats, a game's own order
// stands in.
export function seatOf(
  root: HTMLElement,
  participantIds: Record<string, string> | undefined,
  id: string,
  own: string[],
): number {
  let holder: Seated | null = root;
  while (holder && !holder.miniGameSeats) holder = holder.parentElement;
  const seats = holder?.miniGameSeats ?? [];
  const seat = seats.indexOf(participantIds?.[id] ?? id);
  return (seat >= 0 ? seat : Math.max(0, own.indexOf(id))) % 4;
}

const MUTED_KEY = "mini-game-muted";
// The founder's phone tap (S-04), as quiet as the beep that stands in for it.
const TAP_FILE = "/assets/audio/S-04.flac";
const TAP_VOLUME = 0.35;

export interface PhoneFx {
  tap(): void;
  right(): void;
  wrong(): void;
  // The player's own switch, drawn wherever the screen puts it.
  muteButton(parent: HTMLElement): HTMLButtonElement;
}

// A speaker, with its sound waves or struck through.
const speaker = (off: boolean) =>
  '<svg viewBox="0 0 24 24" width="24" height="24" fill="none" ' +
  'stroke="currentColor" stroke-width="2.4" stroke-linecap="round" ' +
  'stroke-linejoin="round" aria-hidden="true">' +
  '<path fill="currentColor" d="M4 9.5v5h3.5l4.5 4v-13l-4.5 4z"/>' +
  (off
    ? '<path d="M16 9.5l5 5M21 9.5l-5 5"/>'
    : '<path d="M15.5 9a4 4 0 0 1 0 6M18 6.5a8 8 0 0 1 0 11"/>') +
  "</svg>";

export function phoneFx(view: (Window & typeof globalThis) | null): PhoneFx {
  let context: AudioContext | undefined;
  let tapSound: AudioBuffer | undefined;
  let asked = false;
  // Ready before the first tap. Decoding needs no tap; playing does.
  async function loadTap(): Promise<void> {
    try {
      if (!view?.OfflineAudioContext) return;
      const reply = await view.fetch(TAP_FILE);
      const type = reply.headers.get("content-type") ?? "";
      if (!reply.ok || type.includes("text/html")) return;
      const decoder = new view.OfflineAudioContext(1, 1, 48_000);
      tapSound = await decoder.decodeAudioData(await reply.arrayBuffer());
    } catch {
      // The beep stands in.
    }
  }
  function playTap(): boolean {
    try {
      if (!tapSound || !view) return false;
      context ??= new view.AudioContext();
      const source = context.createBufferSource();
      const gain = context.createGain();
      source.buffer = tapSound;
      gain.gain.value = TAP_VOLUME;
      source.connect(gain);
      gain.connect(context.destination);
      source.start();
      return true;
    } catch {
      return false;
    }
  }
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
      if (!playTap()) beep(660, 0, 0.06);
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
      // Only a phone draws this button, so only a phone fetches the sound.
      if (!asked) {
        asked = true;
        void loadTap();
      }
      const button = parent.ownerDocument.createElement("button");
      button.type = "button";
      button.className = "mgk-mute";
      const label = () => {
        const off = muted();
        button.innerHTML = speaker(off);
        button.setAttribute("aria-label", off ? "Sound off" : "Sound on");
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
