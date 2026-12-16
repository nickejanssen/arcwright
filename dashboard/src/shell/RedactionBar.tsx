import type { ReactNode } from "react";

interface RedactionBarProps {
  // Read out in place of the bar.
  label: string;
  width?: "s" | "m" | "l";
  // Defaults to redacted while there is nothing to show. Pass true to keep
  // contents off the page: they are not rendered at all, so they cannot be
  // read from the markup.
  redacted?: boolean;
  children?: ReactNode;
}

export default function RedactionBar({
  label,
  width = "m",
  redacted,
  children,
}: RedactionBarProps) {
  const empty = children === null || children === undefined;
  if (redacted ?? empty) {
    return (
      <span
        role="img"
        aria-label={label}
        className={`cf-redacted cf-redacted-${width}`}
      />
    );
  }
  return <span className="cf-revealed">{children}</span>;
}
