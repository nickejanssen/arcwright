interface SleuthTokenProps {
  count: number;
  kind: "price" | "prize" | "balance";
  label: string;
  size?: "s" | "m" | "l";
  disabled?: boolean;
}

// The game's currency. A price is a ringed coin, a prize a gold burst with a
// plus sign and a balance a squared tile, so the kind never rests on colour.
export default function SleuthToken({
  count,
  kind,
  label,
  size = "m",
  disabled = false,
}: SleuthTokenProps) {
  return (
    <span
      className={`cf-token cf-token-${kind} cf-token-${size}`}
      data-disabled={disabled || undefined}
    >
      <span className="cf-token-coin">
        {kind === "prize" ? `+${count}` : count}
      </span>
      <span className="cf-token-label">{label}</span>
    </span>
  );
}
