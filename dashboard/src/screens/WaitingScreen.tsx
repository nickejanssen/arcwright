// The phone page (spec 0095 screens 3 and 23). It reads the seat this phone
// holds, follows the engine through the feed, and draws the screen the phase
// table names inside the frame with the Menu button. It carries no ID in its
// address.

import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { exchangePlayerToken, getValidPlayerToken } from "../api/auth";
import { createControls } from "../api/controls";
import type { Controls } from "../api/controls";
import { fetchMyRole, handOverAvailable } from "../api/seam";
import type { SeatRole } from "../api/seam";
import { seatStore } from "../api/seatStore";
import type { StoredSeat } from "../api/seatStore";
import {
  ApiError,
  claimRetry,
  getOrCreateAttemptKey,
  readRetry,
  startRetry,
} from "../api/lobby";
import type { LobbyJoinResult } from "../api/lobby";
import type { FeedState } from "../shell/feed";
import { copy } from "../shell/copy";
import PhoneFrame from "../shell/PhoneFrame";
import { OpeningChoice } from "../shell/StartMenu";
import { HostAction, WaitingLine } from "../shell/PhoneWaiting";
import { hasEndedRecap, resolveScreen } from "../shell/phaseScreens";
import type { SlotTable } from "../shell/phaseScreens";
import RewardCard from "./round/RewardCard";
import { applySettings, loadSettings, saveSettings } from "../shell/settings";
import type { Settings } from "../shell/settings";
import { useFeed } from "../shell/useFeed";

export default function WaitingScreen({ gameId }: { gameId?: string | null }) {
  const [seat] = useState<StoredSeat | null>(() => {
    if (gameId === undefined) return seatStore.mostRecent();
    return gameId === null ? null : seatStore.get(gameId);
  });

  useEffect(() => {
    if (seat) seatStore.touch(seat.gameId);
    else if (gameId === undefined) window.location.replace("/join");
  }, [gameId, seat]);

  if (!seat) {
    return gameId === undefined ? null : (
      <div className="sh-phone">
        <main className="sh-phone-body">
          <p className="sh-error" role="alert">
            {copy.seated.cannotRestoreSeat}
          </p>
        </main>
      </div>
    );
  }
  return <Seated seat={seat} />;
}

