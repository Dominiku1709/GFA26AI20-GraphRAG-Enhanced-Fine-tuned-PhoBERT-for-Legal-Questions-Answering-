import { create } from "zustand";
import { createJSONStorage, persist } from "zustand/middleware";

import type { AnswerMode, Generator } from "@/api/types";

interface PrefsState {
  generator: Generator;
  debugMode: boolean;
  /** FD21: not persisted (left out of `partialize`), so every page load starts in "Tra cứu". */
  mode: AnswerMode;
  setMode: (mode: AnswerMode) => void;
  setGenerator: (generator: Generator) => void;
  setDebugMode: (debugMode: boolean) => void;
}

export const usePrefsStore = create<PrefsState>()(
  persist(
    (set) => ({
      generator: "llm",
      debugMode: false,
      mode: "lookup",
      setMode: (mode) => set({ mode }),
      setGenerator: (generator) => set({ generator }),
      setDebugMode: (debugMode) => set({ debugMode }),
    }),
    {
      name: "lqa.prefs",
      storage: createJSONStorage(() => localStorage),
      partialize: (s) => ({ generator: s.generator, debugMode: s.debugMode }),
    },
  ),
);
