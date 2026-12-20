import Stamp from "../../shell/Stamp";
import type { RoundState } from "../../api/round";
import { useState } from "react";
import { awardsOf } from "./awards";
import { caseStamp } from "./outcome";

const lines = {
  investigations_used: "You spent the most. Accounts noticed.",
  subjects_looked_into: "You covered the ground. Thoroughly.",
  investigations_left: "You kept something in reserve. Sensible.",
} as const;

export function cardDetails(
  round: RoundState,
  participantId: string,
  sessionId: string,
) {
  const result = round.closing?.result;
  if (!result || result.winner_deferred || result.solution_sealed === undefined)
    return null;
  const sealed = result.solution_sealed;
  const player = result.players.find(
    (entry) => entry.participant_id === participantId,
  );
  const award = awardsOf(round).find((entry) =>
    entry.participants.includes(participantId),
  );
  return {
    reference: sessionId.replace(/-/g, "").slice(0, 12).toUpperCase(),
    status: caseStamp(result),
    award: award?.title ?? "Agent",
    score:
      !sealed && player?.correct_count != null && result.report_size != null
        ? `${player.correct_count} of ${result.report_size}`
        : null,
    line: award ? lines[award.kind] : "You stayed on the case. Noted.",
  };
}

export default function CaseFileCard({
  round,
  participantId,
  sessionId,
}: {
  round: RoundState;
  participantId: string;
  sessionId: string;
}) {
  const [failed, setFailed] = useState(false);
  const card = cardDetails(round, participantId, sessionId);
  if (!card) return null;

  function save() {
    if (!card) return;
    setFailed(false);
    const canvas = document.createElement("canvas");
    canvas.width = 720;
    canvas.height = 1000;
    const ctx = canvas.getContext("2d");
    if (!ctx) {
      setFailed(true);
      return;
    }
    const tokens = getComputedStyle(document.documentElement);
    ctx.fillStyle = tokens.getPropertyValue("--paper").trim();
    ctx.fillRect(0, 0, canvas.width, canvas.height);
    ctx.strokeStyle = tokens.getPropertyValue("--brown").trim();
    ctx.lineWidth = 4;
    ctx.strokeRect(32, 32, 656, 936);
    ctx.fillStyle = tokens.getPropertyValue("--paper-ink").trim();
    ctx.textAlign = "center";
    ctx.font = "bold 44px Cinzel, Georgia, serif";
    ctx.fillText("CASE FILE", 360, 150, 620);
    ctx.font = "28px DM Sans, sans-serif";
    ctx.fillText(`SESSION REF ${card.reference}`, 360, 210, 620);
    ctx.font = "bold 46px Cinzel, Georgia, serif";
    ctx.fillText(card.status, 360, 390, 620);
    ctx.font = "32px DM Sans, sans-serif";
    ctx.fillText(card.award, 360, 545, 600);
    if (card.score) ctx.fillText(card.score, 360, 620, 600);
    ctx.font = "bold 24px Cinzel, Georgia, serif";
    ctx.fillText("VESPER", 360, 730, 600);
    ctx.font = "italic 38px Cormorant Garamond, Georgia, serif";
    ctx.fillText(card.line, 360, 790, 600);
    canvas.toBlob((blob) => {
      if (!blob) {
        setFailed(true);
        return;
      }
      const url = URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = url;
      link.download = "case-file.png";
      link.click();
      setTimeout(() => URL.revokeObjectURL(url), 1000);
    }, "image/png");
  }

  return (
    <section
      className="cf-folder cf-folder-manila"
      aria-label="Your case-file card"
    >
      <h2 className="cf-folder-tab">Your case file</h2>
      <div className="cf-folder-body">
        <p>Session ref {card.reference}</p>
        <Stamp label={card.status} />
        <p>{card.award}</p>
        {card.score && <p>{card.score}</p>}
        <p>Vesper: {card.line}</p>
        <button className="sh-button" type="button" onClick={save}>
          Save card
        </button>
        {failed && (
          <p role="alert">Could not save the card. Please try again.</p>
        )}
      </div>
    </section>
  );
}
