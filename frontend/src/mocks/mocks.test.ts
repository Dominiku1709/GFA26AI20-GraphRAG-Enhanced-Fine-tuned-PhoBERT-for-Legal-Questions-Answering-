import { afterAll, beforeAll, beforeEach, describe, expect, it } from "vitest";

import type {
  AssistantMessage,
  Attachment,
  AttachmentList,
  AttachmentText,
  AuthToken,
  Conversation,
  ConversationPage,
  ErrorResponse,
  MessagePage,
} from "@/api/types";

import { maskPii, resetDb } from "./db";
import { sseText } from "./fixtures";
import { server } from "./node";
import { type Scenario, setScenario } from "./scenarios";
import { parseSse } from "./sse";

const BASE = "http://localhost/api/v1";

beforeAll(() => server.listen({ onUnhandledFrame: "error" }));
afterAll(() => server.close());
beforeEach(() => {
  resetDb();
  setScenario("answered");
});

async function call<T>(
  path: string,
  init: RequestInit & { token?: string } = {},
): Promise<{ status: number; body: T }> {
  const headers = new Headers(init.headers);
  if (init.token) headers.set("Authorization", `Bearer ${init.token}`);
  if (init.body) headers.set("Content-Type", "application/json");
  const res = await fetch(BASE + path, { ...init, headers });
  return { status: res.status, body: res.status === 204 ? (null as T) : ((await res.json()) as T) };
}

async function register(username = "nguyenvana"): Promise<string> {
  const { status, body } = await call<AuthToken>("/auth/register", {
    method: "POST",
    body: JSON.stringify({ username, password: "matkhau123" }),
  });
  expect(status).toBe(201);
  return body.access_token;
}

const newConversation = async (token: string) =>
  (await call<Conversation>("/conversations", { method: "POST", token, body: "{}" })).body;

/** POST a question with Accept: text/event-stream; return the event names and data in order (pings dropped). */
async function ask(token: string, conversationId: string, content = "Gọi 0912345678 hỏi về giấy phép?") {
  const res = await fetch(`${BASE}/conversations/${conversationId}/messages`, {
    method: "POST",
    headers: { Authorization: `Bearer ${token}`, "Content-Type": "application/json", Accept: "text/event-stream" },
    body: JSON.stringify({ content, debug: false }),
  });
  expect(res.headers.get("Content-Type")).toBe("text/event-stream");
  const frames = parseSse(await res.text()).filter((f) => !("ping" in f));
  return frames.map((f) => ("event" in f ? f : { event: "", data: null }));
}

const eventsOf = (text: string) => parseSse(text).flatMap((f) => ("event" in f ? [f.event] : []));

describe("auth", () => {
  it("registers, rejects duplicates case-insensitively, logs in and checks the token", async () => {
    const token = await register("NguyenVanA");
    expect(
      (await call("/auth/register", { method: "POST", body: '{"username":"nguyenvana","password":"12345678"}' }))
        .status,
    ).toBe(409);
    expect((await call("/auth/me")).status).toBe(401);
    expect((await call<{ username: string }>("/auth/me", { token })).body.username).toBe("nguyenvana");
    const bad = await call<{ error: { code: string } }>("/auth/login", {
      method: "POST",
      body: '{"username":"nguyenvana","password":"sai-mat-khau"}',
    });
    expect([bad.status, bad.body.error.code]).toEqual([401, "INVALID_CREDENTIALS"]);
    const good = await call<AuthToken>("/auth/login", {
      method: "POST",
      body: '{"username":"nguyenvana","password":"matkhau123"}',
    });
    expect(good.status).toBe(200);
    expect((await call("/admin/me", { token: good.body.access_token })).status).toBe(401);
  });
});

describe("conversations", () => {
  it("pages newest first with an opaque cursor and hides other users' conversations", async () => {
    const token = await register();
    const ids = [];
    for (let i = 0; i < 3; i++) ids.push((await newConversation(token)).id);
    const first = (await call<ConversationPage>("/conversations?limit=2", { token })).body;
    expect(first.items).toHaveLength(2);
    expect(first.next_cursor).not.toBeNull();
    const second = (await call<ConversationPage>(`/conversations?limit=2&cursor=${first.next_cursor}`, { token })).body;
    expect(second.items).toHaveLength(1);
    expect(second.next_cursor).toBeNull();
    expect(new Set([...first.items, ...second.items].map((c) => c.id))).toEqual(new Set(ids));
    expect((await call("/conversations?cursor=khong-hop-le", { token })).status).toBe(422);

    const other = await register("nguoikhac");
    expect((await call(`/conversations/${ids[0]}`, { token: other })).status).toBe(404);
    expect((await call(`/conversations/${ids[0]}`, { method: "DELETE", token })).status).toBe(204);
    expect((await call(`/conversations/${ids[0]}`, { token })).status).toBe(404);
  });
});

