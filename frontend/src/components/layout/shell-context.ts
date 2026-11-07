import { createContext, useContext } from "react";

export interface ShellActions {
  openNav: () => void;
  openHistory: () => void;
  /** History is shown as an inline column (≥ 1280 px, not on the documents pages): no need for its button. */
  historyInline: boolean;
}

export const ShellContext = createContext<ShellActions>({
  openNav: () => {},
  openHistory: () => {},
  historyInline: false,
});

export const useShell = () => useContext(ShellContext);
