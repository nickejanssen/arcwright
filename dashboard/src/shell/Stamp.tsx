interface StampProps {
  label: string;
  tone?: "danger" | "gold" | "ink";
  size?: "s" | "m" | "l";
  // The stamp comes down on the page. Reduced motion shows it already down.
  animate?: boolean;
}

export default function Stamp({
  label,
  tone = "danger",
  size = "m",
  animate = false,
}: StampProps) {
  return (
    <span
      className={`cf-stamp cf-stamp-${tone} cf-stamp-${size}${animate ? " cf-stamp-landing" : ""}`}
    >
      {label}
    </span>
  );
}
