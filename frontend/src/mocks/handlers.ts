// MSW handlers for the 22 endpoints of contract v2.0.0 (PRD_FRONTEND 10.9.2). Behaviour mirrors the backend mock.
import { delay, http, HttpResponse, type PathParams } from "msw";

import type {
  AdminToken,
  AnswerMode,
  AssistantMessage,
  Attachment,
  AttachmentList,
  AttachmentText,
  AttachmentTextPage,
  AuthToken,
  Conversation,
  ConversationPage,
  DocumentOutline,
  ErrorCode,
  ErrorResponse,
  Feedback,
  Message,
  MessagePage,
  Unit,
  UserMessage,
} from "@/api/types";

import { type ConversationRow, db, maskPii, type MockAttachment, type MockUser, save, type Session } from "./db";
import { errorMessages, examples, sseText } from "./fixtures";
import { currentScenario, isSmallTalk, noDelay, resolveScenario, type Scenario } from "./scenarios";
import { type Frame, isStage, parseSse, type Step, sseStream } from "./sse";

const API = "*/api/v1";
const HOUR = 3_600_000;
const DAY = 24 * HOUR;
const MAX_QUESTION = 1000;

const MSG_CONVERSATION_NOT_FOUND = "Không tìm thấy hội thoại.";
const MSG_MESSAGE_NOT_FOUND = "Không tìm thấy tin nhắn.";
const MSG_UNIT_NOT_FOUND = "Không tìm thấy điều khoản.";
const MSG_DOCUMENT_NOT_FOUND = "Không tìm thấy văn bản hoặc văn bản không có toàn văn.";
const MSG_NOT_FOUND = "Không tìm thấy tài nguyên yêu cầu.";
const MSG_INPUT_EMPTY = "Câu hỏi không được để trống.";
const MSG_INTERNAL = "Đã xảy ra lỗi hệ thống. Vui lòng thử lại.";
const MSG_MODE_UNAVAILABLE = "Chế độ phân tích tình huống hiện chưa được bật."; // backend qa_service.py
const MSG_DOC_CHECK_UNAVAILABLE = "Chế độ kiểm tra văn bản hiện chưa được bật.";
const MSG_ATTACHMENTS_OFF = "Tính năng tệp đính kèm hiện chưa được bật."; // backend attachment_service.py
const MSG_ATTACHMENT_NOT_FOUND = "Không tìm thấy tệp đính kèm.";
const MSG_UNKNOWN_CHUNK = "Không có đoạn này trong tệp."; // backend attachment_service.py

// ---------------------------------------------------------------- helpers

const now = () => new Date().toISOString();
const later = (ms: number) => new Date(Date.now() + ms).toISOString();
const uuid = () => crypto.randomUUID();
const requestId = () => `req-mock-${uuid().slice(0, 8)}`;
const latency = () => delay(noDelay() ? 0 : 150 + Math.random() * 250);

function ok<T extends object>(body: T, status = 200): Response {
  return HttpResponse.json(body, { status, headers: { "X-Request-Id": requestId() } });
}

const noContent = () => new HttpResponse(null, { status: 204, headers: { "X-Request-Id": requestId() } });

function fail(
  status: number,
  code: ErrorCode,
  opts: { message?: string; details?: Record<string, unknown>; retryAfter?: number } = {},
): Response {
  const id = requestId();
  const body: ErrorResponse = {
    error: {
      code,
      message: opts.message ?? errorMessages[code] ?? MSG_INTERNAL,
      request_id: id,
      ...(opts.details && { details: opts.details }),
    },
  };
  const headers: Record<string, string> = { "X-Request-Id": id };
  if (opts.retryAfter) headers["Retry-After"] = String(opts.retryAfter);
  return HttpResponse.json(body, { status, headers });
}

const invalid = (loc: (string | number)[], msg: string) =>
  fail(422, "VALIDATION_ERROR", { details: { fields: [{ loc, msg }] } });

async function readBody(request: Request): Promise<Record<string, unknown> | null> {
  try {
    const body: unknown = await request.json();
    return body !== null && typeof body === "object" && !Array.isArray(body) ? (body as Record<string, unknown>) : null;
  } catch {
    return null;
  }
}

const b64url = (s: string) => btoa(s).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
const encodeCursor = (payload: object) => b64url(JSON.stringify(payload));
function decodeCursor(cursor: string): Record<string, unknown> | null {
  try {
    const value: unknown = JSON.parse(atob(cursor.replace(/-/g, "+").replace(/_/g, "/")));
    return value !== null && typeof value === "object" ? (value as Record<string, unknown>) : null;
  } catch {
    return null;
  }
}

/** `?limit=` 1..50, default 20; null when invalid. */
function readLimit(url: URL): number | null {
  const raw = url.searchParams.get("limit");
  if (raw === null) return 20;
  const n = Number(raw);
  return Number.isInteger(n) && n >= 1 && n <= 50 ? n : null;
}

const readFlag = (url: URL, name: string) => ["true", "1"].includes(url.searchParams.get(name) ?? "");

