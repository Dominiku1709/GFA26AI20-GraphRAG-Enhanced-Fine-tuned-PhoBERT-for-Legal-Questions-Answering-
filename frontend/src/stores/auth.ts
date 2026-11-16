// Auth store (PRD_FRONTEND FD5, 10.3): "Ghi nhớ" ⇒ localStorage["lqa.auth"], otherwise sessionStorage["lqa.auth"].
import { toast } from "sonner";
import { create } from "zustand";

import { queryClient } from "@/api/queryClient";
import type { AuthToken, User } from "@/api/types";

import { abortAllStreams } from "./streams";

const KEY = "lqa.auth";

export interface Session {
  token: string;
  expiresAt: string;
  user: User;
  remember: boolean;
}

interface AuthState {
  session: Session | null;
  /** The user pressed "Đăng xuất": go to /login without ?next=. */
  loggedOut: boolean;
  login: (token: AuthToken, remember: boolean) => void;
  /** `expired`: the token ran out or the server answered 401 ⇒ toast, keep ?next= to come back. */
  logout: (opts?: { expired?: boolean }) => void;
}

const storages = () => [localStorage, sessionStorage];

function readSession(): Session | null {
  for (const storage of storages()) {
    try {
      const raw = storage.getItem(KEY);
      if (!raw) continue;
      const session = JSON.parse(raw) as Session;
      if (Date.parse(session.expiresAt) > Date.now()) return session;
      storage.removeItem(KEY); // expired ⇒ drop
    } catch {
      // blocked storage or broken JSON: treat as logged out
    }
  }
  return null;
}

function clearStorage(): void {
  for (const storage of storages()) {
    try {
      storage.removeItem(KEY);
    } catch {
      // ignore
    }
  }
}

export const useAuthStore = create<AuthState>()((set, get) => ({
  session: readSession(),
  loggedOut: false,
  login: (token, remember) => {
    const session: Session = { token: token.access_token, expiresAt: token.expires_at, user: token.user, remember };
    clearStorage();
    try {
      (remember ? localStorage : sessionStorage).setItem(KEY, JSON.stringify(session));
    } catch {
      // storage blocked: the session lives until the tab is closed
    }
    set({ session, loggedOut: false });
  },
  logout: ({ expired = false } = {}) => {
    if (!get().session) return;
    clearStorage();
    abortAllStreams();
    queryClient.clear();
    set({ session: null, loggedOut: !expired });
    if (expired) toast("Phiên đăng nhập đã hết hạn.");
  },
}));
