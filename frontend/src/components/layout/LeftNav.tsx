import { BookOpen, CircleHelp, House, LogOut, MessageSquareText } from "lucide-react";
import { Link, NavLink, useLocation, useNavigate } from "react-router";

import { BRAND_NAME, BRAND_TAGLINE } from "@/components/brand/brand";
import { Logo } from "@/components/brand/Logo";
import { ThemeToggle } from "@/components/theme/ThemeToggle";
import { useMeta } from "@/features/system/useMeta";
import { formatDate } from "@/lib/format";
import { cn } from "@/lib/utils";
import { useAuthStore } from "@/stores/auth";

const ITEM = "flex min-h-11 items-center gap-3 rounded-[3px] px-3 text-[17px] text-leather-fg";

interface NavItemProps {
  to: string;
  active?: boolean;
  icon: typeof BookOpen;
  label: string;
  onClick?: () => void;
}

function NavItem({ to, active = false, icon: Icon, label, onClick }: NavItemProps) {
  return (
    <NavLink
      to={to}
      onClick={onClick}
      aria-current={active ? "page" : undefined}
      className={cn(
        ITEM,
        active
          ? "bg-leather-active-bg font-semibold text-leather-fg-strong shadow-[inset_0_0_0_1px_var(--leather-active-ring)]"
          : "hover:bg-leather-active-bg",
      )}
    >
      <Icon aria-hidden="true" className="size-[18px]" strokeWidth={1.6} />
      {label}
    </NavLink>
  );
}

/** PRD_FRONTEND 9.2 LeftNav ("da bọc sách"). `inSheet`: rendered in the mobile drawer (adds ThemeToggle). */
export function LeftNav({ onNavigate, inSheet = false }: { onNavigate?: () => void; inSheet?: boolean }) {
  const { pathname, search } = useLocation();
  const navigate = useNavigate();
  const logout = useAuthStore((s) => s.logout);
  const meta = useMeta();
  const chatActive = pathname.startsWith("/chat");
  const chatTarget = pathname.startsWith("/chat/") ? pathname : "/chat";
  // Keep the nav short on the documents pages and while the technical panel is open.
  const compact = pathname.startsWith("/documents") || new URLSearchParams(search).has("debug");

  return (
    <nav
      aria-label="Điều hướng chính"
      className="flex h-full w-full flex-col gap-1.5 overflow-y-auto border-r-4 border-double border-leather-border bg-leather px-3.5 pt-6 pb-5 text-leather-fg"
    >
      <Link to="/" onClick={onNavigate} className="mb-4 flex items-center gap-3 px-2 text-leather-fg-strong">
        <Logo size={44} />
        <span className="flex min-w-0 flex-col leading-[1.05]">
          <span className="font-display text-[30px] font-bold">{BRAND_NAME}</span>
          <span className="text-[13px] text-leather-muted italic">{BRAND_TAGLINE}</span>
        </span>
      </Link>

      <span className="group-label px-3 py-1 text-leather-gold">{BRAND_NAME}</span>
      <NavItem to="/" icon={House} label={`Trang chủ ${BRAND_NAME}`} onClick={onNavigate} />
      <span className="group-label px-3 pt-4 pb-1 text-leather-gold">Tiện ích</span>
      <NavItem to={chatTarget} active={chatActive} icon={MessageSquareText} label="Hỏi đáp" onClick={onNavigate} />
      <NavItem
        to="/documents"
        active={pathname.startsWith("/documents")}
        icon={BookOpen}
        label="Tra cứu văn bản"
        onClick={onNavigate}
      />

      {!compact && meta && (
        <>
          <div className="mx-1 mt-3.5 mb-1.5 border-t border-leather-active-ring/60" />
          <p className="mx-0.5 border border-leather-active-ring p-3.5 text-[15px] leading-[1.55] italic">
            {BRAND_NAME} trả lời dựa trên <strong>{meta.corpus.in_force_document_count} văn bản</strong> còn hiệu lực
            đến ngày <strong>{formatDate(meta.corpus.cutoff_date)}</strong>.{" "}
            <Link to="/documents" onClick={onNavigate} className="text-leather-gold underline">
              Xem danh sách văn bản
            </Link>
          </p>
        </>
      )}

      <div className="min-h-10 flex-1" />

      {!compact && <NavItem to="/#cach-hoat-dong" icon={CircleHelp} label="Hướng dẫn sử dụng" onClick={onNavigate} />}
      <div className="flex items-center gap-2">
        <button
          type="button"
          onClick={() => {
            logout();
            navigate("/login");
          }}
          className={cn(ITEM, "flex-1 hover:bg-leather-active-bg")}
        >
          <LogOut aria-hidden="true" className="size-[18px]" strokeWidth={1.6} />
          Thoát
        </button>
        {inSheet && <ThemeToggle variant="leather" />}
      </div>
      {!compact && (
        <p className="mx-3 mt-3.5 text-sm text-leather-muted italic">Đồ án tốt nghiệp GraphRAG-PhoBERT-LegalQA</p>
      )}
    </nav>
  );
}