// ---------------------------------------------------------------- auth

function sessionOf(request: Request, sessions: Session[]): Session | undefined {
  const token = /^Bearer (.+)$/.exec(request.headers.get("Authorization") ?? "")?.[1];
  const session = sessions.find((s) => s.token === token);
  return session && Date.parse(session.expires_at) > Date.now() ? session : undefined;
}

interface Ctx {
  request: Request;
  params: Record<string, string>;
  user: MockUser;
}

/** Latency + `UserBearer` check; admin tokens are not user tokens (contract rule 14). */
function authed(resolver: (ctx: Ctx) => Response | Promise<Response>) {
  return async ({ request, params }: { request: Request; params: PathParams }) => {
    await latency();
    const session = sessionOf(request, db.sessions);
    const user = session && db.users.find((u) => u.id === session.user_id);
    if (!user) return fail(401, "UNAUTHORIZED");
    return resolver({ request, params: params as Record<string, string>, user });
  };
}

function adminAuthed(resolver: (ctx: { request: Request; session: Session }) => Response) {
  return async ({ request }: { request: Request }) => {
    await latency();
    const session = sessionOf(request, db.adminSessions);
    return session ? resolver({ request, session }) : fail(401, "UNAUTHORIZED");
  };
}

function issueToken(user: MockUser, ttlMs: number): AuthToken {
  const session: Session = { token: `mock.${uuid()}`, user_id: user.id, expires_at: later(ttlMs) };
  db.sessions.push(session);
  save();
  return {
    access_token: session.token,
    token_type: "bearer",
    expires_at: session.expires_at,
    user: { id: user.id, username: user.username, created_at: user.created_at },
  };
}

// ---------------------------------------------------------------- conversations and messages

const conversationOf = (user: MockUser, id: string | undefined) =>
  db.conversations.find((c) => c.id === id && c.user_id === user.id && c.deleted_at === null);

function toConversation(row: ConversationRow): Conversation {
  const messages = db.messages.filter((m) => m.conversation_id === row.id);
  return {
    id: row.id,
    title: row.title,
    message_count: messages.length,
    created_at: row.created_at,
    updated_at: row.updated_at,
    last_message_at: messages.at(-1)?.created_at ?? null,
  };
}

/** Output form of a stored message: current feedback, `debug` only when asked for. */
function present(message: Message, includeDebug: boolean): Message {
  if (message.role !== "assistant") return message;
  const feedback = db.feedback.find((f) => f.message_id === message.id) ?? null;
  return { ...message, feedback, debug: includeDebug ? message.debug : null };
}

function storeMessage(message: AssistantMessage): void {
  const i = db.messages.findIndex((m) => m.id === message.id);
  if (i >= 0) db.messages[i] = message;
  save();
}

function pendingAnswer(
  conversationId: string,
  replyTo: string,
  mode: AnswerMode,
  attachmentIds: string[],
): AssistantMessage {
  return {
    id: uuid(),
    conversation_id: conversationId,
    role: "assistant",
    reply_to: replyTo,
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
    mode,
    case_analysis: null,
    attachment_ids: attachmentIds,
    doc_check: null,
    created_at: now(),
    completed_at: null,
  };
}

/** The scenario's example answer with the ids and times of `pending` (answers do not depend on the question). */
function finalAnswer(example: AssistantMessage, pending: AssistantMessage): AssistantMessage {
  const completed = example.state === "completed";
  return {
    ...example,
    id: pending.id,
    conversation_id: pending.conversation_id,
    reply_to: pending.reply_to,
    created_at: pending.created_at,
    completed_at: example.completed_at === null ? null : now(),
    feedback: null,
    mode: pending.mode, // small talk keeps the mode it was asked in (backend qa_service)
    attachment_ids: pending.attachment_ids,
    // Examples without debug borrow the fallback one (PRD_FRONTEND 10.9.5); small talk has none (contract 5.1).
    debug: completed && example.status !== "chitchat" ? (example.debug ?? examples.fallbackDebug.debug) : null,
  };
}

const EXAMPLE_OF = {
  answered: examples.answered,
  queued: examples.answered,
  drop: examples.answered,
  not_ready: examples.answered,
  fallback: examples.fallbackDebug,
  refused: examples.refused,
  partial_refusal: examples.partialRefusal,
  llm_unavailable: examples.llmUnavailable,
  failed: examples.failed,
  case_answered: examples.caseAnswered,
  case_fallback: examples.caseFallback,
  case_out_of_scope: examples.caseOutOfScope,
  chitchat: examples.chitchat, // not a scenario: chosen by the question itself
  doc_check: examples.docCheck, // not a scenario: every valid document-check question (backend mock runs the real check)
} as const;

type Resolved = Exclude<Scenario, "random">;
type FileScenario = Extract<Scenario, `attachment${string}`>;
type Answering = Exclude<Resolved, "case_disabled" | "case_rate_limited" | FileScenario>;
const isFileScenario = (s: Resolved): s is FileScenario => s.startsWith("attachment");

