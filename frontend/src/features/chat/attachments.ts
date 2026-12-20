// Attachment upload, polling and removal (contract 5.6; PRD backend E.9). State lives in stores/attachments.ts.
import { useQuery } from "@tanstack/react-query";
import { useMemo } from "react";

import { api } from "@/api/client";
import { ApiError } from "@/api/errors";
import { queryClient } from "@/api/queryClient";
import { queryKeys } from "@/api/queryKeys";
import type { Attachment } from "@/api/types";
import { useMeta } from "@/features/system/useMeta";
import { isReady, type TrayItem, useAttachmentsStore } from "@/stores/attachments";

const POLL_MS = 1000;
const POLL_MAX_MS = 120_000; // E.9: then the chip says reading took too long

const store = () => useAttachmentsStore.getState();
const sleep = (ms: number) => new Promise((r) => setTimeout(r, ms));
const tray = (conversationId: string) => store().trays[conversationId] ?? [];
const present = (conversationId: string, key: string) => tray(conversationId).some((i) => i.key === key);
const refreshCount = (conversationId: string) =>
  void queryClient.invalidateQueries({ queryKey: queryKeys.attachments(conversationId) });

/** Files of this conversation still on the server (expired ones are not listed); off while the feature is off. */
export function useAttachmentList(conversationId: string | undefined, enabled: boolean) {
  return useQuery({
    queryKey: queryKeys.attachments(conversationId ?? ""),
    queryFn: async () =>
      (
        await api.GET("/conversations/{conversation_id}/attachments", {
          params: { path: { conversation_id: conversationId! } },
        })
      ).data!,
    enabled: enabled && !!conversationId,
  });
}

/** Files still on the server by id, for an answer or the history; null until known (or while the feature is off). */
export function useAttachmentsById(conversationId: string): Map<string, Attachment> | null {
  const enabled = !!useMeta()?.attachments?.enabled;
  const { data } = useAttachmentList(conversationId, enabled);
  return useMemo(() => (data ? new Map(data.items.map((a) => [a.id, a])) : null), [data]);
}

/** "n/20 tệp". */
export const useAttachmentCount = (conversationId: string | undefined, enabled: boolean): number =>
  useAttachmentList(conversationId, enabled).data?.items.length ?? 0;

/** A file shown in `AttachmentViewer`: from the tray (with the user's own picture) or from the server list. */
export interface ViewerTarget {
  attachment: Attachment;
  previewUrl: string | null;
  /** The tray chip to turn grey on a 410; null when opened from an answer or the history. */
  trayKey: string | null;
  /** Chunk to scroll to (from a document-check reference). */
  chunkId?: string;
}

const messageOf = (error: unknown) =>
  error instanceof ApiError ? error.message : "Không tải được tệp lên. Vui lòng thử lại.";

/** Polls GET /attachments/{id} every second until ready / failed, at most 2 minutes. */
async function follow(conversationId: string, key: string, id: string): Promise<void> {
  const started = Date.now();
  while (Date.now() - started < POLL_MAX_MS) {
    await sleep(POLL_MS);
    if (!present(conversationId, key)) return; // removed meanwhile
    try {
      const { data } = await api.GET("/attachments/{attachment_id}", { params: { path: { attachment_id: id } } });
      store().update(conversationId, key, { attachment: data! });
      if (data!.status !== "processing") return;
    } catch (error) {
      if (error instanceof ApiError && error.code === "ATTACHMENT_EXPIRED")
        store().update(conversationId, key, { expired: true });
      else store().update(conversationId, key, { problem: messageOf(error) });
      return;
    }
  }
  store().update(conversationId, key, { timedOut: true });
}

