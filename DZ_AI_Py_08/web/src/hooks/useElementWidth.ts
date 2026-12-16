import { useEffect, useRef, useState } from "react";

/** Следит за шириной элемента: графики перерисовываются под размер контейнера. */
export function useElementWidth<T extends HTMLElement>(initial = 640) {
  const ref = useRef<T>(null);
  const [width, setWidth] = useState(initial);

  useEffect(() => {
    const el = ref.current;
    if (!el) return;
    setWidth(Math.round(el.getBoundingClientRect().width) || initial);
    const observer = new ResizeObserver(([entry]) => {
      setWidth(Math.round(entry.contentRect.width) || initial);
    });
    observer.observe(el);
    return () => observer.disconnect();
  }, [initial]);

  return [ref, width] as const;
}