/**
 * The scenario that answers a question in `mode` (10.9.4): case_* only for case analysis, any other scenario there ⇒
 * case_answered (case_fallback with `extractive`, like the backend mock); errors and limits apply to both modes.
 */
function scenarioForMode(s: Resolved, mode: AnswerMode, generator: unknown): Answering {
  if (s === "case_disabled" || s === "case_rate_limited" || isFileScenario(s))
    return mode === "lookup" ? "answered" : "case_answered";
  if (mode === "lookup") return s.startsWith("case_") ? "answered" : s;
  if (["case_fallback", "case_out_of_scope", "failed", "busy", "rate_limited", "not_ready"].includes(s)) return s;
  return generator === "extractive" ? "case_fallback" : "case_answered";
}

type AnswerScenario = keyof typeof EXAMPLE_OF;

function streamSteps(
  scenario: AnswerScenario,
  userMessage: UserMessage,
  final: AssistantMessage,
  includeDebug: boolean,
): Step[] {
  const store = () => storeMessage(final);
  if (scenario === "doc_check")
    // contract 4.4 / rule 8.25: no queue, no LLM, one stage
    return [
      { frame: { event: "message.created", data: { user_message: userMessage, assistant_message_id: final.id } } },
      { frame: { event: "status", data: { stage: "checking_references", queue_position: null, eta_seconds: null } } },
      { frame: { event: "answer", data: present(final, includeDebug) }, effect: store },
      { frame: { event: "done", data: { assistant_message_id: final.id, timings_ms: final.timings_ms } } },
    ];
  const source =
    scenario === "fallback"
      ? sseText.fallback
      : scenario === "failed"
        ? sseText.error
        : scenario === "chitchat"
          ? sseText.chitchat
          : scenario.startsWith("case_")
            ? sseText.caseAnswered // case_fallback / case_out_of_scope have no recorded stream: same stages
            : sseText.answered;
  let steps: Step[] = parseSse(source).map((frame): Step => {
    if ("ping" in frame || frame.event === "status") return { frame };
    switch (frame.event) {
      case "message.created":
        return { frame: { event: frame.event, data: { user_message: userMessage, assistant_message_id: final.id } } };
      case "answer":
        return { frame: { event: "answer", data: present(final, includeDebug) }, effect: store };
      case "done":
        return { frame: { event: "done", data: { assistant_message_id: final.id, timings_ms: final.timings_ms } } };
      case "error": {
        const error = final.error ?? { code: "INTERNAL", message: MSG_INTERNAL };
        return { frame: { event: "error", data: { assistant_message_id: final.id, ...error } }, effect: store };
      }
      default:
        return { frame };
    }
  });
  const queued = (frame: Frame) => isStage(frame, "queued");
  if (scenario === "refused" || scenario === "case_out_of_scope") {
    // Short chain: the engine refuses right after retrieval.
    steps = steps.filter(
      ({ frame }) =>
        !("ping" in frame) &&
        (frame.event !== "status" || ["analyzing", "extracting_facts", "retrieving"].some((s) => isStage(frame, s))),
    );
  } else if (scenario === "queued") {
    const status = (position: number, eta: number): Step => ({
      frame: { event: "status", data: { stage: "queued", queue_position: position, eta_seconds: eta } },
      gapMs: 2000,
    });
    const [created, ...rest] = steps.filter(({ frame }) => !("ping" in frame) && !queued(frame));
    steps = [created!, status(2, 30), status(1, 15), { ...rest[0]!, gapMs: 2000 }, ...rest.slice(1)];
  } else if (scenario === "drop") {
    // message.created + 2 statuses, then the stream closes without `done`; the answer completes on the 3rd poll.
    steps = steps.filter(({ frame }) => !("ping" in frame) && !queued(frame)).slice(0, 3);
    steps.forEach((s) => delete s.effect);
    db.polls[final.id] = 0;
    save();
  }
  return steps;
}

// ---------------------------------------------------------------- attachments (contract 5.6, v2.3.0)

const MB = 1024 * 1024;
const filesOff = () => currentScenario() === "attachments_off";
const offError = () => fail(409, "MODE_UNAVAILABLE", { message: MSG_ATTACHMENTS_OFF });
const limitError = (message: string, limit: number, kind: string) =>
  fail(422, "ATTACHMENT_LIMIT", { message, details: { limit, kind } });

/** Media type from the first bytes: like the backend, the name and the browser's type are not trusted. */
async function sniff(file: File): Promise<Attachment["media_type"] | null> {
  const b = new Uint8Array(await file.slice(0, 5).arrayBuffer());
  if (b[0] === 0xff && b[1] === 0xd8 && b[2] === 0xff) return "image/jpeg";
  if (b[0] === 0x89 && b[1] === 0x50 && b[2] === 0x4e && b[3] === 0x47) return "image/png";
  if (String.fromCharCode(...b) === "%PDF-") return "application/pdf";
  return null;
}