async function upload(conversationId: string, file: File): Promise<void> {
  const key = crypto.randomUUID();
  const previewUrl = file.type.startsWith("image/") ? URL.createObjectURL(file) : null;
  const item: TrayItem = {
    key,
    name: file.name,
    previewUrl,
    attachment: null,
    problem: null,
    expired: false,
    timedOut: false,
    kept: false,
  };
  store().add(conversationId, item);
  try {
    const { data } = await api.POST("/conversations/{conversation_id}/attachments", {
      params: { path: { conversation_id: conversationId } },
      body: { file: file as unknown as string }, // the generated type of a binary field is string
      bodySerializer: (body) => {
        const form = new FormData();
        form.append("file", body.file as unknown as File);
        return form;
      },
    });
    store().update(conversationId, key, { attachment: data! });
    refreshCount(conversationId);
    if (data!.status === "processing") await follow(conversationId, key, data!.id);
  } catch (error) {
    store().update(conversationId, key, { problem: messageOf(error) });
  }
}

/** Uploads the picked files at once, side by side (the server reads them one at a time). */
export function attachFiles(conversationId: string, files: File[]): void {
  files.forEach((f) => void upload(conversationId, f));
}

/** ✕ on a chip: DELETE on the server when it got there; an expired or vanished file just leaves the tray. */
export async function removeFromTray(conversationId: string, item: TrayItem): Promise<void> {
  store().remove(conversationId, [item.key]);
  if (!item.attachment || item.expired) return;
  try {
    await api.DELETE("/attachments/{attachment_id}", { params: { path: { attachment_id: item.attachment.id } } });
  } catch {
    // 404 / 410: already gone; anything else: it expires on its own (ttl_hours)
  }
  refreshCount(conversationId);
}

/** After an ATTACHMENT_* refusal: reload every file of the tray, so an expired or failed one shows it. */
export async function recheckTray(conversationId: string): Promise<void> {
  await Promise.all(
    tray(conversationId)
      .filter((i) => i.attachment && !i.expired)
      .map(async (i) => {
        try {
          const { data } = await api.GET("/attachments/{attachment_id}", {
            params: { path: { attachment_id: i.attachment!.id } },
          });
          store().update(conversationId, i.key, { attachment: data! });
        } catch (error) {
          if (error instanceof ApiError && error.code === "ATTACHMENT_EXPIRED")
            store().update(conversationId, i.key, { expired: true });
        }
      }),
  );
}

/** A 410 turns the chip grey ("Đã hết hạn"), in the tray and in the history; the error goes on to the caller. */
function noteExpiry(conversationId: string, target: ViewerTarget, error: unknown): never {
  if (error instanceof ApiError && error.code === "ATTACHMENT_EXPIRED") {
    if (target.trayKey) store().update(conversationId, target.trayKey, { expired: true });
    refreshCount(conversationId);
  }
  throw error;
}

/** Text read from a ready file, by page and chunk (#27). */
export function useAttachmentText(conversationId: string, target: ViewerTarget) {
  const id = target.attachment.id;
  return useQuery({
    queryKey: queryKeys.attachmentText(id),
    queryFn: async () => {
      try {
        return (await api.GET("/attachments/{attachment_id}/text", { params: { path: { attachment_id: id } } })).data!;
      } catch (error) {
        noteExpiry(conversationId, target, error);
      }
    },
  });
}

/** Stores a corrected chunk (#28); the server masks it again and answers with the whole text. */
export async function saveChunk(
  conversationId: string,
  target: ViewerTarget,
  chunkId: string,
  text: string,
): Promise<void> {
  const id = target.attachment.id;
  try {
    const { data } = await api.PATCH("/attachments/{attachment_id}/text", {
      params: { path: { attachment_id: id } },
      body: { chunk_id: chunkId, text },
    });
    queryClient.setQueryData(queryKeys.attachmentText(id), data!);
  } catch (error) {
    noteExpiry(conversationId, target, error);
  }
}

/** Ids sent with a document-check question. */
export const readyAttachmentIds = (conversationId: string): string[] =>
  tray(conversationId)
    .filter(isReady)
    .map((i) => i.attachment!.id);

/** After message.created: the sent files leave the tray (they stay listed on the server until they expire). */
export function dropSent(conversationId: string, ids: string[]): void {
  store().remove(
    conversationId,
    tray(conversationId)
      .filter((i) => i.attachment && ids.includes(i.attachment.id))
      .map((i) => i.key),
  );
}
