// The picture and sound slots of the tutorial and the briefing (AW-414), named
// by the card IDs of the founder's prompt sheet. A file that is not there is
// never an error: the screen shows and plays what it did before.
// dashboard/public/assets/README.md lists every slot.

// Committed pictures, and the case's own, which stay out of git (D-153).
export const IMAGE_FOLDER = "/assets/images";
export const LOCAL_FOLDER = "/assets/local-case";
export const AUDIO_FOLDER = "/assets/audio";
export const LOCAL_CARDS: readonly string[] = ["B-02", "B-03", "B-04", "B-05"];
// Tried in this order.
export const IMAGE_ENDINGS = ["png", "jpg", "webp"] as const;

export const SOUND_FILES = {
  flush: `${AUDIO_FOLDER}/flush.mp3`,
  boss: `${AUDIO_FOLDER}/boss.mp3`,
  found: `${AUDIO_FOLDER}/found.mp3`,
  tutorial: `${AUDIO_FOLDER}/tutorial.mp3`,
} as const;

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