/** The user's file, its reading finished once `ready_at` has passed; undefined when it is not theirs. */
function attachmentOf(user: MockUser, id: string | undefined): MockAttachment | undefined {
  const row = db.attachments.find((a) => a.attachment.id === id && a.user_id === user.id);
  if (row?.attachment.status === "processing" && Date.now() >= row.ready_at) {
    Object.assign(row.attachment, row.result);
    save();
  }
  return row;
}

const expired = (a: Attachment) => Date.parse(a.expires_at) <= Date.now();

/** Like the backend mock reader: the text of the contract example, its chunk ids renamed for file `index`. */
const textOf = (index: number): AttachmentTextPage[] =>
  examples.attachmentText.pages.map((page) => ({
    ...page,
    chunks: page.chunks.map((c) => ({ ...c, chunk_id: `F${index}.${c.chunk_id.split(".").slice(1).join(".")}` })),
  }));
const CHUNK_ID = /^F[0-9]+\.P[0-9]+\.C[0-9]+$/;
const MAX_CHUNK = 2000; // contract AttachmentTextUpdate.text maxLength

/** Feature on (409), the user's (404), not expired (410, even before any sweep): the backend's `_live`. */
function liveAttachment(user: MockUser, id: string | undefined): MockAttachment | Response {
  if (filesOff()) return offError();
  const row = attachmentOf(user, id);
  if (!row) return fail(404, "NOT_FOUND", { message: MSG_ATTACHMENT_NOT_FOUND });
  return expired(row.attachment) ? fail(410, "ATTACHMENT_EXPIRED") : row;
}

/** Contract rule 23: the files of a document-check question, in the backend's order; null when all can be used. */
function filesRefusal(user: MockUser, conversationId: string, ids: string[]): Response | null {
  if (ids.length === 0) return fail(422, "ATTACHMENT_REQUIRED");
  const max = examples.meta.attachments!.max_per_message;
  if (ids.length > max) return limitError(`Mỗi tin nhắn chỉ được đính kèm tối đa ${max} tệp.`, max, "per_message");
  for (const id of ids) {
    const row = liveAttachment(user, id);
    if (row instanceof Response) return row;
    if (row.attachment.conversation_id !== conversationId)
      return fail(404, "NOT_FOUND", { message: MSG_ATTACHMENT_NOT_FOUND });
    if (row.attachment.status === "processing") return fail(409, "ATTACHMENT_NOT_READY");
    if (row.attachment.status === "failed") return fail(422, "ATTACHMENT_FAILED");
  }
  return null;
}

// ---------------------------------------------------------------- documents

interface MockCorpus {
  units: Record<string, Unit>;
  outlines: Record<string, DocumentOutline>;
}
// Optional file built by `npm run gen:mock-corpus`; without it only the contract examples are served.
const corpusModules = import.meta.glob<{ default: MockCorpus }>("./fixtures/corpus.json");
async function loadCorpus(): Promise<MockCorpus | null> {
  const load = corpusModules["./fixtures/corpus.json"];
  return load ? (await load()).default : null;
}

// ---------------------------------------------------------------- handlers

