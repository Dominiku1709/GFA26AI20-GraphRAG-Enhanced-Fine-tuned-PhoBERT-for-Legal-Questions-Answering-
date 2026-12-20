// Vietnamese labels of attachments (contract v2.3.0, API_CONTRACT 6; PRD backend E.3.5, E.9).
// The sentence of a warning is `warning.message` from the server; these are the short names for badges.
import type { Attachment, AttachmentWarningCode, DocCheckNumber, DocCheckReference } from "@/api/types";

export const WARNING_LABELS: Record<AttachmentWarningCode, string> = {
  ID_DOCUMENT: "Có vẻ là giấy tờ tùy thân",
  PERSONAL_DATA_LIST: "Danh sách dữ liệu của nhiều người",
  LAW_TEXT: "Văn bản luật đã có trong hệ thống",
  LOW_CONFIDENCE: "Chữ đọc chưa chắc chắn",
  NO_TEXT: "Không đọc được chữ",
  TRUNCATED_PAGES: "Chỉ đọc các trang đầu",
};

export const ATTACHMENT_TEXTS = {
  placeholder:
    "Đính kèm văn bản rồi nhập yêu cầu, ví dụ: Kiểm tra giúp tôi các căn cứ được viện dẫn trong văn bản này.",
  needFile: "Hãy đính kèm văn bản cần kiểm tra (nút ghim bên trái) rồi gửi.",
  waitFile: "Đang đọc chữ trong tệp, gửi được khi tệp sẵn sàng.",
  onlyDocCheck: "Tệp dùng ở chế độ Kiểm tra văn bản.",
  switchToDocCheck: "Chuyển sang Kiểm tra văn bản",
} as const;

/** `AttachmentViewer` (FDK2). */
export const VIEWER_TEXTS = {
  open: "Xem chữ",
  check: "Mở trình xem để kiểm tra",
  description:
    "Chữ đọc được từ tệp. Đoạn nào đọc sai thì sửa lại trước khi gửi. Số điện thoại, email, số giấy tờ được che khi lưu.",
  noOriginal: "Tệp gốc không được lưu, chỉ còn phần chữ đã đọc.",
  loading: "Đang tải chữ của tệp",
  empty: "Không có chữ nào trong tệp.",
  edited: "Đã sửa",
  saveFailed: "Không lưu được đoạn này. Vui lòng thử lại.",
} as const;

/** Contract 6 (v2.3.0); a Record over the generated enum, so a new value fails the type check. */
export const REFERENCE_RESULT_LABELS: Record<DocCheckReference["result"], string> = {
  ok: "Hợp lệ",
  expired: "Hết hiệu lực",
  not_found: "Không tồn tại",
  out_of_corpus: "Ngoài phạm vi dữ liệu (không kết luận)",
  unresolved: "Không xác định được văn bản",
};

export const NUMBER_RESULT_LABELS: Record<DocCheckNumber["result"], string> = {
  match: "Khớp",
  mismatch: "Không khớp",
  not_checkable: "Không đối chiếu được",
};

/** `DocCheckCard` (FDK2 phần 2). */
export const DOC_CHECK_TEXTS = {
  title: "Kết quả kiểm tra văn bản",
  references: "Căn cứ được viện dẫn",
  numbers: "Đối chiếu con số",
  expected: "Quy định",
  expired: "Tệp đã hết hạn",
} as const;

/** `F1.P2.C3` ⇒ "Tệp 1 · trang 2 · đoạn 3" (contract AttachmentChunk.chunk_id). */
export const chunkLabel = (chunkId: string): string => {
  const [f, p, c] = chunkId.split(".").map((part) => part.slice(1));
  return `Tệp ${f} · trang ${p} · đoạn ${c}`;
};

export const STATUS_LABELS: Record<Attachment["status"], string> = {
  processing: "Đang đọc",
  ready: "Sẵn sàng",
  failed: "Không đọc được",
};
