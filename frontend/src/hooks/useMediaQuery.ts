import { useSyncExternalStore } from "react";

export function useMediaQuery(query: string): boolean {
  return useSyncExternalStore(
    (onChange) => {
      const media = matchMedia(query);
      media.addEventListener("change", onChange);
      return () => media.removeEventListener("change", onChange);
    },
    () => matchMedia(query).matches,
    () => false,
  );
}

/** Tailwind `xl` (≥ 1280 px): three-column layout with the right panel inline (PRD_FRONTEND 9.2). */
export const XL = "(min-width: 1280px)";
