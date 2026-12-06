// How the TV's written lines are split into pages and how long each page is held.

// The longest block set as one line. A longer one is cut at the end of a
// sentence (or failing that between words), so any page can hold it whole.
export const LINE_MAX_CHARS = 360;

export function splitLong(
  text: string,
  max: number = LINE_MAX_CHARS,
): string[] {
  const parts: string[] = [];
  let rest = text.trim();
  while (rest.length > max) {
    const head = rest.slice(0, max + 1);
    const sentence = Math.max(
      ...[". ", "! ", "? "].map((mark) => head.lastIndexOf(mark)),
    );
    const space = head.lastIndexOf(" ");
    const cut = sentence > 0 ? sentence + 1 : space > 0 ? space : max;
    parts.push(rest.slice(0, cut).trim());
    rest = rest.slice(cut).trim();
  }
  if (rest) parts.push(rest);
  return parts;
}

// The first line of each page: as many whole lines as fit the room's height.
// Where nothing can be measured, everything is one page.
export function paginate(
  lines: Array<{ top: number; bottom: number }>,
  room: number,
): number[] {
  const starts = [0];
  if (room <= 0) return starts;
  lines.forEach((line, i) => {
    const first = starts[starts.length - 1];
    if (i > first && line.bottom - lines[first].top > room + 1) starts.push(i);
  });
  return starts;
}

// Reading time for a page, at a pace for a room reading from across it.
export function dwellMs(chars: number): number {
  return Math.max(8000, chars * 45);
}
