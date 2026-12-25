// The picture, sound and voice slots of the tutorial and the briefing (AW-414),
// pictures named by the card IDs of the founder's prompt sheet. A file that is not there is
// never an error: the screen shows and plays what it did before.
// dashboard/public/assets/README.md lists every slot.

import { pictures } from "./takes";
// Committed pictures, and the case's own, which stay out of git (D-153).
export const IMAGE_FOLDER = "/assets/images";
export const LOCAL_FOLDER = "/assets/local-case";
export const AUDIO_FOLDER = "/assets/audio";
// One file per narrated line. The case's own briefing stays out of git (D-153).
export const VOICE_FOLDER = "/assets/voice";
export const LOCAL_VOICE_FOLDER = "/assets/local-case/voice";
export const LOCAL_CARDS: readonly string[] = ["B-02", "B-03", "B-04", "B-05"];
// Tried in this order.
export const IMAGE_ENDINGS = ["png", "jpg", "webp"] as const;

// One sound effect: its file, how loud it is played, and how it behaves when
// asked for often. docs/design/audio/sound-map.md says what each is for and
// where the levels come from.
export interface Effect {
  file: string;
  gain: number;
  // Asked for again sooner than this, it is not played twice.
  gapMs: number;
  // How far into the file its hit is, for a picture that lands with it.
  hitMs?: number;
  // How long the music makes way for it.
  dipMs?: number;
  // True where a new one plays over the last instead of taking its place.
  overlap?: boolean;
}

const effect = (
  code: string,
  gain: number,
  gapMs: number,
  more: Omit<Effect, "file" | "gain" | "gapMs"> = {},
): Effect => ({
  file: `${AUDIO_FOLDER}/${code}.flac`,
  gain,
  gapMs,
  ...more,
});

export const EFFECTS = {
  // Not delivered yet (S-03 and S-08): the earlier files stay.
  boss: { file: `${AUDIO_FOLDER}/boss.mp3`, gain: 1, gapMs: 0 },
  found: { file: `${AUDIO_FOLDER}/found.mp3`, gain: 1, gapMs: 0 },
  // The office and the evening's turns.
  join: effect("S-01", 2.24, 400),
  start: effect("S-02", 3.67, 400),
  screen: effect("S-05", 1.6, 400),
  waiting: effect("S-11", 1.4, 400),
  flush: effect("S-47", 0.65, 400, { overlap: true }),
  // Sleuthing.
  spend: effect("S-06", 1.32, 250),
  squirm: effect("S-09", 1.05, 1000),
  minute: effect("S-36", 0.47, 1000),
  // Mini-games.
  right: effect("S-12", 1.11, 250),
  wrong: effect("S-13", 0.78, 250),
  heart: effect("S-14", 16.4, 250),
  tick: effect("S-15", 8.41, 250),
  "time-up": effect("S-16", 1.53, 1000),
  claim: effect("S-17", 0.35, 90),
  freeze: effect("S-18", 0.48, 250),
  filed: effect("S-20", 2.4, 120),
  vote: effect("S-21", 1.76, 120),
  fooled: effect("S-22", 1.23, 250, { dipMs: 2500 }),
  hit: effect("S-23", 5.82, 90),
  slip: effect("S-24", 2.88, 120),
  open: effect("S-25", 3.63, 250),
  sudden: effect("S-26", 1.76, 1000, { dipMs: 2500 }),
  winner: effect("S-27", 0.79, 1000, { dipMs: 2000 }),
  prize: effect("S-37", 1.04, 1000, { hitMs: 680 }),
  lifeline: effect("S-38", 1.5, 1000),
  van: effect("S-39", 1.14, 1000),
  question: effect("S-41", 1.68, 400),
  lock: effect("S-42", 3.27, 120),
  go: effect("S-43", 0.22, 400),
  urgent: effect("S-44", 1.48, 250),
  reveal: effect("S-45", 2.88, 250),
  tension: effect("S-46", 2.63, 1000),
  // Last Call and the ending.
  report: effect("S-29", 2.34, 400),
  accusation: effect("S-30", 4.17, 250),
  truth: effect("S-31", 0.6, 1000, { dipMs: 5500 }),
  solved: effect("S-32", 1.11, 1000),
  unsolved: effect("S-33", 1.14, 1000, { hitMs: 4930 }),
  award: effect("S-40", 1.01, 250, { overlap: true }),
} satisfies Record<string, Effect>;

// Founder-delivered tracks, encoded losslessly. Keep the checklist IDs.
export const MUSIC_FILES = {
  "M-01": { loop: true },
  "M-02": { loop: false },
  "M-03": { loop: true },
  "M-04": { loop: true },
  "M-05": { loop: true },
  "M-06": { loop: true },
  "M-07": { loop: true },
  "M-08": { loop: true },
  "M-09": { loop: true },
  "M-10": { loop: true },
  "M-11": { loop: true },
  "M-12": { loop: true },
  "M-13": { loop: false },
  "M-14": { loop: false },
  "M-15": { loop: true },
} as const;

export type MusicSlot = keyof typeof MUSIC_FILES;

export function musicFile(slot: MusicSlot): string {
  return `${AUDIO_FOLDER}/${slot}.flac`;
}

