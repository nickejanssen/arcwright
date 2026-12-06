// The TV's two setup buttons. Neither touches the game: the TV holds no
// sign-in (spec 0095 decision 6).

import { useState } from "react";
import { copy } from "../shell/copy";
import { setSound, soundIsOn } from "./sfx";

export default function TvControls() {
  const [on, setOn] = useState(soundIsOn);
  return (
    <div className="tv-buttons">
      <button
        type="button"
        className="tv-button"
        aria-pressed={on}
        onClick={() => setOn(setSound(!on))}
      >
        {on ? copy.tv.soundOff : copy.tv.soundOn}
      </button>
      <button
        type="button"
        className="tv-button"
        onClick={() => {
          void document.documentElement.requestFullscreen?.().catch(() => {});
        }}
      >
        {copy.tv.fullScreen}
      </button>
    </div>
  );
}
