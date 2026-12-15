// Vietnamese labels for contract enums (contract/API_CONTRACT.md 4.4, 5.3, 6; PRD_FRONTEND appendix B).
import type { DocumentLayer, GraphDirection, QuestionType, Stage } from "@/api/types";
import type { ThemeMode } from "@/lib/theme";

export const STAGE_LABELS: Record<Stage, string> = {
  queued: "Đang xếp hàng…",
  analyzing: "Đang phân tích câu hỏi…",
  extracting_facts: "Đang trích tình tiết của tình huống…", // case analysis only (contract 4.4, v2.2.0)
  retrieving: "Đang tìm điều luật liên quan…",
  expanding_graph: "Đang mở rộng theo đồ thị tri thức…",
  generating: "Đang soạn câu trả lời…",
  verifying: "Đang kiểm tra trích dẫn…",
  regenerating: "Trích dẫn chưa đạt, đang soạn lại…",
  fallback: "Chuyển sang trích nguyên văn điều luật…",
  checking_references: "Đang kiểm tra các căn cứ được viện dẫn…", // document check only (contract 4.4, v2.3.0)
};

/** The five fixed steps of StageProgress (PRD_FRONTEND 9.5.1). */
export const PROGRESS_STEPS: { stage: Stage; label: string }[] = [
  { stage: "analyzing", label: "Phân tích câu hỏi" },
  { stage: "retrieving", label: "Tìm điều luật liên quan" },
  { stage: "expanding_graph", label: "Mở rộng theo đồ thị tri thức" },
  { stage: "generating", label: "Soạn câu trả lời" },
  { stage: "verifying", label: "Kiểm tra trích dẫn" },
];

export const QUESTION_TYPE_LABELS: Record<QuestionType, string> = {
  definition: "Định nghĩa",
  condition: "Điều kiện",
  deadline_or_number: "Thời hạn/con số",
  penalty: "Chế tài",
  rights_obligations: "Quyền/nghĩa vụ",
  prohibited_act: "Hành vi bị cấm",
  effectiveness: "Hiệu lực",
  comparison: "So sánh",
  other: "Khác",
};

export const LAYER_LABELS: Record<DocumentLayer, string> = {
  core: "VĂN BẢN CHÍNH",
  supplementary: "VĂN BẢN HƯỚNG DẪN",
  historical: "HẾT HIỆU LỰC · CHỈ THÔNG TIN",
};

/** GraphRAG reason sentences (contract 5.3); `{seed}` / `{via}` are filled by lib/reason.ts. */
export const REASON_TEMPLATES: Record<GraphDirection, string> = {
  outgoing: "Được {seed} dẫn chiếu tới",
  incoming: "Dẫn chiếu tới {seed}",
  outgoing_2hop: "Được {seed} dẫn chiếu tới (2 bước, qua {via})",
  incoming_2hop: "Dẫn chiếu tới {seed} (2 bước, qua {via})",
  concept: "Định nghĩa / nhắc tới khái niệm {via} trong câu hỏi",
  delegation: "Văn bản quy định chi tiết của {seed}",
  sibling: "Cùng Điều với {seed}",
};

export const SOURCE_LABELS = {
  card: { first_stage: "Tìm trực tiếp", graph: "Từ đồ thị tri thức", attached: "Đính kèm theo quy tắc" },
  panel: { first_stage: "Trực tiếp", graph: "Đồ thị", attached: "Đính kèm" },
} as const;

export const CHECK_LABELS = { passed: "Đạt", failed: "Không đạt" } as const;

export const THEME_LABELS: Record<ThemeMode, string> = {
  light: "Sáng",
  dark: "Tối",
  system: "Theo hệ thống",
};
