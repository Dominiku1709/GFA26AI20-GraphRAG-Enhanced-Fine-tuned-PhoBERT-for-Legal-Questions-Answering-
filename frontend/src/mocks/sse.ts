// SSE for the mock (PRD_FRONTEND 10.9.5): parse contract sse_*.txt into frames, replay them as a ReadableStream.
import { noDelay } from "./scenarios";

export type Frame = { event: string; data: unknown } | { ping: true };

export interface Step {
  frame: Frame;
  /** Wait before this frame; default 300–900 ms, 2–4 s after `generating`. */
  gapMs?: number;
  /** Runs when the frame is due, even if the client has gone (the server always finishes and stores the answer). */
  effect?: () => void;
}

export function parseSse(text: string): Frame[] {
  return text
    .split(/\r?\n\r?\n/)
    .map((block) => block.trim())
    .filter(Boolean)
    .map((block): Frame => {
      if (block.startsWith(":")) return { ping: true };
      const event = /^event: (.*)$/m.exec(block)?.[1] ?? "message";
      const data = /^data: (.*)$/m.exec(block)?.[1];
      return { event, data: data === undefined ? null : JSON.parse(data) };
    });
}

export const isStage = (frame: Frame, stage: string): boolean =>
  "event" in frame && frame.event === "status" && (frame.data as { stage: string }).stage === stage;

const between = (min: number, max: number) => min + Math.random() * (max - min);
const sleep = (ms: number) => new Promise((resolve) => setTimeout(resolve, ms));
const encode = (frame: Frame) =>
  new TextEncoder().encode(
    "ping" in frame ? ": ping\n\n" : `event: ${frame.event}\ndata: ${JSON.stringify(frame.data)}\n\n`,
  );

/** Plays the steps then closes the stream (with or without `done`: that is up to the steps). */
export function sseStream(steps: Step[]): ReadableStream<Uint8Array> {
  let gone = false;
  return new ReadableStream<Uint8Array>({
    start(controller) {
      const send = (frame: Frame) => {
        if (gone) return;
        try {
          controller.enqueue(encode(frame));
        } catch {
          gone = true;
        }
      };
      void (async () => {
        let previous: Frame | undefined;
        for (const step of steps) {
          const generating = previous !== undefined && isStage(previous, "generating");
          let gap = step.gapMs ?? (generating ? between(2000, 4000) : between(300, 900));
          if (noDelay()) gap = step.gapMs ?? 50; // explicit gaps (the queue scenario) are what E2E checks
          if (gap > 3000) {
            await sleep(gap / 2);
            send({ ping: true });
            await sleep(gap / 2);
          } else {
            await sleep(gap);
          }
          step.effect?.();
          send(step.frame);
          previous = step.frame;
        }
        if (!gone) controller.close();
      })();
    },
    cancel() {
      gone = true;
    },
  });
}
