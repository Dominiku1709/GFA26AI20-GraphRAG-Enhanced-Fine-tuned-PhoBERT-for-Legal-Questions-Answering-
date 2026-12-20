import { ArrowDown } from "lucide-react";
import { useEffect, useLayoutEffect, useRef, useState } from "react";
import { useNavigate, useParams } from "react-router";
import { toast } from "sonner";

import { ApiError } from "@/api/errors";
import type { AssistantMessage as AssistantMessageT, Message, UserMessage } from "@/api/types";
import { TopBar } from "@/components/layout/TopBar";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import { LoadError } from "@/features/system/LoadError";
import { useMeta } from "@/features/system/useMeta";
import { formatDate, vnDay } from "@/lib/format";
import {
  abortStreamLater,
  type ConvStream,
  IDLE,
  keepStream,
  recoveryBaseSeconds,
  type StageState,
  useStreamsStore,
} from "@/stores/streams";

import { fetchMessage, flatten, sendQuestion, updateMessage, useConversation, useMessages } from "./api";
import { AssistantMessage, UserBubble } from "./AssistantMessage";
import { MessageFiles } from "./AttachmentTray";
import { Composer } from "./Composer";

const NEAR_BOTTOM_PX = 120;
const POLL_MS = 2000;

const isPending = (m: Message): m is AssistantMessageT => m.role === "assistant" && m.state === "pending";

/**
 * Polls pending answers every 2 s until they complete or fail (PRD_FRONTEND 10.4): after a dropped stream, and
 * when a conversation is reopened while an answer is still being made. Gives up at the FD25 deadline.
 */
function useRecovery(conversationId: string, messages: Message[], stream: ConvStream) {
  const pending = messages.filter(isPending);
  const pendingIds = pending.map((m) => m.id);
  // An answer found pending on reload: the longest limit of the modes waiting (FD25).
  const baseS = Math.max(0, ...pending.map((m) => recoveryBaseSeconds(m.mode)));
  const live = stream.phase === "sending" || stream.phase === "streaming";
  const deadline = stream.phase === "recovering" ? stream.deadline : null;
  const [round, setRound] = useState(0);
  const [expired, setExpired] = useState<string | null>(null);
  const key = pendingIds.join(",");
  const run = `${key}|${round}`; // a new set of pending answers, or "Tải lại", starts a fresh wait

  useEffect(() => {
    if (live || !key) return;
    const until = deadline ?? Date.now() + baseS * 1000;
    const timer = setInterval(async () => {
      if (Date.now() > until) {
        clearInterval(timer);
        setExpired(run);
        return;
      }
      for (const id of key.split(",")) {
        try {
          const message = await fetchMessage(conversationId, id);
          if (message.role === "assistant" && message.state !== "pending") {
            updateMessage(conversationId, id, () => message);
            useStreamsStore.getState().dispatch(conversationId, { type: "reset" });
          }
        } catch {
          // offline for a moment: try again next round
        }
      }
    }, POLL_MS);
    return () => clearInterval(timer);
  }, [conversationId, live, key, deadline, run, baseS]);

  return { timedOut: key !== "" && expired === run, retry: () => setRound((r) => r + 1) };
}

/** Progress shown on a pending answer: the live stream's, or a neutral one for an answer found pending on reload. */
function progressOf(m: AssistantMessageT, stream: ConvStream): StageState {
  if ((stream.phase === "streaming" || stream.phase === "recovering") && stream.assistantId === m.id) {
    return stream.progress;
  }
  const at = Date.parse(m.created_at);
  // shortcut: the stage of an answer found pending on reload is unknown (no SSE); "analyzing" until it completes.
  return { stage: "analyzing", queuePosition: null, etaSeconds: null, etaAt: at, startedAt: at, regenerated: false };
}

