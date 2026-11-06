import { create } from "zustand";
import { createJSONStorage, persist } from "zustand/middleware";

import type { Generator } from "@/api/types";

interface PrefsState {
  generator: Generator;
  debugMode: boolean;
  setGenerator: (generator: Generator) => void;
  setDebugMode: (debugMode: boolean) => void;
}

export const usePrefsStore = create<PrefsState>()(
  persist(
    (set) => ({
      generator: "llm",
      debugMode: false,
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
