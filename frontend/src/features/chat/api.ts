// Conversation messages and the ask flow (PRD_FRONTEND 9.5, 10.4).
import { type InfiniteData, useInfiniteQuery, useQuery } from "@tanstack/react-query";
import { toast } from "sonner";

import { api } from "@/api/client";
import { ApiError, mapErrorToUi } from "@/api/errors";
import { queryClient } from "@/api/queryClient";
import { queryKeys } from "@/api/queryKeys";
import { streamAnswer } from "@/api/sse";
import type { AnswerMode, AssistantMessage, Feedback, Message, MessagePage, Meta, UserMessage } from "@/api/types";
import { CASE_TEXTS } from "@/lib/caseLabels";
import { effectiveMode } from "@/lib/modes";
import { usePrefsStore } from "@/stores/prefs";
import { controllers, useStreamsStore } from "@/stores/streams";

import { dropSent, readyAttachmentIds, recheckTray } from "./attachments";

type Pages = InfiniteData<MessagePage, string | undefined>;

export function useConversation(conversationId: string) {
  return useQuery({
    queryKey: queryKeys.conversation(conversationId),
    queryFn: async () =>
      (await api.GET("/conversations/{conversation_id}", { params: { path: { conversation_id: conversationId } } }))
        .data!,
  });
}

/** First page = newest messages; each page is oldest-first (contract). Updated in place while streaming. */
export function useMessages(conversationId: string) {
  return useInfiniteQuery({
    queryKey: queryKeys.messages(conversationId),
    queryFn: async ({ pageParam }) =>
      (
        await api.GET("/conversations/{conversation_id}/messages", {
          params: { path: { conversation_id: conversationId }, query: { limit: 20, cursor: pageParam } },
        })
      ).data!,
    initialPageParam: undefined as string | undefined,
    getNextPageParam: (page) => page.next_cursor ?? undefined,
    staleTime: Infinity, // kept current by the stream and the recovery poll
  });
}

/** Oldest → newest across pages. */
export const flatten = (data: { pages: MessagePage[] } | undefined): Message[] =>
  data ? [...data.pages].reverse().flatMap((p) => p.items) : [];

function patchPages(conversationId: string, fn: (data: Pages) => Pages) {
  queryClient.setQueryData<Pages>(queryKeys.messages(conversationId), (data) => data && fn(data));
}

function appendNewest(conversationId: string, ...messages: Message[]) {
  patchPages(conversationId, (data) => ({
    ...data,
    pages: data.pages.map((p, i) => (i === 0 ? { ...p, items: [...p.items, ...messages] } : p)),
  }));
}

export function updateMessage(conversationId: string, id: string, fn: (m: Message) => Message) {
  patchPages(conversationId, (data) => ({
    ...data,
    pages: data.pages.map((p) => ({ ...p, items: p.items.map((m) => (m.id === id ? fn(m) : m)) })),
  }));
}

function removeMessage(conversationId: string, id: string) {
  patchPages(conversationId, (data) => ({
    ...data,
    pages: data.pages.map((p) => ({ ...p, items: p.items.filter((m) => m.id !== id) })),
  }));
}

/** A new conversation has no history: seed the cache so the page does not fetch an empty list. */
export function seedEmptyHistory(conversationId: string) {
  queryClient.setQueryData<Pages>(queryKeys.messages(conversationId), {
    pages: [{ items: [], next_cursor: null }],
    pageParams: [undefined],
  });
}

function pendingAnswer(id: string, user: UserMessage, mode: AnswerMode, attachmentIds: string[]): AssistantMessage {
  return {
    id,
    conversation_id: user.conversation_id,
    role: "assistant",
    reply_to: user.id,
    state: "pending",
    status: null,
    generator: null,
    content: null,
    effective_note: "",
    partial_refusal: false,
    as_of: null,
    citations: [],
    system_warnings: [],
    cache_hit: false,
    usage: null,
    timings_ms: null,
    feedback: null,
    error: null,
    debug: null,
    mode, // the server knows it from `pending` on (contract 5.5)
    case_analysis: null,
    attachment_ids: attachmentIds, // the server's pending answer has them too
    doc_check: null,
    created_at: new Date().toISOString(),
    completed_at: null,
  };
}

