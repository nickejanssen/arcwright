import { useEffect, useId, useRef } from "react";
import type { ReactNode } from "react";

export interface SheetAction {
  label: string;
  onPress: () => void;
  quiet?: boolean;
  disabled?: boolean;
}

interface SheetProps {
  text: string;
  title?: string;
  actions: SheetAction[];
  onDismiss?: () => void;
  children?: ReactNode;
}

// A confirmation on its own surface, up from the bottom of the phone. Focus
// moves in when it opens and goes back when it closes; Escape dismisses it
// unless every action is waiting on something.
export default function Sheet({
  text,
  title,
  actions,
  onDismiss,
  children,
}: SheetProps) {
  const id = useId();
  const dialog = useRef<HTMLDivElement>(null);
  const dismiss = useRef<(() => void) | undefined>(undefined);
  const busy = actions.length > 0 && actions.every((a) => a.disabled);
  dismiss.current = busy ? undefined : onDismiss;

  useEffect(() => {
    const before = document.activeElement as HTMLElement | null;
    dialog.current?.focus();
    const onKey = (event: KeyboardEvent) => {
      if (event.key === "Escape") dismiss.current?.();
    };
    document.addEventListener("keydown", onKey);
    return () => {
      document.removeEventListener("keydown", onKey);
      if (before?.isConnected) before.focus();
    };
  }, []);

  return (
    <div className="cf-scrim">
      <div
        ref={dialog}
        className="cf-sheet"
        role="alertdialog"
        aria-modal="true"
        aria-labelledby={title ? `${id}-title` : `${id}-text`}
        aria-describedby={title ? `${id}-text` : undefined}
        tabIndex={-1}
      >
        <div className="cf-sheet-body">
          {title && (
            <h2 id={`${id}-title`} className="cf-sheet-title">
              {title}
            </h2>
          )}
          <p id={`${id}-text`} className="cf-sheet-text">
            {text}
          </p>
          {children}
        </div>
        <div className="cf-sheet-actions">
          {actions.map((action) => (
            <button
              key={action.label}
              type="button"
              className={`cf-button${action.quiet ? " cf-button-quiet" : ""}`}
              disabled={action.disabled}
              onClick={action.onPress}
            >
              {action.label}
            </button>
          ))}
        </div>
      </div>
    </div>
  );
}
