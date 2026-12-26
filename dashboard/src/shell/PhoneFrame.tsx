import { useEffect, useState } from "react";
import type { ReactNode } from "react";
import { copy } from "./copy";
import SettingsPanel from "./SettingsPanel";
import type { Settings } from "./settings";
import StartMenu from "./StartMenu";
import type { StartMenuInfo } from "./StartMenu";

interface PhoneFrameProps {
  children: ReactNode;
  // Null where there is no seat yet, so no Menu button is drawn.
  menu: StartMenuInfo | null;
  settings: Settings;
  onSettingsChange: (next: Settings) => void;
  roomCode: string | null;
  joinUrl: string | null;
}

type Open = "none" | "menu" | "settings";

// Every phone screen sits in this frame: the screen, and the Menu button that
// opens the Start menu (spec 0095 Q1, D-133). Pause sits beside it, one tap
// away for every player, and Resume fills the paused screen.
export default function PhoneFrame(props: PhoneFrameProps) {
  const [wanted, setOpen] = useState<Open>("none");
  // With no menu (the game is gone) nothing stays open, so the screen and its
  // way back are shown.
  const open: Open = props.menu ? wanted : "none";
  const [busy, setBusy] = useState(false);
  const [failed, setFailed] = useState(false);
  const status = props.menu?.sessionStatus;
  const paused = status === "paused";

  // Someone else's tap may have got there first: the room's answer wins.
  useEffect(() => {
    setBusy(false);
    setFailed(false);
  }, [status]);

  async function run(action: () => Promise<void>) {
    setBusy(true);
    setFailed(false);
    try {
      await action();
    } catch {
      setFailed(true);
    }
    setBusy(false);
  }

  return (
    <div className="sh-phone">
      <header className="sh-phone-bar">
        <span className="sh-brand">{copy.brand}</span>
        {props.menu && open === "none" && (
          <div className="sh-phone-tools">
            {status === "active" && (
              <button
                type="button"
                className="sh-button sh-icon-button"
                aria-label={copy.menu.pause}
                disabled={busy}
                onClick={() => void run(props.menu!.controls.pause)}
              >
                <svg viewBox="0 0 24 24" aria-hidden="true">
                  <path d="M8 5v14M16 5v14" />
                </svg>
              </button>
            )}
            <button
              type="button"
              className="sh-button sh-icon-button"
              aria-label={copy.menu.button}
              onClick={() => setOpen("menu")}
            >
              <svg viewBox="0 0 24 24" aria-hidden="true">
                <path d="M4 6h16M4 12h16M4 18h16" />
              </svg>
            </button>
          </div>
        )}
      </header>

      {open === "none" && (
        <main className="sh-phone-body">
          {failed && (
            <p role="alert" className="sh-line">
              {copy.menu.failed}
            </p>
          )}
          {props.children}
          {paused && props.menu && (
            <button
              type="button"
              className="sh-button"
              disabled={busy}
              onClick={() => void run(props.menu!.controls.resume)}
            >
              {copy.menu.resume}
            </button>
          )}
        </main>
      )}

      {open === "menu" && props.menu && (
        <StartMenu
          {...props.menu}
          onOpenSettings={() => setOpen("settings")}
          onClose={() => setOpen("none")}
        />
      )}
      {open === "settings" && (
        <SettingsPanel
          settings={props.settings}
          onChange={props.onSettingsChange}
          roomCode={props.roomCode}
          joinUrl={props.joinUrl}
          onBack={() => setOpen("menu")}
        />
      )}
    </div>
  );
}
