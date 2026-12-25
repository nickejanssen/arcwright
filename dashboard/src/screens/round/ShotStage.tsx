// One shot of a staged story: the TV draws its scene above the spoken line, and
// the phone shows its matching panel. A scene this screen does not know is just
// its line.

import { Fragment, useEffect, useRef, useState } from "react";
import { copy } from "../../shell/copy";
import { playCue, playVoice, stopVoice } from "../../tv/sfx";
import { fits } from "../../tv/takes";
import type { Overlay } from "../../tv/slots";
import type { SceneData, Shot, Showing } from "./shots";
import TimedResponsePanel from "./TimedResponsePanel";
import { CaseBriefPage, PrivateCaseBrief } from "../briefing/CaseBriefPage";
import SitePlan from "./SitePlan";
import Folder from "../../shell/Folder";
import SleuthToken from "../../shell/SleuthToken";

// How far apart the flushes land.
const FLUSH_MS = 560;
// A flush this far past when the shot is first drawn is not heard again.
const PAST_MS = 200;

function Marked({ body, mark }: { body: string; mark?: string }) {
  if (!mark) return <>{body}</>;
  return (
    <>
      {body.split(mark).map((part, i) => (
        <Fragment key={i}>
          {i > 0 && <mark>{mark}</mark>}
          {part}
        </Fragment>
      ))}
    </>
  );
}

// Every other flush knocks the door, or the picture that stands in for it.
const shaken = (flush: number) =>
  flush > 0 && flush % 2 === 0 ? " tv-door-shaken" : "";

// A picture has its own door, so only the words are drawn over one.
function Door({
  label,
  flush = 0,
  painted,
}: {
  label?: string;
  flush?: number;
  painted: boolean;
}) {
  return (
    <div className="tv-hall">
      {!painted && (
        <div className={`tv-door${shaken(flush)}`} aria-hidden="true" />
      )}
      {label && <span>{label}</span>}
    </div>
  );
}

function Scene({
  sceneId,
  data,
  painted,
}: {
  sceneId: string;
  data: SceneData;
  painted: boolean;
}) {
  if (sceneId === "door") {
    return <Door label={data.label} painted={painted} />;
  }
  if (sceneId === "card") {
    return (
      <div className="tv-paper">
        <span>{data.label}</span>
        <strong>
          <Marked body={data.body ?? ""} mark={data.mark} />
        </strong>
      </div>
    );
  }
  if (sceneId === "map") {
    return (
      <ul className="tv-map">
        {(data.rooms ?? []).map((room) => (
          <li
            key={room.name}
            className={`tv-room-tile${room.active ? " tv-room-here" : ""}`}
          >
            <span>{room.floor}</span>
            <strong>
              {room.active && <span aria-hidden="true">▶ </span>}
              {room.name}
            </strong>
          </li>
        ))}
      </ul>
    );
  }
  if (sceneId === "slots") {
    return (
      <ul className="tv-map">
        {(data.slots ?? []).map((slot) => (
          <li key={slot} className="tv-room-tile">
            {slot}
          </li>
        ))}
      </ul>
    );
  }
  return null;
}

function Line({ shot }: { shot: Shot }) {
  return (
    <p className="tv-line" aria-live="polite">
      {shot.speaker && (
        <>
          <span className="tv-speaker">
            {copy.round.speaker(shot.speaker)}
          </span>{" "}
        </>
      )}
      {shot.caption ?? shot.text}
    </p>
  );
}

// Which flush a shot has reached, or 0 for a shot with none. Each is heard.
// They keep the shot's clock, so a screen that joins part-way takes them up
// where the others are.
function useFlushes(shot: Shot, startedAt?: number): { n: number; of: number } {
  const of = shot.sceneId === "flush" ? (shot.data.flushes ?? 1) : 0;
  const [first] = useState(() => {
    const now = Date.now();
    const gone = Math.max(0, now - (startedAt ?? now));
    const n = of > 0 ? Math.min(of, 1 + Math.floor(gone / FLUSH_MS)) : 0;
    const past = n > 0 && gone - (n - 1) * FLUSH_MS > PAST_MS;
    return { at: now - gone, n, heard: past ? n : 0 };
  });
  const [n, setN] = useState(first.n);
  // Once a flush, however often React runs the effect.
  const heard = useRef(first.heard);
  useEffect(() => {
    if (heard.current === n) return;
    heard.current = n;
    playCue("flush");
  }, [n]);
  useEffect(() => {
    if (n >= of) return undefined;
    const wait = first.at + n * FLUSH_MS - Date.now();
    const timer = setTimeout(() => setN(n + 1), Math.max(0, wait));
    return () => clearTimeout(timer);
  }, [n, of]);
  return { n, of };
}

