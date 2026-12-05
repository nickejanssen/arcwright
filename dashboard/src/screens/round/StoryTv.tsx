// Screen 4, the TV story (scene and bridge): the round title, the written lines
// one at a time, a clock, and who is ready. The lines are written by a person
// and shown as text. The TV holds no sign-in and reads only the room view the
// feed already holds.

import { useEffect, useMemo, useRef } from "react";
import type { SlotProps } from "../../shell/phaseScreens";
import { copy } from "../../shell/copy";
import TvLayout from "../../tv/TvLayout";
import { readLines, useStagedLines } from "./staging";
import { ReadyList, TvClock, TvTitle } from "./TvParts";

// After scrolling, the top of the box can cut a line in half. It is moved on to
// the next line's start, so only whole lines are on screen.
function startOnAWholeLine(list: HTMLElement): void {
  if (list.scrollTop <= 0) return;
  const next = Array.from(list.children)
    .map((line) => (line as HTMLElement).offsetTop - list.offsetTop)
    .find((top) => top >= list.scrollTop);
  if (next === undefined) return;
  // Room below the last line, so any line start can be the top of the box.
  list.classList.add("tv-lines-long");
  list.scrollTop = next;
}

export default function StoryTv({ round }: SlotProps) {
  const lines = useMemo(() => readLines(round.lines), [round.lines]);
  const phaseKey = `${round.phaseEntry ?? "none"}:${lines.map((l) => l.text).join("|")}`;
  const shown = useStagedLines(lines, phaseKey);

  // A long story does not fit on the TV: as each new line appears it is scrolled
  // into view, and earlier lines stay reachable by scrolling. Lines that are all
  // there from the start (a reload, or reduced motion) start at the top.
  const box = useRef<HTMLDivElement>(null);
  const before = useRef(0);
  // The box is reused from one story to the next, which starts at the top.
  useEffect(() => {
    const list = box.current;
    if (!list) return;
    list.classList.remove("tv-lines-long");
    list.scrollTop = 0;
  }, [phaseKey]);
  useEffect(() => {
    if (before.current > 0 && shown.length > before.current) {
      const list = box.current;
      list?.lastElementChild?.scrollIntoView({ block: "end" });
      if (list) startOnAWholeLine(list);
    }
    before.current = shown.length;
  }, [shown.length]);

  // A story the host moves on by hand is the ending being told.
  const ending = Boolean(round.hostPaced);
  return (
    <TvLayout
      round={round}
      title={<TvTitle title={round.beatName} />}
      aside={
        ending ? null : (
          <TvClock
            seconds={round.secondsLeft}
            running={round.status === "running"}
          />
        )
      }
      vesper={ending ? copy.vesper.truth : copy.vesper.story}
      tune={ending ? "truth" : "lobby"}
    >
      <div className="tv-story tv-panel">
        <div className="tv-lines" aria-live="polite" ref={box}>
          {shown.map((line, i) => (
            <p key={`${i}:${line.text}`} className="tv-line">
              {line.speaker && (
                <>
                  <span className="tv-speaker">
                    {copy.round.speaker(line.speaker)}
                  </span>{" "}
                </>
              )}
              {line.text}
            </p>
          ))}
        </div>
        {!ending && <ReadyList players={round.players} />}
      </div>
    </TvLayout>
  );
}
