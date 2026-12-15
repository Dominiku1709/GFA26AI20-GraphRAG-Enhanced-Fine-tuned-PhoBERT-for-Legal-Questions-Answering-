// Vietnamese labels of the case-analysis mode (PRD_FRONTEND appendix B.2, copied as written; contract v2.2.0).
import type {
  ApplicationVerdict,
  CaseAction,
  CaseConsent,
  CaseDataType,
  CaseDomain,
  CaseFactSource,
  CaseLabel,
  CaseRole,
  CaseSection,
  FormatIssueCode,
  Stage,
} from "@/api/types";

export const CASE_LABELS: Record<CaseLabel, string> = {
  violation: "Có dấu hiệu vi phạm",
  no_violation: "Không vi phạm",
  obligation_required: "Phải thực hiện nghĩa vụ",
  needs_more_info: "Cần thêm thông tin",
  out_of_scope: "Ngoài phạm vi văn bản",
  no_conclusion: "Chưa tự kết luận (trích căn cứ)",
};

export const VERDICT_LABELS: Record<ApplicationVerdict, string> = {
  met: "Đáp ứng",
  not_met: "Không đáp ứng",
  unclear: "Chưa rõ",
};

export const ROLE_LABELS: Record<CaseRole, string> = {
  controller: "Bên kiểm soát dữ liệu",
  processor: "Bên xử lý dữ liệu",
  third_party: "Bên thứ ba",
  state_agency: "Cơ quan nhà nước",
  data_subject: "Chủ thể dữ liệu",
  unknown: "Chưa rõ",
};

export const DOMAIN_LABELS: Record<CaseDomain, string> = {
  general: "Chung",
  advertising: "Quảng cáo",
  employment: "Lao động",
  recruitment: "Tuyển dụng",
  health_insurance: "Sức khoẻ, bảo hiểm",
  banking_finance: "Tài chính, ngân hàng",
  social_media: "Mạng xã hội",
  cloud_computing: "Điện toán đám mây",
  children: "Trẻ em",
  other: "Khác",
};

export const DATA_TYPE_LABELS: Record<CaseDataType, string> = {
  basic: "Dữ liệu cá nhân cơ bản",
  sensitive: "Dữ liệu cá nhân nhạy cảm",
  children: "Dữ liệu của trẻ em",
  biometric: "Dữ liệu sinh trắc học",
  location: "Dữ liệu vị trí",
  unknown: "Chưa rõ",
};

export const ACTION_LABELS: Record<CaseAction, string> = {
  collection: "Thu thập",
  sharing_disclosure: "Chia sẻ, cung cấp",
  trading: "Mua bán",
  cross_border_transfer: "Chuyển dữ liệu ra nước ngoài",
  breach: "Lộ, lọt dữ liệu",
  advertising: "Quảng cáo",
  deletion: "Xoá, huỷ",
  request_refusal: "Từ chối yêu cầu của chủ thể",
  monitoring: "Giám sát",
  storage: "Lưu trữ",
  consent_withdrawal: "Rút lại sự đồng ý",
  credit_scoring: "Chấm điểm tín dụng",
  document_verification: "Xác thực giấy tờ",
  public_disclosure: "Công khai",
};

export const CONSENT_LABELS: Record<CaseConsent, string> = {
  given: "Có đồng ý",
  not_given: "Không đồng ý",
  silence: "Im lặng (không trả lời)",
  withdrawn: "Đã rút lại",
  unknown: "Chưa rõ",
};

export const PAID_LABELS = { true: "Có thu tiền", false: "Không thu tiền" } as const;

// B.2 has llm / rule only; `rule_and_llm` (contract, `actions` only) is named the same way.
export const FACT_SOURCE_LABELS: Record<CaseFactSource, string> = {
  llm: "Mô hình",
  rule: "Quy tắc",
  rule_and_llm: "Quy tắc + Mô hình",
};

export const FACT_FIELD_LABELS = {
  role: "Vai trò",
  domain: "Lĩnh vực",
  data_type: "Loại dữ liệu",
  actions: "Hành vi",
  consent: "Sự đồng ý",
  paid: "Thu tiền",
} as const;

export const FORMAT_ISSUE_LABELS: Record<FormatIssueCode, string> = {
  F1: "Thiếu mục",
  F2: "Nhãn không hợp lệ",
  F3: "Dòng Quy định không có mã căn cứ",
  F4: "Dòng Áp dụng sai dạng",
  LLM: "Lỗi gọi mô hình",
};

export const SECTION_LABELS: Record<CaseSection, string> = {
  rules: "Quy định",
  application: "Áp dụng",
  conclusion: "Kết luận",
};

/** Stage labels that differ in case mode; the other stages keep the lookup ones (STAGE_LABELS). */
export const CASE_STAGE_LABELS: Partial<Record<Stage, string>> = {
  extracting_facts: "Đang trích tình tiết…",
  generating: "Đang phân tích theo IRAC…",
  regenerating: "Phân tích chưa đạt kiểm tra, đang soạn lại…",
  fallback: "Chuyển sang khung đối chiếu…",
};

/** The six fixed steps of StageProgress in case mode (PRD_FRONTEND 9.5.1). */
export const CASE_PROGRESS_STEPS: { stage: Stage; label: string }[] = [
  { stage: "analyzing", label: "Phân tích câu hỏi" },
  { stage: "extracting_facts", label: "Trích tình tiết" },
  { stage: "retrieving", label: "Tìm điều luật theo từng vấn đề" },
  { stage: "expanding_graph", label: "Mở rộng theo đồ thị tri thức" },
  { stage: "generating", label: "Phân tích IRAC" },
  { stage: "verifying", label: "Kiểm tra trích dẫn" },
];

export const CASE_TEXTS = {
  mode: { lookup: "Tra cứu", case_analysis: "Phân tích tình huống", doc_check: "Kiểm tra văn bản" },
  experimental: "Thử nghiệm",
  footer: "Tính năng mở rộng, chưa được đánh giá định lượng. Không thay thế tư vấn pháp lý.",
  fallbackStatus: "Khung đối chiếu",
  fallbackBox:
    "Bản phân tích của mô hình chưa vượt qua kiểm tra sau 2 lần, nên hệ thống chỉ trình bày khung đối chiếu và nguyên văn căn cứ, không tự kết luận.",
  fallbackBoxExtractive:
    "Bạn đã chọn chế độ trích nguyên văn: hệ thống chỉ trình bày khung đối chiếu và nguyên văn căn cứ, không tự kết luận.",
  placeholder:
    "Kể lại tình huống: ai làm gì, với loại dữ liệu nào, có hỏi ý kiến người có dữ liệu không, có thu tiền không…",
  composerHint: "Mỗi lượt phân tích dùng nhiều tài nguyên; tối đa 3 câu/phút.",
  progressFooter: "Câu trả lời chỉ hiển thị sau khi đã kiểm tra trích dẫn. Phân tích tình huống thường mất 30–60 giây.",
  unavailableToast: "Chế độ phân tích tình huống đang tạm tắt.",
} as const;

/** Label of an enum value; a value from a newer backend shows as the raw code instead of crashing (9.5.5). */
export function labelOf<K extends string>(labels: Record<K, string>, value: string): string {
  const label = (labels as Record<string, string | undefined>)[value];
  if (label === undefined) console.warn("Unknown case-analysis value", value);
  return label ?? value;
}