/** PRD_FRONTEND 9.5. */
export default function ConversationPage() {
  const { conversationId = "" } = useParams();
  const conversation = useConversation(conversationId);
  const history = useMessages(conversationId);
  const stream = useStreamsStore((s) => s.byConversation[conversationId] ?? IDLE);
  const returned = useStreamsStore((s) => s.returned[conversationId]);
  const meta = useMeta();
  const messages = flatten(history.data);
  // contract: only the answer carries `attachment_ids`; they are shown under the question it replies to
  const filesOf = new Map(
    messages.flatMap((m) =>
      m.role === "assistant" && m.attachment_ids.length > 0 ? [[m.reply_to, m.attachment_ids]] : [],
    ),
  );
  const recovery = useRecovery(conversationId, messages, stream);

  // PRD_FRONTEND 9.10: a deleted / unknown conversation ⇒ toast and back to /chat.
  const navigate = useNavigate();
  const gone = conversation.error instanceof ApiError && conversation.error.code === "NOT_FOUND";
  useEffect(() => {
    if (!gone) return;
    toast("Cuộc trò chuyện không còn tồn tại.");
    navigate("/chat", { replace: true });
  }, [gone, navigate]);

  // Leaving the conversation aborts its stream on the client; the server still finishes and stores the answer.
  useEffect(() => {
    keepStream(conversationId);
    return () => abortStreamLater(conversationId);
  }, [conversationId]);

  const scroller = useRef<HTMLDivElement>(null);
  const nearBottom = useRef(true);
  const prevHeight = useRef<number | null>(null);
  const lastId = messages.at(-1)?.id;
  // "Tin nhắn mới ↓" when the reader is scrolled up and a message arrived after the last one seen at the bottom.
  const [scrolledUp, setScrolledUp] = useState(false);
  const [seenId, setSeenId] = useState(lastId);
  const newBelow = scrolledUp && lastId !== seenId;
  const toBottom = () => {
    const el = scroller.current;
    if (el) el.scrollTop = el.scrollHeight;
  };

  // Open at the bottom; afterwards follow new content only when the reader is near the bottom.
  const stageKey = stream.phase === "streaming" ? stream.progress.stage : stream.phase;
  useLayoutEffect(() => {
    const el = scroller.current;
    if (!el) return;
    if (prevHeight.current !== null) {
      // Older messages were added at the top: keep what the reader was looking at in place.
      el.scrollTop += el.scrollHeight - prevHeight.current;
      prevHeight.current = null;
    } else if (nearBottom.current) {
      el.scrollTop = el.scrollHeight;
    }
  }, [lastId, stageKey, messages.length]);
  useLayoutEffect(() => {
    nearBottom.current = true;
    toBottom();
  }, [conversationId]);
  // Content growing in place (an answer being typed out, FD27) also keeps a reader at the bottom there.
  const list = useRef<HTMLOListElement>(null);
  useEffect(() => {
    const el = list.current;
    if (!el) return;
    const observer = new ResizeObserver(() => {
      if (nearBottom.current && prevHeight.current === null) toBottom();
    });
    observer.observe(el);
    return () => observer.disconnect();
  }, []);

  const onScroll = () => {
    const el = scroller.current;
    if (!el) return;
    nearBottom.current = el.scrollHeight - el.scrollTop - el.clientHeight <= NEAR_BOTTOM_PX;
    setScrolledUp(!nearBottom.current);
    if (nearBottom.current) setSeenId(lastId);
    if (el.scrollTop < 40 && history.hasNextPage && !history.isFetchingNextPage) {
      prevHeight.current = el.scrollHeight;
      void history.fetchNextPage();
    }
  };

  const latest = [...messages]
    .reverse()
    .find((m): m is AssistantMessageT => m.role === "assistant" && m.state === "completed" && m.as_of !== null);
  const asOf = latest?.as_of ?? vnDay(new Date());
  const busy = stream.phase !== "idle" || messages.some(isPending);
  const send = (content: string) => void sendQuestion(conversationId, content);
  const retryOf = (m: AssistantMessageT) => {
    const question = messages.find((q): q is UserMessage => q.role === "user" && q.id === m.reply_to);
    return question ? () => send(question.content) : undefined;
  };

  return (
    <>
      <TopBar
        title={conversation.data ? (conversation.data.title ?? "Cuộc trò chuyện mới") : ""}
        subtitle={
          meta && `Áp dụng pháp luật tại ngày ${formatDate(asOf)} · Dữ liệu đến ${formatDate(meta.corpus.cutoff_date)}`
        }
      />
      <div className="relative flex min-h-0 flex-1 flex-col">
        <div ref={scroller} onScroll={onScroll} className="min-h-0 flex-1 overflow-y-auto px-4 pt-9 pb-7 lg:px-8">
          {history.isPending && (
            <div
              className="mx-auto flex max-w-[860px] flex-col gap-7"
              role="status"
              aria-busy="true"
              aria-label="Đang tải tin nhắn"
            >
              <Skeleton className="ml-auto h-16 w-2/3" />
              <Skeleton className="h-48 w-full" />
            </div>
          )}
          {history.isError && <LoadError onRetry={() => void history.refetch()} />}
          {history.isFetchingNextPage && <Skeleton className="mx-auto mb-6 h-10 max-w-[860px]" />}
          <ol ref={list} className="mx-auto flex max-w-[860px] flex-col gap-7" aria-label="Tin nhắn">
            {messages.map((m) => (
              <li key={m.id}>
                {m.role === "user" ? (
                  <>
                    <UserBubble content={m.content} />
                    <MessageFiles conversationId={conversationId} ids={filesOf.get(m.id) ?? []} />
                  </>
                ) : (
                  <AssistantMessage
                    msg={m}
                    stage={m.state === "pending" ? progressOf(m, stream) : undefined}
                    onRetry={m.state === "failed" ? retryOf(m) : undefined}
                  />
                )}
              </li>
            ))}
          </ol>
          {recovery.timedOut && (
            <div role="alert" className="mx-auto mt-6 flex max-w-[860px] flex-wrap items-center gap-3 text-[17px]">
              Chưa nhận được câu trả lời. Hãy tải lại sau.
              <Button variant="secondary" size="sm" onClick={recovery.retry}>
                Tải lại
              </Button>
            </div>
          )}
        </div>
        {newBelow && (
          <Button
            variant="secondary"
            size="sm"
            onClick={toBottom}
            className="absolute bottom-3 left-1/2 -translate-x-1/2 shadow-md"
          >
            Tin nhắn mới <ArrowDown aria-hidden="true" className="size-4" />
          </Button>
        )}
      </div>
      <Composer
        key={returned?.content ?? ""}
        initialValue={returned?.content}
        error={returned?.error}
        placeholder="Hỏi tiếp về Luật BVDLCN hoặc Luật An ninh mạng…"
        busy={busy}
        onSubmit={send}
        conversationId={conversationId}
      />
    </>
  );
}