// Pictures already loaded once. The next shot that uses one starts with it, so
// it does not blink or move the words between shots.
const seen = new Set<string>();
const failed = new Set<string>();

// Loads the story's pictures ahead, so no shot shows its drawing first and
// then swaps.
export function preloadArt(art: string[][]): void {
  for (const urls of art) {
    const tryAt = (at: number) => {
      const url = urls[at];
      if (!url || seen.has(url)) return;
      const image = new window.Image();
      image.onload = () => seen.add(url);
      image.onerror = () => {
        failed.add(url);
        tryAt(at + 1);
      };
      image.src = url;
    };
    tryAt(0);
  }
}

// The picture behind a shot, shown once it has loaded. A file that is not there
// is tried under each ending and then dropped, leaving the shot as drawn.
function Framed({
  shot,
  art,
  voice,
  recording,
  over,
  startedAt,
  captionInHost = false,
}: {
  shot: Shot;
  art: string[];
  voice: string | null;
  recording?: { url: string; ms?: number } | null;
  over: Overlay;
  startedAt?: number;
  captionInHost?: boolean;
}) {
  const [expired, expire] = useState(false);
  useEffect(() => {
    if (!art.length) return;
    const timer = setTimeout(() => expire(true), 60000);
    return () => clearTimeout(timer);
  }, []);
  const [at, setAt] = useState(() =>
    Math.max(
      0,
      art.findIndex((url) => seen.has(url) || !failed.has(url)),
    ),
  );
  const [ready, setLoaded] = useState(() => seen.has(art[at]));
  const loaded = ready && !expired;
  // The door rattles once for each flush, and the line lands on the last.
  const { n, of } = useFlushes(shot, startedAt);
  // The line is spoken when its words show.
  const landed = n >= of;
  useEffect(() => {
    if (!landed) return;
    const lead = Math.max(0, of - 1) * FLUSH_MS;
    const local = fits(recording?.ms, shot.ms - lead)
      ? recording?.url
      : undefined;
    const fallback = shot.data.mute_old_voice ? null : voice;
    if (!local && !fallback) return;
    playVoice(
      fallback ?? "",
      startedAt === undefined ? undefined : startedAt + lead,
      shot.voiceRate,
      local,
    );
    return stopVoice;
  }, [voice, landed, recording?.url]);
  const picture = !expired && at < art.length && (
    <img
      className={`tv-shot-image${shaken(n)}`}
      alt=""
      src={art[at]}
      hidden={!loaded}
      onLoad={() => {
        seen.add(art[at]);
        setLoaded(true);
      }}
      onError={() => {
        seen.delete(art[at]);
        setLoaded(false);
        setAt(at + 1);
      }}
    />
  );
  // The page stands in for a picture that is missing or still loading.
  if (shot.caseBrief && !loaded) {
    return (
      <div className="tv-shot tv-brief-page">
        {picture}
        <CaseBriefPage page={shot.caseBrief} tv />
        {landed && !captionInHost && <Line shot={shot} />}
      </div>
    );
  }
  if (shot.sceneId === "map" && shot.data.interactive) {
    return (
      <div className="tv-shot tv-practice-map">
        <div className="tv-plan-wrap">
          <SitePlan
            pins={[
              {
                id: "practice_bathroom",
                number: 1,
                x: 0,
                y: 0,
                name: "Bathroom",
                drawings: [],
                found: false,
                price: { kind: "price", cost: 1 },
              },
            ]}
          />
        </div>
      </div>
    );
  }
  const drawn =
    of > 0 ? (
      <Door label={copy.round.flush(n, of)} flush={n} painted={loaded} />
    ) : (
      <Scene sceneId={shot.sceneId} data={shot.data} painted={loaded} />
    );
  const stage = shot.data.teaching_stage;
  const publicResponses =
    shot.publicResponses?.filter((response) => {
      if (stage === 14 || stage === 15) return Boolean(response.finding);
      if (stage === 16) return response.kind === "single";
      if (stage === 17) return response.kind === "repeat";
      return false;
    }) ?? [];
  if (stage === 16 && publicResponses.length) {
    const accusation = publicResponses.find((response) => response.picks);
    const hunches = shot.publicResponses?.find(
      (response) => response.kind === "summary",
    );
    return (
      <div className="tv-shot tv-brief-page">
        <Folder
          tab="Practice reveal"
          title={accusation?.label ?? "Your first hunches"}
        >
          {accusation?.picks && (
            <div className="cf-practice-picks">
              {accusation.picks.map((pick, index) => (
                <div key={`${pick.name}:${index}`}>
                  <strong>{pick.name}</strong>
                  <p>
                    {pick.option === null
                      ? "No pick"
                      : accusation.options?.[pick.option]}
                  </p>
                </div>
              ))}
            </div>
          )}
          {accusation?.correct_option && (
            <p>
              <strong>Answer:</strong>{" "}
              {accusation.options?.[accusation.correct_option]}
            </p>
          )}
          {hunches && (
            <p>
              First hunches · {hunches.correct_count} of{" "}
              {hunches.response_count} right
            </p>
          )}
          {accusation?.reaction && (
            <p>
              <strong>Vesper:</strong> {accusation.reaction}
            </p>
          )}
        </Folder>
        {landed && !captionInHost && <Line shot={shot} />}
      </div>
    );
  }
  const raceResult =
    stage === 17
      ? publicResponses.find((response) => response.kind === "repeat")
      : undefined;
  if (raceResult) {
    return (
      <div className="tv-shot tv-brief-page">
        <Folder
          tab="Practice race"
          title={
            raceResult.winners?.length
              ? raceResult.winners.join(", ")
              : "Race complete"
          }
        >
          {raceResult.winners?.length ? (
            <div className="rd-practice-reward">
              <SleuthToken
                count={raceResult.reward ?? 0}
                kind="prize"
                label="Practice sleuth earned"
                size="l"
              />
            </div>
          ) : (
            <p>
              {raceResult.tied
                ? "Tied. No prize awarded."
                : "No practice prize awarded."}
            </p>
          )}
        </Folder>
        {landed && !captionInHost && <Line shot={shot} />}
      </div>
    );
  }
  return (
    <div
      className={`tv-shot${loaded ? " tv-shot-art" : shot.data.interactive || shot.sceneId === "slots" ? " tv-shot-filled" : ""}`}
    >
      {picture}
      {publicResponses.some((response) => response.finding) ? (
        <div className="tv-shot-over tv-shot-over-left tv-practice-shared">
          {publicResponses
            .filter((response) => response.finding)
            .map((response) => (
              <section key={response.label} className="tv-paper">
                <span>On the table</span>
                <strong>{response.finding}</strong>
              </section>
            ))}
        </div>
      ) : !loaded ? (
        drawn
      ) : over === "none" ||
        (shot.sceneId === "card" && !shot.data.body) ? null : (
        <div className={`tv-shot-over tv-shot-over-${over}`}>{drawn}</div>
      )}
      {landed && !captionInHost && <Line shot={shot} />}
    </div>
  );
}

