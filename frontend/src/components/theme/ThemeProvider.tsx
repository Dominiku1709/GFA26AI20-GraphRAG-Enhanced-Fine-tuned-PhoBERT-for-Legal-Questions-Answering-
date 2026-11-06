import { useEffect, type ReactNode } from "react";

import { DARK_QUERY, resolveDark } from "@/lib/theme";
import { useThemeStore } from "@/stores/theme";

function apply(dark: boolean) {
  const root = document.documentElement;
  if (root.classList.contains("dark") === dark) return;
  // Disable transitions for one frame so the switch does not animate colours.
  root.classList.add("theme-switching");
  root.classList.toggle("dark", dark);
  root.style.colorScheme = dark ? "dark" : "light";
  requestAnimationFrame(() => requestAnimationFrame(() => root.classList.remove("theme-switching")));
}

export function ThemeProvider({ children }: { children: ReactNode }) {
  const mode = useThemeStore((s) => s.mode);

  useEffect(() => {
    const media = matchMedia(DARK_QUERY);
    apply(resolveDark(mode, media.matches));
    if (mode !== "system") return;
    const onChange = (e: MediaQueryListEvent) => apply(resolveDark("system", e.matches));
    media.addEventListener("change", onChange);
    return () => media.removeEventListener("change", onChange);
  }, [mode]);

  return children;
}
