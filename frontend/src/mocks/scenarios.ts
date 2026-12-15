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
  // case analysis (10.9.4): used by questions sent with mode = case_analysis
  "case_answered",
  "case_fallback",
  "case_out_of_scope",
  "case_disabled",
  "case_rate_limited",
  // attachments (10.9.4): picked at upload; a question asked meanwhile is answered as `answered`
  "attachment_ready",
  "attachment_warning",
  "attachment_failed",
  "attachment_expired", // MSW only: the file expires 2.5 s after upload ⇒ 410
  "attachments_off", // MSW only: /meta.attachments.enabled = false, file endpoints ⇒ 409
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

// shortcut: a few phrases of backend/app/services/small_talk.py (the reference list), enough for the demo and E2E;
// every group gets the greeting reply of the contract example. Copy more phrases if the mock needs them.
const SMALL_TALK = new Set(["xin chao", "chao", "chao ban", "hello", "hi", "cam on", "cam on ban", "tam biet", "bye"]);

/** Contract rule 8.17: the whole message is small talk, or has no letter or digit at all. */
export function isSmallTalk(text: string): boolean {
  const words = text
    .normalize("NFD")
    .replace(/\p{Diacritic}/gu, "")
    .replace(/đ/gi, "d")
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, " ")
    .trim();
  return words === "" || SMALL_TALK.has(words);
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
