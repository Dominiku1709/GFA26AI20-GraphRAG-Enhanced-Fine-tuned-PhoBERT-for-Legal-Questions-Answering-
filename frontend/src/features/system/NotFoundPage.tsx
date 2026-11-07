import { Link } from "react-router";

import { Logo } from "@/components/brand/Logo";
import { Ornament } from "@/components/brand/Ornament";

export default function NotFoundPage() {
  return (
    <main className="flex min-h-dvh flex-col items-center justify-center gap-4 bg-bg-2 p-6 text-center">
      <Logo size={56} />
      <h1 className="font-display text-[38px] font-semibold">Không tìm thấy trang.</h1>
      <Ornament />
      <Link
        to="/"
        className="inline-flex min-h-11 items-center text-lg font-semibold text-accent underline underline-offset-2 hover:text-accent-hover"
      >
        Về trang chủ
      </Link>
    </main>
  );
}
