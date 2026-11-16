import { FileText, Menu, Network, ShieldCheck } from "lucide-react";
import { useEffect, useState } from "react";
import { Link, useLocation } from "react-router";

import { BRAND_NAME, BRAND_TAGLINE } from "@/components/brand/brand";
import { Logo } from "@/components/brand/Logo";
import { Ornament } from "@/components/brand/Ornament";
import { ThemeToggle } from "@/components/theme/ThemeToggle";
import { AccountMenu } from "@/components/layout/TopBar";
import { Sheet, SheetContent, SheetTitle } from "@/components/ui/sheet";
import { useMeta } from "@/features/system/useMeta";
import { formatDate } from "@/lib/format";
import { cn } from "@/lib/utils";
import { useAuthStore } from "@/stores/auth";

import { BookShelf } from "./BookShelf";
import { CAPABILITIES, HOME_DOCUMENT_SENTENCE, HOME_DOCUMENTS, STEPS } from "./content";

// Not logged in: "Tra cứu văn bản" goes through the login page (PRD_FRONTEND 9.11).
const nav = (loggedIn: boolean) => [
  { label: "Trang chủ", to: "/" },
  { label: "Cách hoạt động", to: "/#cach-hoat-dong" },
  { label: "Tra cứu văn bản", to: loggedIn ? "/documents" : "/login?next=/documents" },
  { label: "Phạm vi", to: "/#pham-vi" },
];

function HomeHeader() {
  const [open, setOpen] = useState(false);
  // Read from storage only: the home page calls no API but /meta (E0).
  const loggedIn = useAuthStore((s) => s.session !== null);
  const links = (onClick?: () => void) =>
    nav(loggedIn).map((n, i) => (
      <Link
        key={n.to}
        to={n.to}
        onClick={onClick}
        aria-current={i === 0 ? "page" : undefined}
        className={cn("inline-flex min-h-11 items-center text-lg font-medium", i === 0 ? "text-accent" : "text-fg")}
      >
        {n.label}
      </Link>
    ));

  return (
    <header className="rule-double sticky top-0 z-30 bg-bg-2">
      <div className="mx-auto flex max-w-[1200px] items-center gap-x-10 gap-y-3 px-4 py-3.5 sm:px-6">
        <Link to="/" className="flex min-w-0 items-center gap-3">
          <Logo size={44} />
          <span className="flex min-w-0 flex-col leading-[1.05]">
            <span className="font-display text-[26px] font-bold sm:text-[30px]">{BRAND_NAME}</span>
            <span className="hidden truncate text-[13px] text-fg-muted italic sm:block">{BRAND_TAGLINE}</span>
          </span>
        </Link>
        <nav aria-label="Điều hướng chính" className="hidden flex-1 gap-7 lg:flex">
          {links()}
        </nav>
        <div className="ml-auto flex items-center gap-1.5 sm:gap-2.5">
          <ThemeToggle variant="round" />
          {loggedIn ? (
            <>
              <Link
                to="/chat"
                className="inline-flex min-h-11 items-center bg-accent-solid px-3.5 text-[17px] font-semibold whitespace-nowrap text-accent-solid-fg hover:brightness-110 sm:px-5"
              >
                Vào hỏi đáp
              </Link>
              {/* Below 640 px the header has no room for it; logout is in the app. */}
              <span className="hidden sm:flex">
                <AccountMenu />
              </span>
            </>
          ) : (
            <>
              <Link
                to="/register"
                className="hidden min-h-11 items-center border border-fg px-5 text-[17px] font-semibold text-fg hover:bg-surface sm:inline-flex"
              >
                Đăng ký
              </Link>
              <Link
                to="/login"
                className="inline-flex min-h-11 items-center bg-accent-solid px-3.5 text-[17px] font-semibold whitespace-nowrap text-accent-solid-fg hover:brightness-110 sm:px-5"
              >
                Đăng nhập
              </Link>
            </>
          )}
          <button
            type="button"
            aria-label="Mở menu"
            onClick={() => setOpen(true)}
            className="flex size-11 items-center justify-center lg:hidden"
          >
            <Menu aria-hidden="true" className="size-5" />
          </button>
        </div>
      </div>
      <Sheet open={open} onOpenChange={setOpen}>
        <SheetContent side="right" className="w-72 max-w-[85vw] bg-bg-2 px-6 pt-16">
          <SheetTitle className="sr-only">Menu</SheetTitle>
          <nav aria-label="Điều hướng chính" className="flex flex-col">
            {links(() => setOpen(false))}
            {!loggedIn && (
              <Link to="/register" onClick={() => setOpen(false)} className="inline-flex min-h-11 items-center text-lg">
                Đăng ký
              </Link>
            )}
          </nav>
        </SheetContent>
      </Sheet>
    </header>
  );
}

function SectionTitle({ id, children }: { id: string; children: string }) {
  return (
    <div className="flex flex-col items-center gap-[22px]">
      <h2 id={id} className="text-center font-display text-[36px] leading-[1.1] font-semibold sm:text-[46px]">
        {children}
      </h2>
      <Ornament />
    </div>
  );
}

