// The pop-up that explains a part of the phone the first time it appears in a
// game (AW-410). One idea each, one at a time, closed with one tap. It sits at
// the foot of the screen and blocks nothing behind it.

import { useState } from "react";
import { copy } from "./copy";
import { markSeen, readSeen } from "./helpSeen";
import type { HelpTopic } from "./helpSeen";

export default function FirstUseHelp(props: {
  gameKey: string;
  // The parts on screen now, in the order they should be explained.
  topics: readonly HelpTopic[];
}) {
  const [seen, setSeen] = useState(() => readSeen(props.gameKey));
  const topic = props.topics.find((t) => !seen.has(t));
  if (!topic) return null;
  const words = copy.help[topic];
  return (
    <aside className="rd-help" role="dialog" aria-label={words.title}>
      <h2 className="rd-help-title">{words.title}</h2>
      <p>{words.text}</p>
      <button
        type="button"
        className="sh-button sh-button-small"
        onClick={() => setSeen(markSeen(props.gameKey, topic))}
      >
        {copy.help.dismiss}
      </button>
    </aside>
  );
}
