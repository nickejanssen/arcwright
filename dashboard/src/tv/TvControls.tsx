// The TV's two setup buttons. Neither touches the game: the TV holds no
// sign-in (spec 0095 decision 6). The sound button says whether sound is on,
// and the choice is kept for the next time the page loads.

import { useEffect, useRef, useState } from "react";
import { copy } from "../shell/copy";
import { setSound, soundIsOn } from "./sfx";

const STORAGE_KEY = "arcwright:tv-sound";

type Choice = "on" | "off" | null;

function storedChoice(): Choice {
  try {
    const saved = window.localStorage.getItem(STORAGE_KEY);
    return saved === "on" || saved === "off" ? saved : null;
  } catch {
    return null;
  }
}

function keep(choice: Choice): void {
  try {
    if (choice) window.localStorage.setItem(STORAGE_KEY, choice);
  } catch {
    // The choice then lasts only until the page is reloaded.
  }
}

export default function TvControls({ lobby = false }: { lobby?: boolean }) {
  const [on, setOn] = useState(soundIsOn);
  const [choice, setChoice] = useState<Choice>(storedChoice);
  const soundButton = useRef<HTMLButtonElement>(null);

  // A browser plays nothing after a reload until someone has tapped, so a
  // remembered "on" starts with the first tap or key press on the page. The
  // sound button answers for itself.
  const waiting = choice === "on" && !on;
  useEffect(() => {
    if (!waiting) return;
    function start(event: Event) {
      if (soundButton.current?.contains(event.target as Node)) return;
      setOn(setSound(true));
    }
    document.addEventListener("click", start);
    document.addEventListener("keydown", start);
    return () => {
      document.removeEventListener("click", start);
      document.removeEventListener("keydown", start);
    };
  }, [waiting]);

  function choose(wanted: boolean) {
    const next = wanted ? "on" : "off";
    keep(next);
    setChoice(next);
    setOn(setSound(wanted));
  }

  return (
    <div className="tv-buttons">
      {lobby && choice === null && !on && (
        <div className="tv-sound-ask">
          <p className="tv-sound-ask-text">{copy.tv.soundAsk}</p>
          <button
            type="button"
            className="tv-button"
            onClick={() => choose(true)}
          >
            {copy.tv.soundAskYes}
          </button>
          <button
            type="button"
            className="tv-button"
            onClick={() => choose(false)}
          >
            {copy.tv.soundAskNo}
          </button>
        </div>
      )}
      <button
        ref={soundButton}
        type="button"
        className="tv-button"
        aria-pressed={on}
        onClick={() => choose(!on)}
      >
        {on
          ? copy.tv.soundIsOn
          : waiting
            ? copy.tv.soundTapToTurnOn
            : copy.tv.soundIsOff}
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
