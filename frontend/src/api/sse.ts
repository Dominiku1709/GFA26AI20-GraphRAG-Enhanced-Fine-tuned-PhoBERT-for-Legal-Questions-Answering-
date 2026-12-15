// POST …/messages as SSE (PRD_FRONTEND 10.4, contract 4). Never re-sends the POST: a retry would ask the question twice.
import { fetchEventSource } from "@microsoft/fetch-event-source";

import { useAuthStore } from "@/stores/auth";

import { toApiError } from "./errors";
import type { AnswerMode, AssistantMessage, Generator, SseDone, SseError, SseMessageCreated, SseStatus } from "./types";

export interface StreamHandlers {
  created: (data: SseMessageCreated) => void;
  status: (data: SseStatus) => void;
  answer: (data: AssistantMessage) => void;
  done: (data: SseDone) => void;
  error: (data: SseError) => void;
}

/**
 * Resolves "ended" after `done` or `error`, "dropped" when the stream broke (network, closed early) or never opened
 * because of the network. Rejects with ApiError when the server refused before opening the stream (4xx/503).
 * Aborting via `signal` resolves "ended".
 */
export async function streamAnswer(opts: {
  conversationId: string;
  content: string;
  generator: Generator;
  mode: AnswerMode;
  /** Sent only with doc_check (contract 8.22: other modes stay byte-identical to v2.2.0). */
  attachmentIds?: string[];
  debug: boolean;
  signal: AbortSignal;
  handlers: StreamHandlers;
}): Promise<"ended" | "dropped"> {
  const { conversationId, content, generator, mode, attachmentIds, debug, signal, handlers } = opts;
  const token = useAuthStore.getState().session?.token;
  const base = import.meta.env.VITE_API_BASE_URL ?? "/api/v1";
  let ended = false;
  let refused: unknown = null;

  try {
    await fetchEventSource(`${base}/conversations/${conversationId}/messages`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        Accept: "text/event-stream",
        "X-Request-Id": crypto.randomUUID(),
        ...(token && { Authorization: `Bearer ${token}` }),
      },
      body: JSON.stringify({
        content,
        generator,
        mode,
        debug,
        ...(mode === "doc_check" && { attachment_ids: attachmentIds ?? [] }),
      }),
      signal,
      openWhenHidden: true, // otherwise the library closes and re-POSTs when the tab is hidden
      async onopen(res) {
        if (res.ok && res.headers.get("Content-Type")?.startsWith("text/event-stream")) return;
        refused = await toApiError(res);
        throw refused;
      },
      onmessage(ev) {
        if (!ev.data) return;
        const data: unknown = JSON.parse(ev.data);
        switch (ev.event) {
          case "message.created":
            return handlers.created(data as SseMessageCreated);
          case "status":
            return handlers.status(data as SseStatus);
          case "answer":
            return handlers.answer(data as AssistantMessage);
          case "done":
            ended = true;
            return handlers.done(data as SseDone);
          case "error":
            ended = true;
            return handlers.error(data as SseError);
          default:
            console.warn("Unknown SSE event", ev.event);
        }
      },
      onerror(err) {
        throw err; // stop: fetchEventSource would otherwise retry the POST
      },
    });
  } catch {
    if (refused === null) return signal.aborted ? "ended" : "dropped";
    if ((refused as { status?: number }).status === 401) useAuthStore.getState().logout({ expired: true });
    throw refused;
  }
  return ended || signal.aborted ? "ended" : "dropped";
}
