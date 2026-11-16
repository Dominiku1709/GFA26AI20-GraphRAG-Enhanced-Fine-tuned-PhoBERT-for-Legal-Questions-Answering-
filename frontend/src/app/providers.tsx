import { QueryClientProvider } from "@tanstack/react-query";
import type { CSSProperties, ReactNode } from "react";
import { Toaster } from "sonner";

import { queryClient } from "@/api/queryClient";
import { ThemeProvider } from "@/components/theme/ThemeProvider";
import { TooltipProvider } from "@/components/ui/tooltip";
import { SessionExpiryTimer } from "@/features/auth/guards";
import { OfflineBanner } from "@/features/system/OfflineBanner";

// Toast colours come from the theme tokens, so they follow light/dark without telling sonner the theme.
const TOAST_STYLE = {
  "--normal-bg": "var(--surface)",
  "--normal-text": "var(--fg)",
  "--normal-border": "var(--border)",
  "--border-radius": "2px",
  fontFamily: "inherit",
  fontSize: "16px",
} as CSSProperties;

export function Providers({ children }: { children: ReactNode }) {
  return (
    <QueryClientProvider client={queryClient}>
      <ThemeProvider>
        <TooltipProvider delayDuration={300}>
          {children}
          <SessionExpiryTimer />
          <OfflineBanner />
          <Toaster position="top-center" style={TOAST_STYLE} />
        </TooltipProvider>
      </ThemeProvider>
    </QueryClientProvider>
  );
}
