/**
 * The 12 in-force documents shown on the public home page (PRD_FRONTEND 9.11). A constant because `/documents`
 * needs a login and the corpus is frozen (snapshot 13/09/2026); values match contract/examples/documents.json.
 */
export interface HomeDocument {
  kind: "law" | "guide";
  /** Text on the book spine. */
  spine: string;
  /** Name on the catalogue card. */
  name: string;
  number: string;
  /** Laws only: effective date, dd/MM/yyyy. */
  effectiveFrom?: string;
  /** Short italic note after the name. */
  note?: string;
}

export const HOME_DOCUMENTS: HomeDocument[] = [
  {
    kind: "law",
    spine: "LUẬT BẢO VỆ DỮ LIỆU CÁ NHÂN",
    name: "Luật Bảo vệ dữ liệu cá nhân",
    number: "91/2025/QH15",
    effectiveFrom: "01/01/2026",
  },
  {
    kind: "law",
    spine: "LUẬT AN NINH MẠNG",
    name: "Luật An ninh mạng",
    number: "116/2025/QH15",
    effectiveFrom: "01/07/2026",
  },
  { kind: "guide", spine: "NĐ 356/2025", name: "Nghị định 356/2025", number: "356/2025/NĐ-CP" },
  { kind: "guide", spine: "NĐ 330/2026", name: "Nghị định 330/2026", number: "330/2026/NĐ-CP", note: "xử phạt" },
  { kind: "guide", spine: "NĐ 333/2026", name: "Nghị định 333/2026", number: "333/2026/NĐ-CP" },
  { kind: "guide", spine: "NĐ 331/2026", name: "Nghị định 331/2026", number: "331/2026/NĐ-CP" },
  { kind: "guide", spine: "NĐ 332/2026", name: "Nghị định 332/2026", number: "332/2026/NĐ-CP" },
  { kind: "guide", spine: "NĐ 329/2026", name: "Nghị định 329/2026", number: "329/2026/NĐ-CP" },
  { kind: "guide", spine: "NĐ 341/2026", name: "Nghị định 341/2026", number: "341/2026/NĐ-CP" },
  { kind: "guide", spine: "NĐ 343/2026", name: "Nghị định 343/2026", number: "343/2026/NĐ-CP" },
  { kind: "guide", spine: "NĐ 327/2026", name: "Nghị định 327/2026", number: "327/2026/NĐ-CP" },
  { kind: "guide", spine: "TT 47/2026", name: "Thông tư 47/2026/TT-BCA", number: "47/2026/TT-BCA" },
];

/** Hero footnote: "Luật …, Nghị định 356/2025, 330/2026, … và Thông tư 47/2026/TT-BCA." */
export const HOME_DOCUMENT_SENTENCE =
  "Luật Bảo vệ dữ liệu cá nhân 91/2025/QH15, Luật An ninh mạng 116/2025/QH15, Nghị định 356/2025, 330/2026, 333/2026, 331/2026, 332/2026, 329/2026, 341/2026, 343/2026, 327/2026 và Thông tư 47/2026/TT-BCA.";

export const CAPABILITIES = [
  {
    title: "Trả lời có căn cứ đến từng khoản",
    text: "Mỗi ý trong câu trả lời gắn với một Điều, Khoản cụ thể. Bấm vào để đọc nguyên văn trong văn bản gốc.",
    graph: false,
  },
  {
    title: "Lần theo dẫn chiếu giữa các văn bản",
    text: "Đồ thị tri thức nối luật với nghị định, thông tư hướng dẫn và các khoản dẫn chiếu nhau, để không bỏ sót căn cứ nằm ở văn bản khác.",
    graph: true,
  },
  {
    title: "Kiểm tra trích dẫn trước khi trả lời",
    text: "Hệ thống đối chiếu mã căn cứ, con số, chủ thể và chế tài với đoạn luật được trích. Không đạt thì soạn lại hoặc trả nguyên văn.",
    graph: false,
  },
] as const;

export const STEPS = [
  {
    numeral: "I",
    title: "Phân tích câu hỏi",
    text: "Tách từ, nhận diện loại câu hỏi và thực thể pháp lý.",
    graph: false,
  },
  {
    numeral: "II",
    title: "Tìm điều luật",
    text: "BM25 kết hợp PhoBERT đã fine-tune, chọn 5 đoạn phù hợp nhất.",
    graph: false,
  },
  {
    numeral: "III",
    title: "Mở rộng theo đồ thị",
    text: "Đi theo dẫn chiếu, hướng dẫn thi hành, thêm tối đa 3 đoạn.",
    graph: true,
  },
  {
    numeral: "IV",
    title: "Soạn câu trả lời",
    text: "Qwen3.5-4B chạy cục bộ, chỉ dùng các đoạn đã tìm được.",
    graph: false,
  },
  {
    numeral: "V",
    title: "Kiểm tra trích dẫn",
    text: "Đạt mới hiển thị; không đạt thì soạn lại hoặc trích nguyên văn.",
    graph: false,
  },
] as const;
