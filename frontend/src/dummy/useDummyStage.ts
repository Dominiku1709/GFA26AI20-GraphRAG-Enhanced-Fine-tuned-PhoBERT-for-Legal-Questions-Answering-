import { useEffect, useState } from "react";

import type { Stage } from "@/api/types";
import type { StageState } from "@/features/chat/StageProgress";

// FS1 dummy: replays the stage order of contract/examples/sse_answered.txt in a loop (real SSE in FS4).
const SEQUENCE: { stage: Stage; queuePosition: number | null; etaSeconds: number | null }[] = [
  { stage: "queued", queuePosition: 2, etaSeconds: 29 },
  { stage: "queued", queuePosition: 1, etaSeconds: 15 },
  { stage: "analyzing", queuePosition: null, etaSeconds: null },
  { stage: "retrieving", queuePosition: null, etaSeconds: null },
  { stage: "expanding_graph", queuePosition: null, etaSeconds: null },
  { stage: "generating", queuePosition: null, etaSeconds: null },
  { stage: "verifying", queuePosition: null, etaSeconds: null },
];

export function useDummyStage(): StageState {
  const [i, setI] = useState(0);
  const [startedAt, setStartedAt] = useState(() => Date.now());
  useEffect(() => {
    const t = setInterval(() => {
      setI((v) => {
        const next = (v + 1) % SEQUENCE.length;
        if (next === 0) setStartedAt(Date.now());
        return next;
      });
    }, 2500);
    return () => clearInterval(t);
  }, []);
  const step = SEQUENCE[i] ?? SEQUENCE[0]!;
  return { ...step, startedAt };
}
