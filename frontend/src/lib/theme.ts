export type ThemeMode = "light" | "dark" | "system";

/** Same rule as the blocking script in index.html (PRD_FRONTEND 8.3). */
export function resolveDark(mode: ThemeMode, prefersDark: boolean): boolean {
  return mode === "dark" || (mode !== "light" && prefersDark);
}

export const DARK_QUERY = "(prefers-color-scheme: dark)";
