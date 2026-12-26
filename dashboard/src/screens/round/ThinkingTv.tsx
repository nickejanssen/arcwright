// Screen 6, the TV in thinking time. With a site plan (D-169) it is a living map
// (D-225, AW-462 N2): each agent walks to the place they have just searched, the
// room lights up, and beside the map one thing at a time is said large: who went
// where, a find somebody shows, who squirmed, or a place nobody has searched.
// Between them the finds shared so far are on the table. It never shows a
// finding nobody shared, or a visit to anything off the map: the room view it
// reads holds neither. With no plan it is the quiet screen: the title, a large
// clock, the order to sleuth and who is ready. In the last minute the host
// nudges.

import { useEffect, useLayoutEffect, useRef, useState } from "react";
import type { PlanCard, PlanPlace, RoundState } from "../../api/round";
import type { SlotProps } from "../../shell/phaseScreens";
import { useNudge } from "../../shell/clock";
import { copy } from "../../shell/copy";
import TvLayout from "../../tv/TvLayout";
import { playCue } from "../../tv/sfx";
import { useBeats } from "./beats";
import Portrait from "./Portrait";
import SitePlan, { ObjectDrawing } from "./SitePlan";
import type { PlanPin } from "./SitePlan";
import {
  nextGameTitle,
  ReadyList,
  RoundLedger,
  TvClock,
  TvTitle,
} from "./TvParts";

type Plan = NonNullable<RoundState["plan"]>;

// The most findings on the table at once: the newest, so nothing overflows.
const SHOWN = 2;
// A find of this many letters is set large while it has the side to itself.
const SHORT = 36;
const REACTION_INTERVAL_MS = 40_000;

const HUNT_LINES: Record<string, string[]> = {
  nudge: [copy.vesper.choicesNudge],
  first_find: [
    "That's the first find of the round. If it was yours, it's in your notebook.",
    "Our first find. Do try to build on it.",
    "And we have a find. Read all of it before you believe it.",
  ],
  shared: [
    "Something new on the table. Have a look, it may change your mind.",
    "One of you has shared. That is not at all how I trained you, and I'm very pleased.",
    "One of you has shared a find. It's on the TV, so have a read.",
  ],
  retained: [
    "One of you hasn't shared a thing in some time. I mention it purely to cause trouble.",
    "Somebody is building quite a collection and showing it to nobody.",
    "If you've kept a find, open it again on your telephone and tap Show everyone.",
  ],
  inactive: [
    "If you're not sure where to go, pick a place nobody has searched.",
    "If you're stuck, scroll to People to question. Try someone you haven't spoken to.",
    "Read your notebook again. There's usually a name in it you've skated over.",
  ],
};

interface HuntHistory {
  lastAt: number;
  used: string[];
  seen: number;
  idleEntries: number[];
  caption?: HuntCaption;
}
interface HuntCaption {
  sessionId: string;
  entry: number | null;
  text: string;
  kind: string;
  eventSeq?: number;
  shownAt: number;
}
const huntHistory = new Map<string, HuntHistory>();

function historyFor(sessionId: string): HuntHistory {
  const existing = huntHistory.get(sessionId);
  if (existing) return existing;
  const history: HuntHistory = {
    lastAt: 0,
    used: [],
    seen: 0,
    idleEntries: [],
  };
  try {
    const saved = sessionStorage.getItem(`hunt-lines:${sessionId}`);
    if (saved) Object.assign(history, JSON.parse(saved));
  } catch {
    /* The in-memory history still works when storage is unavailable. */
  }
  huntHistory.set(sessionId, history);
  return history;
}

