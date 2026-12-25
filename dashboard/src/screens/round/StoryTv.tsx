// Screen 4, the TV story (scene and bridge): the round title, the written lines
// one at a time, a clock, and readiness when the room is waiting for players.
// Automatic stories turn their own pages. Host-paced stories turn on a host tap.
// A staged story shows one shot at a time and never asks anyone to be ready.

import { useEffect, useMemo, useRef, useState } from "react";
import type { SlotProps } from "../../shell/phaseScreens";
import { copy } from "../../shell/copy";
import { loadVoices, playCue } from "../../tv/sfx";
import { overlayAt, shotArt, shotVoice, storyOf } from "../../tv/slots";
import TvLayout from "../../tv/TvLayout";
import { Backdrop } from "../../tv/Media";
import { pictures, take } from "../../tv/takes";
import { currentPage, hostPages } from "./pageSplit";
import PagedLines from "./PagedLines";
import { splitLong } from "./pages";
import { isPracticeMapShot, readShots, useShot } from "./shots";
import { preloadArt, TvShot } from "./ShotStage";
import { readLines, useStagedLines } from "./staging";
import TurnedLines from "./TurnedLines";
import {
  nextGameTitle,
  ReadyList,
  RoundLedger,
  roundCardNumber,
  TvClock,
  TvTitle,
} from "./TvParts";
import { LOCAL_FOLDER, IMAGE_FOLDER } from "../../tv/slots";
import SleuthToken from "../../shell/SleuthToken";

function RoundCard({
  round,
  number,
  line,
  sessionId,
}: {
  round: SlotProps["round"];
  number: number;
  line: string | null;
  sessionId: string;
}) {
  const [at, setAt] = useState(0);
  const images = [
    ...(number === 4 ? pictures("R-01", true) : []),
    `${LOCAL_FOLDER}/B-0${number + 1}.jpg`,
    `${IMAGE_FOLDER}/B-01.jpg`,
  ];
  const [shared, setShared] = useState<{
    findings: string[];
    count: number;
  } | null>(null);
  useEffect(() => {
    if (number === 1) return;
    let current = true;
    void fetch(`/v1/sessions/${encodeURIComponent(sessionId)}/case-brief`)
      .then((response) => (response.ok ? response.json() : null))
      .then((page: { shared?: string[]; shared_count?: number } | null) => {
        if (current && Array.isArray(page?.shared))
          setShared({
            findings: page.shared,
            count: page.shared_count ?? page.shared.length,
          });
      })
      .catch(() => undefined);
    return () => {
      current = false;
    };
  }, [number, sessionId]);
  const hasLedger =
    round.players.length > 0 &&
    round.players.length <= 4 &&
    round.players.every((p) => p.budget != null && p.wins != null);
  const title = number === 4 ? "Final sweep" : `Round ${number}`;
  return (
    <TvLayout
      round={round}
      title={<TvTitle title={`${copy.brand} · Round ${number} of 4`} />}
      aside={
        <TvClock
          seconds={round.secondsLeft}
          running={round.status === "running"}
        />
      }
      vesper={line}
      tune="band"
      players={hasLedger ? <RoundLedger players={round.players} /> : undefined}
    >
      <section className="tv-round-card">
        {images[at] && (
          <img src={images[at]} alt="" onError={() => setAt(at + 1)} />
        )}
        <div className="tv-round-card-content">
          <h2>{title}</h2>
          {round.nextGame ? (
            <div className="tv-round-next">
              <span>Next up</span>
              <strong>{nextGameTitle(round.nextGame.gameId)}</strong>
              {round.nextGame.prize > 0 && (
                <SleuthToken
                  count={round.nextGame.prize}
                  kind="prize"
                  label={round.nextGame.prize === 1 ? "sleuth" : "sleuths"}
                />
              )}
            </div>
          ) : (
            <p>Your last chance to investigate.</p>
          )}
        </div>
        {shared && shared.findings.length > 0 && (
          <div className="tv-round-card-shared">
            <h3>Latest on the table</h3>
            <ul>
              {shared.findings.map((finding, i) => (
                <li key={`${i}:${finding}`}>{finding}</li>
              ))}
            </ul>
            {shared.count > shared.findings.length && (
              <p>+{shared.count - shared.findings.length} more in Brief</p>
            )}
          </div>
        )}
      </section>
    </TvLayout>
  );
}

