import { ArrowRight } from "lucide-react";
import { Link, useNavigate } from "react-router";

import { Logo } from "@/components/brand/Logo";
import { TopBar } from "@/components/layout/TopBar";
import { conversations, meta } from "@/dummy/data";
import { HealthPill } from "@/features/system/HealthPill";

import { Composer } from "./Composer";

const SAMPLES = [
  { label: "ĐỊNH NGHĨA", question: "Dữ liệu cá nhân nhạy cảm gồm những loại nào?" },
  { label: "MỨC PHẠT", question: "Mua bán dữ liệu cá nhân trái phép bị phạt bao nhiêu tiền?" },
  { label: "THỜI HẠN", question: "Bị lộ dữ liệu khách hàng thì phải báo cho ai trong bao lâu?" },
  { label: "HƯỚNG DẪN THI HÀNH", question: "Hồ sơ xin giấy phép kinh doanh sản phẩm an ninh mạng gồm những gì?" },
];

/** PRD_FRONTEND 9.4. */
export default function NewChatPage() {
  const navigate = useNavigate();
  // Dummy: "sending" opens the example conversation with an answered question (real send in FS4).
  const send = () => navigate(`/c/${conversations[1]?.id ?? ""}`);

  return (
    <>
      <TopBar title="Cuộc trò chuyện mới" right={<HealthPill />} />
      <div className="min-h-0 flex-1 overflow-y-auto px-4 py-8 lg:px-8">
        <div className="mx-auto flex max-w-[820px] flex-col items-center text-center">
          <Logo size={56} />
          <h2 className="mt-5 text-2xl font-bold sm:text-[30px] sm:leading-tight">
            Hỏi về bảo vệ dữ liệu cá nhân và an ninh mạng
          </h2>
          <p className="mt-3 max-w-xl text-fg-2">
            Mỗi câu trả lời đều dẫn tới điều, khoản cụ thể và được kiểm tra trích dẫn trước khi hiển thị.
          </p>
          <div className="mt-5 flex flex-wrap justify-center gap-2 text-[13px]">
            <span className="rounded-full bg-surface-2 px-3 py-1.5 text-fg-2">
              Luật BVDLCN 91/2025 · Luật ANM 116/2025
            </span>
            <span className="rounded-full bg-surface-2 px-3 py-1.5 text-fg-2">
              {meta.corpus.in_force_document_count - 2} nghị định, thông tư hướng dẫn
            </span>
            <Link
              to="/documents"
              className="inline-flex items-center gap-1 rounded-full bg-accent-soft px-3 py-1.5 font-semibold text-accent"
            >
              Xem danh sách văn bản <ArrowRight aria-hidden="true" className="size-3.5" />
            </Link>
          </div>

          <ul className="mt-8 grid w-full grid-cols-1 gap-3 text-left sm:grid-cols-2">
            {SAMPLES.map((s) => (
              <li key={s.label}>
                <button
                  type="button"
                  onClick={send}
                  className="h-full w-full rounded-card border bg-surface p-4 text-left hover:border-border-strong hover:bg-surface-2"
                >
                  <span className="block text-xs font-semibold tracking-[.06em] text-accent">{s.label}</span>
                  <span className="mt-1.5 block text-[15px] font-medium">{s.question}</span>
                </button>
              </li>
            ))}
          </ul>
        </div>
      </div>
      <Composer placeholder="Nhập câu hỏi về Luật BVDLCN hoặc Luật An ninh mạng…" onSubmit={send} />
    </>
  );
}