function useHuntReaction(sessionId: string, round: RoundState, nudge: boolean) {
  const [reaction, setReaction] = useState<HuntCaption | null>(null);
  useEffect(() => {
    const plan = round.plan;
    if (!plan || round.status !== "running") return;
    const history = historyFor(sessionId);
    const now = Date.now();
    const caption = history.caption;
    if (
      caption &&
      (caption.entry !== round.phaseEntry ||
        !Number.isFinite(caption.shownAt) ||
        now - caption.shownAt >= REACTION_INTERVAL_MS ||
        (caption.kind === "retained" &&
          !plan.activity?.some((event) => event.seq === caption.eventSeq)))
    ) {
      delete history.caption;
    }
    setReaction(history.caption ?? null);
    if (now - history.lastAt < REACTION_INTERVAL_MS) return;
    let next: { seq: number; kind: string } | undefined;
    for (const event of plan.activity ?? []) {
      if (
        event.seq > history.seen &&
        HUNT_LINES[event.kind]?.some((line) => !history.used.includes(line))
      ) {
        next = event;
      }
    }
    const idle =
      plan.inactive &&
      round.phaseEntry !== null &&
      !history.idleEntries.includes(round.phaseEntry) &&
      HUNT_LINES.inactive.some((line) => !history.used.includes(line));
    const kind = next?.kind ?? (idle ? "inactive" : nudge ? "nudge" : null);
    const line = kind
      ? HUNT_LINES[kind].find((candidate) => !history.used.includes(candidate))
      : undefined;
    if (!line) return;
    history.lastAt = now;
    history.used.push(line);
    history.caption = {
      sessionId,
      entry: round.phaseEntry,
      text: line,
      kind: kind ?? "",
      eventSeq: next?.seq,
      shownAt: now,
    };
    if (next) history.seen = next.seq;
    else if (kind === "inactive" && round.phaseEntry !== null)
      history.idleEntries.push(round.phaseEntry);
    try {
      sessionStorage.setItem(
        `hunt-lines:${sessionId}`,
        JSON.stringify(history),
      );
    } catch {
      /* Storage is optional. */
    }
    setReaction(history.caption);
  }, [sessionId, round.phaseEntry, round.plan, round.status, nudge]);
  return reaction?.sessionId === sessionId &&
    reaction.entry === round.phaseEntry &&
    round.status === "running"
    ? reaction.text
    : null;
}

// A card there is no room for at all. A visit that found nothing prints 0.
const AWAY = -1;

// How many finds each card prints, so the cards never run past their box: the
// fullest card gives up its last find first, and says how many it left out.
// Measured before the browser paints, and again whenever the room for them
// changes: `cards` names what is shown and where.
function useFit(counts: number[], cards: string) {
  const list = useRef<HTMLUListElement>(null);
  const [shape, setShape] = useState(0);
  useEffect(() => {
    const again = () => setShape((n) => n + 1);
    window.addEventListener("resize", again);
    return () => window.removeEventListener("resize", again);
  }, []);
  const key = `${cards}#${shape}`;
  const [fit, setFit] = useState({ key, printed: counts });
  const printed = fit.key === key ? fit.printed : counts;
  useLayoutEffect(() => {
    const box = list.current;
    if (!box || box.scrollHeight <= box.clientHeight + 1) return;
    const most = Math.max(...printed);
    if (most <= 1) {
      // One find each and still too tall: the oldest card steps back and the
      // others get its room.
      const oldest = printed.findIndex((n) => n !== AWAY);
      if (oldest === printed.length - 1) return;
      setFit({ key, printed: counts.map((n, i) => (i <= oldest ? AWAY : n)) });
      return;
    }
    const at = printed.indexOf(most);
    setFit({ key, printed: printed.map((n, i) => (i === at ? n - 1 : n)) });
  });
  return { list, printed };
}

const FULL = 1;
// How dark the map is where nobody has been this round.
const DIM = 0.35;

// The number and colour an agent wears here, on the map and in the ledger.
function Seat({ seat }: { seat: number }) {
  return (
    <span className="tv-seat" data-seat={seat}>
      {seat}
    </span>
  );
}

function Finds({ card, printed }: { card: PlanCard; printed: number }) {
  return (
    <>
      <ul className="tv-shared-finds">
        {card.found.slice(0, printed).map((f, j) => (
          <li key={j}>
            <ObjectDrawing drawing={f.drawing} className="tv-shared-object" />
            <strong>{f.name ?? f.label}</strong>
          </li>
        ))}
      </ul>
      {printed < card.found.length && (
        <p className="tv-shared-more">
          {copy.round.tvMoreFinds(card.found.length - printed)}
        </p>
      )}
    </>
  );
}

