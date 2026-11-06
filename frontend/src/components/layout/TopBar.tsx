import { History, Menu } from "lucide-react";
import type { ReactNode } from "react";
import { Link } from "react-router";

import { BRAND_NAME } from "@/components/brand/brand";
import { Logo } from "@/components/brand/Logo";
import { Button } from "@/components/ui/button";

import { useShell } from "./shell-context";

/**
 * Page header. Below 1024 px it also carries the logo and the menu button (MobileNav);
 * below 1280 px the history button (history is a Sheet there).
 */
export function TopBar({ title, subtitle, right }: { title?: ReactNode; subtitle?: ReactNode; right?: ReactNode }) {
  const { openNav, openHistory } = useShell();
  return (
    <header className="flex min-h-16 shrink-0 items-center gap-2 border-b bg-surface px-2 sm:px-4 lg:px-8">
      <Button variant="icon" className="lg:hidden" aria-label="Mở menu" onClick={openNav}>
        <Menu aria-hidden="true" className="size-5" />
      </Button>
      <Link
        to="/"
        className="flex items-center gap-2 rounded-control lg:hidden"
        aria-label={`${BRAND_NAME} — trang chủ`}
      >
        <Logo size={28} />
      </Link>
      <div className="min-w-0 flex-1 py-2 pl-1 lg:pl-0">
        {title && <h1 className="truncate text-base font-semibold">{title}</h1>}
        {subtitle && <p className="truncate text-[13px] text-fg-muted">{subtitle}</p>}
      </div>
      {right}
      <Button variant="icon" className="xl:hidden" aria-label="Lịch sử trò chuyện" onClick={openHistory}>
        <History aria-hidden="true" className="size-5" />
      </Button>
    </header>
  );
}
