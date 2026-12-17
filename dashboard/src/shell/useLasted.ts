import { useEffect, useState } from "react";

// How long a problem must go on before a shared screen mentions it.
export const TROUBLE_AFTER_MS = 10_000;

// True once `condition` has held without a break for `ms`.
export function useLasted(condition: boolean, ms: number): boolean {
  const [lasted, setLasted] = useState(false);
  useEffect(() => {
    if (!condition) return;
    const timer = setTimeout(() => setLasted(true), ms);
    return () => {
      clearTimeout(timer);
      setLasted(false);
    };
  }, [condition, ms]);
  return condition && lasted;
}
