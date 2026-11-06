import { useLayoutEffect, useRef } from "react";
import { Navigate, useParams } from "react-router";

import type { AssistantMessage as AssistantMessageT } from "@/api/types";
import { TopBar } from "@/components/layout/TopBar";
import { getConversation, getMessages, meta } from "@/dummy/data";
import { useDummyStage } from "@/dummy/useDummyStage";
import { formatDate, vnDay } from "@/lib/format";
import { HealthPill } from "@/features/system/HealthPill";

import { AssistantMessage, UserBubble } from "./AssistantMessage";
import { Composer } from "./Composer";

/** PRD_FRONTEND 9.5. */
export default function ConversationPage() {
  const { conversationId = "" } = useParams();
  const conversation = getConversation(conversationId);
  const messages = getMessages(conversationId);
  const stage = useDummyStage();
  const scroller = useRef<HTMLDivElement>(null);

  // Open at the bottom (latest message).
  useLayoutEffect(() => {
    const el = scroller.current;
    if (el) el.scrollTop = el.scrollHeight;
  }, [conversationId]);

  if (!conversation) return <Navigate to="/" replace />;

  const latest = [...messages]
    .reverse()
    .find((m): m is AssistantMessageT => m.role === "assistant" && m.state === "completed");
  const asOf = latest?.as_of ?? vnDay(new Date());
  const busy = messages.some((m) => m.role === "assistant" && m.state === "pending");

  return (
    <>
      <TopBar
        title={conversation.title ?? "Cuộc trò chuyện mới"}
        subtitle={`Áp dụng pháp luật tại ngày ${formatDate(asOf)} · Dữ liệu đến ${formatDate(meta.corpus.cutoff_date)}`}
        right={<HealthPill />}
      />
      <div ref={scroller} className="min-h-0 flex-1 overflow-y-auto px-4 py-6 lg:px-8">
        <ol className="mx-auto flex max-w-[820px] flex-col gap-6" aria-label="Tin nhắn">
          {messages.map((m) => (
            <li key={m.id}>
              {m.role === "user" ? (
                <UserBubble content={m.content} />
              ) : (
                <AssistantMessage msg={m} stage={m.state === "pending" ? stage : undefined} />
              )}
            </li>
          ))}
        </ol>
      </div>
      <Composer placeholder="Hỏi tiếp về Luật BVDLCN hoặc Luật An ninh mạng…" busy={busy} />
    </>
  );
}
