import { History, LogOut, Menu } from "lucide-react";
import type { ReactNode } from "react";
import { Link, useNavigate } from "react-router";

import { BRAND_NAME } from "@/components/brand/brand";
import { Logo } from "@/components/brand/Logo";
import { ThemeToggle } from "@/components/theme/ThemeToggle";
import { Button } from "@/components/ui/button";
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu";
import { HealthPill } from "@/features/system/HealthPill";
import { useAuthStore } from "@/stores/auth";

import { useShell } from "./shell-context";

/** Avatar with the username and "Đăng xuất" (TopBar and the home page header when logged in). */
export function AccountMenu() {
  const navigate = useNavigate();
  const user = useAuthStore((s) => s.session?.user);
  const logout = useAuthStore((s) => s.logout);
  if (!user) return null;
  return (
    <DropdownMenu>
      <DropdownMenuTrigger
        aria-label={`Tài khoản ${user.username}`}
        className="flex size-[42px] shrink-0 items-center justify-center rounded-full bg-accent-solid font-display text-xl font-bold text-accent-solid-fg uppercase shadow-[0_0_0_2px_var(--bg),0_0_0_3px_var(--gold)]"
      >
        {user.username.charAt(0)}
      </DropdownMenuTrigger>
      <DropdownMenuContent align="end" className="min-w-48">
        <DropdownMenuLabel className="text-base font-semibold">{user.username}</DropdownMenuLabel>
        <DropdownMenuSeparator />
        <DropdownMenuItem
          onSelect={() => {
            logout();
            navigate("/login");
          }}
          className="min-h-10"
        >
          <LogOut aria-hidden="true" />
          Đăng xuất
        </DropdownMenuItem>
      </DropdownMenuContent>
    </DropdownMenu>
  );
}

/**
 * App header (PRD_FRONTEND 9.2): title + subtitle · HealthPill · ThemeToggle pill · avatar.
 * Below 1024 px it also carries the menu button and logo; below 1280 px the history button.
 */
export function TopBar({ title, subtitle }: { title?: ReactNode; subtitle?: ReactNode }) {
  const { openNav, openHistory, historyInline } = useShell();
  return (
    <header className="flex min-h-[67px] shrink-0 items-center gap-2 border-b bg-bg px-2 py-2 sm:gap-3.5 sm:px-4 lg:px-7">
      <Button variant="icon" className="lg:hidden" aria-label="Mở menu" onClick={openNav}>
        <Menu aria-hidden="true" className="size-5" />
      </Button>
      <Link to="/" className="lg:hidden" aria-label={`${BRAND_NAME} — trang chủ`}>
        <Logo size={30} />
      </Link>
      <div className="min-w-0 flex-1 pl-1 lg:pl-0">
        {title && <h1 className="truncate font-display text-xl leading-tight font-semibold">{title}</h1>}
        {subtitle && <p className="truncate text-[15px] text-fg-muted italic">{subtitle}</p>}
      </div>
      <HealthPill />
      <span className="hidden sm:inline-flex">
        <ThemeToggle variant="pill" />
      </span>
      {!historyInline && (
        <Button variant="icon" aria-label="Lịch sử trò chuyện" onClick={openHistory}>
          <History aria-hidden="true" className="size-5" />
        </Button>
      )}
      <AccountMenu />
    </header>
  );
}
