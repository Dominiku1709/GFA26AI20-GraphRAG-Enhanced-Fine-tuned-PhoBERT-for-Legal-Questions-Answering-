import { lazy, Suspense, type ReactNode } from "react";
import { createBrowserRouter } from "react-router";

import { AppShell } from "@/components/layout/AppShell";
import { Skeleton } from "@/components/ui/skeleton";
import { GuestOnly, RequireAuth } from "@/features/auth/guards";
import ConversationPage from "@/features/chat/ConversationPage";
import NewChatPage from "@/features/chat/NewChatPage";
import HomePage from "@/features/home/HomePage";
import NotFoundPage from "@/features/system/NotFoundPage";

// /documents/* is a separate chunk (PRD_FRONTEND 9.1); so are the auth pages, which alone need zod + react-hook-form.
const LoginPage = lazy(() => import("@/features/auth/LoginPage"));
const RegisterPage = lazy(() => import("@/features/auth/RegisterPage"));
const DocumentsLayout = lazy(() => import("@/features/documents/DocumentsLayout"));
const DocumentsIndex = lazy(() =>
  import("@/features/documents/DocumentsLayout").then((m) => ({ default: m.DocumentsIndex })),
);
const DocumentOutlinePage = lazy(() => import("@/features/documents/DocumentOutlinePage"));
const UnitReaderPage = lazy(() => import("@/features/documents/UnitReaderPage"));

function Lazy({ children }: { children: ReactNode }) {
  return (
    <Suspense
      fallback={
        <div className="space-y-3 p-8">
          <Skeleton className="h-8 w-1/3" />
          <Skeleton className="h-32 w-full" />
        </div>
      }
    >
      {children}
    </Suspense>
  );
}

// PRD_FRONTEND 9.1. Chat and documents still show dummy data until FS3–FS6.
export const router = createBrowserRouter([
  { path: "/", element: <HomePage /> },
  {
    path: "/login",
    element: (
      <GuestOnly>
        <Lazy>
          <LoginPage />
        </Lazy>
      </GuestOnly>
    ),
  },
  {
    path: "/register",
    element: (
      <GuestOnly>
        <Lazy>
          <RegisterPage />
        </Lazy>
      </GuestOnly>
    ),
  },
  {
    element: (
      <RequireAuth>
        <AppShell />
      </RequireAuth>
    ),
    children: [
      { path: "/chat", element: <NewChatPage /> },
      { path: "/chat/:conversationId", element: <ConversationPage /> },
      {
        path: "/documents",
        element: (
          <Lazy>
            <DocumentsLayout />
          </Lazy>
        ),
        children: [
          {
            index: true,
            element: (
              <Lazy>
                <DocumentsIndex />
              </Lazy>
            ),
          },
          {
            path: ":docId",
            element: (
              <Lazy>
                <DocumentOutlinePage />
              </Lazy>
            ),
          },
          {
            path: ":docId/:unitId",
            element: (
              <Lazy>
                <UnitReaderPage />
              </Lazy>
            ),
          },
        ],
      },
    ],
  },
  { path: "*", element: <NotFoundPage /> },
]);
