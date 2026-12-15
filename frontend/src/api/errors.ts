// ApiError and the error → UI table of PRD_FRONTEND 10.6 (branch on `code`, never on `message`).
import type { ErrorCode, ErrorResponse } from "./types";

export class ApiError extends Error {
  readonly status: number;
  readonly code: ErrorCode;
  readonly details: Record<string, unknown> | undefined;
  readonly requestId: string | undefined;
  /** Seconds, from the Retry-After header (429, 503). */
  readonly retryAfter: number | undefined;

  constructor(status: number, body: ErrorResponse["error"] | undefined, retryAfter: number | undefined) {
    super(body?.message ?? "Đã có lỗi xảy ra. Vui lòng thử lại.");
    this.name = "ApiError";
    this.status = status;
    this.code = body?.code ?? "INTERNAL"; // body not in the contract format ⇒ INTERNAL
    this.details = body?.details;
    this.requestId = body?.request_id;
    this.retryAfter = retryAfter;
  }
}

/** Builds the ApiError of a failed response; also used for the SSE request, which does not go through openapi-fetch. */
export async function toApiError(response: Response): Promise<ApiError> {
  let body: ErrorResponse["error"] | undefined;
  try {
    const json = (await response.json()) as Partial<ErrorResponse>;
    if (typeof json.error?.code === "string" && typeof json.error.message === "string") body = json.error;
  } catch {
    // not JSON
  }
  const retryAfter = Number(response.headers.get("Retry-After"));
  return new ApiError(response.status, body, Number.isFinite(retryAfter) && retryAfter > 0 ? retryAfter : undefined);
}

export type UiError =
  /** Shown under the form / field / composer. */
  | { kind: "inline"; message: string; field?: "username"; retryAfter?: number }
  | { kind: "toast"; message: string; retryAfter?: number; retryOnce?: boolean }
  /** Already handled elsewhere (401 ⇒ logout in api/client.ts). */
  | { kind: "none" };

const GENERIC = "Đã có lỗi xảy ra. Vui lòng thử lại.";

export function mapErrorToUi(error: unknown): UiError {
  if (!(error instanceof ApiError)) return { kind: "toast", message: GENERIC }; // network error
  const { code, retryAfter } = error;
  switch (code) {
    case "INPUT_EMPTY":
    case "INPUT_TOO_LONG":
      return { kind: "inline", message: error.message };
    case "VALIDATION_ERROR":
      console.error("VALIDATION_ERROR", error.details?.fields);
      return { kind: "toast", message: "Dữ liệu gửi lên không hợp lệ." };
    case "RATE_LIMITED":
      return { kind: "inline", message: error.message, retryAfter };
    case "BUSY": {
      const eta = error.details?.eta_seconds; // optional, in the contract since v2.2.0
      const wait = retryAfter ?? 10;
      return {
        kind: "toast",
        message:
          typeof eta === "number"
            ? `Hệ thống đang bận (ước tính chờ ${eta} giây), vui lòng thử lại sau ${wait} giây.`
            : `Hệ thống đang bận, vui lòng thử lại sau ${wait} giây.`,
        retryAfter,
      };
    }
    case "ENGINE_NOT_READY":
      return { kind: "toast", message: "Hệ thống đang khởi động…", retryAfter, retryOnce: true };
    case "NOT_FOUND":
      return { kind: "toast", message: "Cuộc trò chuyện không còn tồn tại." };
    case "MODE_UNAVAILABLE":
      return { kind: "toast", message: "Chế độ phân tích tình huống đang tạm tắt." }; // FD24
    // v2.3.0, contract 4.7: the file rules of a question (8.23); the server's sentence names the problem
    case "ATTACHMENT_NOT_ALLOWED":
    case "ATTACHMENT_REQUIRED":
    case "ATTACHMENT_LIMIT":
    case "ATTACHMENT_TYPE":
    case "ATTACHMENT_NOT_READY":
    case "ATTACHMENT_EXPIRED":
    case "ATTACHMENT_FAILED":
      return { kind: "inline", message: error.message };
    case "INVALID_STATE":
      return { kind: "toast", message: "Câu trả lời chưa hoàn tất." };
    case "UNAUTHORIZED":
      return { kind: "none" };
    case "INVALID_CREDENTIALS":
      return { kind: "inline", message: "Tên đăng nhập hoặc mật khẩu không đúng." };
    case "USERNAME_TAKEN":
      return { kind: "inline", field: "username", message: "Tên đăng nhập đã được sử dụng." };
    default:
      return { kind: "toast", message: error.requestId ? `${GENERIC} (Mã lỗi: ${error.requestId})` : GENERIC };
  }
}
