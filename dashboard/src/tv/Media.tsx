import { useEffect, useState } from "react";
import type { ReactNode } from "react";
import { prefersReducedMotion } from "../mini-game-kit/dom";
import { take, pictures } from "./takes";

export function usePicture(paths: string[]) {
  const key = paths.join("\n");
  const [found, set] = useState<{ key: string; url: string } | null>(null);
  useEffect(() => {
    if (!key || !window.Image) return;
    const queue = key.split("\n");
    let active = true;
    function next() {
      const url = queue.shift();
      if (!active || !url) return;
      const img = new window.Image();
      img.onload = () => {
        if (active) set({ key, url });
      };
      img.onerror = next;
      img.src = url;
    }
    next();
    return () => {
      active = false;
    };
  }, [key]);
  return found?.key === key ? found.url : null;
}

export function Video({ src, loop = false }: { src: string; loop?: boolean }) {
  const [ready, setReady] = useState(false);
  const [failed, fail] = useState(false);
  const [reduced, reduce] = useState(
    () => typeof window === "undefined" || prefersReducedMotion(window),
  );
  useEffect(() => {
    const query = window.matchMedia?.("(prefers-reduced-motion: reduce)");
    const change = () => {
      reduce(prefersReducedMotion(window));
      setReady(false);
    };
    query?.addEventListener?.("change", change);
    return () => query?.removeEventListener?.("change", change);
  }, []);
  if (failed || reduced) return null;
  return (
    <video
      aria-hidden="true"
      muted
      playsInline
      loop={loop}
      autoPlay
      src={src}
      style={{ opacity: ready ? 1 : 0 }}
      onPlaying={() => setReady(true)}
      onWaiting={() => setReady(false)}
      onError={() => fail(true)}
      onEnded={() => fail(true)}
    />
  );
}

export function Backdrop({
  code,
  spare,
  video,
  still,
  drawing,
  limit = false,
}: {
  code: string;
  // The case picture that stands in until the one asked for has been made.
  spare?: string;
  video?: string;
  still?: string | null;
  // Shown under the video when there is no still.
  drawing?: ReactNode;
  limit?: boolean;
}) {
  const image = usePicture(
    still === undefined
      ? [
          ...pictures(code, /^[EBR]-/.test(code)),
          ...(spare ? pictures(spare, true) : []),
        ]
      : [],
  );
  const [expired, expire] = useState(false);
  useEffect(() => {
    if (!limit) return;
    const timer = setTimeout(() => expire(true), 60000);
    return () => clearTimeout(timer);
  }, [limit]);
  const src = still === undefined ? image : still;
  const clip = video && take(video);
  if ((!src || expired) && !clip) return null;
  return (
    <div className="tv-backdrop" aria-hidden="true">
      {src && !expired ? <img src={src} alt="" /> : drawing}
      {clip && (
        <Video key={clip.url} src={clip.url} loop={video === "VID-02"} />
      )}
    </div>
  );
}

export function Face({
  mood,
  fallback,
  className,
}: {
  mood: string;
  fallback: string;
  className?: string;
}) {
  const src = usePicture(pictures("V-01-" + mood));
  const [visible, show] = useState(true);
  useEffect(() => {
    const timer = setTimeout(() => show(false), 6000);
    return () => clearTimeout(timer);
  }, []);
  return visible ? (
    <img className={className} src={src ?? fallback} alt="" decoding="sync" />
  ) : null;
}