export function TvShot({
  showing,
  art = [],
  voice = null,
  recording,
  over = "right",
  captionInHost = false,
}: {
  showing: Showing;
  art?: string[];
  voice?: string | null;
  recording?: { url: string; ms?: number } | null;
  over?: Overlay;
  captionInHost?: boolean;
}) {
  return (
    <Framed
      key={`${showing.index}:${art[0] ?? ""}`}
      shot={showing.shot}
      art={art}
      voice={voice}
      recording={recording}
      over={over}
      startedAt={showing.startedAt}
      captionInHost={captionInHost}
    />
  );
}

export function PhoneShot({
  showing,
  sessionId,
  phaseEntry,
  getToken,
}: {
  showing: Showing;
  sessionId?: string;
  phaseEntry?: number | null;
  getToken?: () => Promise<string>;
}) {
  const { sleuths, phone } = showing.shot.data;
  if (showing.shot.caseBrief && sessionId)
    return <PrivateCaseBrief sessionId={sessionId} getToken={getToken} />;
  return (
    <div className="rd-shot">
      {!showing.shot.data.interactive && sleuths !== undefined && (
        <p className="rd-shot-sleuths">{copy.round.sleuths(sleuths)}</p>
      )}
      {phone && !showing.shot.data.interactive ? (
        <div className="rd-shot-panel">
          {phone.note && <span>{phone.note}</span>}
          <strong>{phone.title}</strong>
          {phone.text && <span>{phone.text}</span>}
          {phone.action && !showing.shot.data.interactive && (
            <span className="rd-shot-action">{phone.action}</span>
          )}
        </div>
      ) : (
        <p className="sh-title">
          {showing.shot.data.interactive
            ? (showing.shot.data.label ?? "Practice case")
            : copy.round.eyesUp}
        </p>
      )}
      {showing.shot.data.interactive &&
        sessionId &&
        phaseEntry != null &&
        getToken && (
          <>
            {showing.shot.data.body && (
              <p className="sh-line">{showing.shot.data.body}</p>
            )}
            <TimedResponsePanel
              key={`${sessionId}:${phaseEntry}`}
              sessionId={sessionId}
              phaseEntry={phaseEntry}
              getToken={getToken}
            />
          </>
        )}
    </div>
  );
}
