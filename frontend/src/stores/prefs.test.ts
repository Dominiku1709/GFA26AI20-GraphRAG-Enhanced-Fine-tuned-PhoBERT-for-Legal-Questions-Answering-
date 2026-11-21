import { expect, it, vi } from "vitest";

it("FD21: the answer mode is not persisted, generator and technical mode are", async () => {
  const data = new Map<string, string>();
  vi.stubGlobal("localStorage", {
    getItem: (k: string) => data.get(k) ?? null,
    setItem: (k: string, v: string) => void data.set(k, v),
    removeItem: (k: string) => void data.delete(k),
  });
  const { usePrefsStore } = await import("./prefs");
  usePrefsStore.getState().setMode("case_analysis");
  usePrefsStore.getState().setGenerator("extractive");
  const saved = JSON.parse(data.get("lqa.prefs")!) as { state: Record<string, unknown> };
  expect(saved.state).toEqual({ generator: "extractive", debugMode: false });
  vi.unstubAllGlobals();
});
