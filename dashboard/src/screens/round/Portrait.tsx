// A person's portrait: the painted file when one has been dropped into a
// portrait slot (L1b), else a drawing made from their ID, so the same person
// looks the same on every phone and on the TV. It holds no words.

import { useEffect, useState } from "react";
import Art from "../../art/Art";
import { portraitSlots, portraitSvg } from "../../art/portrait";
import type { Mood } from "../../art/portrait";
import { PORTRAIT_FOLDERS } from "../../tv/slots";

// The first of these addresses that loads as a picture, or null.
function usePainted(addresses: string[]): string | null {
  const key = addresses.join("\n");
  const [found, setFound] = useState<{ key: string; src: string } | null>(null);
  useEffect(() => {
    if (!key || typeof window.Image === "undefined") return;
    let current = true;
    const tried = key.split("\n");
    const attempt = (at: number) => {
      if (at >= tried.length) return;
      const probe = new window.Image();
      probe.onload = () => {
        if (current) setFound({ key, src: tried[at] });
      };
      probe.onerror = () => {
        if (current) attempt(at + 1);
      };
      probe.src = tried[at];
    };
    attempt(0);
    return () => {
      current = false;
    };
  }, [key]);
  return found?.key === key ? found.src : null;
}

export default function Portrait(props: {
  seed: string;
  mood?: Mood;
  className?: string;
}) {
  const mood = props.mood ?? "neutral";
  const painted = usePainted(portraitSlots(props.seed, mood, PORTRAIT_FOLDERS));
  const className = `rd-portrait${props.className ? ` ${props.className}` : ""}`;
  return painted ? (
    <img
      className={className}
      src={painted}
      alt=""
      style={{ objectFit: "cover" }}
    />
  ) : (
    <Art svg={portraitSvg(props.seed, mood)} className={className} />
  );
}
