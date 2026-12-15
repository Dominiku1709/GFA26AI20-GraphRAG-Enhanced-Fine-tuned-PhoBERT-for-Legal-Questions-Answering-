import { BookOpen, CircleHelp } from "lucide-react";
import { useState } from "react";
import { Link, useNavigate } from "react-router";

import { BRAND_NAME } from "@/components/brand/brand";
import { Logo } from "@/components/brand/Logo";
import { Ornament } from "@/components/brand/Ornament";
import { TopBar } from "@/components/layout/TopBar";
import { toast } from "sonner";

import { mapErrorToUi } from "@/api/errors";
import { useMeta } from "@/features/system/useMeta";
import type { AnswerMode } from "@/api/types";
import { formatDate, vnDay } from "@/lib/format";
import { usePrefsStore } from "@/stores/prefs";

import { useStreamsStore } from "@/stores/streams";

import { createConversation, startConversation } from "./api";
import { Composer } from "./Composer";
import { ExperimentalTag, useCaseEnabled } from "./ModeToggle";

const SAMPLES: { label: string; question: string; mode: AnswerMode }[] = [
  { label: "ĐỊNH NGHĨA", question: "Dữ liệu cá nhân nhạy cảm gồm những loại nào?", mode: "lookup" },
  { label: "MỨC PHẠT", question: "Mua bán dữ liệu cá nhân trái phép bị phạt bao nhiêu tiền?", mode: "lookup" },
  { label: "THỜI HẠN", question: "Bị lộ dữ liệu khách hàng thì phải báo cho ai trong bao lâu?", mode: "lookup" },
  {
    label: "HƯỚNG DẪN THI HÀNH",
    question: "Hồ sơ xin giấy phép kinh doanh sản phẩm an ninh mạng gồm những gì?",
    mode: "lookup",
  },
  {
    label: "TÌNH HUỐNG",
    question:
      "Ứng dụng giao đồ ăn gửi tin nhắn hỏi khách có đồng ý cho dùng dữ liệu để gửi quảng cáo không. Nhiều khách không trả lời, công ty coi như họ đã đồng ý và bắt đầu gửi quảng cáo. Làm vậy có đúng luật không?",
    mode: "case_analysis",
  },
  {
    label: "TÌNH HUỐNG",
    question:
      "Công ty tôi bán danh sách số điện thoại khách hàng cho đối tác với giá 50 triệu đồng, không hỏi ý kiến khách. Như vậy có vi phạm không?",
    mode: "case_analysis",
  },
];

const PILL =
  "inline-flex min-h-11 items-center gap-2.5 border border-gold bg-surface px-[18px] text-[17px] text-fg hover:bg-surface-2";

/** PRD_FRONTEND 9.4 (`/chat`). */
export default function NewChatPage() {
  const navigate = useNavigate();
  const meta = useMeta();
  const [starting, setStarting] = useState(false);
  const caseEnabled = useCaseEnabled();
  const setMode = usePrefsStore((s) => s.setMode);
  // FD10: the conversation is created with the first question, then the page moves to it while it streams.
  const send = async (content: string) => {
    setStarting(true);
    try {
      navigate(`/chat/${await startConversation(content)}`);
    } catch (error) {
      const ui = mapErrorToUi(error);
      if (ui.kind !== "none") toast(ui.message);
      setStarting(false);
    }
  };
  // FDK1: a file needs a conversation to go to; the draft question follows to the new page.
  const attachHere = async (draft: string) => {
    const id = await createConversation();
    if (draft.trim()) useStreamsStore.getState().setReturned(id, { content: draft });
    navigate(`/chat/${id}`);
    return id;
  };

  return (
    <>
      <TopBar
        title="Cuộc trò chuyện mới"
        subtitle={
          meta &&
          `Áp dụng pháp luật tại ngày ${formatDate(vnDay(new Date()))} · Dữ liệu đến ${formatDate(meta.corpus.cutoff_date)}`
        }
      />
      <div className="min-h-0 flex-1 overflow-y-auto px-4 pt-12 pb-8 sm:pt-20 lg:px-8">
        <div className="mx-auto flex max-w-[860px] flex-col items-center gap-5 text-center">
          <Logo size={60} />
          <h2 className="font-display text-[34px] leading-[1.1] font-semibold sm:text-[44px]">
            {BRAND_NAME} sẵn sàng trợ giúp bạn!
          </h2>
          <Ornament />
          <p className="max-w-xl text-lg text-fg-2">
            Mỗi câu trả lời đều dẫn tới điều, khoản cụ thể và được kiểm tra trích dẫn trước khi hiển thị.
          </p>
          <div className="mt-1 flex flex-wrap justify-center gap-3.5">
            <Link to="/#cach-hoat-dong" className={PILL}>
              <CircleHelp aria-hidden="true" className="size-[18px] text-accent" strokeWidth={1.6} />
              Hướng dẫn sử dụng {BRAND_NAME} hiệu quả
            </Link>
            <Link to="/documents" className={PILL}>
              <BookOpen aria-hidden="true" className="size-[18px] text-accent" strokeWidth={1.6} />
              {meta && `${meta.corpus.in_force_document_count} `}văn bản {BRAND_NAME} hỗ trợ
            </Link>
          </div>

          <ul className="mt-6 grid w-full grid-cols-1 gap-4 text-left sm:grid-cols-2 lg:grid-cols-3">
            {SAMPLES.filter((s) => s.mode === "lookup" || caseEnabled).map((s) => (
              <li key={s.question}>
                <button
                  type="button"
                  disabled={starting}
                  onClick={() => {
                    setMode(s.mode); // a case card switches to "Phân tích tình huống" first (9.4)
                    void send(s.question);
                  }}
                  className="flex h-full w-full flex-col gap-1.5 border border-t-[3px] border-border border-t-gold bg-surface px-5 pt-4 pb-5 text-left hover:bg-surface-2"
                >
                  <span className="flex items-center gap-2">
                    <span className="group-label text-gold-strong">{s.label}</span>
                    {s.mode === "case_analysis" && <ExperimentalTag />}
                  </span>
                  <span className="text-lg leading-snug">{s.question}</span>
                </button>
              </li>
            ))}
          </ul>
        </div>
      </div>
      <Composer
        placeholder="Nhập câu hỏi về Luật BVDLCN hoặc Luật An ninh mạng…"
        busy={starting}
        onSubmit={(content) => void send(content)}
        ensureConversation={attachHere}
      />
    </>
  );
}
