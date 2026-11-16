import { beforeEach, describe, expect, it, vi } from "vitest";

import type { AuthToken } from "@/api/types";

// Minimal Web Storage for Node (Vitest runs without a DOM).
function memoryStorage(): Storage {
  const data = new Map<string, string>();
  return {
    get length() {
      return data.size;
    },
    clear: () => data.clear(),
    getItem: (k) => data.get(k) ?? null,
    key: (i) => [...data.keys()][i] ?? null,
    removeItem: (k) => void data.delete(k),
    setItem: (k, v) => void data.set(k, String(v)),
  };
}

const token = (expiresInMs: number): AuthToken => ({
  access_token: "mock.abc",
  token_type: "bearer",
  expires_at: new Date(Date.now() + expiresInMs).toISOString(),
  user: { id: "u1", username: "nguyenvana", created_at: "2026-11-01T00:00:00Z" },
});

/** The store reads storage when the module loads, so load it after preparing storage. */
const loadStore = async () => {
  vi.resetModules();
  return (await import("./auth")).useAuthStore;
};

beforeEach(() => {
  vi.stubGlobal("localStorage", memoryStorage());
  vi.stubGlobal("sessionStorage", memoryStorage());
});

describe("auth store (FD5, PRD_FRONTEND 10.3)", () => {
  it("remember ⇒ localStorage, otherwise sessionStorage; a reload restores the session", async () => {
    let store = await loadStore();
    store.getState().login(token(60_000), true);
    expect(localStorage.getItem("lqa.auth")).not.toBeNull();
    expect(sessionStorage.getItem("lqa.auth")).toBeNull();

    store.getState().login(token(60_000), false);
    expect(localStorage.getItem("lqa.auth")).toBeNull();
    expect(sessionStorage.getItem("lqa.auth")).not.toBeNull();

    store = await loadStore();
    expect(store.getState().session?.user.username).toBe("nguyenvana");
  });

  it("drops an expired session on load", async () => {
    localStorage.setItem(
      "lqa.auth",
      JSON.stringify({ token: "t", expiresAt: "2020-01-01T00:00:00Z", user: {}, remember: true }),
    );
    const store = await loadStore();
    expect(store.getState().session).toBeNull();
    expect(localStorage.getItem("lqa.auth")).toBeNull();
  });

  it("logout clears storage; only a manual logout skips ?next=", async () => {
    const store = await loadStore();
    store.getState().login(token(60_000), true);
    store.getState().logout();
    expect([store.getState().session, store.getState().loggedOut, localStorage.getItem("lqa.auth")]).toEqual([
      null,
      true,
      null,
    ]);
    store.getState().login(token(60_000), true);
    store.getState().logout({ expired: true });
    expect(store.getState().loggedOut).toBe(false);
  });
});
