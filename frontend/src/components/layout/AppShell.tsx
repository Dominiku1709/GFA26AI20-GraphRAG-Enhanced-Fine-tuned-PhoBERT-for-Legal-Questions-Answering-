import { lazy, Suspense, useMemo, useState } from "react";
import { Outlet, useLocation, useSearchParams } from "react-router";

import { Sheet, SheetContent, SheetTitle } from "@/components/ui/sheet";
import { Skeleton } from "@/components/ui/skeleton";
import { HistorySidebar } from "@/features/conversations/HistorySidebar";
import { useMediaQuery, XL } from "@/hooks/useMediaQuery";

import { LeftNav } from "./LeftNav";
import { ShellContext } from "./shell-context";

const DebugPanel = lazy(() => import("@/features/debug/DebugPanel"));

function PanelSkeleton() {
  return (
    <div className="space-y-3 p-4">
      <Skeleton className="h-6 w-2/3" />
      <Skeleton className="h-24 w-full" />
      <Skeleton className="h-40 w-full" />
    </div>
  );
}

/** PRD_FRONTEND 9.2: LeftNav · content · RightPanel (history, or the technical panel when `?debug=`). */
export function AppShell() {
  const [navOpen, setNavOpen] = useState(false);
  const [historyOpen, setHistoryOpen] = useState(false);
  const [params, setParams] = useSearchParams();
  const { pathname } = useLocation();
  const isXl = useMediaQuery(XL);

  const conversationId = pathname.startsWith("/chat/") ? pathname.slice(6) : undefined;
  const debugId = conversationId ? params.get("debug") : null;
  const closeDebug = () =>
    setParams(
      (p) => {
        p.delete("debug");
        return p;
      },
      { replace: true },
    );

  // The documents pages have their own list column; like the mockup they get no inline history column.
  const historyInline = isXl && !pathname.startsWith("/documents");
  const actions = useMemo(
    () => ({ openNav: () => setNavOpen(true), openHistory: () => setHistoryOpen(true), historyInline }),
    [historyInline],
  );

  const debug = debugId && conversationId && (
    <Suspense fallback={<PanelSkeleton />}>
      <DebugPanel conversationId={conversationId} messageId={debugId} onClose={closeDebug} />
    </Suspense>
  );

  return (
    <ShellContext.Provider value={actions}>
      <div className="flex h-dvh overflow-hidden">
        <aside className="hidden w-68 shrink-0 lg:flex">
          <LeftNav />
        </aside>

        <main className="flex min-w-0 flex-1 flex-col">
          <Outlet />
        </main>

        {isXl && (debug || historyInline) && (
          <aside
            className={`flex shrink-0 flex-col border-l bg-surface-2 ${debug ? "w-[440px]" : "w-[300px]"}`}
            aria-label={debug ? "Chi tiết kỹ thuật" : "Lịch sử trò chuyện"}
          >
            {debug || <HistorySidebar />}
          </aside>
        )}
      </div>

      <Sheet open={navOpen} onOpenChange={setNavOpen}>
        <SheetContent
          side="left"
          closeClassName="text-leather-fg hover:bg-leather-active-bg hover:text-leather-fg-strong"
          className="w-[300px] max-w-[88vw] border-0 bg-leather p-0"
        >
          <SheetTitle className="sr-only">Menu</SheetTitle>
          <LeftNav inSheet onNavigate={() => setNavOpen(false)} />
        </SheetContent>
      </Sheet>

      <Sheet open={historyOpen && !historyInline} onOpenChange={setHistoryOpen}>
        {/* pt-12: room for the sheet close button above "Cuộc trò chuyện mới" */}
        <SheetContent side="right" className="w-80 max-w-[88vw] bg-surface-2 p-0 pt-12">
          <SheetTitle className="sr-only">Lịch sử trò chuyện</SheetTitle>
          <HistorySidebar onNavigate={() => setHistoryOpen(false)} />
        </SheetContent>
      </Sheet>

      <Sheet open={Boolean(debug) && !isXl} onOpenChange={(open) => !open && closeDebug()}>
        <SheetContent side="right" showCloseButton={false} className="w-full bg-surface-2 p-0 sm:max-w-full">
          <SheetTitle className="sr-only">Chi tiết kỹ thuật</SheetTitle>
          {!isXl && debug}
        </SheetContent>
      </Sheet>
    </ShellContext.Provider>
  );
}
