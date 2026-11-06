import { Link } from "react-router";

import { Logo } from "@/components/brand/Logo";

export default function NotFoundPage() {
  return (
    <main className="flex min-h-dvh flex-col items-center justify-center gap-4 p-6 text-center">
      <Logo size={48} />
      <h1 className="text-2xl font-bold">Không tìm thấy trang.</h1>
      <Link to="/" className="inline-flex min-h-11 items-center font-semibold text-accent hover:underline">
        Về trang chủ
      </Link>
    </main>
  );
}
