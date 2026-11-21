// SSE sessions per conversation (PRD_FRONTEND 10.4): a pure reducer + a store. Side effects live in features/chat/api.ts.
import { create } from "zustand";

import type { AnswerMode, Stage } from "@/api/types";

export interface StageState {
  stage: Stage;
  queuePosition: number | null;
  etaSeconds: number | null;
  /** epoch ms when `etaSeconds` arrived (the countdown runs from there) */
  etaAt: number;
  /** epoch ms when the question was sent */
  startedAt: number;
  /** a regenerate happened earlier in this run */
  regenerated: boolean;
}

export type ConvStream =
  | { phase: "idle" }
  | { phase: "sending"; startedAt: number }
  | { phase: "streaming"; assistantId: string; progress: StageState }
  /** The stream broke after `message.created`: poll the answer until `deadline`. */
  | { phase: "recovering"; assistantId: string; progress: StageState; deadline: number };

export type StreamEvent =
  | { type: "send"; now: number }
  | { type: "created"; assistantId: string; now: number }
  | { type: "status"; stage: Stage; queuePosition: number | null; etaSeconds: number | null; now: number }
  | { type: "answer" }
  | { type: "error" }
  /** Closed without `done`/`error`, or network error after the request went out. */
  | { type: "drop"; now: number; mode: AnswerMode }
  | { type: "reset" };

// FD25: give up waiting (300 s for case analysis, 180 s for lookup) + the last ETA after the stream broke.
export const recoveryBaseSeconds = (mode: AnswerMode): number => (mode === "case_analysis" ? 300 : 180);

export function streamReducer(state: ConvStream, event: StreamEvent): ConvStream {
  switch (event.type) {
    case "send":
      return { phase: "sending", startedAt: event.now };
    case "created": {
      if (state.phase !== "sending") return state;
      const progress: StageState = {
        stage: "analyzing",
        queuePosition: null,
        etaSeconds: null,
        etaAt: event.now,
        startedAt: state.startedAt,
        regenerated: false,
      };
      return { phase: "streaming", assistantId: event.assistantId, progress };
    }
    case "status": {
      if (state.phase !== "streaming") return state;
      const { stage, queuePosition, etaSeconds, now } = event;
      const progress: StageState = {
        ...state.progress,
        stage,
        queuePosition,
        etaSeconds,
        etaAt: now,
        regenerated: state.progress.regenerated || stage === "regenerating",
      };
      return { ...state, progress };
    }
    case "answer":
    case "error":
    case "reset":
      return { phase: "idle" };
    case "drop": {
      if (state.phase === "streaming") {
        const eta = state.progress.etaSeconds ?? 0;
        return {
          phase: "recovering",
          assistantId: state.assistantId,
          progress: state.progress,
          deadline: event.now + (recoveryBaseSeconds(event.mode) + eta) * 1000,
        };
      }
      // No assistant id yet: nothing to poll; the caller reloads the history instead.
      return state.phase === "sending" ? { phase: "idle" } : state;
    }
  }
}

/** A question that could not be sent goes back into the composer, with the reason when it belongs under it. */
export interface Returned {
  content: string;
  error?: string;
}

interface StreamsState {
  byConversation: Record<string, ConvStream>;
  /** Send lock after 429 / 503 (epoch ms); rate limits are per user, so one lock for all conversations. */
  lockedUntil: number;
  returned: Record<string, Returned | undefined>;
  dispatch: (conversationId: string, event: StreamEvent) => void;
  lock: (seconds: number) => void;
  setReturned: (conversationId: string, returned: Returned | undefined) => void;
}

export const useStreamsStore = create<StreamsState>()((set) => ({
  byConversation: {},
  lockedUntil: 0,
  returned: {},
  dispatch: (conversationId, event) =>
    set((s) => ({
      byConversation: {
        ...s.byConversation,
        [conversationId]: streamReducer(s.byConversation[conversationId] ?? IDLE, event),
      },
    })),
  lock: (seconds) => set({ lockedUntil: Date.now() + seconds * 1000 }),
  setReturned: (conversationId, returned) => set((s) => ({ returned: { ...s.returned, [conversationId]: returned } })),
}));

export const IDLE: ConvStream = { phase: "idle" };

/** One AbortController per running stream (client side only: the server always finishes the answer). */
export const controllers = new Map<string, AbortController>();

const pendingAborts = new Map<string, ReturnType<typeof setTimeout>>();

/**
 * Leaving a conversation aborts its stream (client side). Deferred one tick so React StrictMode's
 * unmount/remount in development, and /chat → /chat/:id right after sending, do not cut a live stream.
 */
export function abortStreamLater(conversationId: string): void {
  pendingAborts.set(
    conversationId,
    setTimeout(() => {
      pendingAborts.delete(conversationId);
      const controller = controllers.get(conversationId);
      if (!controller) return;
      controller.abort();
      controllers.delete(conversationId);
      useStreamsStore.getState().dispatch(conversationId, { type: "reset" });
    }, 0),
  );
}

export function keepStream(conversationId: string): void {
  clearTimeout(pendingAborts.get(conversationId));
  pendingAborts.delete(conversationId);
}

export function abortAllStreams(): void {
  for (const [id, controller] of controllers) {
    controller.abort();
    useStreamsStore.getState().dispatch(id, { type: "reset" });
  }
  controllers.clear();
}
