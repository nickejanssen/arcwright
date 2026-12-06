// A person's portrait, drawn from their ID so the same person looks the same on
// every phone and on the TV. It holds no words.

import Art from "../../art/Art";
import { portraitSvg } from "../../art/portrait";
import type { Mood } from "../../art/portrait";

export default function Portrait(props: {
  seed: string;
  mood?: Mood;
  className?: string;
}) {
  return (
    <Art
      svg={portraitSvg(props.seed, props.mood ?? "neutral")}
      className={`rd-portrait${props.className ? ` ${props.className}` : ""}`}
    />
  );
}
