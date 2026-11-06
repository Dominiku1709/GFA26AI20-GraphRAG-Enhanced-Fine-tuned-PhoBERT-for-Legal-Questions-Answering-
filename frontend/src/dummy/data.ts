/**
 * FS1 dummy data — TEMPORARY. Static pages read from here until FS2–FS6 replace each screen with real data
 * hooks (TanStack Query + MSW); then this folder is deleted (see docs/logs/frontend/FS1.md).
 *
 * Everything comes from contract/examples (validated against openapi.yaml by validate_examples.py) or from
 * data/corpus via nd332_d9_units.json. JSON imports are typed as plain strings, hence the casts to contract types.
 */
import type {
  AssistantMessage,
  Conversation,
  DebugInfo,
  Document,
  DocumentOutline,
  Health,
  Message,
  Meta,
  Unit,
  User,
  UserMessage,
} from "@/api/types";

import answeredJson from "../../../contract/examples/assistant_message_answered.json";
import failedJson from "../../../contract/examples/assistant_message_failed.json";
import fallbackJson from "../../../contract/examples/assistant_message_fallback_debug.json";
import llmUnavailableJson from "../../../contract/examples/assistant_message_llm_unavailable.json";
import partialJson from "../../../contract/examples/assistant_message_partial_refusal.json";
import pendingJson from "../../../contract/examples/assistant_message_pending.json";
import refusedJson from "../../../contract/examples/assistant_message_refused.json";
import conversationPageJson from "../../../contract/examples/conversation_page.json";
import outlineJson from "../../../contract/examples/document_outline.json";
import documentsJson from "../../../contract/examples/documents.json";
import healthJson from "../../../contract/examples/health_ok.json";
import metaJson from "../../../contract/examples/meta.json";
import unitJson from "../../../contract/examples/unit.json";
import userJson from "../../../contract/examples/user.json";
import userMessageJson from "../../../contract/examples/user_message.json";
import articleJson from "./nd332_d9_units.json";

const as = <T>(v: unknown) => v as T;

export const meta = as<Meta>(metaJson);
export const health = as<Health>(healthJson);
export const currentUser = as<User>(userJson);
export const documents = as<{ items: Document[] }>(documentsJson).items;
export const outlines: Record<string, DocumentOutline> = { ND332_2026: as<DocumentOutline>(outlineJson) };

const units = new Map<string, Unit>();
for (const u of [...as<Unit[]>(articleJson), as<Unit>(unitJson)]) units.set(u.id, u);
export const getUnit = (id: string) => units.get(id);

const answered = as<AssistantMessage>(answeredJson);
const fallback = as<AssistantMessage>(fallbackJson);

// The user question of Q192 is not a separate example; its normalized text is in the debug block.
const fallbackQuestion: UserMessage = {
  id: fallback.reply_to ?? "",
  conversation_id: fallback.conversation_id,
  role: "user",
  content: fallback.debug?.analysis.normalized_question ?? "",
  created_at: fallback.created_at,
};

/** Extra conversation showing the remaining answer states; its questions are placeholders, not real data. */
const STATES_ID = "00000000-0000-4000-8000-000000000001";
const stateExamples: [string, AssistantMessage][] = [
  ["Trả lời một phần (partial_refusal)", as<AssistantMessage>(partialJson)],
  ["Không tìm thấy căn cứ (refused)", as<AssistantMessage>(refusedJson)],
  ["Mô hình không sẵn sàng (llm_unavailable)", as<AssistantMessage>(llmUnavailableJson)],
  ["Lỗi xử lý (failed)", as<AssistantMessage>(failedJson)],
  ["Đang xử lý (pending)", as<AssistantMessage>(pendingJson)],
];
const stateMessages: Message[] = stateExamples.flatMap(([label, msg], i) => {
  const userId = `00000000-0000-4000-8000-0000000001${String(i).padStart(2, "0")}`;
  const assistantId = `00000000-0000-4000-8000-0000000002${String(i).padStart(2, "0")}`;
  const question: UserMessage = {
    id: userId,
    conversation_id: STATES_ID,
    role: "user",
    content: `[Dummy] Câu hỏi minh hoạ trạng thái: ${label}`,
    created_at: msg.created_at,
  };
  return [question, { ...msg, id: assistantId, conversation_id: STATES_ID, reply_to: userId }];
});

const now = new Date().toISOString();
export const conversations: Conversation[] = [
  {
    id: STATES_ID,
    title: "[Dummy] Các trạng thái câu trả lời",
    message_count: stateMessages.length,
    created_at: now,
    updated_at: now,
    last_message_at: now,
  },
  ...as<{ items: Conversation[] }>(conversationPageJson).items,
];

const messages: Record<string, Message[]> = {
  [answered.conversation_id]: [as<UserMessage>(userMessageJson), answered],
  [fallback.conversation_id]: [fallbackQuestion, fallback],
  [STATES_ID]: stateMessages,
};

export const getConversation = (id: string) => conversations.find((c) => c.id === id);
export const getMessages = (conversationId: string) => messages[conversationId] ?? [];

/** Debug block for the panel; completed answers without one reuse the fallback example's (PRD_FRONTEND 10.9.5). */
export function getAssistantWithDebug(conversationId: string, messageId: string) {
  const msg = getMessages(conversationId).find(
    (m): m is AssistantMessage => m.id === messageId && m.role === "assistant",
  );
  if (!msg) return undefined;
  const debug: DebugInfo | null = msg.debug ?? (msg.state === "completed" ? fallback.debug : null);
  return { ...msg, debug };
}

/** Readable location of a unit id, from every place the dummy data knows one. */
const locations = new Map<string, string>();
for (const u of units.values()) locations.set(u.id, u.location);
for (const m of Object.values(messages).flat()) {
  if (m.role !== "assistant") continue;
  for (const c of m.citations) locations.set(c.id, c.location);
  for (const c of m.debug?.context ?? []) locations.set(c.id, c.location);
}
// Seed of the GraphRAG citation in the answered example (ND332_2026.D12.K4); not in any example as a unit.
locations.set("ND332_2026.D12.K4", "khoản 4 Điều 12 NĐ 332/2026");
export const locate = (id: string) => locations.get(id);

/**
 * Article containing a unit. The real version walks `parent_id` via GET /units/{id} (PRD_FRONTEND 10.7);
 * the dummy only reads the id pattern `DOC.D<n>[.K<n>[.P<x>]]`.
 */
export function articleOf(unitId: string): { id: string; number: string } | undefined {
  const m = /^([A-Za-z0-9_]+\.D([0-9a-z]+))(\.|$)/.exec(unitId);
  return m?.[1] && m[2] ? { id: m[1], number: m[2] } : undefined;
}
