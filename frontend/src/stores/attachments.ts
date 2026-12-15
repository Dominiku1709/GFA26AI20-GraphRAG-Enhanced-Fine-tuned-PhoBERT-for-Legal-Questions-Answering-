// Files picked in the composer, per conversation (PRD backend E.9 `AttachmentTray`). In memory only: the browser
// keeps no file or text (PRD_FRONTEND 11.3); after a reload the tray is empty and the files expire on the server.
import { create } from "zustand";

import type { Attachment } from "@/api/types";

export interface TrayItem {
  key: string;
  name: string;
  /** Object URL of the user's own image, never fetched back from the server (D38); null for a PDF. */
  previewUrl: string | null;
  /** null while uploading. */
  attachment: Attachment | null;
  /** The server refused the upload, or polling failed: its message. */
  problem: string | null;
  expired: boolean;
  timedOut: boolean;
  /** ID_DOCUMENT / PERSONAL_DATA_LIST answered with "Vẫn dùng". */
  kept: boolean;
}

interface AttachmentsState {
  trays: Record<string, TrayItem[]>;
  /** A pick refused before upload (type, size, count), shown under the tray. */
  notices: Record<string, string | undefined>;
  add: (conversationId: string, item: TrayItem) => void;
  update: (conversationId: string, key: string, patch: Partial<TrayItem>) => void;
  remove: (conversationId: string, keys: string[]) => void;
  setNotice: (conversationId: string, notice: string | undefined) => void;
}

export const useAttachmentsStore = create<AttachmentsState>()((set) => ({
  trays: {},
  notices: {},
  add: (id, item) => set((s) => ({ trays: { ...s.trays, [id]: [...(s.trays[id] ?? []), item] } })),
  update: (id, key, patch) =>
    set((s) => ({
      trays: { ...s.trays, [id]: (s.trays[id] ?? []).map((i) => (i.key === key ? { ...i, ...patch } : i)) },
    })),
  remove: (id, keys) =>
    set((s) => {
      const tray = s.trays[id] ?? [];
      tray.forEach((i) => keys.includes(i.key) && i.previewUrl && URL.revokeObjectURL(i.previewUrl));
      return { trays: { ...s.trays, [id]: tray.filter((i) => !keys.includes(i.key)) } };
    }),
  setNotice: (id, notice) => set((s) => ({ notices: { ...s.notices, [id]: notice } })),
}));

const NO_ITEMS: TrayItem[] = [];
export const useTray = (conversationId: string | undefined): TrayItem[] =>
  useAttachmentsStore((s) => (conversationId && s.trays[conversationId]) || NO_ITEMS);

/** A file the next document-check question can take. */
export const isReady = (i: TrayItem): boolean => i.attachment?.status === "ready" && !i.expired;
/** Still uploading or being read: sending waits (E.9). */
export const isBusy = (i: TrayItem): boolean =>
  !i.problem && !i.expired && !i.timedOut && (i.attachment === null || i.attachment.status === "processing");
