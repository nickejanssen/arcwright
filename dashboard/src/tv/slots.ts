// The picture, sound and voice slots of the tutorial and the briefing (AW-414),
// pictures named by the card IDs of the founder's prompt sheet. A file that is not there is
// never an error: the screen shows and plays what it did before.
// dashboard/public/assets/README.md lists every slot.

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

export const SOUND_FILES = {
  flush: `${AUDIO_FOLDER}/flush.mp3`,
  boss: `${AUDIO_FOLDER}/boss.mp3`,
  found: `${AUDIO_FOLDER}/found.mp3`,
  tutorial: `${AUDIO_FOLDER}/tutorial.mp3`,
  // Mini-game moments: each has a synthesised stand-in until a file is there.
  tick: `${AUDIO_FOLDER}/tick.mp3`,
  question: `${AUDIO_FOLDER}/question.mp3`,
  lock: `${AUDIO_FOLDER}/lock.mp3`,
  right: `${AUDIO_FOLDER}/right.mp3`,
  wrong: `${AUDIO_FOLDER}/wrong.mp3`,
  urgent: `${AUDIO_FOLDER}/urgent.mp3`,
  reveal: `${AUDIO_FOLDER}/reveal.mp3`,
  winner: `${AUDIO_FOLDER}/winner.mp3`,
  tension: `${AUDIO_FOLDER}/tension.mp3`,
  hit: `${AUDIO_FOLDER}/hit.mp3`,
  go: `${AUDIO_FOLDER}/go.mp3`,
  "time-up": `${AUDIO_FOLDER}/time-up.mp3`,
} as const;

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

// By the briefing's screen number. The pictures are for the case's eight
// screens; a briefing of any other length shows none.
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

// Where the picture behind this shot may be, or nowhere.
export function shotArt(
  shots: Array<{ sceneId: string }>,
  index: number,
): string[] {
  const story = storyOf(shots);
  let card: string | undefined;
  if (story === "tutorial") {
    const slot = TUTORIAL_ART[index + 1];
    if (slot && slot[0] === shots[index]?.sceneId) card = slot[1];
  } else if (story === "briefing" && shots.length === BRIEFING_SCREENS) {
    card = BRIEFING_ART[index + 1];
  }
  if (!card) return [];
  const folder = LOCAL_CARDS.includes(card) ? LOCAL_FOLDER : IMAGE_FOLDER;
  return IMAGE_ENDINGS.map((ending) => `${folder}/${card}.${ending}`);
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
  if (storyOf(shots) !== "tutorial") return "right";
  return TUTORIAL_OVERLAY[index + 1] ?? "right";
}

// Painted portraits of the people a player meets, tried in this order (L1b).
// The first folder is the private case's and stays out of git (D-153).
export const PORTRAIT_FOLDERS: readonly string[] = [
  `${LOCAL_FOLDER}/map/portraits`,
  `${IMAGE_FOLDER}/portraits`,
];
