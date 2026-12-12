// One shot of a staged story: the TV draws its scene above the spoken line, and
// the phone shows its matching panel. A scene this screen does not know is just
// its line.

import { Fragment, useEffect, useRef, useState } from "react";
import { copy } from "../../shell/copy";
import { playCue } from "../../tv/sfx";
import type { SceneData, Shot, Showing } from "./shots";

// How far apart the flushes land.
const FLUSH_MS = 560;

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

function Door({ label, flush }: { label?: string; flush?: number }) {
  return (
    <div className="tv-hall">
      <div
        className={`tv-door${flush && flush % 2 === 0 ? " tv-door-shaken" : ""}`}
        aria-hidden="true"
      />
      {label && <span>{label}</span>}
    </div>
  );
}

function Scene({ sceneId, data }: { sceneId: string; data: SceneData }) {
  if (sceneId === "door") return <Door label={data.label} />;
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
      {shot.text}
    </p>
  );
}

// The door rattles once for each flush, and the line lands on the last.
function Flushes({ shot }: { shot: Shot }) {
  const of = shot.data.flushes ?? 1;
  const [n, setN] = useState(1);
  // Once a flush, however often React runs the effect.
  const heard = useRef(0);
  useEffect(() => {
    if (heard.current === n) return;
    heard.current = n;
    playCue("flush");
  }, [n]);
  useEffect(() => {
    if (n >= of) return undefined;
    const timer = setTimeout(() => setN(n + 1), FLUSH_MS);
    return () => clearTimeout(timer);
  }, [n, of]);
  return (
    <>
      <Door label={copy.round.flush(n, of)} flush={n} />
      {n >= of && <Line shot={shot} />}
    </>
  );
}

// Pictures already loaded once. The next shot that uses one starts with it, so
// it does not blink or move the words between shots.
const seen = new Set<string>();

// The picture behind a shot, shown once it has loaded. A file that is not there
// is tried under each ending and then dropped, leaving the shot as drawn.
function Framed({ shot, art }: { shot: Shot; art: string[] }) {
  const [at, setAt] = useState(() =>
    Math.max(
      0,
      art.findIndex((url) => seen.has(url)),
    ),
  );
  const [loaded, setLoaded] = useState(() => seen.has(art[at]));
  return (
    <div className={`tv-shot${loaded ? " tv-shot-art" : ""}`}>
      {at < art.length && (
        <img
          className="tv-shot-image"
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
      )}
      {shot.sceneId === "flush" ? (
        <Flushes shot={shot} />
      ) : (
        <>
          <Scene sceneId={shot.sceneId} data={shot.data} />
          <Line shot={shot} />
        </>
      )}
    </div>
  );
}

export function TvShot({
  showing,
  art = [],
}: {
  showing: Showing;
  art?: string[];
}) {
  return (
    <Framed
      key={`${showing.index}:${art[0] ?? ""}`}
      shot={showing.shot}
      art={art}
    />
  );
}

export function PhoneShot({ showing }: { showing: Showing }) {
  const { sleuths, phone } = showing.shot.data;
  return (
    <div className="rd-shot">
      {sleuths !== undefined && (
        <p className="rd-shot-sleuths">{copy.round.sleuths(sleuths)}</p>
      )}
      {phone ? (
        <div className="rd-shot-panel">
          {phone.note && <span>{phone.note}</span>}
          <strong>{phone.title}</strong>
          {phone.text && <span>{phone.text}</span>}
          {/* A picture of a button: the practice case takes no taps. */}
          {phone.action && (
            <span className="rd-shot-action">{phone.action}</span>
          )}
        </div>
      ) : (
        <p className="sh-title">{copy.round.eyesUp}</p>
      )}
    </div>
  );
}