export const handlers = [
  // 1–2 system
  http.get(`${API}/health`, async () => {
    await latency();
    return ok({ ...examples.health, checked_at: now() });
  }),
  http.get(`${API}/meta`, async () => {
    await latency();
    const caseAnalysis = examples.meta.case_analysis && {
      ...examples.meta.case_analysis,
      enabled: currentScenario() !== "case_disabled", // FD24
    };
    const attachments = examples.meta.attachments && { ...examples.meta.attachments, enabled: !filesOff() };
    // contract: doc_check is off when attachments are off
    const docCheck = examples.meta.doc_check && { ...examples.meta.doc_check, enabled: !filesOff() };
    return ok({ ...examples.meta, qa_mode: "mock", case_analysis: caseAnalysis, attachments, doc_check: docCheck });
  }),

  // 3–5 user accounts (contract 7.1)
  http.post(`${API}/auth/register`, async ({ request }) => {
    await latency();
    const body = await readBody(request);
    const username = typeof body?.username === "string" ? body.username.trim().toLowerCase() : "";
    if (!/^[a-z0-9._]{3,32}$/.test(username)) return invalid(["body", "username"], "Invalid username");
    const password = body?.password;
    if (typeof password !== "string" || password.length < 8 || password.length > 128)
      return invalid(["body", "password"], "Password must be 8-128 characters");
    if (db.users.some((u) => u.username === username)) return fail(409, "USERNAME_TAKEN");
    const user: MockUser = { id: uuid(), username, password, created_at: now() };
    db.users.push(user);
    return ok(issueToken(user, 30 * DAY), 201); // registering logs in as with remember = true
  }),
  http.post(`${API}/auth/login`, async ({ request }) => {
    await latency();
    const body = await readBody(request);
    if (typeof body?.username !== "string" || !body.username || typeof body.password !== "string" || !body.password)
      return invalid(["body"], "username and password are required");
    const username = body.username.trim().toLowerCase();
    const user = db.users.find((u) => u.username === username && u.password === body.password);
    if (!user) return fail(401, "INVALID_CREDENTIALS");
    return ok(issueToken(user, body.remember === true ? 30 * DAY : 12 * HOUR));
  }),
  http.get(
    `${API}/auth/me`,
    authed(({ user }) => ok({ id: user.id, username: user.username, created_at: user.created_at })),
  ),

  // 6–8 documents
  http.get(
    `${API}/documents`,
    authed(() => ok(examples.documents)),
  ),
  http.get(
    `${API}/documents/:docId/outline`,
    authed(async ({ params }) => {
      const doc = examples.documents.items.find((d) => d.doc_id === params.docId);
      const example = examples.documentOutline.doc_id === params.docId ? examples.documentOutline : undefined;
      const outline = (await loadCorpus())?.outlines[params.docId!] ?? example;
      return doc?.has_full_text && outline ? ok(outline) : fail(404, "NOT_FOUND", { message: MSG_DOCUMENT_NOT_FOUND });
    }),
  ),
  http.get(
    `${API}/units/:unitId`,
    authed(async ({ params }) => {
      const unit =
        (await loadCorpus())?.units[params.unitId!] ?? (examples.unit.id === params.unitId ? examples.unit : undefined);
      return unit ? ok(unit) : fail(404, "NOT_FOUND", { message: MSG_UNIT_NOT_FOUND });
    }),
  ),

  // 9–13 conversations
  http.post(
    `${API}/conversations`,
    authed(async ({ request, user }) => {
      const body = (await readBody(request)) ?? {};
      const title = body.title ?? null;
      if (title !== null && (typeof title !== "string" || title.length > 120))
        return invalid(["body", "title"], "Title must be a string of at most 120 characters");
      const t = now();
      const row: ConversationRow = {
        id: uuid(),
        user_id: user.id,
        title,
        created_at: t,
        updated_at: t,
        deleted_at: null,
      };
      db.conversations.push(row);
      save();
      return ok(toConversation(row), 201);
    }),
  ),
  http.get(
    `${API}/conversations`,
    authed(({ request, user }) => {
      const url = new URL(request.url);
      const limit = readLimit(url);
      if (limit === null) return invalid(["query", "limit"], "limit must be 1..50");
      // Most recently updated first; cursor = (updated_at, id) of the last item, like the backend.
      const key = (c: ConversationRow) => `${c.updated_at}|${c.id}`;
      let rows = db.conversations
        .filter((c) => c.user_id === user.id && c.deleted_at === null)
        .sort((a, b) => key(b).localeCompare(key(a)));
      const cursor = url.searchParams.get("cursor");
      if (cursor !== null) {
        const after = decodeCursor(cursor);
        if (typeof after?.k !== "string") return invalid(["query", "cursor"], "Invalid cursor");
        rows = rows.filter((c) => key(c) < (after.k as string));
      }
      const page = rows.slice(0, limit);
      const body: ConversationPage = {
        items: page.map(toConversation),
        next_cursor: rows.length > limit ? encodeCursor({ k: key(page.at(-1)!) }) : null,
      };
      return ok(body);
    }),
  ),
  http.get(
    `${API}/conversations/:conversationId`,
    authed(({ params, user }) => {
      const row = conversationOf(user, params.conversationId);
      return row ? ok(toConversation(row)) : fail(404, "NOT_FOUND", { message: MSG_CONVERSATION_NOT_FOUND });
    }),
  ),
  http.patch(
    `${API}/conversations/:conversationId`,
    authed(async ({ request, params, user }) => {
      const row = conversationOf(user, params.conversationId);
      if (!row) return fail(404, "NOT_FOUND", { message: MSG_CONVERSATION_NOT_FOUND });
      const title = (await readBody(request))?.title;
      if (typeof title !== "string" || title.length < 1 || title.length > 120)
        return invalid(["body", "title"], "Title must be 1..120 characters");
      row.title = title;
      row.updated_at = now();
      save();
      return ok(toConversation(row));
    }),
  ),
  http.delete(
    `${API}/conversations/:conversationId`,
    authed(({ params, user }) => {
      const row = conversationOf(user, params.conversationId);
      if (!row) return fail(404, "NOT_FOUND", { message: MSG_CONVERSATION_NOT_FOUND });
      row.deleted_at = now(); // soft delete, like the backend
      save();
      return noContent();
    }),
  ),

  // contract #23–#28 attachments (v2.3.0)
  http.post(
    `${API}/conversations/:conversationId/attachments`,
    authed(async ({ request, params, user }) => {
      if (filesOff()) return offError();
      const row = conversationOf(user, params.conversationId);
      if (!row) return fail(404, "NOT_FOUND", { message: MSG_CONVERSATION_NOT_FOUND });
      const file = (await request.formData().catch(() => null))?.get("file");
      if (!(file instanceof File)) return invalid(["body", "file"], "Thiếu tệp (trường `file`).");
      const limits = examples.meta.attachments!;
      if (file.size > limits.max_mb * MB)
        return limitError(`Tệp đính kèm tối đa ${limits.max_mb} MB.`, limits.max_mb, "size_mb");
      const mediaType = await sniff(file);
      if (!mediaType) return fail(415, "ATTACHMENT_TYPE");
      const mine = db.attachments.filter((a) => a.attachment.conversation_id === row.id);
      const max = limits.max_per_conversation;
      if (mine.filter((a) => !expired(a.attachment)).length >= max)
        return limitError(`Mỗi hội thoại chỉ được đính kèm tối đa ${max} tệp.`, max, "per_conversation");
      const scenario = currentScenario();
      const example =
        scenario === "attachment_warning"
          ? examples.attachmentWarning
          : scenario === "attachment_failed"
            ? examples.attachmentFailed
            : examples.attachmentReady;
      const t = Date.now();
      const attachment: Attachment = {
        id: uuid(),
        conversation_id: row.id,
        index: Math.max(0, ...mine.map((a) => a.attachment.index)) + 1,
        filename: maskPii(file.name.split(/[\\/]/).pop() ?? "").slice(0, 120) || "tep_dinh_kem",
        media_type: mediaType,
        size_bytes: file.size,
        pages: null,
        status: "processing",
        confidence: null,
        warnings: [],
        error: null,
        created_at: new Date(t).toISOString(),
        expires_at: new Date(t + (scenario === "attachment_expired" ? 2500 : limits.ttl_hours * HOUR)).toISOString(),
      };
      const { status, pages, confidence, warnings, error } = example;
      const text = status === "ready" ? textOf(attachment.index) : [];
      const readMs = noDelay() ? 300 : 1500 + Math.random() * 1500; // the time OCR takes
      db.attachments.push({
        attachment,
        user_id: user.id,
        ready_at: t + readMs,
        result: { status, pages, confidence, warnings, error },
        text,
      });
      save();
      return ok(attachment, 202);
    }),
  ),
  http.get(
    `${API}/conversations/:conversationId/attachments`,
    authed(({ params, user }) => {
      if (filesOff()) return offError();
      const row = conversationOf(user, params.conversationId);
      if (!row) return fail(404, "NOT_FOUND", { message: MSG_CONVERSATION_NOT_FOUND });
      const items = db.attachments
        .filter((a) => a.attachment.conversation_id === row.id && !expired(a.attachment))
        .map((a) => attachmentOf(user, a.attachment.id)!.attachment);
      return ok<AttachmentList>({ items });
    }),
  ),
  http.get(
    `${API}/attachments/:attachmentId`,
    authed(({ params, user }) => {
      const row = liveAttachment(user, params.attachmentId);
      return row instanceof Response ? row : ok(row.attachment);
    }),
  ),
  http.delete(
    `${API}/attachments/:attachmentId`,
    authed(({ params, user }) => {
      const row = liveAttachment(user, params.attachmentId);
      if (row instanceof Response) return row;
      db.attachments = db.attachments.filter((a) => a !== row);
      save();
      return noContent();
    }),
  ),
  http.get(
    `${API}/attachments/:attachmentId/text`,
    authed(({ params, user }) => {
      const row = liveAttachment(user, params.attachmentId);
      if (row instanceof Response) return row;
      // no text before the file is ready (the backend has no chunks yet); `?? []` for a mock db saved before FDK2
      const pages = row.attachment.status === "ready" ? (row.text ?? []) : [];
      return ok<AttachmentText>({ attachment_id: row.attachment.id, pages });
    }),
  ),
  http.patch(
    `${API}/attachments/:attachmentId/text`,
    authed(async ({ request, params, user }) => {
      const row = liveAttachment(user, params.attachmentId);
      if (row instanceof Response) return row;
      const body = await readBody(request);
      const { chunk_id: chunkId, text } = body ?? {};
      if (typeof chunkId !== "string" || !CHUNK_ID.test(chunkId))
        return invalid(["body", "chunk_id"], "chunk_id must look like F1.P1.C1");
      if (typeof text !== "string" || text.length < 1 || text.length > MAX_CHUNK)
        return invalid(["body", "text"], `text must have 1 to ${MAX_CHUNK} characters`);
      const chunk = (row.attachment.status === "ready" ? (row.text ?? []) : [])
        .flatMap((p) => p.chunks)
        .find((c) => c.chunk_id === chunkId);
      if (!chunk) return invalid(["body", "chunk_id"], MSG_UNKNOWN_CHUNK);
      Object.assign(chunk, { text: maskPii(text.normalize("NFC")), edited: true }); // masked again (contract 5.6)
      save();
      return ok<AttachmentText>({ attachment_id: row.attachment.id, pages: row.text });
    }),
  ),

  // 14–16 messages
  http.get(
    `${API}/conversations/:conversationId/messages`,
    authed(({ request, params, user }) => {
      const row = conversationOf(user, params.conversationId);
      if (!row) return fail(404, "NOT_FOUND", { message: MSG_CONVERSATION_NOT_FOUND });
      const url = new URL(request.url);
      const limit = readLimit(url);
      if (limit === null) return invalid(["query", "limit"], "limit must be 1..50");
      const all = db.messages.filter((m) => m.conversation_id === row.id);
      let end = all.length;
      const cursor = url.searchParams.get("cursor");
      if (cursor !== null) {
        const before = decodeCursor(cursor)?.s;
        if (typeof before !== "number" || !Number.isInteger(before))
          return invalid(["query", "cursor"], "Invalid cursor");
        end = Math.min(before, all.length);
      }
      // First page = newest `limit` messages, oldest first inside the page; next_cursor = older page.
      const start = Math.max(0, end - limit);
      const body: MessagePage = {
        items: all.slice(start, end).map((m) => present(m, readFlag(url, "include_debug"))),
        next_cursor: start > 0 ? encodeCursor({ s: start }) : null,
      };
      return ok(body);
    }),
  ),
  http.post(
    `${API}/conversations/:conversationId/messages`,
    authed(async ({ request, params, user }) => {
      const row = conversationOf(user, params.conversationId);
      if (!row) return fail(404, "NOT_FOUND", { message: MSG_CONVERSATION_NOT_FOUND });
      const body = await readBody(request);
      if (typeof body?.content !== "string") return invalid(["body", "content"], "Field required");
      if (body.mode !== undefined && !["lookup", "case_analysis", "doc_check"].includes(body.mode as string))
        return invalid(["body", "mode"], "mode must be lookup, case_analysis or doc_check");
      const mode = (body.mode ?? "lookup") as AnswerMode;
      const ids = body.attachment_ids ?? [];
      if (!Array.isArray(ids) || ids.some((id) => typeof id !== "string"))
        return invalid(["body", "attachment_ids"], "attachment_ids must be a list of ids");
      const picked = resolveScenario(currentScenario());
      // Contract 8.18: checked before anything else (after the conversation).
      if (mode === "case_analysis" && picked === "case_disabled")
        return fail(409, "MODE_UNAVAILABLE", { message: MSG_MODE_UNAVAILABLE });
      const docCheck = mode === "doc_check";
      if (docCheck && filesOff()) return fail(409, "MODE_UNAVAILABLE", { message: MSG_DOC_CHECK_UNAVAILABLE });
      if (ids.length > 0 && !docCheck) return fail(422, "ATTACHMENT_NOT_ALLOWED"); // contract 8.23: files only in doc_check
      const refusal = docCheck && filesRefusal(user, row.id, ids as string[]); // rule 23
      if (refusal) return refusal;
      if (mode === "case_analysis" && picked === "case_rate_limited")
        return fail(429, "RATE_LIMITED", {
          retryAfter: 20,
          message: "Bạn gửi quá nhiều câu hỏi. Vui lòng thử lại sau 20 giây.",
        });
      // rule 8.26: doc_check shares the lookup rate limit; no other scenario reaches it (no queue, no LLM)
      const scenario = docCheck
        ? picked === "rate_limited"
          ? "rate_limited"
          : "doc_check"
        : scenarioForMode(picked, mode, body.generator);
      const content = body.content.trim();
      if (!content) return fail(422, "INPUT_EMPTY", { message: MSG_INPUT_EMPTY });
      if (body.content.length > MAX_QUESTION)
        return fail(422, "INPUT_TOO_LONG", {
          message: `Câu hỏi dài ${body.content.length} ký tự, quá giới hạn ${MAX_QUESTION}. Hãy rút gọn.`,
          details: { length: body.content.length, max: MAX_QUESTION },
        });
      if (body.generator !== undefined && body.generator !== "llm" && body.generator !== "extractive")
        return invalid(["body", "generator"], "generator must be llm or extractive");
      const includeDebug = body.debug === true;

      // Small talk (contract rule 8.17): after the rate limit, but no queue, engine or scenario answer.
      const smallTalk = !docCheck && isSmallTalk(content);
      const chosen = smallTalk && scenario !== "rate_limited" ? "chitchat" : scenario;
      if (chosen === "busy") return fail(503, "BUSY", { retryAfter: 10, details: { queue_size: 8, eta_seconds: 135 } });
      if (chosen === "rate_limited")
        return fail(429, "RATE_LIMITED", {
          retryAfter: 15,
          message: "Bạn gửi quá nhiều câu hỏi. Vui lòng thử lại sau 15 giây.",
        });
      if (chosen === "not_ready" && !db.notReadyServed) {
        db.notReadyServed = true;
        save();
        return fail(503, "ENGINE_NOT_READY", { retryAfter: 5 });
      }

      // Stored before message.created, like the backend (contract rule 3).
      const userMessage: UserMessage = {
        id: uuid(),
        conversation_id: row.id,
        role: "user",
        content: maskPii(content),
        created_at: now(),
      };
      const pending = pendingAnswer(row.id, userMessage.id, mode, ids as string[]);
      db.messages.push(userMessage, pending);
      row.title ??= userMessage.content.slice(0, 60);
      row.updated_at = userMessage.created_at;
      save();
      const final = finalAnswer(EXAMPLE_OF[chosen], pending);

      if (!(request.headers.get("Accept") ?? "").includes("text/event-stream")) {
        storeMessage(final); // JSON mode: wait and return the finished answer
        return ok(present(final, includeDebug));
      }
      return new HttpResponse(sseStream(streamSteps(chosen, userMessage, final, includeDebug)), {
        headers: {
          "Content-Type": "text/event-stream",
          "Cache-Control": "no-cache",
          "X-Request-Id": requestId(),
        },
      });
    }),
  ),
  http.get(
    `${API}/conversations/:conversationId/messages/:messageId`,
    authed(({ request, params, user }) => {
      const row = conversationOf(user, params.conversationId);
      if (!row) return fail(404, "NOT_FOUND", { message: MSG_CONVERSATION_NOT_FOUND });
      const message = db.messages.find((m) => m.id === params.messageId && m.conversation_id === row.id);
      if (!message) return fail(404, "NOT_FOUND", { message: MSG_MESSAGE_NOT_FOUND });
      const polls = db.polls[message.id];
      if (polls !== undefined && message.role === "assistant") {
        // `drop` scenario: pending for the first 2 polls, completed on the 3rd.
        db.polls[message.id] = polls + 1;
        if (polls + 1 >= 3) {
          delete db.polls[message.id];
          storeMessage(finalAnswer(examples.answered, message));
        }
        save();
      }
      const current = db.messages.find((m) => m.id === message.id)!;
      return ok(present(current, readFlag(new URL(request.url), "include_debug")));
    }),
  ),

  // 17–18 feedback
  http.put(
    `${API}/messages/:messageId/feedback`,
    authed(async ({ request, params, user }) => {
      const message = db.messages.find((m) => m.id === params.messageId && m.role === "assistant");
      if (!message || !conversationOf(user, message.conversation_id))
        return fail(404, "NOT_FOUND", { message: MSG_MESSAGE_NOT_FOUND });
      if (message.role !== "assistant" || message.state !== "completed") return fail(409, "INVALID_STATE");
      const body = await readBody(request);
      const score = body?.score;
      if (score !== 1 && score !== -1) return invalid(["body", "score"], "score must be -1 or 1");
      const note = body?.note ?? null;
      if (note !== null && (typeof note !== "string" || note.length > 500))
        return invalid(["body", "note"], "note must be at most 500 characters");
      const feedback: Feedback = { message_id: message.id, score, note, updated_at: now() };
      db.feedback = [...db.feedback.filter((f) => f.message_id !== message.id), feedback];
      save();
      return ok(feedback);
    }),
  ),
  http.delete(
    `${API}/messages/:messageId/feedback`,
    authed(({ params, user }) => {
      const message = db.messages.find((m) => m.id === params.messageId && m.role === "assistant");
      if (!message || !conversationOf(user, message.conversation_id))
        return fail(404, "NOT_FOUND", { message: MSG_MESSAGE_NOT_FOUND });
      db.feedback = db.feedback.filter((f) => f.message_id !== message.id);
      save();
      return noContent();
    }),
  ),

  // 19–22 admin (FS8, optional): one fixed account admin / admin
  http.post(`${API}/admin/login`, async ({ request }) => {
    await latency();
    const body = await readBody(request);
    if (typeof body?.username !== "string" || typeof body.password !== "string")
      return invalid(["body"], "username and password are required");
    if (body.username !== "admin" || body.password !== "admin") return fail(401, "INVALID_CREDENTIALS");
    const session: Session = { token: `mock-admin.${uuid()}`, user_id: "admin", expires_at: later(8 * HOUR) };
    db.adminSessions.push(session);
    save();
    const token: AdminToken = {
      access_token: session.token,
      token_type: "bearer",
      expires_at: session.expires_at,
      username: "admin",
    };
    return ok(token);
  }),
  http.get(
    `${API}/admin/me`,
    adminAuthed(({ session }) => ok({ username: "admin", expires_at: session.expires_at })),
  ),
  http.get(
    `${API}/admin/feedback`,
    adminAuthed(({ request }) => {
      const score = new URL(request.url).searchParams.get("score");
      if (score !== null && score !== "1" && score !== "-1")
        return invalid(["query", "score"], "score must be -1 or 1");
      // shortcut: serves the contract example (one page), not the mock db's feedback; build it from db in FS8
      const items = examples.adminFeedbackPage.items.filter((i) => score === null || i.score === Number(score));
      return ok({ items, next_cursor: null });
    }),
  ),
  http.get(
    `${API}/admin/stats`,
    adminAuthed(() => ok(examples.adminStats)),
  ),

  // Anything else under /api/v1: the contract's 404 instead of MSW's passthrough.
  http.all(`${API}/*`, () => fail(404, "NOT_FOUND", { message: MSG_NOT_FOUND })),
];
