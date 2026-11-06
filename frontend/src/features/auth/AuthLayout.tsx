import { Eye, EyeOff } from "lucide-react";
import { useId, useState, type ReactNode } from "react";
import { Link } from "react-router";

import { BRAND_NAME } from "@/components/brand/brand";
import { Logo } from "@/components/brand/Logo";
import { ThemeToggle } from "@/components/theme/ThemeToggle";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";

/** PRD_FRONTEND 9.3: header (logo, ThemeToggle), centered card ≤ 440 px, footer. */
export function AuthLayout({
  title,
  description,
  children,
}: {
  title: string;
  description: string;
  children: ReactNode;
}) {
  return (
    <div className="flex min-h-dvh flex-col">
      <header className="flex items-center justify-between px-4 py-3 sm:px-8">
        <Link to="/login" className="flex items-center gap-2.5 rounded-control">
          <Logo />
          <span className="text-[15px] font-bold">{BRAND_NAME}</span>
        </Link>
        <ThemeToggle />
      </header>
      <main className="flex flex-1 items-start justify-center px-4 py-8 sm:items-center">
        <div className="w-full max-w-[440px] rounded-card border bg-surface p-6 sm:p-8">
          <h1 className="text-2xl font-bold">{title}</h1>
          <p className="mt-2 text-sm text-fg-2">{description}</p>
          <div className="mt-6">{children}</div>
        </div>
      </main>
      <footer className="px-4 py-5 text-center text-xs text-fg-muted">
        Đồ án tốt nghiệp · GraphRAG-PhoBERT-LegalQA · Thông tin chỉ nhằm tra cứu, không thay thế tư vấn pháp lý.
      </footer>
    </div>
  );
}

export function Field({
  label,
  hint,
  type = "text",
  autoComplete,
}: {
  label: string;
  hint?: string;
  type?: "text" | "password";
  autoComplete?: string;
}) {
  const id = useId();
  const hintId = useId();
  const [shown, setShown] = useState(false);
  const isPassword = type === "password";
  return (
    <div className="space-y-1.5">
      <Label htmlFor={id}>{label}</Label>
      <div className="relative">
        <Input
          id={id}
          type={isPassword && !shown ? "password" : "text"}
          autoComplete={autoComplete}
          aria-describedby={hint ? hintId : undefined}
          className={isPassword ? "pr-12" : undefined}
        />
        {isPassword && (
          <button
            type="button"
            onClick={() => setShown((v) => !v)}
            aria-label={shown ? "Ẩn mật khẩu" : "Hiện mật khẩu"}
            className="absolute inset-y-0 right-0 flex w-11 items-center justify-center text-fg-muted hover:text-fg"
          >
            {shown ? <EyeOff aria-hidden="true" className="size-4" /> : <Eye aria-hidden="true" className="size-4" />}
          </button>
        )}
      </div>
      {hint && (
        <p id={hintId} className="text-xs text-fg-muted">
          {hint}
        </p>
      )}
    </div>
  );
}
