// A conversation with one person, on the phone (AW-399 M3, D-170, D-183). The
// engine decides what can be asked now, what each reply is and whether a finding
// can still be shown; this screen draws the conversation as a chat and sends
// what the player taps. Every word a person says is the case's own, looked up by
// the engine. The reply to a question appears right here, under the question,
// the moment it comes back; it is also saved to the notebook by the engine.

import { useEffect, useRef, useState } from "react";
import { createChoiceTracker } from "../../api/player";
import type { Conversation, PlayerApi } from "../../api/player";
import { copy } from "../../shell/copy";
import Portrait from "./Portrait";
import { ObjectDrawing } from "./SitePlan";

// How long the portrait keeps shaking after a catch, in milliseconds.
const SQUIRM_MS = 1600;

export default function ConversationPhone(props: {
  api: PlayerApi;
  subjectId: string;
  onBack: () => void;
}) {
  const { api, subjectId } = props;
  const tracker = useRef(createChoiceTracker()).current;
  const [convo, setConvo] = useState<Conversation | null>(null);
  const [failed, setFailed] = useState(false);
  const [busy, setBusy] = useState(false);
  const [picking, setPicking] = useState(false);
  const [squirming, setSquirming] = useState(false);
  const alive = useRef(true);
  const newest = useRef<HTMLLIElement | null>(null);
  const seen = useRef(0);

  async function load(): Promise<void> {
    try {
      const fresh = await api.conversation(subjectId);
      if (alive.current) {
        setConvo(fresh);
        setFailed(false);
      }
    } catch {
      if (alive.current) setFailed(true);
    }
  }

  useEffect(() => {
    alive.current = true;
    void load();
    return () => {
      alive.current = false;
    };
  }, [api, subjectId]);

  // A new reply scrolls into view, so it is always the first thing seen.
  const count = convo ? convo.exchanges.length : 0;
  useEffect(() => {
    if (count > seen.current)
      newest.current?.scrollIntoView?.({ block: "nearest" });
    seen.current = count;
  }, [count]);

  async function ask(opportunityId: string): Promise<void> {
    const attempt = tracker.attempt(opportunityId);
    setBusy(true);
    setFailed(false);
    try {
      await api.choose(attempt.choiceId, attempt.opportunityId);
      tracker.answered();
      await load();
    } catch {
      if (alive.current) setFailed(true);
    } finally {
      if (alive.current) setBusy(false);
    }
  }

  async function show(conceptId: string): Promise<void> {
    setBusy(true);
    setFailed(false);
    try {
      const result = await api.showFinding(subjectId, conceptId);
      if (!alive.current) return;
      setPicking(false);
      if (result.caught) {
        setSquirming(true);
        setTimeout(() => {
          if (alive.current) setSquirming(false);
        }, SQUIRM_MS);
      }
      await load();
    } catch {
      if (alive.current) {
        setFailed(true);
        void load();
      }
    } finally {
      if (alive.current) setBusy(false);
    }
  }

  if (convo === null) {
    return (
      <section className="rd-talk">
        <button
          type="button"
          className="sh-button sh-button-quiet"
          onClick={props.onBack}
        >
          {copy.talk.back}
        </button>
        <p className="sh-line" role={failed ? "alert" : "status"}>
          {failed ? copy.talk.failed : copy.talk.loading}
        </p>
      </section>
    );
  }

  const name = convo.subjectName ?? convo.subjectLabel;
  const rattled = convo.exchanges.some((e) => e.kind === "show" && e.caught);
  // One bubble for each thing said, in order: what the player said or showed,
  // then the person's reply.
  const bubbles: Array<{
    key: string;
    who: "you" | "them";
    text: string;
    catch?: boolean;
    found?: Conversation["exchanges"][number]["found"];
    shown?: { drawing: string | null };
  }> = [];
  if (convo.greeting) {
    bubbles.push({ key: "greeting", who: "them", text: convo.greeting });
  }
  const shownDrawing = (label: string) =>
    convo.showOptions.find((o) => o.label === label)?.drawing ?? null;
  convo.exchanges.forEach((e, i) => {
    bubbles.push({
      key: `a${i}`,
      who: "you",
      text: e.kind === "show" ? copy.talk.youShowed(e.prompt) : e.prompt,
      shown:
        e.kind === "show" ? { drawing: shownDrawing(e.prompt) } : undefined,
    });
    bubbles.push({
      key: `r${i}`,
      who: "them",
      text: e.reply,
      catch: e.kind === "show" && e.caught === true,
      found: e.found,
    });
  });

  return (
    <section className="rd-talk">
      <button
        type="button"
        className="sh-button sh-button-quiet"
        onClick={props.onBack}
      >
        {copy.talk.back}
      </button>

      <header className="rd-talk-head">
        <Portrait
          seed={convo.subjectId}
          mood={rattled ? "rattled" : "neutral"}
          className={squirming ? "rd-portrait-squirm" : ""}
        />
        <h2 className="sh-heading rd-talk-name">{copy.talk.with(name)}</h2>
      </header>

      <ol className="rd-chat" aria-live="polite">
        {bubbles.map((b, i) => (
          <li
            key={b.key}
            ref={i === bubbles.length - 1 ? newest : undefined}
            className={`rd-bubble rd-bubble-${b.who}${
              b.catch ? " rd-bubble-catch" : ""
            }${i === bubbles.length - 1 && b.who === "them" ? " rd-bubble-new" : ""}`}
          >
            <span className="rd-bubble-who">
              {b.who === "you" ? copy.talk.you : name}
            </span>
            {b.shown && (
              <ObjectDrawing
                drawing={b.shown.drawing}
                className="rd-bubble-art"
              />
            )}
            <span className="rd-bubble-text">{b.text}</span>
            {b.catch && (
              <span className="rd-bubble-note">{copy.talk.caught}</span>
            )}
          </li>
        ))}
      </ol>

      {!convo.open && <p className="sh-line">{copy.talk.closed}</p>}

      {convo.open && !picking && (
        <>
          {convo.questions.length > 0 ? (
            <div className="rd-ask">
              <h3 className="rd-subject">{copy.talk.askHeading}</h3>
              <ul className="rd-items">
                {convo.questions.map((q) => (
                  <li key={q.opportunityId}>
                    <button
                      type="button"
                      className="rd-item"
                      disabled={busy}
                      onClick={() => void ask(q.opportunityId)}
                    >
                      <span className="rd-item-label">{q.label}</span>
                    </button>
                  </li>
                ))}
              </ul>
              <p className="sh-line">{copy.talk.askNote}</p>
            </div>
          ) : (
            <p className="sh-line">{copy.talk.noQuestions}</p>
          )}

          <div className="rd-show">
            <h3 className="rd-subject">{copy.talk.showHeading}</h3>
            {convo.canShow ? (
              <>
                <p className="sh-line">{copy.talk.showNote}</p>
                <button
                  type="button"
                  className="sh-button"
                  disabled={busy || convo.showOptions.length === 0}
                  onClick={() => setPicking(true)}
                >
                  {copy.talk.showButton}
                </button>
              </>
            ) : (
              <p className="sh-line">{copy.talk.showUsed}</p>
            )}
          </div>
        </>
      )}

      {convo.open && picking && (
        <div className="rd-show">
          <h3 className="rd-subject">{copy.talk.pickHeading}</h3>
          {convo.showOptions.length === 0 && (
            <p className="sh-line">{copy.talk.nothingToShow}</p>
          )}
          <ul className="rd-items">
            {convo.showOptions.map((option) => (
              <li key={option.conceptId}>
                <button
                  type="button"
                  className="rd-item rd-item-show"
                  disabled={busy}
                  onClick={() => void show(option.conceptId)}
                >
                  <ObjectDrawing
                    drawing={option.drawing}
                    className="rd-found-art"
                  />
                  <span className="rd-item-label">
                    {option.name ?? option.label}
                  </span>
                </button>
              </li>
            ))}
          </ul>
          <button
            type="button"
            className="sh-button sh-button-quiet"
            disabled={busy}
            onClick={() => setPicking(false)}
          >
            {copy.talk.cancel}
          </button>
        </div>
      )}

      {failed && (
        <p className="sh-error" role="alert">
          {copy.talk.failed}
        </p>
      )}
    </section>
  );
}
