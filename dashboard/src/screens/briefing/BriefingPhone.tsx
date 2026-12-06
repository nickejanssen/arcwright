// The phone while the rules are read: the card and "Got it". The timer starts
// when every player has tapped it, or the host starts it.

import { usePlayerApi } from "../../api/usePlayerApi";
import { copy } from "../../shell/copy";
import type { SlotProps } from "../../shell/phaseScreens";
import PhoneRoundFrame, { ReadyControl } from "../round/PhoneRoundFrame";
import { useBriefingCard } from "./cards";
import type { LoadBriefing } from "./cards";

export default function BriefingPhone(
  props: SlotProps & { load?: LoadBriefing },
) {
  const { sessionId, round, seat, getToken } = props;
  const api = usePlayerApi(sessionId, getToken);
  const card = useBriefingCard(round.briefing, props.load);
  const whole = typeof card === "object" ? card : null;
  const eligible = round.eligibleToPlay ?? [];
  const watching =
    eligible.length > 0 && !eligible.includes(seat?.participantId ?? "");

  return (
    <PhoneRoundFrame
      sessionId={sessionId}
      getToken={getToken}
      seat={seat}
      round={round}
      left={null}
      showClock={false}
      now={
        <>
          <section className="rd-card">
            <h1 className="sh-title">
              {whole?.title ?? copy.briefing.howItWorks}
            </h1>
            {watching ? (
              <p>{copy.endgame.duelWatching}</p>
            ) : whole ? (
              <ul className="rd-rules">
                {whole.rules.map((rule) => (
                  <li key={rule}>{rule}</li>
                ))}
              </ul>
            ) : (
              <p>
                {card === "missing"
                  ? copy.briefing.missing
                  : copy.briefing.loading}
              </p>
            )}
          </section>
          {!watching && (
            <ReadyControl
              api={api}
              round={round}
              seat={seat}
              label={copy.briefing.gotIt}
              done={copy.briefing.done}
            />
          )}
        </>
      }
    />
  );
}
