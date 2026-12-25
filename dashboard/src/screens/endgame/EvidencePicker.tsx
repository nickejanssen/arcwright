// The finds on offer for one card of the report: the chosen one in full on top,
// then short names under plain headings. A tap opens a find's whole text where
// it sits, and only the button under that text chooses it.

import type { TheoryOption } from "../../api/endgame";
import { copy } from "../../shell/copy";
import type { FindGroup } from "./evidenceGroups";

export function ChosenFind({ option }: { option: TheoryOption }) {
  return (
    <div className="report-chosen">
      <p className="report-chosen-name">
        <span aria-hidden="true">✓ </span>
        {option.label}
      </p>
      <p>{option.text}</p>
    </div>
  );
}

export default function EvidencePicker({
  cardLabel,
  groups,
  picked,
  open,
  setOpen,
  onChoose,
}: {
  cardLabel: string;
  groups: readonly FindGroup[];
  picked: string | undefined;
  open: string | null;
  setOpen: (value: string | null) => void;
  onChoose: (value: string) => void;
}) {
  const chosen = groups
    .flatMap((group) => group.options)
    .find((option) => option.value === picked);
  return (
    <>
      {chosen && <ChosenFind option={chosen} />}
      {groups.map((group) => (
        <div className="report-group" data-find-group key={group.key}>
          {group.title && <h3 className="rd-subject">{group.title}</h3>}
          {group.options.map((option) => (
            <div className="report-find" key={option.value}>
              <button
                type="button"
                className="sh-button sh-button-quiet report-option"
                aria-label={`${cardLabel}: ${option.label}`}
                aria-current={option.value === picked ? "true" : undefined}
                aria-expanded={option.value === open}
                onClick={() =>
                  setOpen(option.value === open ? null : option.value)
                }
              >
                <span aria-hidden="true">
                  {option.value === picked ? "✓" : "○"}
                </span>
                <span>{option.label}</span>
              </button>
              {option.value === open && (
                <div className="report-preview">
                  <p>{option.text}</p>
                  {option.value !== picked && (
                    <button
                      type="button"
                      className="sh-button"
                      aria-label={`${copy.endgame.chooseFind} ${option.label}`}
                      onClick={(event) => {
                        // The button leaves with the text: keep the place.
                        event.currentTarget
                          .closest(".report-find")
                          ?.querySelector("button")
                          ?.focus({ preventScroll: true });
                        onChoose(option.value);
                        setOpen(null);
                      }}
                    >
                      {copy.endgame.chooseFind}
                    </button>
                  )}
                </div>
              )}
            </div>
          ))}
        </div>
      ))}
    </>
  );
}
