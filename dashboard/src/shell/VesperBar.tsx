interface VesperBarProps {
  name: string;
  role?: string;
  // Null while he has nothing to say. The caption stays in the page, so a
  // screen reader hears the next line arrive.
  line: string | null;
  // Without one the slot is drawn empty.
  portraitSrc?: string;
}

// The host's portrait and his one caption.
export default function VesperBar({
  name,
  role,
  line,
  portraitSrc,
}: VesperBarProps) {
  return (
    <div className="cf-vesper">
      <div className="cf-vesper-face">
        {portraitSrc && <img src={portraitSrc} alt="" />}
      </div>
      <div className="cf-vesper-box">
        <span className="cf-vesper-label">
          {role ? `${name} // ${role}` : name}
        </span>
        <p className="cf-vesper-line" aria-live="polite">
          {line}
        </p>
      </div>
    </div>
  );
}
