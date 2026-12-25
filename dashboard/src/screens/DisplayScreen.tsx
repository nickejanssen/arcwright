// The shared TV page. It holds no sign-in (spec 0095 decision 6): it reads only
// public routes and shows what the engine says. It has no controls; the host
// acts from a phone.

import { Backdrop, usePicture } from "../tv/Media";
import { take, pictures, lobbyTest } from "../tv/takes";
import { useEffect, useLayoutEffect, useRef, useState } from "react";
import type { ReactNode } from "react";
import Art from "../art/Art";
import { OFFICE_SVG } from "../art/office";
import type { LobbyState } from "../api/lobby";
import type { RoundState } from "../api/round";
import type { FeedState } from "../shell/feed";
import { formatClock } from "../shell/clock";
import { copy } from "../shell/copy";
import { resolveScreen } from "../shell/phaseScreens";
import type { SlotTable } from "../shell/phaseScreens";
import QrCode from "../shell/QrCode";
import SleuthToken from "../shell/SleuthToken";
import { nextGameTitle } from "./round/TvParts";
import { useFeed } from "../shell/useFeed";
import {
  effectsPlayed,
  endEffects,
  forgetMoments,
  playCue,
  playTune,
  playVoice,
  stopVoice,
  soundIsOn,
} from "../tv/sfx";
import TvLayout, { TvNotices, TvTrouble } from "../tv/TvLayout";
import { TROUBLE_AFTER_MS, useLasted } from "../shell/useLasted";

export { formatClock };

interface Props {
  sessionId: string;
}

function publicJoinBaseUrl(): string {
  const configured = new URLSearchParams(window.location.search).get(
    "join_base_url",
  );
  if (!configured) return window.location.origin;

  try {
    const parsed = new URL(configured);
    if (parsed.protocol === "http:" || parsed.protocol === "https:") {
      return parsed.origin;
    }
  } catch {
    // Fall back to the display origin if the rehearsal URL is malformed.
  }
  return window.location.origin;
}

export default function DisplayScreen({ sessionId }: Props) {
  useEffect(
    () => () => {
      playTune(null);
      endEffects(0);
      forgetMoments();
    },
    [sessionId],
  );
  // An old rehearsal link may still carry a host sign-in. The TV never holds
  // one, so it is removed from the address bar and ignored.
  useEffect(() => {
    if (window.location.hash.includes("host_token")) {
      window.history.replaceState(
        null,
        "",
        `${window.location.pathname}${window.location.search}`,
      );
    }
  }, []);

  const feed = useFeed(sessionId);
  const successor = feed.lobby?.retry_session_id;
  useEffect(() => {
    if (successor)
      window.location.replace(`/display/${encodeURIComponent(successor)}`);
  }, [successor]);
  return (
    <TvView
      sessionId={sessionId}
      feed={feed}
      joinBaseUrl={publicJoinBaseUrl()}
    />
  );
}

interface TvViewProps {
  sessionId: string;
  feed: FeedState;
  joinBaseUrl: string;
  slots?: SlotTable;
}

