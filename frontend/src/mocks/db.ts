// In-browser data store of the mock, saved to localStorage["lqa.mockdb"] after every change (PRD_FRONTEND 10.9.3).
import type { Attachment, AttachmentTextPage, Feedback, Message, User } from "@/api/types";

const KEY = "lqa.mockdb";

export interface MockUser extends User {
  password: string; // shortcut: plain text, mock only — the backend stores argon2 hashes
}
export interface Session {
  token: string;
  user_id: string; // "admin" for admin sessions
  expires_at: string;
}
export interface ConversationRow {
  id: string;
  user_id: string;
  title: string | null;
  created_at: string;
  updated_at: string;
  deleted_at: string | null;
}
export interface MockDb {
  users: MockUser[];
  sessions: Session[];
  adminSessions: Session[];
  conversations: ConversationRow[];
  /** Messages in creation order; assistant messages keep their `debug` and drop it on output when not asked for. */
  messages: Message[];
  feedback: Feedback[];
  /** `drop` scenario: how many times each still-pending answer has been polled. */
  polls: Record<string, number>;
  /** `not_ready` scenario: the first question already got ENGINE_NOT_READY. */
  notReadyServed: boolean;
  /** Uploaded files (no bytes kept, like the backend); `processing` until `ready_at` (ms), then `result`. */
  attachments: MockAttachment[];
}
export interface MockAttachment {
  attachment: Attachment;
  user_id: string;
  ready_at: number;
  result: Pick<Attachment, "status" | "pages" | "confidence" | "warnings" | "error">;
  /** The text read (served once `ready`), with the user's corrections; empty for a file that cannot be read. */
  text: AttachmentTextPage[];
}

const empty = (): MockDb => ({
  users: [],
  sessions: [],
  adminSessions: [],
  conversations: [],
  messages: [],
  feedback: [],
  polls: {},
  notReadyServed: false,
  attachments: [],
});

/** localStorage, or undefined in Node (Vitest) and when storage is blocked. */
export function storage(): Storage | undefined {
  try {
    return globalThis.localStorage ?? undefined;
  } catch {
    return undefined;
  }
}

function load(): MockDb {
  try {
    const raw = storage()?.getItem(KEY);
    return raw ? { ...empty(), ...(JSON.parse(raw) as Partial<MockDb>) } : empty();
  } catch {
    return empty();
  }
}

export const db: MockDb = load();

export function save(): void {
  try {
    storage()?.setItem(KEY, JSON.stringify(db));
  } catch {
    // Quota or blocked storage: the mock keeps working in memory.
  }
}

export function resetDb(): void {
  Object.assign(db, empty());
  storage()?.removeItem(KEY);
}

/** Fake PII masking before a user message is stored, so the UI shows the temp-message swap (contract section 2). */
export const maskPii = (text: string): string =>
  text
    .replace(/[\w.+-]+@[\w-]+(?:\.[\w-]+)+/g, "[EMAIL]")
    .replace(/\b0\d{9,10}\b/g, "[SĐT]")
    .replace(/\b(?:\d{12}|\d{9})\b/g, "[SỐ GIẤY TỜ]");