function PlanStage({ plan, round }: { plan: Plan; round: RoundState }) {
  const { beat, fresh, since, played, stood, before } = useBeats(
    plan,
    round.status === "running",
  );
  useEffect(() => {
    if (!beat || !fresh) return;
    if (beat.kind === "moves") playCue("spend");
    if (beat.kind === "shared") playCue("found");
    if (beat.kind === "squirm") playCue("squirm");
  }, [beat, fresh]);

  const who = (id: string) => {
    const at = round.players.findIndex((p) => p.participantId === id);
    return {
      name: round.players[at]?.name ?? copy.unnamedPlayer,
      seat: at < 0 ? null : at + 1,
      budget: round.players[at]?.budget ?? null,
    };
  };
  const places = new Map(plan.places.map((p) => [p.subjectId, p]));
  const nameOf = (place: PlanPlace | undefined) =>
    place ? (place.name ?? place.label) : null;

  // A room lights up when the map shows somebody get there, not before.
  const coming = new Set(
    (plan.whereabouts ?? [])
      .filter((move) => move.seq > played.moves)
      .map((move) => `${move.participantId} ${move.subjectId}`),
  );
  const light = new Map(
    plan.places.map((place) => [
      place.subjectId,
      place.visitors.some((id) => !coming.has(`${id} ${place.subjectId}`))
        ? FULL
        : 0,
    ]),
  );
  const walking = new Set(
    beat?.kind === "moves" && fresh
      ? beat.moves.map((move) => move.participantId)
      : [],
  );
  const agents = round.players.map((p, i) => ({
    id: p.participantId,
    seat: i + 1,
    at: stood.get(p.participantId) ?? null,
    from: walking.has(p.participantId)
      ? (before.get(p.participantId) ?? null)
      : undefined,
  }));
  const pins: PlanPin[] = plan.places.map((place) => ({
    id: place.subjectId,
    kind: place.kind,
    number: place.number,
    name: nameOf(place),
    x: place.x,
    y: place.y,
    drawings: [],
    found: light.get(place.subjectId) === FULL,
    marks: agents
      .filter((agent) => agent.at === place.subjectId)
      .map((agent) => String(agent.seat)),
  }));
  const calling =
    beat?.kind === "moves"
      ? beat.moves.map((move) => move.subjectId)
      : beat?.kind === "quiet"
        ? [beat.place.subjectId]
        : beat?.kind === "shared"
          ? [beat.card.subjectId]
          : beat?.kind === "squirm"
            ? [beat.squirm.subjectId]
            : [];

  return (
    <div className="tv-thinking tv-panel tv-plan-stage">
      <div className="tv-plan-wrap">
        <SitePlan
          pins={pins}
          life={{
            light,
            dark: DIM,
            agents,
            // Only a place this round's map marks: a ring round nothing would
            // send the room looking for a place that isn't there.
            calling: calling.filter((subject) => places.has(subject)),
          }}
        />
      </div>
      {beat ? (
        <div
          key={since}
          className="tv-plan-side tv-panel tv-beat"
          data-beat={beat.kind}
          role="status"
        >
          {beat.kind === "moves" && (
            <MovesBeat
              moves={beat.moves.map((move) => ({
                ...who(move.participantId),
                place: places.get(move.subjectId),
              }))}
              // Said with a move and never alone: a sleuth spent off the map is
              // nobody else's business.
              left={fresh}
            />
          )}
          {beat.kind === "quiet" && (
            <>
              <p className="tv-beat-place">{nameOf(beat.place)}</p>
              <p className="tv-beat-line">
                {beat.place.kind === "person"
                  ? copy.round.tvUnspoken
                  : copy.round.tvUnsearched}
              </p>
            </>
          )}
          {beat.kind === "squirm" && (
            <div className="tv-squirm">
              <Portrait
                seed={beat.squirm.subjectId}
                mood="rattled"
                className="tv-squirm-art"
              />
              <p className="tv-squirm-text">
                {copy.round.tvSquirm(
                  who(beat.squirm.participantId).name,
                  beat.squirm.subjectName ?? beat.squirm.subjectLabel,
                )}
              </p>
            </div>
          )}
          {beat.kind === "shared" && (
            <Table
              cards={[beat.card]}
              who={who}
              places={places}
              heading={false}
            />
          )}
        </div>
      ) : (
        <div className="tv-plan-side tv-panel">
          <Table
            cards={plan.cards.filter((card) => card.seq <= played.cards)}
            who={who}
            places={places}
          />
        </div>
      )}
    </div>
  );
}

