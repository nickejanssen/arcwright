// Screen 4, the TV story (scene and bridge): the round title, the written lines
// one at a time, a clock, and readiness when the room is waiting for players.
// Automatic stories turn their own pages. Host-paced stories turn on a host tap.
// A staged story shows one shot at a time and never asks anyone to be ready.

import { useEffect, useMemo, useRef } from "react";
import type { SlotProps } from "../../shell/phaseScreens";
import { copy } from "../../shell/copy";
import { loadVoices, playCue } from "../../tv/sfx";
import { overlayAt, shotArt, shotVoice, storyOf } from "../../tv/slots";
import TvLayout from "../../tv/TvLayout";
import PagedLines from "./PagedLines";
import { splitLong } from "./pages";
import { readShots, useShot } from "./shots";
import { preloadArt, TvShot } from "./ShotStage";
import { readLines, useStagedLines } from "./staging";
import TurnedLines from "./TurnedLines";
import { ReadyList, TvClock, TvTitle } from "./TvParts";

export default function StoryTv({ round }: SlotProps) {
  const lines = useMemo(() => readLines(round.lines), [round.lines]);
  const phaseKey = `${round.phaseEntry ?? "none"}:${lines.map((l) => l.text).join("|")}`;
  const shown = useStagedLines(lines, phaseKey).length;
  // A very long line is set as several, which arrive together.
  const parts = lines.map((line) => splitLong(line.text));
  const rows = lines.flatMap((line, i) =>
    parts[i].map((text, n) => ({
      key: `${i}.${n}:${text}`,
      length: text.length,
      content: (
        <>
          {n === 0 && line.speaker && (
            <>
              <span className="tv-speaker">
                {copy.round.speaker(line.speaker)}
              </span>{" "}
            </>
          )}
          {text}
        </>
      ),
    })),
  );
  const arrived = parts.slice(0, shown).flat().length;

  const hostPaced = Boolean(round.hostPaced);
  const shots = useMemo(() => readShots(round.lines), [round.lines]);
  const showing = useShot(shots, round);
  // The boss is talking: once as the tutorial or the briefing opens.
  const story = hostPaced ? null : storyOf(shots);
  const practiceMapCaption =
    showing?.shot.sceneId === "map" && showing.shot.data.interactive
      ? (showing.shot.caption ?? showing.shot.text)
      : null;
  const opening = showing?.index === 0;
  const stung = useRef("");
  useEffect(() => {
    const visit = `${round.phaseEntry}:${story}`;
    if (!story || !opening || stung.current === visit) return;
    stung.current = visit;
    playCue("boss");
  }, [story, opening, round.phaseEntry]);
  useEffect(() => {
    if (!story) return;
    preloadArt(shots.map((_, i) => shotArt(shots, i)));
    loadVoices(shots.flatMap((_, i) => shotVoice(shots, i) ?? []));
  }, [story, round.phaseEntry]);
  const truthScene =
    round.phase === "scene" && round.closing?.reveal && !round.closing.result;
  const waitingForReady =
    round.waitingFor === undefined || round.waitingFor.length > 0;
  return (
    <TvLayout
      round={round}
      title={<TvTitle title={round.beatName} />}
      aside={
        hostPaced ? null : (
          <TvClock
            seconds={round.secondsLeft}
            running={round.status === "running"}
          />
        )
      }
      // The practice map uses the stage for the map and the host bar for its caption.
      vesper={
        practiceMapCaption ??
        (lines.length > 0
          ? null
          : hostPaced
            ? copy.vesper.truth
            : truthScene
              ? copy.vesper.timedTruth
              : copy.vesper.story)
      }
      tune={hostPaced || truthScene ? "truth" : story ? "tutorial" : "lobby"}
    >
      <div className="tv-story tv-panel">
        {hostPaced ? (
          <TurnedLines round={round} />
        ) : showing ? (
          <TvShot
            showing={showing}
            art={shotArt(shots, showing.index)}
            over={overlayAt(shots, showing.index)}
            // A paused room is quiet; a resume starts the lines over.
            voice={
              round.status === "running"
                ? shotVoice(shots, showing.index)
                : null
            }
          />
        ) : (
          <PagedLines rows={rows} shown={arrived} contentKey={phaseKey} />
        )}
        {!hostPaced && !showing && waitingForReady && (
          <ReadyList players={round.players} />
        )}
      </div>
    </TvLayout>
  );
}
