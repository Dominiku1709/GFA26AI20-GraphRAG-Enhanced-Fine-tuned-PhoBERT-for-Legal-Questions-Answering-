import { BookOpen, LogOut, MessagesSquare } from "lucide-react";
import { Link, NavLink, useLocation, useNavigate } from "react-router";

import { BRAND_NAME, BRAND_TAGLINE } from "@/components/brand/brand";
import { Logo } from "@/components/brand/Logo";
import { ThemeToggle } from "@/components/theme/ThemeToggle";
import { Button } from "@/components/ui/button";
import { currentUser, meta } from "@/dummy/data";
import { formatDate } from "@/lib/format";
import { cn } from "@/lib/utils";

interface NavItemProps {
  to: string;
  active: boolean;
  icon: typeof BookOpen;
  label: string;
  onClick?: () => void;
}

function NavItem({ to, active, icon: Icon, label, onClick }: NavItemProps) {
  return (
    <NavLink
      to={to}
      onClick={onClick}
      aria-current={active ? "page" : undefined}
      className={cn(
        "flex min-h-11 items-center gap-3 rounded-control px-3 text-sm font-medium",
        active ? "bg-accent-soft text-accent" : "text-fg-2 hover:bg-surface-2 hover:text-fg",
      )}
    >
      <Icon aria-hidden="true" className="size-[18px]" />
      {label}
    </NavLink>
  );
}

export function LeftNav({ onNavigate }: { onNavigate?: () => void }) {
  const { pathname } = useLocation();
  const navigate = useNavigate();
  const chatActive = pathname === "/" || pathname.startsWith("/c/");
  const chatTarget = pathname.startsWith("/c/") ? pathname : "/";

  return (
    <nav aria-label="Điều hướng chính" className="flex h-full w-full flex-col gap-1 p-4">
      <Link to="/" onClick={onNavigate} className="mb-5 flex items-center gap-3 rounded-control">
        <Logo />
        <span className="min-w-0">
          <span className="block text-[15px] leading-tight font-bold">{BRAND_NAME}</span>
          <span className="block truncate text-xs text-fg-muted">{BRAND_TAGLINE}</span>
        </span>
      </Link>

      <p className="px-3 pb-1 text-xs font-semibold tracking-[.06em] text-fg-muted uppercase">Chức năng</p>
      <NavItem to={chatTarget} active={chatActive} icon={MessagesSquare} label="Hỏi đáp" onClick={onNavigate} />
      <NavItem
        to="/documents"
        active={pathname.startsWith("/documents")}
        icon={BookOpen}
        label="Tra cứu văn bản"
        onClick={onNavigate}
      />

      <div className="flex-1" />

      <p className="mb-3 rounded-card bg-surface-2 p-3 text-[13px] leading-relaxed text-fg-2">
        Dữ liệu gồm <strong className="font-semibold text-fg">{meta.corpus.in_force_document_count} văn bản</strong> còn
        hiệu lực, chốt ngày <strong className="font-semibold text-fg">{formatDate(meta.corpus.cutoff_date)}</strong>.
      </p>

      <div className="-mx-2 flex items-center gap-1.5 border-t pt-3">
        <span
          aria-hidden="true"
          className="ml-2 flex size-8 shrink-0 items-center justify-center rounded-full bg-fg text-sm font-semibold text-bg uppercase"
        >
          {currentUser.username.charAt(0)}
        </span>
        <span className="min-w-0 flex-1" title={currentUser.username}>
          <span className="block truncate text-sm font-semibold">{currentUser.username}</span>
          <span className="block truncate text-xs whitespace-nowrap text-fg-muted">Người dùng</span>
        </span>
        <ThemeToggle />
        <Button variant="icon" aria-label="Đăng xuất" onClick={() => navigate("/login")}>
          <LogOut aria-hidden="true" className="size-[18px]" />
        </Button>
      </div>
    </nav>
  );
}
