// A host-paced step's written lines on the TV: the page the host has turned to,
// its lines arriving one at a time. Nothing here turns a page.

import { useLayoutEffect, useRef } from "react";
import type { RoundState } from "../../api/round";
import { copy } from "../../shell/copy";
import { currentPage, hostPages } from "./pageSplit";
import type { PageBlock } from "./pageSplit";
import { useStagedLines } from "./staging";

// Words far wider than usual could outgrow the page; set them smaller rather
// than cut them off.
const SMALLEST = 0.6;

function Page({ blocks }: { blocks: PageBlock[] }) {
  // One step of the staging for each written line on this page.
  const lines = blocks.filter(
    (block, i) => i === 0 || blocks[i - 1].line !== block.line,
  );
  const arrived = useStagedLines(
    lines.map((block) => ({
      text: block.text,
      speaker: null,
      pauseBeforeMs: block.pauseBeforeMs,
    })),
    blocks[0]?.key ?? "",
  ).length;
  const shown = new Set(lines.slice(0, arrived).map((block) => block.line));
  const box = useRef<HTMLDivElement>(null);

  useLayoutEffect(() => {
    const list = box.current;
    if (!list) return;
    const rows = Array.from(list.children) as HTMLElement[];
    let scale = 1;
    rows.forEach((row) => (row.style.zoom = ""));
    while (list.scrollHeight > list.clientHeight + 1 && scale > SMALLEST) {
      scale -= 0.05;
      rows.forEach((row) => (row.style.zoom = String(scale)));
    }
  });

  return (
    <div className="tv-lines" aria-live="polite" ref={box}>
      {blocks
        .filter((block) => shown.has(block.line))
        .map((block) => (
          <p key={block.key} className="tv-line">
            {block.label && (
              <>
                <span className="tv-speaker">{block.label}</span>{" "}
              </>
            )}
            {block.text}
          </p>
        ))}
    </div>
  );
}

export default function TurnedLines({ round }: { round: RoundState }) {
  const pages = hostPages(round);
  const page = currentPage(round, pages);
  return (
    <>
      <Page key={`${round.phaseEntry}:${page}`} blocks={pages[page] ?? []} />
      {pages.length > 1 && (
        <p className="tv-page">{copy.round.page(page + 1, pages.length)}</p>
      )}
    </>
  );
}
