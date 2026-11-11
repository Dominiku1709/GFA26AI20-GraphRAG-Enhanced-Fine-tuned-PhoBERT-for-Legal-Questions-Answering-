// Mock scenarios for POST …/messages (PRD_FRONTEND 10.9.4). Order: ?scenario= → localStorage → "answered".
import { db, save, storage } from "./db";

export const SCENARIOS = [
  "answered",
  "fallback",
  "refused",
  "partial_refusal",
  "llm_unavailable",
  "failed",
  "busy",
  "rate_limited",
  "not_ready",
  "queued",
  "drop",
  "random",
] as const;
export type Scenario = (typeof SCENARIOS)[number];

const KEY = "lqa.mockScenario";
let inMemory: Scenario = "answered"; // used where there is no localStorage (Vitest)

const isScenario = (s: string | null | undefined): s is Scenario => SCENARIOS.includes(s as Scenario);

export function currentScenario(): Scenario {
  const fromUrl = typeof location === "undefined" ? null : new URLSearchParams(location.search).get("scenario");
  if (isScenario(fromUrl)) return fromUrl;
  const stored = storage()?.getItem(KEY);
  return isScenario(stored) ? stored : inMemory;
}

export function setScenario(s: Scenario): void {
  inMemory = s;
  storage()?.setItem(KEY, s);
  db.notReadyServed = false; // `not_ready` fails the first question after it is chosen
  save();
}

/** `random` resolves to one of the four answer kinds. */
export function resolveScenario(s: Scenario): Exclude<Scenario, "random"> {
  if (s !== "random") return s;
  const kinds = ["answered", "fallback", "refused", "partial_refusal"] as const;
  return kinds[Math.floor(Math.random() * kinds.length)]!;
}

/** E2E sets localStorage["lqa.mockNoDelay"] = "1"; Vitest has no storage and runs fast too. */
export const noDelay = (): boolean => {
  const s = storage();
  return !s || s.getItem("lqa.mockNoDelay") === "1";
};
