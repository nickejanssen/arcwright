// A person's portrait: the painted file when one has been dropped into a
// portrait slot (L1b), else a drawing made from their ID, so the same person
// looks the same on every phone and on the TV. It holds no words.

import { useEffect, useState } from "react";
import { usePicture } from "../../tv/Media";
import { take } from "../../tv/takes";
import Art from "../../art/Art";
import { portraitSlots, portraitSvg } from "../../art/portrait";
import type { Mood } from "../../art/portrait";
import { PORTRAIT_FOLDERS } from "../../tv/slots";

export function portraitPaths(seed: string, mood: Mood) {
  const paths: string[] = [];
  for (const which of mood === "rattled" ? ["rattled", "calm"] : ["calm"]) {
    const files = portraitSlots(
      seed,
      which === "rattled" ? "rattled" : "neutral",
      PORTRAIT_FOLDERS,
    );
    if (!files.length) return [];
    const local = take("H-01-" + seed + "-" + which);
    if (local) paths.push(local.url);
    for (const file of files)
      for (const ext of ["webp", "png", "jpg", "jpeg"])
        paths.push(file.slice(0, -4) + ext);
  }
  return paths;
}

export default function Portrait(props: {
  seed: string;
  mood?: Mood;
  className?: string;
}) {
  const mood = props.mood ?? "neutral";
  const painted = usePicture(portraitPaths(props.seed, mood));
  const [expired, expire] = useState<string | null>(null);
  const key = props.seed + ":" + painted;
  useEffect(() => {
    expire(null);
    const id = setTimeout(() => expire(key), 60000);
    return () => clearTimeout(id);
  }, [key]);
  if (expired === key) return null;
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
