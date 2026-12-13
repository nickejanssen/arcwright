// The phone at the winner step: who won, why, and this player's own score. The
// room has just been told the same on the TV.

import type { SlotProps } from "../../shell/phaseScreens";
import PhoneRoundFrame from "../round/PhoneRoundFrame";
import EyesUpEndgame from "./EyesUpEndgame";
import WinnerCard from "./WinnerCard";

export default function WinnerPhone(props: SlotProps) {
  const { sessionId, getToken, seat, round } = props;
  const result = round.closing?.result;
  if (!result || result.winner_deferred) return <EyesUpEndgame {...props} />;
  return (
    <PhoneRoundFrame
      sessionId={sessionId}
      getToken={getToken}
      seat={seat}
      round={round}
      left={null}
      now={<WinnerCard round={round} me={seat?.participantId} />}
    />
  );
}
