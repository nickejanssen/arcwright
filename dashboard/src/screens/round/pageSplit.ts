// The pages of a step the host paces. The host turns them from a phone and the
// TV shows the page the engine says is current, so both must split the same
// words the same way. They do it from the words alone, never by measuring a
// screen: a phone cannot measure the TV.

import type { RoundState } from "../../api/round";
import { copy } from "../../shell/copy";
import { accusationRows } from "../endgame/accusations";
import { splitLong } from "./pages";
import { readLines } from "./staging";
import type { StageLine } from "./staging";

export interface PageBlock {
  key: string;
  // Which written line this is part of; a long line is set as several blocks.
  line: number;
  // Who it is from or to, ahead of the line's first block.
  label: string | null;
  text: string;
  pauseBeforeMs: number;
}

// A TV page, in the TV's own units (it is laid out alike at every size). The
// browser measures about 85 characters to a row and 31 units of height; these
// leave some spare, and the browser fit test holds them to the screen.
const CHARS_PER_ROW = 76;
const ROW_REM = 3.6;
const GAP_REM = 1.5;
const PAGE_REM = 30;

function blockRem(block: PageBlock): number {
  const chars = block.text.length + (block.label ? block.label.length + 1 : 0);
  return Math.max(1, Math.ceil(chars / CHARS_PER_ROW)) * ROW_REM;
}

export function budgetPages(blocks: PageBlock[]): PageBlock[][] {
  const pages: PageBlock[][] = [];
  let used = 0;
  for (const block of blocks) {
    const height = blockRem(block);
    const page = pages[pages.length - 1];
    if (page && used + GAP_REM + height <= PAGE_REM) {
      page.push(block);
      used += GAP_REM + height;
    } else {
      pages.push([block]);
      used = height;
    }
  }
  return pages;
}

function toBlocks(
  lines: StageLine[],
  label: (line: StageLine) => string | null,
): PageBlock[] {
  return lines.flatMap((line, i) =>
    splitLong(line.text).map((text, n) => ({
      key: `${i}.${n}:${text}`,
      line: i,
      label: n === 0 ? label(line) : null,
      text,
      pauseBeforeMs: line.pauseBeforeMs,
    })),
  );
}

// The recap's lines, each addressed to a player by name.
export function recapLines(round: RoundState): StageLine[] {
  return readLines(
    (round.closing?.recap?.lines ?? []).map((line) => {
      const player = round.players.find(
        (item) => item.participantId === line.participant_id,
      );
      return {
        text: line.text,
        speaker: player?.name ?? copy.unnamedPlayer,
        hints: line.hints,
      };
    }),
  );
}

export function recapLabel(line: StageLine): string {
  return copy.endgame.toPlayer(line.speaker ?? copy.unnamedPlayer);
}

export function storyLabel(line: StageLine): string | null {
  return line.speaker ? copy.round.speaker(line.speaker) : null;
}

// The pages of the current step; empty when it shows no written lines.
export function hostPages(round: RoundState): PageBlock[][] {
  if (round.phase === "reveal") return accusationRows(round).map(() => []);
  if (round.phase === "recap") {
    return budgetPages(toBlocks(recapLines(round), recapLabel));
  }
  if (round.phase === "scene" || round.phase === "bridge") {
    return budgetPages(toBlocks(readLines(round.lines), storyLabel));
  }
  return [];
}

// The page on the TV now, from 0.
export function currentPage(round: RoundState, pages: unknown[]): number {
  return Math.max(0, Math.min(round.hostPage ?? 0, pages.length - 1));
}
