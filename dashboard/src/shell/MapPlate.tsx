import type { CSSProperties, ReactNode } from "react";

interface MapPlateProps {
  title: string;
  legend?: ReactNode;
  // Width divided by height of the map itself. Held at every screen width.
  aspect: number;
  children?: ReactNode;
}

// The frame the one map sits in. What is drawn inside belongs to the caller.
export default function MapPlate({
  title,
  legend,
  aspect,
  children,
}: MapPlateProps) {
  return (
    <figure className="cf-map">
      <figcaption className="cf-map-head">
        <span className="cf-map-title">{title}</span>
        {legend && <div className="cf-map-legend">{legend}</div>}
      </figcaption>
      <div
        className="cf-map-frame"
        style={{ "--cf-aspect": String(aspect) } as CSSProperties}
      >
        {children}
      </div>
    </figure>
  );
}
