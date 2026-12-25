// A timed step's written lines on the TV, never cut off. When they do not all
// fit their box they are shown a page at a time, in whole lines. A page stays up
// long enough to be read before the next takes its place, and once the last line
// has arrived the pages come round again, unless they tell a story, which ends
// on its last page. A step the host paces never uses this: see HostPages.

import { useEffect, useLayoutEffect, useRef, useState } from "react";
import type { ReactNode } from "react";
import { copy } from "../../shell/copy";
import { dwellMs, paginate } from "./pages";

export interface PagedRow {
  key: string;
  // How much there is to read.
  length: number;
  content: ReactNode;
}

interface Props {
  // Every line there will be, so the pages are known before they arrive.
  rows: PagedRow[];
  // How many of them have arrived.
  shown: number;
  // Names this set of lines; new lines start again at the first page.
  contentKey: string;
  background?: (page: number, count: number) => ReactNode;
  // Told once: the last page stays.
  once?: boolean;
}

export default function PagedLines({
  rows,
  shown,
  contentKey,
  background,
  once = false,
}: Props) {
  const [sizing, setSizing] = useState(0);
  const key = `${contentKey}#${sizing}`;
  const [layout, setLayout] = useState({ key: "", starts: [0] });
  const measuring = layout.key !== key;
  const starts = measuring ? [0] : layout.starts;
  const [at, setAt] = useState({ contentKey, page: 0 });
  const page = Math.min(
    at.contentKey === contentKey ? at.page : 0,
    starts.length - 1,
  );
  const box = useRef<HTMLDivElement>(null);
  const counter = useRef<HTMLParagraphElement>(null);

  // Measured with every line drawn, before the browser paints.
  useLayoutEffect(() => {
    const list = box.current;
    if (!measuring || !list) return;
    const lines = Array.from(list.children, (line) =>
      line.getBoundingClientRect(),
    );
    const room = list.clientHeight;
    const label = counter.current;
    // The page number takes room only when there is more than one page.
    const freed = label
      ? label.offsetHeight +
        (parseFloat(window.getComputedStyle(list.parentElement!).rowGap) || 0)
      : 0;
    const whole = paginate(lines, room + freed);
    setLayout({
      key,
      starts: whole.length > 1 ? paginate(lines, room) : whole,
    });
  });

  // A different screen size or a font arriving late changes what fits.
  useEffect(() => {
    let live = true;
    const again = () => live && setSizing((n) => n + 1);
    window.addEventListener?.("resize", again);
    if (document.fonts && document.fonts.status !== "loaded") {
      void document.fonts.ready.then(again);
    }
    return () => {
      live = false;
      window.removeEventListener?.("resize", again);
    };
  }, []);

  const end = starts[page + 1] ?? rows.length;
  const last = page === starts.length - 1;
  // Turn once the next page has something on it; from the last page, only
  // after every line has arrived.
  const turn =
    !measuring &&
    starts.length > 1 &&
    (last ? !once && shown >= rows.length : shown > end);
  const reading = rows
    .slice(starts[page], end)
    .reduce((sum, row) => sum + row.length, 0);
  useEffect(() => {
    if (!turn) return undefined;
    const timer = setTimeout(
      () => setAt({ contentKey, page: last ? 0 : page + 1 }),
      dwellMs(reading),
    );
    return () => clearTimeout(timer);
  }, [turn, contentKey, page]);

  const drawn = measuring
    ? rows
    : rows.slice(starts[page], Math.min(end, shown));
  return (
    <>
      {!measuring && background?.(page, starts.length)}
      <div className="tv-lines" aria-live="polite" ref={box}>
        {drawn.map((row) => (
          <p key={row.key} className="tv-line">
            {row.content}
          </p>
        ))}
      </div>
      {(measuring || starts.length > 1) && (
        <p className="tv-page" ref={counter}>
          {copy.round.page(page + 1, starts.length)}
        </p>
      )}
    </>
  );
}
