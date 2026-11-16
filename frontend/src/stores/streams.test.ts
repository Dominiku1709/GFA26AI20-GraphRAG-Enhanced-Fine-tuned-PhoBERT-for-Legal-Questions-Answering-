import { describe, expect, it } from "vitest";

import type { Stage } from "@/api/types";

import { type ConvStream, IDLE, RECOVERY_BASE_S, streamReducer, type StreamEvent } from "./streams";

const run = (events: StreamEvent[], from: ConvStream = IDLE) => events.reduce(streamReducer, from);
const status = (stage: Stage, extra: Partial<Extract<StreamEvent, { type: "status" }>> = {}): StreamEvent => ({
  type: "status",
  stage,
  queuePosition: null,
  etaSeconds: null,
  now: 3000,
  ...extra,
});

describe("streamReducer (PRD_FRONTEND 10.4)", () => {
  it("idle → sending → streaming, keeping the send time", () => {
    const s = run([
      { type: "send", now: 1000 },
      { type: "created", assistantId: "a1", now: 2000 },
    ]);
    expect(s).toMatchObject({
      phase: "streaming",
      assistantId: "a1",
      progress: { stage: "analyzing", startedAt: 1000 },
    });
  });

  it("status updates the stage; the queue ETA counts from when it arrived", () => {
    const s = run([
      { type: "send", now: 1000 },
      { type: "created", assistantId: "a1", now: 2000 },
      status("queued", { queuePosition: 2, etaSeconds: 30, now: 2500 }),
    ]);
    expect(s).toMatchObject({ progress: { stage: "queued", queuePosition: 2, etaSeconds: 30, etaAt: 2500 } });
  });

  it("remembers a regenerate after the stage moves on", () => {
    const s = run([
      { type: "send", now: 0 },
      { type: "created", assistantId: "a1", now: 0 },
      status("regenerating"),
      status("verifying"),
    ]);
    expect(s).toMatchObject({ progress: { stage: "verifying", regenerated: true } });
  });

  it.each<StreamEvent["type"]>(["answer", "error", "reset"])("%s ends the run", (type) => {
    const s = run([{ type: "send", now: 0 }, { type: "created", assistantId: "a1", now: 0 }, { type } as StreamEvent]);
    expect(s).toEqual(IDLE);
  });

  it("drop after message.created ⇒ recovering until 180 s + last ETA (FD25)", () => {
    const s = run([
      { type: "send", now: 0 },
      { type: "created", assistantId: "a1", now: 0 },
      status("queued", { queuePosition: 1, etaSeconds: 15 }),
      { type: "drop", now: 10_000 },
    ]);
    expect(s).toMatchObject({
      phase: "recovering",
      assistantId: "a1",
      deadline: 10_000 + (RECOVERY_BASE_S + 15) * 1000,
    });
  });

  it("drop before message.created ⇒ idle (nothing to poll; the history is reloaded)", () => {
    expect(
      run([
        { type: "send", now: 0 },
        { type: "drop", now: 1 },
      ]),
    ).toEqual(IDLE);
  });

  it("ignores events that do not fit the phase", () => {
    expect(run([status("retrieving")])).toEqual(IDLE);
    expect(run([{ type: "created", assistantId: "a1", now: 0 }])).toEqual(IDLE);
    expect(run([{ type: "drop", now: 0 }])).toEqual(IDLE);
  });
});
