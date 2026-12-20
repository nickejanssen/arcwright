import { useState } from "react";
import type { TheoryForm } from "../../api/endgame";
import { copy } from "../../shell/copy";

export default function ReportCards({
  form,
  locked,
  busy,
  confirm,
  setConfirm,
  save,
  lock,
  waitingFor = [],
}: {
  form: TheoryForm;
  locked: boolean;
  busy: boolean;
  confirm: boolean;
  setConfirm: (confirm: boolean) => void;
  save: (
    answers: Record<string, string>,
    proof: string | null,
  ) => Promise<void>;
  lock: () => Promise<void>;
  waitingFor?: readonly string[];
}) {
  const [active, setActive] = useState(0);
  const [preview, setPreview] = useState<string | null>(null);
  const { answers, state } = form.theory;
  const complete = form.slots.every((slot) => answers[slot.slot_id]);
  return (
    <section className="report">
      <h1 className="sh-title">{copy.endgame.yourTheory}</h1>
      {state === "locked" && (
        <div role="status">
          <p className="report-filed">✓ {copy.endgame.filed}</p>
          <p>
            {waitingFor.length
              ? copy.waitingFor(waitingFor)
              : copy.endgame.filedEyesUp}
          </p>
        </div>
      )}
      {state === "no_theory" && <p>{copy.endgame.noTheory}</p>}
      <nav className="report-index" aria-label={copy.endgame.reportCards}>
        {form.slots.map((slot, i) => {
          const answer = slot.options.find(
            (option) => option.value === answers[slot.slot_id],
          );
          return (
            <button
              type="button"
              key={slot.slot_id}
              className="sh-button sh-button-quiet report-card-tab"
              aria-expanded={i === active}
              aria-controls={`report-card-${i}`}
              onClick={() => {
                setActive(i);
                setPreview(null);
              }}
            >
              <span>{slot.label}</span>
              <small>{answer?.label ?? copy.endgame.cardEmpty}</small>
            </button>
          );
        })}
      </nav>
      {form.slots.map((slot, i) => {
        const picked = slot.options.find(
          (option) => option.value === answers[slot.slot_id],
        );
        return (
          <fieldset
            className="report-card"
            id={`report-card-${i}`}
            key={slot.slot_id}
            data-report-options
            hidden={i !== active}
            disabled={locked || busy}
          >
            <legend>{slot.label}</legend>
            {slot.options.length === 0 && <p>{copy.endgame.noEvidence}</p>}
            {slot.options.map((option) => (
              <button
                type="button"
                key={option.value}
                className="sh-button sh-button-quiet report-option"
                aria-label={`${slot.label}: ${option.label}`}
                aria-pressed={option.value === picked?.value}
                aria-expanded={
                  option.text ? option.value === preview : undefined
                }
                onClick={() =>
                  option.text
                    ? setPreview(option.value)
                    : void save(
                        { ...answers, [slot.slot_id]: option.value },
                        null,
                      )
                }
              >
                <span aria-hidden="true">
                  {option.value === picked?.value ? "✓" : "○"}
                </span>
                <span>{option.label}</span>
              </button>
            ))}
            {slot.options
              .filter((option) => option.value === preview && option.text)
              .map((option) => (
                <div key={option.value} className="report-preview">
                  <p>{option.text}</p>
                  <button
                    type="button"
                    className="sh-button"
                    onClick={() => {
                      void save(
                        { ...answers, [slot.slot_id]: option.value },
                        null,
                      );
                      setPreview(null);
                    }}
                  >
                    Choose {option.label}
                  </button>
                </div>
              ))}
          </fieldset>
        );
      })}
      {!locked &&
        (confirm ? (
          <div
            className="report-actions report-actions-sticky"
            role="dialog"
            aria-label={copy.endgame.confirmFile}
          >
            <p>{copy.endgame.confirmFile}</p>
            <button
              type="button"
              className="sh-button"
              disabled={busy}
              onClick={() => void lock()}
            >
              {copy.endgame.sealReport}
            </button>
            <button
              type="button"
              className="sh-button sh-button-quiet"
              disabled={busy}
              onClick={() => setConfirm(false)}
            >
              {copy.round.notNow}
            </button>
          </div>
        ) : (
          <div className="report-actions report-actions-sticky">
            <button
              type="button"
              className="sh-button"
              disabled={!complete || busy}
              onClick={() => setConfirm(true)}
            >
              {copy.endgame.fileReport}
            </button>
          </div>
        ))}
    </section>
  );
}