export function TvView({ sessionId, feed, joinBaseUrl, slots }: TvViewProps) {
  const { lobby, round } = feed;
  useStartCue(lobby?.status ?? null);
  useTvCues(round);
  // One failed poll is not news; the room is told once it has lasted.
  const cutOff = useLasted(
    feed.unreachable && !feed.gone && lobby !== null,
    TROUBLE_AFTER_MS,
  );

  if (feed.gone) {
    return (
      <TvPage>
        <TvMessage text={copy.tv.gameGone} vesper={copy.vesper.gameGone} />
      </TvPage>
    );
  }
  if (!lobby) {
    return (
      <TvPage>
        <TvMessage
          text={
            feed.unreachable
              ? copy.tv.cannotReach
              : feed.opening
                ? copy.tv.opening
                : copy.tv.connecting
          }
          vesper={
            feed.unreachable ? copy.vesper.cannotReach : copy.vesper.connecting
          }
        />
      </TvPage>
    );
  }

  const resolved = resolveScreen("tv", lobby, round, slots);
  let body;
  if (resolved.kind === "room") {
    body = <Lobby lobby={lobby} joinBaseUrl={joinBaseUrl} />;
  } else if (resolved.kind === "paused") {
    body = (
      <TvLayout vesper={copy.vesper.paused}>
        <div className="tv-center tv-panel">
          <p className="tv-title">{copy.tv.paused}</p>
          {round?.secondsLeft != null && (
            <p className="tv-text">
              {copy.tv.timeLeft(formatClock(round.secondsLeft))}
            </p>
          )}
        </div>
      </TvLayout>
    );
  } else if (resolved.kind === "ended") {
    body = <TvMessage text={copy.tv.gameOver} vesper={copy.vesper.ended} />;
  } else if (resolved.kind === "phase" && round) {
    const Slot = resolved.Slot;
    body = <Slot sessionId={sessionId} lobby={lobby} round={round} />;
  } else {
    body = (
      <TvMessage
        text={copy.tv.playContinues}
        vesper={copy.vesper.playContinues}
      />
    );
  }

  // While the engine is out of reach, what it last said may be old.
  const notices =
    !feed.unreachable && round?.notice === "mini_game_stalled"
      ? [copy.round.miniGameStalled]
      : [];
  return (
    <TvTrouble.Provider value={cutOff ? copy.vesper.engineUnreachable : null}>
      <TvPage notices={notices}>{body}</TvPage>
    </TvTrouble.Provider>
  );
}

const NO_NOTICES: readonly string[] = [];

function TvPage({
  notices = NO_NOTICES,
  children,
}: {
  notices?: readonly string[];
  children: ReactNode;
}) {
  return (
    <TvNotices.Provider value={notices}>
      <main className="tv-root">{children}</main>
    </TvNotices.Provider>
  );
}

// The host starts the game.
function useStartCue(status: string | null) {
  const before = useRef(status);
  useEffect(() => {
    if (status === null) return;
    if (before.current === "created" && status === "active") playCue("start");
    before.current = status;
  }, [status]);
}

// How long one player holds the room up before the room is told.
export const WAITING_MS = 20_000;

// A page turns when the game moves on, a click answers a player who locks in,
// and one player holding everybody up gets a nudge.
function useTvCues(round: RoundState | null) {
  const entry = round?.phaseEntry ?? null;
  // Last Call counts reports; everywhere else a tap on "ready" counts too.
  const reporting = round?.phase === "commit" && !round.briefing;
  const settled =
    round?.players.filter((p) => p.locked || (!reporting && p.ready)).length ??
    0;
  const before = useRef({ entry, settled });
  // Counted as a new screen arrives, before it plays anything of its own.
  const played = useRef(0);
  useLayoutEffect(() => {
    played.current = effectsPlayed();
  });
  useEffect(() => {
    // A read that failed says nothing: what was last known still stands.
    if (entry === null) return;
    const last = before.current;
    before.current = { entry, settled };
    if (last.entry === null) return;
    if (entry !== last.entry) {
      endEffects();
      if (effectsPlayed() === played.current) playCue("screen");
    } else if (settled > last.settled) playCue(reporting ? "report" : "lock");
  }, [entry, settled, reporting]);

  const stopped = round?.status === "paused" || round?.status === "ended";
  useEffect(() => {
    if (stopped) endEffects(0);
  }, [stopped]);

  const awaited = round?.waitingFor ?? [];
  const last =
    round?.status === "running" &&
    round.phase !== "commit" &&
    !round.hostPaced &&
    round.players.length > 1 &&
    awaited.length === 1
      ? awaited[0]
      : null;
  useEffect(() => {
    if (last === null) return undefined;
    const timer = setTimeout(() => playCue("waiting", `${entry}`), WAITING_MS);
    return () => clearTimeout(timer);
  }, [entry, last]);
}