const CAP_ICONS = [FileText, Network, ShieldCheck];

/** PRD_FRONTEND 9.11 — public home page, outside AppShell. Only /meta is needed (no login). */
export default function HomePage() {
  const meta = useMeta();
  // Until /meta answers: the 12 documents of content.ts, and an ellipsis for the date.
  const count = meta?.corpus.in_force_document_count ?? HOME_DOCUMENTS.length;
  const cutoff = meta ? formatDate(meta.corpus.cutoff_date) : "…";
  const laws = HOME_DOCUMENTS.filter((d) => d.kind === "law");
  const guides = HOME_DOCUMENTS.filter((d) => d.kind === "guide");

  const { hash } = useLocation();

  // React Router does not scroll to `#anchor` on navigation ("Hướng dẫn sử dụng" → /#cach-hoat-dong).
  useEffect(() => {
    if (hash) document.getElementById(hash.slice(1))?.scrollIntoView();
  }, [hash]);

  useEffect(() => {
    if (import.meta.env.DEV && meta && HOME_DOCUMENTS.length !== count) {
      console.warn(`content.ts lists ${HOME_DOCUMENTS.length} documents, /meta says ${count}`);
    }
  }, [meta, count]);

  return (
    <div className="flex min-h-dvh flex-col bg-bg-2">
      <HomeHeader />
      <main className="flex-1">
        {/* Hero — leather, same in both themes */}
        <section className="bg-leather px-3 py-7 text-leather-fg-strong sm:px-6">
          <div className="mx-auto flex max-w-[1200px] flex-wrap items-center gap-14 border border-leather-border px-6 py-12 outline outline-1 outline-offset-[6px] outline-leather-border sm:px-14 sm:pt-[72px] sm:pb-16">
            <div className="flex min-w-0 flex-[1_1_480px] flex-col gap-5">
              <span className="font-display text-[22px] text-leather-gold italic">{BRAND_NAME}</span>
              <h1 className="font-display text-[42px] leading-[1.02] font-semibold tracking-[-0.01em] text-balance sm:text-[64px]">
                Trợ lý pháp luật về dữ liệu cá nhân và an ninh mạng
              </h1>
              <p className="max-w-[560px] text-lg leading-[1.6] text-leather-fg sm:text-[21px]">
                Giải đáp câu hỏi pháp luật và tra cứu nguyên văn văn bản. Mỗi câu trả lời dẫn tới đúng Điều, Khoản và
                được kiểm tra trích dẫn trước khi hiển thị.
              </p>
              <p className="max-w-[560px] text-base leading-[1.65] text-leather-muted">
                <span className="text-leather-gold">(*)</span>{" "}
                <strong className="font-semibold text-leather-fg-strong">
                  Phiên bản hiện tại hỗ trợ {count} văn bản còn hiệu lực đến ngày {cutoff}:
                </strong>{" "}
                {HOME_DOCUMENT_SENTENCE}
              </p>
              <div className="mt-2.5 flex flex-wrap gap-3.5">
                <Link
                  to="/register"
                  className="inline-flex min-h-14 items-center bg-leather-gold px-9 text-xl font-semibold text-leather hover:brightness-105"
                >
                  Đăng ký sử dụng
                </Link>
                <Link
                  to="/login"
                  className="inline-flex min-h-14 items-center border border-leather-gold px-9 text-xl font-semibold text-leather-fg-strong hover:bg-leather-active-bg"
                >
                  Đăng nhập
                </Link>
              </div>
            </div>
            <div className="flex min-w-0 flex-[1_1_440px] justify-center">
              <BookShelf />
            </div>
          </div>
        </section>

        {/* What it does */}
        <section aria-labelledby="home-cap" className="px-4 pt-20 pb-20 sm:px-6 sm:pt-[88px]">
          <div className="mx-auto flex max-w-[1200px] flex-col items-center gap-12">
            <SectionTitle id="home-cap">{`${BRAND_NAME} có thể làm gì cho bạn?`}</SectionTitle>
            <div className="grid w-full grid-cols-[repeat(auto-fit,minmax(min(300px,100%),1fr))] gap-8">
              {CAPABILITIES.map((c, i) => {
                const Icon = CAP_ICONS[i] ?? FileText;
                return (
                  <article
                    key={c.title}
                    className="frame-inner flex flex-col items-center gap-4 bg-bg px-[38px] pt-11 pb-[46px] text-center"
                  >
                    <span
                      aria-hidden="true"
                      className={cn(
                        "flex size-[78px] items-center justify-center rounded-full text-accent-solid-fg shadow-[0_0_0_4px_var(--bg),0_0_0_5px_var(--gold)]",
                        c.graph ? "bg-graph" : "bg-accent-solid",
                      )}
                    >
                      <Icon className="size-8" strokeWidth={1.5} />
                    </span>
                    <h3 className="font-display text-[28px] leading-[1.2] font-bold">{c.title}</h3>
                    <p className="text-lg leading-[1.65] text-fg-2">{c.text}</p>
                  </article>
                );
              })}
            </div>
          </div>
        </section>

        {/* How it works */}
        <section
          id="cach-hoat-dong"
          aria-labelledby="home-steps"
          className="scroll-mt-24 border-y bg-surface-2 px-4 py-20 sm:px-6"
        >
          <div className="mx-auto flex max-w-[1200px] flex-col items-center gap-12">
            <SectionTitle id="home-steps">Mỗi câu trả lời đi qua 5 bước</SectionTitle>
            <ol className="grid w-full grid-cols-[repeat(auto-fit,minmax(min(200px,100%),1fr))] gap-7">
              {STEPS.map((s) => (
                <li key={s.numeral} className="flex flex-col items-center gap-2.5 text-center">
                  <span className="font-display text-lg text-fg-muted italic">Chương</span>
                  <span
                    className={cn(
                      "font-display text-[52px] leading-[0.9] font-bold",
                      s.graph ? "text-graph" : "text-accent",
                    )}
                  >
                    {s.numeral}
                  </span>
                  <h3 className={cn("mt-1 text-[21px] font-semibold", s.graph && "text-graph")}>{s.title}</h3>
                  <p className="text-[17px] leading-[1.6] text-fg-2">{s.text}</p>
                </li>
              ))}
            </ol>
          </div>
        </section>

        {/* Scope */}
        <section id="pham-vi" aria-labelledby="home-scope" className="scroll-mt-24 px-4 py-20 sm:px-6 sm:py-[88px]">
          <div className="mx-auto flex max-w-[1100px] flex-col items-center gap-[22px]">
            <SectionTitle id="home-scope">{`Văn bản ${BRAND_NAME} hỗ trợ`}</SectionTitle>
            <div className="mt-5 grid w-full grid-cols-[repeat(auto-fit,minmax(min(380px,100%),1fr))] gap-6">
              {laws.map((d) => (
                <div
                  key={d.number}
                  className="relative flex flex-col gap-1.5 border border-t-4 border-border border-t-accent-solid bg-bg bg-[repeating-linear-gradient(0deg,transparent_0,transparent_31px,var(--surface-2)_31px,var(--surface-2)_32px)] px-[26px] pt-[22px] pb-7"
                >
                  <span className="text-sm text-fg-muted italic">Luật · {d.number}</span>
                  <strong className="font-display text-[28px] font-bold">{d.name}</strong>
                  <span className="text-[17px] text-fg-2">Hiệu lực từ {d.effectiveFrom}</span>
                  <span
                    aria-hidden="true"
                    className="absolute bottom-2.5 left-1/2 -ml-1.5 size-3 rounded-full border bg-bg-2"
                  />
                </div>
              ))}
            </div>
            <div className="mt-2 flex w-full flex-col gap-3">
              <h3 className="text-lg font-semibold text-fg-muted italic">{guides.length} văn bản hướng dẫn thi hành</h3>
              <ul className="grid grid-cols-[repeat(auto-fit,minmax(min(190px,100%),1fr))] gap-3">
                {guides.map((d) => (
                  <li
                    key={d.number}
                    className={cn(
                      "border border-t-[3px] border-border bg-bg px-4 py-3 text-lg",
                      d.note ? "border-t-accent-solid" : "border-t-gold",
                    )}
                  >
                    {d.name}
                    {d.note && <span className="text-accent italic"> · {d.note}</span>}
                  </li>
                ))}
              </ul>
            </div>
            <p className="mt-[18px] max-w-[680px] text-center text-[19px] leading-[1.6] text-fg-2 italic">
              Câu hỏi ngoài phạm vi nhận câu trả lời “Không tìm thấy căn cứ” thay vì một câu trả lời phỏng đoán.
            </p>
            <Link
              to="/register"
              className="mt-2 inline-flex min-h-14 items-center bg-accent-solid px-10 text-xl font-semibold text-accent-solid-fg outline outline-1 outline-offset-4 outline-accent-solid hover:brightness-110"
            >
              Đăng ký sử dụng
            </Link>
          </div>
        </section>
      </main>

      <footer className="border-t-4 border-double border-leather-border bg-leather text-leather-muted">
        <div className="mx-auto flex max-w-[1200px] flex-wrap justify-between gap-6 px-6 py-10 text-base leading-[1.7]">
          <div className="flex max-w-[480px] flex-col gap-2">
            <span className="font-display text-[28px] font-bold text-leather-fg-strong">{BRAND_NAME}</span>
            <span>
              Đồ án tốt nghiệp GraphRAG-PhoBERT-LegalQA. Thông tin chỉ nhằm tra cứu, không thay thế tư vấn pháp lý.
            </span>
          </div>
          <div className="flex flex-col gap-1">
            <Link to="/chat" className="inline-flex min-h-8 items-center text-leather-fg-strong hover:underline">
              Hỏi đáp
            </Link>
            <Link to="/documents" className="inline-flex min-h-8 items-center text-leather-fg-strong hover:underline">
              Tra cứu văn bản
            </Link>
            <span className="italic">Dữ liệu đến {cutoff}</span>
          </div>
        </div>
      </footer>
    </div>
  );
}