// By the tutorial's shot number, with the scene that shot draws, so a re-cut
// script drops a picture rather than showing it over the wrong words. A shot
// not listed keeps its drawing. C-01 to C-06 are character sheets the pictures
// are made from; no screen shows them.
export const TUTORIAL_ART: Readonly<Record<number, [string, string]>> = {
  1: ["door", "T-01"],
  2: ["flush", "T-02"],
  3: ["door", "T-02"],
  4: ["card", "T-03"],
  5: ["card", "T-04"],
  6: ["card", "T-09"],
  24: ["card", "T-11"],
  7: ["card", "T-06"],
  8: ["card", "T-05"],
  9: ["card", "T-07"],
  10: ["card", "T-07"],
  11: ["card", "T-06"],
  12: ["card", "T-05"],
  13: ["card", "T-01"],
  14: ["map", "T-08"],
  15: ["map", "T-08"],
  16: ["map", "T-08"],
  17: ["card", "T-08"],
  18: ["card", "T-08"],
  19: ["card", "T-08"],
  20: ["card", "T-08"],
  21: ["card", "T-08"],
};

// By the line's number on the case's approved sheet, which has eight. A line that
// only introduces someone is not on that sheet and is not counted: the case page
// shows who it names. A briefing with any other count shows no pictures.
export const BRIEFING_SCREENS = 8;
export const BRIEFING_ART: Readonly<Record<number, string>> = {
  1: "B-01",
  2: "B-02",
  3: "B-03",
  4: "B-04",
  5: "B-01",
  6: "B-05",
  8: "B-05",
};

export type Story = "tutorial" | "briefing";

// Which of the two staged stories these shots are, if either.
export function storyOf(shots: Array<{ sceneId: string }>): Story | null {
  if (shots.some((shot) => shot.sceneId === "flush")) return "tutorial";
  if (shots.length > 0 && shots.every((shot) => shot.sceneId === "briefing")) {
    return "briefing";
  }
  return null;
}

interface BriefingShot {
  sceneId: string;
  caseBrief?: { introductions?: readonly number[] } | null;
}

// This line's number on the approved sheet, or none for one that introduces
// someone.
function sheetLine(shots: BriefingShot[], index: number): number | null {
  const introductions = shots[index]?.caseBrief?.introductions ?? [];
  const onSheet = shots.map((_, i) => !introductions.includes(i));
  if (!onSheet[index]) return null;
  if (onSheet.filter(Boolean).length !== BRIEFING_SCREENS) return null;
  return onSheet.slice(0, index + 1).filter(Boolean).length;
}

// Where the picture behind this shot may be, or nowhere.
export function shotArt(shots: BriefingShot[], index: number): string[] {
  const story = storyOf(shots);
  let card: string | undefined;
  if (story === "tutorial") {
    const slot = TUTORIAL_ART[index + 1];
    if (slot && slot[0] === shots[index]?.sceneId) card = slot[1];
  } else if (story === "briefing") {
    const line = sheetLine(shots, index);
    if (line !== null) card = BRIEFING_ART[line];
  }
  if (!card) return [];
  const paths = pictures(card, LOCAL_CARDS.includes(card));
  if (
    story === "tutorial" &&
    index === 1 &&
    typeof window !== "undefined" &&
    new URLSearchParams(window.location?.search).get("shot2") !== "T-02"
  )
    return [...pictures("T-10"), ...paths];
  return paths;
}

// The voice file of a narrated line, named by its beat and number. A line with
// no recorded time has none: playing it could cut it off (D-194).
export function shotVoice(
  shots: Array<{ sceneId: string; voiceMs?: number | null }>,
  index: number,
): string | null {
  const story = storyOf(shots);
  if (!story || !shots[index]?.voiceMs) return null;
  const line = String(index + 1).padStart(2, "0");
  return story === "tutorial"
    ? `${VOICE_FOLDER}/how_to_play-${line}.mp3`
    : `${LOCAL_VOICE_FOLDER}/briefing_room-${line}.mp3`;
}

// Where a shot's drawn pieces go once its picture is up. The picture is shown
// whole, so "left" and "right" are the bare sides beside it; "wide" puts one
// piece on each side, "centre" lays it over the picture and "none" drops it.
export type Overlay = "none" | "left" | "right" | "centre" | "wide";

// By the tutorial's shot number; a shot not listed puts them on the right.
const TUTORIAL_OVERLAY: Readonly<Record<number, Overlay>> = {
  // Vesper's own office: "Upstairs" there would name the wrong place.
  1: "none",
  // The picture and the words already show how the cleaners worked.
  4: "none",
  // Beside the dog it names.
  9: "left",
  // The painted plan has upstairs on the left and downstairs on the right.
  14: "wide",
  15: "wide",
  16: "wide",
  // The finding on the TV is the lesson; the plan behind it is done with.
  17: "centre",
  18: "centre",
  19: "centre",
  20: "centre",
  21: "centre",
};

export function overlayAt(
  shots: Array<{ sceneId: string }>,
  index: number,
): Overlay {
  const story = storyOf(shots);
  if (story === "briefing") return "none";
  if (story !== "tutorial") return "right";
  return TUTORIAL_OVERLAY[index + 1] ?? "right";
}

// Painted portraits of the people a player meets, tried in this order (L1b).
// The first folder is the private case's and stays out of git (D-153).
export const PORTRAIT_FOLDERS: readonly string[] = [
  `${LOCAL_FOLDER}/map/portraits`,
  `${IMAGE_FOLDER}/portraits`,
];
