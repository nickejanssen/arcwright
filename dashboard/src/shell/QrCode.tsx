// The join QR code, drawn in the page: nothing about the room is sent to
// another service, and it works without the internet. The encoder is Project
// Nayuki's (dashboard/third_party/README.md).

import { useMemo } from "react";
import { qrcodegen } from "../../third_party/qrcodegen/qrcodegen";

// The clear margin a scanner needs around the code, in modules.
const MARGIN = 4;

export function qrPath(text: string): { size: number; path: string } {
  const code = qrcodegen.QrCode.encodeText(text, qrcodegen.QrCode.Ecc.MEDIUM);
  const parts: string[] = [];
  for (let y = 0; y < code.size; y += 1) {
    for (let x = 0; x < code.size; x += 1) {
      if (code.getModule(x, y))
        parts.push(`M${x + MARGIN} ${y + MARGIN}h1v1h-1z`);
    }
  }
  return { size: code.size + MARGIN * 2, path: parts.join("") };
}

export default function QrCode({
  text,
  label,
}: {
  text: string;
  label: string;
}) {
  const { size, path } = useMemo(() => qrPath(text), [text]);
  return (
    <svg
      className="tv-qr"
      role="img"
      aria-label={label}
      viewBox={`0 0 ${size} ${size}`}
      shapeRendering="crispEdges"
      data-qr-text={text}
    >
      <rect className="tv-qr-paper" width={size} height={size} />
      <path className="tv-qr-ink" d={path} />
    </svg>
  );
}
