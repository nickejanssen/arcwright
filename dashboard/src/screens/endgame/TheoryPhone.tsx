import { useEffect, useMemo, useRef, useState } from "react";
import { theoryApi } from "../../api/endgame";
import type { TheoryForm } from "../../api/endgame";
import type { Holding } from "../../api/player";
import { usePlayerApi } from "../../api/usePlayerApi";
import { copy } from "../../shell/copy";
import type { SlotProps } from "../../shell/phaseScreens";
import LockedIn from "../../shell/LockedIn";
import BriefingPhone from "../briefing/BriefingPhone";
import { useStars } from "../notebook/stars";
import PhoneRoundFrame from "../round/PhoneRoundFrame";
import ReportCards from "./ReportCards";

export default function TheoryPhone(props: SlotProps) {
  // The rules come first; the report opens with its clock.
  if (props.round.briefing) return <BriefingPhone {...props} />;
  return <Report {...props} />;
}

function Report({ sessionId, getToken, seat, round }: SlotProps) {
  const api = useMemo(
    () =>
      theoryApi(sessionId, async () => {
        if (!getToken) throw new Error("No sign-in");
        return getToken();
      }),
    [sessionId, getToken],
  );
  const [form, setForm] = useState<TheoryForm | null>(null);
  const [busy, setBusy] = useState(false);
  const [failed, setFailed] = useState(false);
  const [confirm, setConfirm] = useState(false);
  const [attempt, setAttempt] = useState(0);
  const requestVersion = useRef(0);
  const player = usePlayerApi(sessionId, getToken);
  const [finds, setFinds] = useState<Holding[] | null>(null);
  const [starred] = useStars(sessionId, seat?.participantId);
  const seatLocked = Boolean(
    round.players.find((player) => player.participantId === seat?.participantId)
      ?.locked,
  );

  useEffect(() => {
    let active = true;
    const version = ++requestVersion.current;
    api
      .read()
      .then((value) => {
        if (active && requestVersion.current === version) {
          setForm(value);
          setFailed(false);
        }
      })
      .catch(() => {
        if (active && requestVersion.current === version) setFailed(true);
      });
    return () => {
      active = false;
    };
  }, [api, round.phaseEntry, seatLocked, attempt]);

  // Where each find came from, for the headings. Without it they are all still
  // offered, in one list.
  useEffect(() => {
    let active = true;
    player
      .holdings()
      .then((list) => {
        if (active) setFinds(list);
      })
      .catch(() => {});
    return () => {
      active = false;
    };
  }, [player, round.phaseEntry, attempt]);

  async function save(answers: Record<string, string>, proof: string | null) {
    setBusy(true);
    setFailed(false);
    setConfirm(false);
    const version = ++requestVersion.current;
    try {
      const theory = await api.save(answers, proof);
      if (requestVersion.current === version)
        setForm((current) => (current ? { ...current, theory } : current));
    } catch {
      if (requestVersion.current === version) setFailed(true);
    } finally {
      setBusy(false);
    }
  }
  async function lock() {
    setBusy(true);
    setFailed(false);
    const version = ++requestVersion.current;
    try {
      const theory = await api.lock(
        form?.four_card_report ? form.phase_entry : undefined,
      );
      if (requestVersion.current === version)
        setForm((current) => (current ? { ...current, theory } : current));
      if (requestVersion.current === version) setConfirm(false);
    } catch {
      if (requestVersion.current === version) {
        setFailed(true);
        // The report's sheet would hide the reason under a long list.
        if (form?.four_card_report) setConfirm(false);
      }
    } finally {
      setBusy(false);
    }
  }

  const locked =
    seatLocked ||
    form?.theory.state === "locked" ||
    !form?.open ||
    round.status !== "running";
  const complete = Boolean(
    form && form.slots.every((slot) => form.theory.answers[slot.slot_id]),
  );
  const problem = failed && (
    <>
      <p role="alert">{copy.round.failed}</p>
      <button
        type="button"
        className="sh-button"
        onClick={() => setAttempt((n) => n + 1)}
      >
        {copy.endgame.retry}
      </button>
    </>
  );
  const content = form?.four_card_report ? (
    <ReportCards
      {...{ form, locked, busy, confirm, setConfirm, save, lock }}
      {...{ finds, starred, problem }}
      waitingFor={round.players
        .filter(
          (player) =>
            player.participantId !== seat?.participantId && !player.locked,
        )
        .map((player) => player.name ?? copy.unnamedPlayer)}
    />
  ) : (
    form && (
      <section className="endgame-theory">
        <h1 className="sh-title">{copy.endgame.yourTheory}</h1>
        {form.theory.state === "locked" && <LockedIn />}
        {form.theory.state === "no_theory" && <p>{copy.endgame.noTheory}</p>}
        <div>
          {(form.account.length
            ? form.account
            : form.slots.map((slot) => ({ text: "", slot_id: slot.slot_id }))
          ).map((part, i) => {
            if (part.slot_id === null) {
              // Each blank sits on its own line, so the full stop that closed
              // the line above is not drawn at the start of this one.
              const text = part.text.replace(/^[\s.,;:]+/, "");
              return text ? <span key={i}>{text}</span> : null;
            }
            const slot = form.slots.find(
              (item) => item.slot_id === part.slot_id,
            );
            if (!slot) return null;
            return (
              <label key={i}>
                {slot.label}{" "}
                <select
                  aria-label={slot.label}
                  value={form.theory.answers[slot.slot_id] ?? ""}
                  disabled={locked || busy}
                  onChange={(event) =>
                    void save(
                      {
                        ...form.theory.answers,
                        [slot.slot_id]: event.target.value,
                      },
                      form.theory.proof,
                    )
                  }
                >
                  <option value="">{copy.endgame.choose}</option>
                  {slot.options.map((option) => (
                    <option key={option.value} value={option.value}>
                      {option.label}
                    </option>
                  ))}
                </select>
              </label>
            );
          })}
        </div>
        <label>
          {copy.endgame.proof}{" "}
          <select
            aria-label={copy.endgame.proof}
            value={form.theory.proof ?? ""}
            disabled={locked || busy}
            onChange={(event) =>
              void save(form.theory.answers, event.target.value || null)
            }
          >
            <option value="">{copy.endgame.choose}</option>
            {form.proof_options.map((option) => (
              <option key={option.value} value={option.value}>
                {option.label}
              </option>
            ))}
          </select>
        </label>
        {!locked && (
          <>
            <p>{copy.endgame.saved}</p>
            {confirm ? (
              <div role="dialog" aria-label={copy.endgame.confirmLock}>
                <p>{copy.endgame.confirmLock}</p>
                <button
                  type="button"
                  className="sh-button"
                  disabled={busy}
                  onClick={() => void lock()}
                >
                  {copy.endgame.lock}
                </button>
                <button
                  type="button"
                  className="sh-button"
                  disabled={busy}
                  onClick={() => setConfirm(false)}
                >
                  {copy.round.notNow}
                </button>
              </div>
            ) : (
              <button
                type="button"
                className="sh-button"
                disabled={!complete || busy}
                onClick={() => setConfirm(true)}
              >
                {copy.endgame.lock}
              </button>
            )}
          </>
        )}
      </section>
    )
  );
  return (
    <PhoneRoundFrame
      sessionId={sessionId}
      getToken={getToken}
      seat={seat}
      round={round}
      left={null}
      now={
        <>
          {content}
          {/* The report draws its own, beside its button. */}
          {!form?.four_card_report && problem}
        </>
      }
    />
  );
}
