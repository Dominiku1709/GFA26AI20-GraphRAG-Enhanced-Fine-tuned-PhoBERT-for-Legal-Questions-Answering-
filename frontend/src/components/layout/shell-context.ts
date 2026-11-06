import { createContext, useContext } from "react";

export interface ShellActions {
  openNav: () => void;
  openHistory: () => void;
}

export const ShellContext = createContext<ShellActions>({ openNav: () => {}, openHistory: () => {} });

export const useShell = () => useContext(ShellContext);