// The lobby is the agency's office (D-181), with the way in beside it.
function Lobby({
  lobby,
  joinBaseUrl,
}: {
  lobby: LobbyState;
  joinBaseUrl: string;
}) {
  const joinUrl = lobby.join_code
    ? `${joinBaseUrl}/join?code=${encodeURIComponent(lobby.join_code)}`
    : null;
  const office = usePicture(pictures("L-01"));
  const painted = office !== null || take("VID-02") !== null;
  const [testing, test] = useState(false);
  const line = take("LOB-06");
  useEffect(() => {
    if (!line || !lobbyTest(window.location.search)) return;
    let timer: ReturnType<typeof setTimeout> | undefined;
    function listen(event: KeyboardEvent) {
      if (
        event.key.toLowerCase() !== "l" ||
        event.repeat ||
        !soundIsOn() ||
        !line
      )
        return;
      test(true);
      playVoice(line.url);
      clearTimeout(timer);
      timer = setTimeout(() => test(false), line.ms);
    }
    window.addEventListener("keydown", listen);
    return () => {
      window.removeEventListener("keydown", listen);
      clearTimeout(timer);
      stopVoice();
    };
  }, [line?.url]);
  const enough = lobby.player_count >= lobby.min_players;
  // Whoever is new since the last read. A reloaded TV greets nobody twice.
  const seated = lobby.players.map((p) => p.participant_id);
  const known = useRef(new Set(seated));
  useEffect(() => {
    const arrived = seated.filter((id) => !known.current.has(id));
    arrived.forEach((id) => known.current.add(id));
    if (arrived.length > 0) playCue("join");
  }, [seated.join()]);
  return (
    <TvLayout
      title={<span className="tv-brand">{copy.brand}</span>}
      aside={<span className="tv-agency">{copy.agency}</span>}
      vesper={
        testing
          ? "That's everyone, so press Start when you're ready. Take your time. I am professionally trained to stand near a wall."
          : enough
            ? copy.vesper.lobbyReady
            : copy.vesper.lobby
      }
      tune="M-01"
      lobby
    >
      <div className={painted ? "tv-lobby tv-painted" : "tv-lobby"}>
        {painted ? (
          <Backdrop
            code="L-01"
            still={office}
            video="VID-02"
            drawing={<Art svg={OFFICE_SVG} className="tv-office" />}
          />
        ) : (
          <Art svg={OFFICE_SVG} className="tv-office" />
        )}
        <div className="tv-join tv-panel">
          <p className="tv-label">{copy.tv.joinOnPhone}</p>
          {joinUrl && <QrCode text={joinUrl} label={copy.tv.qrAlt} />}
          {lobby.join_code && (
            <>
              <p className="tv-label">{copy.tv.roomCode}</p>
              <p className="tv-code">{lobby.join_code}</p>
            </>
          )}
        </div>
        <div className="tv-table tv-panel">
          {lobby.tonight && lobby.tonight.length > 0 && (
            <section className="mg-tonight">
              <h2>Tonight</h2>
              <ol>
                {lobby.tonight.map((game, index) => (
                  <li key={`${game.game}:${index}`}>
                    <strong>{nextGameTitle(game.game)}</strong>
                    {game.prize > 0 && (
                      <SleuthToken
                        count={game.prize}
                        kind="prize"
                        label="sleuth"
                        size="s"
                      />
                    )}
                  </li>
                ))}
              </ol>
            </section>
          )}
          <p className="tv-text">
            {enough
              ? copy.tv.readyToStart(lobby.player_count)
              : copy.tv.needsPlayers(lobby.min_players)}
          </p>
          {lobby.players.length > 0 && (
            <>
              <p className="tv-label">{copy.tv.atTheTable}</p>
              <ul className="tv-names">
                {lobby.players.map((p) => (
                  <li key={p.participant_id}>
                    {p.display_name ?? copy.unnamedPlayer}
                    {p.title === "closest" && (
                      <span> � {copy.retry.title}</span>
                    )}
                  </li>
                ))}
              </ul>
            </>
          )}
        </div>
      </div>
    </TvLayout>
  );
}

function TvMessage({ text, vesper }: { text: string; vesper: string }) {
  return (
    <TvLayout vesper={vesper}>
      <div className="tv-center tv-panel">
        <p className="tv-text">{text}</p>
      </div>
    </TvLayout>
  );
}
