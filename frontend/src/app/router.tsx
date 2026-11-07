import { lazy, Suspense, type ReactNode } from "react";
import { createBrowserRouter } from "react-router";

import { AppShell } from "@/components/layout/AppShell";
import { Skeleton } from "@/components/ui/skeleton";
import LoginPage from "@/features/auth/LoginPage";
import RegisterPage from "@/features/auth/RegisterPage";
import ConversationPage from "@/features/chat/ConversationPage";
import NewChatPage from "@/features/chat/NewChatPage";
import HomePage from "@/features/home/HomePage";
import NotFoundPage from "@/features/system/NotFoundPage";

// /documents/* is a separate chunk (PRD_FRONTEND 9.1).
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

// FS1 dummy: no RequireAuth yet (FS2); every page is reachable without logging in.
export const router = createBrowserRouter([
  { path: "/", element: <HomePage /> },
  { path: "/login", element: <LoginPage /> },
  { path: "/register", element: <RegisterPage /> },
  {
    element: <AppShell />,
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