function Seated({ seat }: { seat: StoredSeat }) {
  const feed = useFeed(seat.gameId);
  const [role, setRole] = useState<SeatRole>("player");
  const [settings, setSettings] = useState<Settings>(() => loadSettings());

  useEffect(() => {
    let cancelled = false;
    fetchMyRole(seat.gameId, () => getValidPlayerToken(seat.gameId))
      .then((value) => {
        if (!cancelled) setRole(value);
      })
      .catch(() => undefined);
    return () => {
      cancelled = true;
    };
  }, [seat.gameId]);

  useEffect(() => {
    applySettings(document.documentElement, settings);
  }, [settings]);

  // The game is gone, so the seat is of no use.
  useEffect(() => {
    if (feed.gone) seatStore.clear(seat.gameId);
  }, [feed.gone, seat.gameId]);

  const getToken = useCallback(
    () => getValidPlayerToken(seat.gameId),
    [seat.gameId],
  );

  const claiming = useRef(false);
  const [canRetry, setCanRetry] = useState(false);
  const [retryBusy, setRetryBusy] = useState(false);
  const [retryError, setRetryError] = useState(false);
  const successorId = feed.lobby?.retry_session_id;
  const successorCode = feed.lobby?.successor_join_code;
  const retryWindow =
    feed.lobby?.status === "completed" || hasEndedRecap(feed.lobby, feed.round);
  useEffect(() => {
    if (!retryWindow) return;
    let cancelled = false;
    let timer: ReturnType<typeof setTimeout> | undefined;
    async function check() {
      try {
        const state = await readRetry(seat.gameId, await getToken());
        if (!cancelled) setCanRetry(state.available);
      } catch {
        if (!cancelled) timer = setTimeout(check, 2000);
      }
    }
    void check();
    return () => {
      cancelled = true;
      clearTimeout(timer);
    };
  }, [retryWindow, getToken, seat.gameId]);

  const pendingRetryKey = `arcwright:pending-retry:${seat.gameId}`;
  const retainAttempt = useCallback(
    (code: string) => {
      const attempt = getOrCreateAttemptKey(pendingRetryKey);
      window.sessionStorage.setItem(`arcwright:pending-join:${code}`, attempt);
      return attempt;
    },
    [pendingRetryKey],
  );

  const enterNewRoom = useCallback(
    async (result: LobbyJoinResult, code: string) => {
      const auth = await exchangePlayerToken(result.player_token);
      if (
        !seatStore.save({
          gameId: result.session_id,
          joinCode: code,
          participantId: result.participant_id,
          characterId: result.character_id,
          displayName: result.display_name,
          joinToken: result.join_token,
          auth,
        })
      )
        throw new Error("Could not save seat");
      seatStore.clear(seat.gameId);
      try {
        window.sessionStorage.removeItem(pendingRetryKey);
        window.sessionStorage.removeItem(`arcwright:pending-join:${code}`);
      } catch {
        // The successor seat is already saved.
      }
      window.history.replaceState({ gameId: result.session_id }, "", "/play");
      window.location.reload();
    },
    [pendingRetryKey, seat.gameId],
  );

  const fallback = useCallback(() => {
    seatStore.clear(seat.gameId);
    window.location.replace("/join?retry=1");
  }, [seat.gameId]);

  useEffect(() => {
    if (!successorId || !successorCode || claiming.current || retryBusy) return;
    claiming.current = true;
    void (async () => {
      try {
        const attempt = retainAttempt(successorCode);
        if (!seat.joinToken) throw new Error("Missing old sign-in");
        const result = await claimRetry(seat.gameId, seat.joinToken, attempt);
        await enterNewRoom(result, successorCode);
      } catch {
        fallback();
      }
    })();
  }, [
    seat,
    successorId,
    successorCode,
    retryBusy,
    retainAttempt,
    enterNewRoom,
    fallback,
  ]);

  async function retry() {
    if (claiming.current || retryBusy) return;
    claiming.current = true;
    setRetryBusy(true);
    setRetryError(false);
    let readyCode: string | null = null;
    try {
      if (!seat.joinToken) throw new Error("Missing old sign-in");
      const attempt = getOrCreateAttemptKey(pendingRetryKey);
      const result = await startRetry(
        seat.gameId,
        await getToken(),
        seat.joinToken,
        attempt,
      );
      readyCode = result.join_code;
      if (readyCode) retainAttempt(readyCode);
      if (result.claim && readyCode) {
        await enterNewRoom(result.claim, readyCode);
        return;
      }
    } catch {
      if (readyCode) {
        fallback();
        return;
      }
      setRetryError(true);
    }
    claiming.current = false;
    setRetryBusy(false);
  }

  const controls = useMemo(
    () => createControls(seat.gameId, () => getValidPlayerToken(seat.gameId)),
    [seat.gameId],
  );

  function changeSettings(next: Settings) {
    setSettings(next);
    saveSettings(next);
  }

  const joinUrl = `${window.location.origin}/join?code=${encodeURIComponent(seat.joinCode)}`;

  return (
    <PhoneView
      sessionId={seat.gameId}
      displayName={seat.displayName}
      participantId={seat.participantId}
      characterId={seat.characterId}
      getToken={getToken}
      joinCode={seat.joinCode}
      joinUrl={joinUrl}
      feed={feed}
      role={role}
      controls={controls}
      settings={settings}
      onSettingsChange={changeSettings}
      retry={canRetry ? retry : undefined}
      retryBusy={retryBusy}
      retryError={retryError}
    />
  );
}