function MovesBeat({
  moves,
  left,
}: {
  moves: Array<{
    name: string;
    seat: number | null;
    budget: number | null;
    place: PlanPlace | undefined;
  }>;
  left: boolean;
}) {
  return (
    <ul className="tv-moves" data-count={moves.length}>
      {moves.map((move, i) => (
        <li key={i}>
          {move.seat !== null && <Seat seat={move.seat} />}{" "}
          <span className="tv-move">
            <span className="tv-move-who">
              {move.place?.kind === "person"
                ? copy.round.tvQuestioned(move.name)
                : copy.round.tvSearched(move.name)}
            </span>{" "}
            <strong className="tv-move-place">
              {move.place?.name ?? move.place?.label}
            </strong>{" "}
            {left && moves.length === 1 && move.budget === 1 && (
              <span className="tv-move-left">{copy.round.left(1)}</span>
            )}
          </span>
        </li>
      ))}
    </ul>
  );
}

// The finds the room has been shown, or the one being shown now.
function Table({
  cards,
  who,
  places,
  heading = true,
}: {
  cards: PlanCard[];
  who: (id: string) => { name: string; seat: number | null };
  places: ReadonlyMap<string, PlanPlace>;
  heading?: boolean;
}) {
  // The newest, by their number.
  const shown = cards.filter(
    (card) => cards.filter((c) => c.seq > card.seq).length < SHOWN,
  );
  const { list, printed } = useFit(
    shown.map((card) => card.found.length),
    shown.map((card) => card.seq).join(),
  );
  const hidden = cards.length - printed.filter((n) => n !== AWAY).length;
  return (
    <>
      {heading && (
        // The count shares the heading's line: under two long cards there is no
        // room for it.
        <div className="tv-plan-top">
          <h2 className="tv-plan-heading">On the table</h2>
          {hidden > 0 && (
            <p className="tv-found-line">{copy.round.tvMoreShown(hidden)}</p>
          )}
        </div>
      )}
      {cards.length === 0 ? (
        <p className="tv-found-line">
          No finds shared yet. Tap Show everyone on a finding.
        </p>
      ) : (
        <ul className="tv-shared" ref={list}>
          {shown.map((card, i) => {
            if (printed[i] === AWAY) return null;
            const by = who(card.participantId);
            return (
              <li
                key={card.seq}
                className="tv-shared-card"
                data-short={
                  card.found.map((f) => f.name ?? f.label).join().length <=
                    SHORT || undefined
                }
              >
                <p className="tv-shared-top">
                  {by.seat !== null && <Seat seat={by.seat} />}{" "}
                  <span>{copy.round.tvShows(by.name)}</span>{" "}
                </p>
                <Finds card={card} printed={printed[i]} />{" "}
                {/* The map rings a place it has; anything else is named. */}
                {!places.has(card.subjectId) && (
                  <p className="tv-shared-who">
                    {card.subjectName ?? card.subjectLabel}
                  </p>
                )}
              </li>
            );
          })}
        </ul>
      )}
    </>
  );
}

export default function ThinkingTv({ round, sessionId }: SlotProps) {
  const nudge = useNudge(round);
  const lastMinute = nudge && Boolean(round.nextGame);
  useEffect(() => {
    if (lastMinute) playCue("minute", `${round.phaseEntry}`);
  }, [lastMinute, round.phaseEntry]);
  const plan = round.plan ?? null;
  const reaction = useHuntReaction(sessionId, round, nudge);
  const hasLedger =
    round.players.length > 0 &&
    round.players.length <= 4 &&
    round.players.every((p) => p.budget != null && p.wins != null);
  return (
    <TvLayout
      round={round}
      title={<TvTitle title={round.beatName} />}
      aside={
        <div className="tv-hunt-timing">
          {round.nextGame && (
            <span>
              Next up: {nextGameTitle(round.nextGame.gameId)} ·{" "}
              {round.nextGame.prize} sleuth
            </span>
          )}
          <TvClock
            seconds={round.secondsLeft}
            running={round.status === "running"}
          />
        </div>
      }
      vesper={
        (nudge && round.nextGame
          ? copy.miniGameIntro.tease(nextGameTitle(round.nextGame.gameId))
          : reaction) ??
        (plan
          ? copy.vesper.huntChoices
          : nudge
            ? copy.vesper.choicesNudge
            : copy.vesper.choices)
      }
      showHost
      tune="M-04"
      players={hasLedger ? <RoundLedger players={round.players} /> : undefined}
    >
      {plan && plan.places.length > 0 ? (
        // A new round starts with nothing left over from the last.
        <PlanStage key={round.phaseEntry} plan={plan} round={round} />
      ) : (
        <div className="tv-thinking tv-panel">
          <p className="tv-prompt">{copy.round.investigateOnPhones}</p>
          <ReadyList players={round.players} />
        </div>
      )}
    </TvLayout>
  );
}