/** Answers received over SSE in this tab and not typed out yet (FD27): a fast answer can complete before its page. */
export const liveAnswers = new Set<string>();

const refreshLists = (conversationId: string) => {
  void queryClient.invalidateQueries({ queryKey: queryKeys.conversations });
  void queryClient.invalidateQueries({ queryKey: queryKeys.conversation(conversationId) });
};

/**
 * Sends a question and follows its SSE stream; at most one stream per conversation.
 * `notReadyRetried`: ENGINE_NOT_READY is retried once automatically (safe: the stream never opened).
 */
export async function sendQuestion(conversationId: string, content: string, notReadyRetried = false): Promise<void> {
  if (controllers.has(conversationId)) return;
  const { dispatch, lock, setReturned } = useStreamsStore.getState();
  const { generator, debugMode, mode: chosen, setMode } = usePrefsStore.getState();
  const mode = effectiveMode(chosen, queryClient.getQueryData<Meta>(queryKeys.meta)); // FD24
  const attachmentIds = mode === "doc_check" ? readyAttachmentIds(conversationId) : [];
  const controller = new AbortController();
  controllers.set(conversationId, controller);
  setReturned(conversationId, undefined);

  const tempId = `temp-${crypto.randomUUID()}`;
  appendNewest(conversationId, {
    id: tempId,
    conversation_id: conversationId,
    role: "user",
    content,
    created_at: new Date().toISOString(),
  });
  dispatch(conversationId, { type: "send", now: Date.now() });
  let assistantId: string | null = null;

  try {
    const result = await streamAnswer({
      conversationId,
      content,
      generator,
      mode,
      attachmentIds,
      debug: debugMode,
      signal: controller.signal,
      handlers: {
        created: (d) => {
          assistantId = d.assistant_message_id;
          dropSent(conversationId, attachmentIds);
          updateMessage(conversationId, tempId, () => d.user_message); // the stored, PII-masked question
          appendNewest(conversationId, pendingAnswer(d.assistant_message_id, d.user_message, mode, attachmentIds));
          dispatch(conversationId, { type: "created", assistantId: d.assistant_message_id, now: Date.now() });
          refreshLists(conversationId); // the server titles a conversation with its first question
        },
        status: (d) =>
          dispatch(conversationId, {
            type: "status",
            stage: d.stage,
            queuePosition: d.queue_position,
            etaSeconds: d.eta_seconds,
            now: Date.now(),
          }),
        answer: (m) => {
          liveAnswers.add(m.id);
          updateMessage(conversationId, m.id, () => m);
          dispatch(conversationId, { type: "answer" });
        },
        done: () => refreshLists(conversationId), // updated_at / ordering of the history
        error: (e) => {
          updateMessage(conversationId, e.assistant_message_id, (m) =>
            m.role === "assistant" ? { ...m, state: "failed", error: { code: e.code, message: e.message } } : m,
          );
          dispatch(conversationId, { type: "error" });
          refreshLists(conversationId);
        },
      },
    });
    if (result === "dropped") {
      if (assistantId) {
        dispatch(conversationId, { type: "drop", now: Date.now(), mode }); // ConversationPage polls the answer
      } else {
        // Broke before message.created: the server may or may not have the question.
        dispatch(conversationId, { type: "reset" });
        await queryClient.invalidateQueries({ queryKey: queryKeys.messages(conversationId) });
        const history = flatten(queryClient.getQueryData<Pages>(queryKeys.messages(conversationId)));
        if (!history.some((m) => m.role === "user" && m.content === content)) {
          setReturned(conversationId, { content });
          toast("Mất kết nối khi gửi câu hỏi. Vui lòng gửi lại.");
        }
      }
    }
  } catch (error) {
    // Refused before the stream opened (4xx / 503): nothing was stored.
    removeMessage(conversationId, tempId);
    dispatch(conversationId, { type: "reset" });
    controllers.delete(conversationId);
    let ui = mapErrorToUi(error);
    if (error instanceof ApiError && error.code === "MODE_UNAVAILABLE") {
      ui = { kind: "toast", message: `Chế độ ${CASE_TEXTS.mode[mode].toLowerCase()} đang tạm tắt.` };
      setMode("lookup"); // FD24: back to "Tra cứu"; the question returns to the composer below
      void queryClient.invalidateQueries({ queryKey: queryKeys.meta });
    }
    if (error instanceof ApiError && error.code.startsWith("ATTACHMENT_")) void recheckTray(conversationId);
    if (ui.kind === "toast" && ui.retryOnce && !notReadyRetried) {
      toast(ui.message);
      setTimeout(() => void sendQuestion(conversationId, content, true), (ui.retryAfter ?? 5) * 1000);
      return;
    }
    if (ui.kind !== "none" && ui.retryAfter) lock(ui.retryAfter);
    if (ui.kind === "toast") toast(ui.message);
    if (error instanceof ApiError && error.code === "NOT_FOUND") {
      void queryClient.invalidateQueries({ queryKey: queryKeys.conversation(conversationId) }); // page sends to /chat
      return;
    }
    // INPUT_EMPTY / INPUT_TOO_LONG go under the composer; a rate limit shows as the countdown there instead.
    setReturned(conversationId, { content, error: ui.kind === "inline" && !ui.retryAfter ? ui.message : undefined });
  } finally {
    if (controllers.get(conversationId) === controller) controllers.delete(conversationId);
  }
}