interface PhoneViewProps {
  sessionId: string;
  displayName: string;
  // This seat's own row in the room view, and its sign-in, for the screens
  // that read or send for this player.
  participantId?: string;
  characterId?: string;
  getToken?: () => Promise<string>;
  joinCode: string;
  joinUrl: string;
  feed: FeedState;
  role: SeatRole;
  controls: Controls;
  settings: Settings;
  onSettingsChange: (next: Settings) => void;
  slots?: SlotTable;
  retry?: () => void;
  retryBusy?: boolean;
  retryError?: boolean;
}

export function PhoneView(props: PhoneViewProps) {
  const { feed } = props;
  const { lobby, round } = feed;
  const [choiceRevision, setChoiceRevision] = useState(0);

  if (feed.gone) {
    return (
      <PhoneFrame
        menu={null}
        settings={props.settings}
        onSettingsChange={props.onSettingsChange}
        roomCode={null}
        joinUrl={null}
      >
        <p className="sh-line">{copy.seated.gameGone}</p>
        <a className="sh-button" href="/join">
          {copy.seated.joinAgain}
        </a>
      </PhoneFrame>
    );
  }

  if (lobby?.status === "abandoned") {
    const code = lobby.successor_join_code;
    return (
      <PhoneFrame
        menu={null}
        settings={props.settings}
        onSettingsChange={props.onSettingsChange}
        roomCode={null}
        joinUrl={null}
      >
        <p className="sh-line">
          {code ? copy.seated.roomClosedNewCode(code) : copy.seated.roomClosed}
        </p>
        <a
          className="sh-button"
          href={code ? `/join?code=${encodeURIComponent(code)}` : "/join"}
        >
          {copy.join.submit}
        </a>
      </PhoneFrame>
    );
  }

  // The room itself says who is host, so a hand-over is picked up. Until it
  // has said, this is what the seat's own sign-in was told.
  const isHost =
    round?.players.find((p) => p.participantId === props.participantId)
      ?.isHost ?? props.role === "host";

  let body;
  // The round, when one of its phase screens is up.
  let playing = null;
  if (!lobby) {
    body = <p className="sh-line">{copy.tv.connecting}</p>;
  } else {
    const resolved = resolveScreen("phone", lobby, round, props.slots);
    if (resolved.kind === "room") {
      const names = lobby.players
        .map((p) => p.display_name ?? copy.unnamedPlayer)
        .join(", ");
      body = (
        <>
          <p className="sh-title">{copy.seated.youAreIn(props.displayName)}</p>
          {isHost ? (
            <HostLobby
              enough={lobby.player_count >= lobby.min_players}
              minPlayers={lobby.min_players}
              controls={props.controls}
              hasAlternateOpening={!!lobby.has_alternate_opening}
            />
          ) : (
            <p className="sh-line">{copy.seated.waitingForHost}</p>
          )}
          {names && <p className="sh-line">{copy.seated.atTheTable(names)}</p>}
        </>
      );
    } else if (resolved.kind === "paused") {
      body = <p className="sh-title">{copy.paused.phone}</p>;
    } else if (resolved.kind === "ended") {
      body = <p className="sh-title">{copy.seated.gameOver}</p>;
    } else if (resolved.kind === "phase" && round) {
      const Slot = resolved.Slot;
      playing = {
        round,
        participantId: props.participantId ?? "",
        isHost,
        controls: props.controls,
      };
      body = (
        <Slot
          sessionId={props.sessionId}
          lobby={lobby}
          round={round}
          seat={{
            participantId: props.participantId ?? "",
            characterId: props.characterId,
            displayName: props.displayName,
          }}
          getToken={props.getToken}
          onInvestigationChosen={() =>
            setChoiceRevision((revision) => revision + 1)
          }
        />
      );
    } else {
      body = <p className="sh-title">{copy.seated.eyesOnTv}</p>;
      // Even a step this phone has no screen for can be moved on.
      if (round) {
        playing = {
          round,
          participantId: props.participantId ?? "",
          isHost,
          controls: props.controls,
        };
      }
    }
  }

  return (
    <PhoneFrame
      menu={
        lobby
          ? {
              role: isHost ? "host" : "player",
              sessionStatus: lobby.status,
              phase: round?.phase ?? null,
              briefing: Boolean(round?.briefing),
              playerCount: lobby.player_count,
              minPlayers: lobby.min_players,
              hasAlternateOpening: lobby.has_alternate_opening,
              controls: props.controls,
              canHandOver: handOverAvailable(),
            }
          : null
      }
      settings={props.settings}
      onSettingsChange={props.onSettingsChange}
      roomCode={props.joinCode}
      joinUrl={props.joinUrl}
    >
      <div className="rd-phone-layout">
        <div className="rd-phone-active">
          {round?.notice === "mini_game_stalled" && (
            <p role="status" className="sh-line">
              {copy.round.miniGameStalled}
            </p>
          )}
          {/* Next is the step's one action, so it leads. Start now only skips
              a wait, so it follows the rules the host is reading too. */}
          {playing?.round.hostPaced && <HostAction {...playing} />}
          {isHost &&
            props.retry &&
            (lobby?.status === "completed" || hasEndedRecap(lobby, round)) && (
              <section className="survey">
                <p className="sh-title">{copy.retry.heading}</p>
                <button
                  className="sh-button"
                  type="button"
                  disabled={props.retryBusy}
                  onClick={props.retry}
                >
                  {copy.retry.action}
                </button>
                {props.retryError && <p role="alert">{copy.round.failed}</p>}
              </section>
            )}
          {body}
          {playing && !playing.round.hostPaced && <HostAction {...playing} />}
          {playing && <WaitingLine {...playing} />}
        </div>
        {props.getToken &&
          round?.status === "running" &&
          round.phaseEntry !== null && (
            <RewardCard
              key={`${props.sessionId}:${props.participantId}`}
              sessionId={props.sessionId}
              getToken={props.getToken}
              round={round}
              choiceRevision={choiceRevision}
            />
          )}
      </div>
    </PhoneFrame>
  );
}

