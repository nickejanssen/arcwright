import { Face } from "../tv/Media";
interface VesperBarProps {
  name: string;
  role?: string;
  // Null while he has nothing to say. The caption stays in the page, so a
  // screen reader hears the next line arrive.
  line: string | null;
  // Without one the slot is drawn empty.
  portraitSrc?: string;
  mood?: string;
}

// Longer than this takes five lines on the TV, and his name makes way for it.
const LONG_LINE = 240;

// The host's portrait and his one caption.
export default function VesperBar({
  name,
  role,
  line,
  portraitSrc,
  mood,
}: VesperBarProps) {
  return (
    <div className="cf-vesper">
      <div className="cf-vesper-face">
        {portraitSrc &&
          (mood ? (
            line && <Face key={line} mood={mood} fallback={portraitSrc} />
          ) : (
            <img src={portraitSrc} alt="" />
          ))}
      </div>
      <div
        className="cf-vesper-box"
        data-long={(line?.length ?? 0) > LONG_LINE || undefined}
      >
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
