// Route guards (PRD_FRONTEND 9.1, 10.3).
import { useQuery } from "@tanstack/react-query";
import { useEffect, type ReactNode } from "react";
import { Navigate, useLocation, useSearchParams } from "react-router";

import { api } from "@/api/client";
import { queryKeys } from "@/api/queryKeys";
import { useAuthStore } from "@/stores/auth";

/** Only same-site paths are followed after login (no open redirect via ?next=//evil.com). */
export function safeNext(next: string | null): string {
  return next && next.startsWith("/") && !next.startsWith("//") && !next.startsWith("/\\") ? next : "/chat";
}

/** No session ⇒ /login?next=…; with a session, GET /auth/me once (401 ⇒ logout in api/client.ts). */
export function RequireAuth({ children }: { children: ReactNode }) {
  const session = useAuthStore((s) => s.session);
  const loggedOut = useAuthStore((s) => s.loggedOut);
  const { pathname, search } = useLocation();
  useQuery({
    queryKey: queryKeys.me,
    queryFn: async () => (await api.GET("/auth/me")).data,
    enabled: session !== null,
    staleTime: Infinity,
  });
  if (!session) {
    return <Navigate to={loggedOut ? "/login" : `/login?next=${encodeURIComponent(pathname + search)}`} replace />;
  }
  return children;
}

/** /login and /register: already logged in ⇒ go on to ?next= or /chat. */
export function GuestOnly({ children }: { children: ReactNode }) {
  const session = useAuthStore((s) => s.session);
  const [params] = useSearchParams();
  return session ? <Navigate to={safeNext(params.get("next"))} replace /> : children;
}

// setTimeout fires at once beyond ~24.8 days; a tab open that long is not worth handling.
const MAX_TIMEOUT = 2 ** 31 - 1;

/** Logs out at `expiresAt` (PRD_FRONTEND 10.3). Mounted once in Providers. */
export function SessionExpiryTimer() {
  const expiresAt = useAuthStore((s) => s.session?.expiresAt);
  useEffect(() => {
    if (!expiresAt) return;
    const ms = Date.parse(expiresAt) - Date.now();
    if (ms > MAX_TIMEOUT) return;
    const timer = setTimeout(() => useAuthStore.getState().logout({ expired: true }), Math.max(ms, 0));
    return () => clearTimeout(timer);
  }, [expiresAt]);
  return null;
}
