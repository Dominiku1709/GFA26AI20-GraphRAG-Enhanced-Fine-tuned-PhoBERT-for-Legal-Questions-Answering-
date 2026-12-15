// Vietnamese labels of attachments (contract v2.3.0, API_CONTRACT 6; PRD backend E.3.5, E.9).
// The sentence of a warning is `warning.message` from the server; these are the short names for badges.
import type { Attachment, AttachmentWarningCode } from "@/api/types";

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
} as const;

export const STATUS_LABELS: Record<Attachment["status"], string> = {
  processing: "Đang đọc",
  ready: "Sẵn sàng",
  failed: "Không đọc được",
};
