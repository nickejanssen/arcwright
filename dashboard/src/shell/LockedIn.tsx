// The one look for "your answer is in": a gold tick and the words, never a
// greyed or struck-out control (AW-399).

import { copy } from "./copy";

export default function LockedIn({ detail }: { detail?: string }) {
  return (
    <p className="locked-in" role="status">
      <span aria-hidden="true" className="locked-tick">
        ✓
      </span>{" "}
      <strong>{copy.lockedIn}</strong>
      {detail && (
        <>
          {" "}
          <span className="locked-detail">{detail}</span>
        </>
      )}
    </p>
  );
}