describe("questions over SSE", () => {
  it.each<[Scenario, string]>([
    ["answered", sseText.answered],
    ["fallback", sseText.fallback],
    ["failed", sseText.error],
  ])("%s replays the frames of the contract example in order", async (scenario, text) => {
    setScenario(scenario);
    const token = await register();
    const conversation = await newConversation(token);
    const frames = await ask(token, conversation.id);
    expect(frames.map((f) => f.event)).toEqual(eventsOf(text));

    const created = frames[0]!.data as { user_message: { content: string }; assistant_message_id: string };
    expect(created.user_message.content).toBe("Gọi [SĐT] hỏi về giấy phép?");
    const stored = await call<AssistantMessage>(
      `/conversations/${conversation.id}/messages/${created.assistant_message_id}`,
      { token },
    );
    expect(stored.body.state).toBe(scenario === "failed" ? "failed" : "completed");
    expect(stored.body.conversation_id).toBe(conversation.id);
  });

  it("small talk answers right away with status chitchat, whatever the scenario (contract rule 8.17)", async () => {
    setScenario("busy");
    const token = await register();
    const conversation = await newConversation(token);
    for (const content of ["Xin chào!", "cảm ơn", "???"]) {
      const frames = await ask(token, conversation.id, content);
      expect(frames.map((f) => f.event)).toEqual(eventsOf(sseText.chitchat));
      const answer = frames.find((f) => f.event === "answer")!.data as AssistantMessage;
      expect([answer.status, answer.citations.length, answer.debug]).toEqual(["chitchat", 0, null]);
    }
    const legal = await call(`/conversations/${conversation.id}/messages`, {
      method: "POST",
      token,
      body: JSON.stringify({ content: "Chào hỏi về giấy phép kinh doanh?" }), // not small talk: the busy scenario
    });
    expect(legal.status).toBe(503);
  });

  it("drop closes without done; the answer is pending for 2 polls, completed on the 3rd", async () => {
    setScenario("drop");
    const token = await register();
    const conversation = await newConversation(token);
    const frames = await ask(token, conversation.id);
    expect(frames.map((f) => f.event)).toEqual(["message.created", "status", "status"]);
    const id = (frames[0]!.data as { assistant_message_id: string }).assistant_message_id;
    const poll = async () =>
      (await call<AssistantMessage>(`/conversations/${conversation.id}/messages/${id}`, { token })).body.state;
    expect([await poll(), await poll(), await poll()]).toEqual(["pending", "pending", "completed"]);
  });

  it("rejects before the stream opens: rate limit with Retry-After, empty question", async () => {
    const token = await register();
    const conversation = await newConversation(token);
    const empty = await call<{ error: { code: string } }>(`/conversations/${conversation.id}/messages`, {
      method: "POST",
      token,
      body: '{"content":"   "}',
    });
    expect(empty.body.error.code).toBe("INPUT_EMPTY");
    setScenario("rate_limited");
    const res = await fetch(`${BASE}/conversations/${conversation.id}/messages`, {
      method: "POST",
      headers: { Authorization: `Bearer ${token}`, "Content-Type": "application/json" },
      body: '{"content":"Câu hỏi"}',
    });
    expect([res.status, res.headers.get("Retry-After")]).toEqual([429, "15"]);
  });
});

describe("messages and feedback", () => {
  it("pages history newest first (oldest first inside a page) and stores feedback", async () => {
    const token = await register();
    const conversation = await newConversation(token);
    await ask(token, conversation.id);
    const first = (await call<MessagePage>(`/conversations/${conversation.id}/messages?limit=1`, { token })).body;
    expect(first.items.map((m) => m.role)).toEqual(["assistant"]);
    const older = (
      await call<MessagePage>(`/conversations/${conversation.id}/messages?limit=1&cursor=${first.next_cursor}`, {
        token,
      })
    ).body;
    expect([older.items.map((m) => m.role), older.next_cursor]).toEqual([["user"], null]);

    const answerId = first.items[0]!.id;
    const put = await call(`/messages/${answerId}/feedback`, {
      method: "PUT",
      token,
      body: '{"score":-1,"note":null}',
    });
    expect(put.status).toBe(200);
    const again = (await call<MessagePage>(`/conversations/${conversation.id}/messages`, { token })).body;
    expect((again.items[1] as AssistantMessage).feedback?.score).toBe(-1);
    expect((await call(`/messages/${answerId}/feedback`, { method: "DELETE", token })).status).toBe(204);
  });
});