/** An empty conversation: on the first question (FD10) or the first attached file (FDK1). */
export async function createConversation(): Promise<string> {
  const { data } = await api.POST("/conversations", { body: {} });
  seedEmptyHistory(data!.id);
  void queryClient.invalidateQueries({ queryKey: queryKeys.conversations });
  return data!.id;
}

/** Creates the conversation on the first question (FD10), then streams; resolves with the new id. */
export async function startConversation(content: string): Promise<string> {
  const id = await createConversation();
  void sendQuestion(id, content);
  return id;
}

/** One answer with its `debug` block, for the technical panel (PRD_FRONTEND 9.8: always asked for). */
export function useDebugMessage(conversationId: string, messageId: string) {
  return useQuery({
    queryKey: queryKeys.debug(messageId),
    queryFn: async () =>
      (
        await api.GET("/conversations/{conversation_id}/messages/{message_id}", {
          params: { path: { conversation_id: conversationId, message_id: messageId }, query: { include_debug: true } },
        })
      ).data!,
  });
}

export async function fetchMessage(conversationId: string, messageId: string): Promise<Message> {
  const { data } = await api.GET("/conversations/{conversation_id}/messages/{message_id}", {
    params: { path: { conversation_id: conversationId, message_id: messageId } },
  });
  return data!;
}

/** Last rating request per message: the next one waits for it, so the server sees clicks in order. */
const ratings = new Map<string, Promise<void>>();

/**
 * Rates an answer: PUT a score (with an optional note), or DELETE with `null` (PRD_FRONTEND 9.5.4).
 * The cache changes at once and is not overwritten by the reply (a later click may already have changed it);
 * on error it goes back to what it was before this click, with a toast.
 */
export function rateAnswer(msg: AssistantMessage, score: 1 | -1 | null, note: string | null = null): Promise<void> {
  const previous = msg.feedback;
  const show = (feedback: Feedback | null) =>
    updateMessage(msg.conversation_id, msg.id, (m) => (m.role === "assistant" ? { ...m, feedback } : m));
  show(score === null ? null : { message_id: msg.id, score, note, updated_at: new Date().toISOString() });
  const path = { params: { path: { message_id: msg.id } } };
  const send = async () => {
    try {
      if (score === null) await api.DELETE("/messages/{message_id}/feedback", path);
      else await api.PUT("/messages/{message_id}/feedback", { ...path, body: { score, note } });
    } catch (error) {
      show(previous);
      const ui = mapErrorToUi(error);
      if (ui.kind !== "none") toast(ui.message);
    }
  };
  const run = (ratings.get(msg.id) ?? Promise.resolve()).then(send);
  ratings.set(msg.id, run);
  return run;
}