// The host's part of the lobby: who they are, and the Start button. The Menu
// has Start too.
function HostLobby({
  enough,
  minPlayers,
  controls,
  hasAlternateOpening,
}: {
  enough: boolean;
  minPlayers: number;
  controls: Controls;
  hasAlternateOpening: boolean;
}) {
  const [starting, setStarting] = useState(false);
  const [firstTime, setFirstTime] = useState(true);
  const [message, setMessage] = useState<string | null>(null);

  async function start() {
    setStarting(true);
    setMessage(null);
    try {
      await controls.start(!firstTime);
    } catch (error) {
      const denied =
        error instanceof ApiError &&
        (error.status === 401 || error.status === 403);
      setMessage(denied ? copy.menu.notAllowed : copy.menu.startFailed);
      setStarting(false);
    }
  }

  return (
    <>
      <p className="sh-line sh-host">
        <svg
          className="sh-crown"
          viewBox="0 0 24 24"
          aria-hidden="true"
          focusable="false"
        >
          <path
            fill="currentColor"
            d="M3 7l4.5 4L12 4l4.5 7L21 7l-2 12H5L3 7z"
          />
        </svg>
        <span>{copy.seated.youAreHost}</span>
      </p>
      {hasAlternateOpening && (
        <OpeningChoice
          firstTime={firstTime}
          onChange={setFirstTime}
          disabled={starting}
        />
      )}
      <button
        type="button"
        className="sh-button"
        disabled={!enough || starting}
        onClick={() => void start()}
      >
        {starting ? copy.menu.starting : copy.menu.startGame}
      </button>
      {!enough && (
        <p className="sh-line">{copy.menu.needsPlayers(minPlayers)}</p>
      )}
      {message && (
        <p className="sh-error" role="alert">
          {message}
        </p>
      )}
    </>
  );
}
