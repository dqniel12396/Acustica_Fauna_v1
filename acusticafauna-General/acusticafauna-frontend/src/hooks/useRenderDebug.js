import { useRef } from "react";

export default function useRenderDebug(name) {
  const countRef = useRef(0);
  countRef.current += 1;

  if (
    import.meta.env.DEV &&
    typeof window !== "undefined" &&
    window.__ACUSTICAFAUNA_DEBUG_RENDERS__ === true
  ) {
    console.debug(`[render] ${name}`, countRef.current);
  }

  return countRef.current;
}
