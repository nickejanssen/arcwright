import { useState } from "react";
import type { ReactNode } from "react";
import type { TheoryForm } from "../../api/endgame";
import type { Holding } from "../../api/player";
import { copy } from "../../shell/copy";
import { groupFinds } from "./evidenceGroups";
import EvidencePicker, { ChosenFind } from "./EvidencePicker";

export default function ReportCards({
  form,
  locked,
  busy,
  confirm,
  setConfirm,
  save,
  lock,
  waitingFor = [],
  finds = null,
  starred = new Set<string>(),
  problem,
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
  // The player's own notebook, to group the finds; null until it is read.
  finds?: readonly Holding[] | null;
  starred?: ReadonlySet<string>;
  // A refused or failed request, shown beside the button that made it.
  problem?: ReactNode;
}) {
  const [active, setActive] = useState(0);
  const [preview, setPreview] = useState<string | null>(null);
  const { answers, state } = form.theory;
  const complete = form.slots.every((slot) => answers[slot.slot_id]);
  // The finds chosen so far, to be read once more before the seal.
  const chosenFinds = form.slots.flatMap((slot) =>
    slot.options.filter(
      (option) => option.text && option.value === answers[slot.slot_id],
    ),
  );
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
            {slot.options.some((option) => option.text) ? (
              <EvidencePicker
                cardLabel={slot.label}
                groups={groupFinds(slot.options, finds, starred)}
                picked={answers[slot.slot_id]}
                open={preview}
                setOpen={setPreview}
                onChoose={(value) =>
                  void save({ ...answers, [slot.slot_id]: value }, null)
                }
              />
            ) : (
              slot.options.map((option) => (
                <button
                  type="button"
                  key={option.value}
                  className="sh-button sh-button-quiet report-option"
                  aria-label={`${slot.label}: ${option.label}`}
                  aria-pressed={option.value === picked?.value}
                  onClick={() =>
                    void save(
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
              ))
            )}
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
            {/* The words scroll; the two buttons under them never do. */}
            <div className="report-seal-read">
              <p>{copy.endgame.confirmFile}</p>
              {chosenFinds.map((option) => (
                <ChosenFind key={option.value} option={option} />
              ))}
            </div>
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
            {problem}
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
      {locked && problem}
    </section>
  );
}
