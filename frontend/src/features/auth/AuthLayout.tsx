import { ChevronLeft, Eye, EyeOff } from "lucide-react";
import { useId, useState, type FormEventHandler, type ReactNode } from "react";
import { Link } from "react-router";

import { BRAND_NAME } from "@/components/brand/brand";
import { Logo } from "@/components/brand/Logo";
import { Ornament } from "@/components/brand/Ornament";
import { ThemeToggle } from "@/components/theme/ThemeToggle";

/** PRD_FRONTEND 9.3: parchment page, header with double rule, centred double-framed form ≤ 560 px. */
export function AuthLayout({
  title,
  description,
  onSubmit,
  children,
}: {
  title: string;
  description: string;
  onSubmit: FormEventHandler<HTMLFormElement>;
  children: ReactNode;
}) {
  return (
    <div className="flex min-h-dvh flex-col bg-bg-2">
      <header className="rule-double flex flex-wrap items-center gap-x-6 gap-y-3 px-4 py-[18px] sm:px-8">
        <Link to="/" className="flex items-center gap-2.5">
          <Logo size={40} />
          <span className="font-display text-[28px] font-bold">{BRAND_NAME}</span>
        </Link>
        <Link
          to="/"
          className="inline-flex min-h-11 items-center gap-2 border border-fg px-4 text-[17px] text-fg hover:bg-surface"
        >
          <ChevronLeft aria-hidden="true" className="size-4" /> Quay về trang chủ
        </Link>
        <span className="flex-1" />
        <ThemeToggle variant="round" />
      </header>
      <main className="flex flex-1 justify-center px-3 pt-8 pb-16 sm:px-4 sm:pt-12">
        <form
          onSubmit={onSubmit}
          className="frame-inner flex w-full max-w-[560px] flex-col gap-5 self-start bg-bg px-6 py-10 shadow-[var(--shadow)] [outline-offset:-10px] sm:px-12 sm:py-11"
        >
          <div className="flex flex-col items-center gap-3">
            <Logo size={48} />
            <h1 className="text-center font-display text-[32px] leading-[1.1] font-semibold sm:text-[38px]">{title}</h1>
            <Ornament />
          </div>
          <p className="text-center text-lg text-fg-2">{description}</p>
          {children}
          <p className="mt-1.5 text-center text-[15px] text-fg-muted italic">
            Đồ án tốt nghiệp GraphRAG-PhoBERT-LegalQA · Thông tin chỉ nhằm tra cứu, không thay thế tư vấn pháp lý.
          </p>
        </form>
      </main>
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
    <div className="flex flex-col gap-2">
      <label htmlFor={id} className="text-[17px] font-semibold">
        <span aria-hidden="true" className="text-accent">
          *{" "}
        </span>
        {label}
      </label>
      <div className="flex items-center rounded-[2px] border border-input-border bg-surface pr-0.5 focus-within:outline-2 focus-within:outline-accent">
        <input
          id={id}
          type={isPassword && !shown ? "password" : "text"}
          required
          autoComplete={autoComplete}
          aria-describedby={hint ? hintId : undefined}
          className="min-h-12 min-w-0 flex-1 bg-transparent px-3.5 text-lg text-fg outline-none"
        />
        {isPassword && (
          <button
            type="button"
            onClick={() => setShown((v) => !v)}
            aria-label={shown ? "Ẩn mật khẩu" : "Hiện mật khẩu"}
            className="flex size-11 items-center justify-center text-fg-muted hover:text-fg"
          >
            {shown ? <EyeOff aria-hidden="true" className="size-5" /> : <Eye aria-hidden="true" className="size-5" />}
          </button>
        )}
      </div>
      {hint && (
        <p id={hintId} className="text-[15px] text-fg-muted italic">
          {hint}
        </p>
      )}
    </div>
  );
}

export const SUBMIT =
  "frame-outer mt-1.5 flex min-h-13 items-center justify-center bg-accent-solid text-[19px] font-semibold text-accent-solid-fg hover:brightness-110";