describe("attachments", () => {
  const PNG = new Uint8Array([0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a]);
  const upload = async (token: string, conversationId: string, bytes: BlobPart, name: string) => {
    const form = new FormData();
    form.append("file", new File([bytes], name));
    const res = await fetch(`${BASE}/conversations/${conversationId}/attachments`, {
      method: "POST",
      headers: { Authorization: `Bearer ${token}` },
      body: form,
    });
    return { status: res.status, body: (await res.json()) as Attachment & ErrorResponse };
  };

  it("reads a file after a while, checks its bytes not its name, keeps it to its owner", async () => {
    setScenario("attachment_warning");
    const token = await register();
    const conversation = await newConversation(token);
    const first = await upload(token, conversation.id, PNG, "C:\\anh\\the.jpg"); // PNG bytes, misleading name
    expect([first.status, first.body.status, first.body.media_type, first.body.filename]).toEqual([
      202,
      "processing",
      "image/png",
      "the.jpg",
    ]);
    const get = () => call<Attachment>(`/attachments/${first.body.id}`, { token });
    expect((await get()).body.status).toBe("processing");
    await new Promise((r) => setTimeout(r, 350));
    const ready = (await get()).body;
    expect([ready.status, ready.warnings.map((w) => w.code)]).toEqual(["ready", ["ID_DOCUMENT"]]);

    const text = await upload(token, conversation.id, new TextEncoder().encode("hello"), "a.png");
    expect([text.status, text.body.error.code]).toEqual([415, "ATTACHMENT_TYPE"]);
    expect((await call(`/attachments/${first.body.id}`, { token: await register("nguoikhac") })).status).toBe(404);
    const list = await call<AttachmentList>(`/conversations/${conversation.id}/attachments`, { token });
    expect(list.body.items.map((a) => a.index)).toEqual([1]);
    expect((await call(`/attachments/${first.body.id}`, { method: "DELETE", token })).status).toBe(204);
    expect((await get()).status).toBe(404);
  });

  it("files only go with doc_check, which checks them (rule 23) and answers with the real example", async () => {
    const token = await register();
    const conversation = await newConversation(token);
    const post = (body: object, accept = "application/json") =>
      fetch(`${BASE}/conversations/${conversation.id}/messages`, {
        method: "POST",
        headers: { Authorization: `Bearer ${token}`, "Content-Type": "application/json", Accept: accept },
        body: JSON.stringify({ content: "Kiểm tra giúp tôi", ...body }),
      });
    const code = async (body: object) => ((await (await post(body)).json()) as ErrorResponse).error.code;
    expect(await code({ attachment_ids: [crypto.randomUUID()] })).toBe("ATTACHMENT_NOT_ALLOWED");
    expect(await code({ mode: "doc_check", attachment_ids: [] })).toBe("ATTACHMENT_REQUIRED");
    const { id } = (await upload(token, conversation.id, PNG, "a.png")).body;
    expect(await code({ mode: "doc_check", attachment_ids: [id] })).toBe("ATTACHMENT_NOT_READY");
    await new Promise((r) => setTimeout(r, 350));

    const frames = parseSse(
      await (await post({ mode: "doc_check", attachment_ids: [id] }, "text/event-stream")).text(),
    );
    const events = frames.flatMap((f) => ("event" in f ? [f] : []));
    expect(events.map((f) => f.event)).toEqual(["message.created", "status", "answer", "done"]);
    expect((events[1]!.data as { stage: string }).stage).toBe("checking_references");
    const answer = events[2]!.data as AssistantMessage;
    expect([answer.mode, answer.generator, answer.attachment_ids, answer.doc_check?.summary.total]).toEqual([
      "doc_check",
      "extractive",
      [id],
      6,
    ]);
    setScenario("attachments_off");
    expect(await code({ mode: "doc_check", attachment_ids: [id] })).toBe("MODE_UNAVAILABLE");
  });

  it("serves the text once ready and stores a corrected chunk, masked again (#27–#28)", async () => {
    const token = await register();
    const conversation = await newConversation(token);
    await upload(token, conversation.id, PNG, "a.png");
    const { id } = (await upload(token, conversation.id, PNG, "b.png")).body;
    const path = `/attachments/${id}/text`;
    expect((await call<AttachmentText>(path, { token })).body.pages).toEqual([]); // still being read
    await new Promise((r) => setTimeout(r, 350));
    const chunks = (await call<AttachmentText>(path, { token })).body.pages.flatMap((p) => p.chunks);
    expect(chunks[0]!.chunk_id).toBe("F2.P1.C1"); // ids of the second file

    const patch = (body: object) =>
      call<AttachmentText & ErrorResponse>(path, { method: "PATCH", token, body: JSON.stringify(body) });
    const saved = await patch({ chunk_id: "F2.P1.C2", text: "Gọi 0912345678" });
    expect(saved.body.pages[0]!.chunks[1]).toEqual({ chunk_id: "F2.P1.C2", text: "Gọi [SĐT]", edited: true });
    expect((await call<AttachmentText>(path, { token })).body.pages[0]!.chunks[1]!.edited).toBe(true);
    for (const bad of [
      { chunk_id: "F2.P9.C9", text: "x" },
      { chunk_id: "F2.P1.C1", text: "" },
      { chunk_id: "x", text: "x" },
    ])
      expect((await patch(bad)).body.error.code).toBe("VALIDATION_ERROR");
    expect((await call(path, { token: await register("nguoikhac") })).status).toBe(404);
  });
});

describe("maskPii", () => {
  it("masks e-mail, phone and ID numbers", () => {
    expect(maskPii("a.b@vi.du.vn 0912345678 012345678901 123456789")).toBe("[EMAIL] [SĐT] [SỐ GIẤY TỜ] [SỐ GIẤY TỜ]");
  });
});