export default function StoryTv({ round, sessionId }: SlotProps) {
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
  // Vesper speaks from his own box, so the stage is left for the picture.
  const hostCaption =
    showing &&
    showing.shot.sceneId !== "flush" &&
    (isPracticeMapShot(showing.shot) ||
      story !== null ||
      showing.shot.speaker === "Vesper")
      ? (showing.shot.caption ?? showing.shot.text)
      : null;
  // Between rounds he has one line. It goes in his box, over the case's place.
  const bridge =
    round.phase === "bridge" &&
    !hostPaced &&
    !showing &&
    lines.length === 1 &&
    lines[0].speaker === "Vesper"
      ? lines[0].text
      : null;
  const opening = showing?.index === 0;
  const stung = useRef("");
  useEffect(() => {
    const visit = `${round.phaseEntry}:${story}`;
    if (!story || !opening || stung.current === visit) return;
    stung.current = visit;
    playCue("boss", visit);
  }, [story, opening, round.phaseEntry]);
  useEffect(() => {
    if (!story) return;
    preloadArt(shots.map((_, i) => shotArt(shots, i)));
    loadVoices(
      shots.flatMap((_, i) => {
        const local =
          story === "tutorial"
            ? take("HTP-" + String(i + 1).padStart(2, "0"))
            : null;
        return local?.url ?? shotVoice(shots, i) ?? [];
      }),
    );
  }, [story, round.phaseEntry]);
  const truthScene =
    round.phase === "scene" && round.closing?.reveal && !round.closing.result;
  const escape = round.lines.some(
    (line) =>
      (line.hints as { animation_hint?: string } | undefined)
        ?.animation_hint === "got_away",
  );
  // The TV is not told which line names the culprit, so the hit opens the scene.
  useEffect(() => {
    if (truthScene && !escape) playCue("truth", `${round.phaseEntry}`);
  }, [truthScene, escape, round.phaseEntry]);
  const pages = hostPaced ? hostPages(round) : [];
  function truthArt(page: number, count: number) {
    const scene = "B-0" + (2 + (page % 3));
    const code = page === 0 || page === count - 1 ? "V-03" : scene;
    return <Backdrop key={page} code={code} spare={scene} limit />;
  }
  const recording =
    story === "tutorial" && showing
      ? take("HTP-" + String(showing.index + 1).padStart(2, "0"))
      : null;
  const waitingForReady =
    round.waitingFor === undefined || round.waitingFor.length > 0;
  const cardNumber = roundCardNumber(round);
  if (cardNumber !== null) {
    return (
      <RoundCard
        key={round.phaseEntry}
        round={round}
        number={cardNumber}
        line={lines[0]?.text ?? null}
        sessionId={sessionId}
      />
    );
  }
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
      vesper={
        hostCaption ??
        bridge ??
        (lines.length > 0
          ? null
          : hostPaced
            ? copy.vesper.truth
            : truthScene
              ? copy.vesper.timedTruth
              : copy.vesper.story)
      }
      tune={escape ? "M-14" : truthScene ? "M-12" : story ? "M-03" : undefined}
    >
      <div className="tv-story tv-panel">
        {escape ? (
          <Backdrop code="E-01" video="VID-01" limit />
        ) : truthScene && hostPaced ? (
          truthArt(currentPage(round, pages), pages.length)
        ) : null}
        {!story && showing?.shot.sceneId === "card" && (
          <Backdrop code="R-01" spare="B-05" limit />
        )}
        {bridge !== null ? (
          <Backdrop code="B-02" limit />
        ) : hostPaced ? (
          <TurnedLines round={round} />
        ) : showing ? (
          <TvShot
            showing={showing}
            art={shotArt(shots, showing.index)}
            recording={round.status === "running" ? recording : null}
            over={overlayAt(shots, showing.index)}
            captionInHost={hostCaption !== null}
            // A paused room is quiet; a resume starts the lines over.
            voice={
              round.status === "running"
                ? shotVoice(shots, showing.index)
                : null
            }
          />
        ) : (
          <PagedLines
            background={truthScene && !escape ? truthArt : undefined}
            once={Boolean(truthScene)}
            rows={rows}
            shown={arrived}
            contentKey={phaseKey}
          />
        )}
        {!hostPaced && !showing && waitingForReady && (
          <ReadyList players={round.players} />
        )}
      </div>
    </TvLayout>
  );
}
