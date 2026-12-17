// A head-and-shoulders portrait for a person the case lets a player talk to
// (AW-399 M3). One fixed drawing is built from the subject's ID, so the same
// person always looks the same on every phone and no art is needed per case.
// Generic cartoon features only: it never carries anything the case says about
// the person. The markup holds no player or case text. Colours are in
// styles/art.css. "rattled" is the face when they have just been caught out.

const SKIN = ["f-skin", "f-skin2", "f-skin3"];
const HAIR = ["f-ink", "f-brown", "f-silver", "f-amber", "f-grey"];
const CLOTHES = ["f-vgreen", "f-red", "f-grey", "f-brown", "f-tile2", "f-mus"];

// A small, stable hash of the ID: the same text always gives the same number.
function hash(text: string): number {
  let h = 2166136261;
  for (const ch of text) {
    h ^= ch.codePointAt(0) ?? 0;
    h = Math.imul(h, 16777619);
  }
  return h >>> 0;
}

export type Mood = "neutral" | "rattled";

export function portraitSvg(seed: string, mood: Mood = "neutral"): string {
  const h = hash(seed);
  const pick = <T>(list: T[], shift: number): T =>
    list[(h >>> shift) % list.length];
  const skin = pick(SKIN, 0);
  const hair = pick(HAIR, 3);
  const clothes = pick(CLOTHES, 6);
  const style = (h >>> 9) % 5;
  const glasses = (h >>> 12) % 3 === 0;
  const moustache = (h >>> 14) % 4 === 0;
  const collar = (h >>> 16) % 2 === 0;

  const hairBack =
    style === 2
      ? `<path d="M30 70 Q28 28 60 24 Q92 28 90 70 L90 104 L72 100 L48 100 L30 104Z" class="${hair} s-ink" stroke-width="3" stroke-linejoin="round"/>`
      : "";
  const hairFront =
    [
      `<path d="M34 56 Q36 28 60 28 Q84 28 86 56 Q74 42 60 44 Q46 42 34 56Z" class="${hair} s-ink" stroke-width="3" stroke-linejoin="round"/>`,
      `<path d="M34 60 Q30 24 60 22 Q90 24 86 60 Q80 40 60 40 Q40 40 34 60Z" class="${hair} s-ink" stroke-width="3" stroke-linejoin="round"/>`,
      `<path d="M34 62 Q34 30 60 28 Q86 30 86 62 Q76 46 60 48 Q44 46 34 62Z" class="${hair} s-ink" stroke-width="3" stroke-linejoin="round"/>`,
      `<path d="M40 40 Q60 26 80 40 Q70 36 60 38 Q50 36 40 40Z" class="${hair} s-ink" stroke-width="3" stroke-linejoin="round"/><circle cx="60" cy="24" r="9" class="${hair} s-ink" stroke-width="3"/>`,
      `<path d="M46 38 Q60 30 74 38 Q66 36 60 37 Q54 36 46 38Z" class="${hair} s-ink" stroke-width="2.5" stroke-linejoin="round"/>`,
    ][style] ?? "";

  const rattled = mood === "rattled";
  const brows = rattled
    ? '<path d="M42 58 L54 52 M78 58 L66 52" class="f-none s-ink" stroke-width="3.5" stroke-linecap="round"/>'
    : '<path d="M42 55 Q48 51 54 55 M66 55 Q72 51 78 55" class="f-none s-ink" stroke-width="3" stroke-linecap="round"/>';
  const eyes = rattled
    ? '<ellipse cx="48" cy="64" rx="6.5" ry="7.5" class="f-paper s-ink" stroke-width="2"/><ellipse cx="72" cy="64" rx="6.5" ry="7.5" class="f-paper s-ink" stroke-width="2"/><circle cx="50" cy="65" r="2.2" class="f-ink"/><circle cx="70" cy="65" r="2.2" class="f-ink"/>'
    : '<ellipse cx="48" cy="64" rx="5.5" ry="5" class="f-paper s-ink" stroke-width="2"/><ellipse cx="72" cy="64" rx="5.5" ry="5" class="f-paper s-ink" stroke-width="2"/><circle cx="49" cy="65" r="2.6" class="f-ink"/><circle cx="71" cy="65" r="2.6" class="f-ink"/>';
  const mouth = rattled
    ? '<path d="M50 90 Q60 82 70 90 Q60 96 50 90Z" class="f-ink s-ink" stroke-width="2.5" stroke-linejoin="round"/>'
    : '<path d="M50 88 Q60 94 70 88" class="f-none s-ink" stroke-width="3" stroke-linecap="round"/>';
  const sweat = rattled
    ? '<path d="M94 44 Q90 54 94 58 Q99 54 94 44Z" class="f-tile2 s-ink" stroke-width="2"/><path d="M26 52 Q22 60 26 63 Q30 60 26 52Z" class="f-tile2 s-ink" stroke-width="2"/>'
    : "";
  const glassesArt = glasses
    ? '<circle cx="48" cy="64" r="9" class="f-none s-ink" stroke-width="2.5"/><circle cx="72" cy="64" r="9" class="f-none s-ink" stroke-width="2.5"/><path d="M57 64 H63" class="f-none s-ink" stroke-width="2.5"/>'
    : "";
  const moustacheArt = moustache
    ? `<path d="M46 80 Q53 74 60 80 Q67 74 74 80 Q67 84 60 82 Q53 84 46 80Z" class="${hair} s-ink" stroke-width="2.2" stroke-linejoin="round"/>`
    : "";
  const collarArt = collar
    ? '<path d="M46 108 L60 122 L74 108 L66 104 L60 112 L54 104Z" class="f-paper s-ink" stroke-width="2.5" stroke-linejoin="round"/>'
    : "";

  return (
    `<svg viewBox="0 0 120 140" class="chr portrait${rattled ? " portrait-rattled" : ""}" aria-hidden="true">` +
    hairBack +
    `<path d="M10 140 Q12 108 44 102 L76 102 Q108 108 110 140Z" class="${clothes} s-ink" stroke-width="3.5" stroke-linejoin="round"/>` +
    collarArt +
    `<rect x="50" y="90" width="20" height="18" class="${skin} s-ink" stroke-width="3"/>` +
    `<ellipse cx="31" cy="68" rx="5" ry="8" class="${skin} s-ink" stroke-width="2.5"/><ellipse cx="89" cy="68" rx="5" ry="8" class="${skin} s-ink" stroke-width="2.5"/>` +
    `<path d="M32 62 Q32 34 60 32 Q88 34 88 62 L86 78 Q82 100 60 102 Q38 100 34 78Z" class="${skin} s-ink" stroke-width="3.5" stroke-linejoin="round"/>` +
    hairFront +
    brows +
    eyes +
    glassesArt +
    `<path d="M60 66 Q66 76 60 80" class="f-none s-ink" stroke-width="2.5" stroke-linecap="round"/>` +
    moustacheArt +
    mouth +
    sweat +
    "</svg>"
  );
}

// Where a painted portrait of this person may be, best first. A file is named
// by the subject's ID, with "-rattled" for the caught-out face. An ID that is
// not a plain file name has no slot.
export function portraitSlots(
  seed: string,
  mood: Mood,
  folders: readonly string[],
): string[] {
  if (!/^[A-Za-z0-9][\w-]*$/.test(seed)) return [];
  const file = `${seed}${mood === "rattled" ? "-rattled" : ""}.webp`;
  return folders.map((folder) => `${folder}/${file}`);
}
