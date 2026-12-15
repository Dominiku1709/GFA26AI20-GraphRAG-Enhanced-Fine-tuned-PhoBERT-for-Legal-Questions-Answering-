import { describe, expect, it, vi } from "vitest";

import type { ErrorCode } from "./types";
import { ApiError, mapErrorToUi, toApiError } from "./errors";

const apiError = (code: ErrorCode, status = 400, extra: { retryAfter?: number; details?: object } = {}) =>
  new ApiError(
    status,
    { code, message: `server: ${code}`, request_id: "req-1", details: extra.details as never },
    extra.retryAfter,
  );

describe("toApiError", () => {
  it("reads ErrorResponse and Retry-After", async () => {
    const res = new Response(
      JSON.stringify({ error: { code: "RATE_LIMITED", message: "chậm lại", request_id: "r" } }),
      {
        status: 429,
        headers: { "Retry-After": "15" },
      },
    );
    const error = await toApiError(res);
    expect([error.status, error.code, error.message, error.retryAfter, error.requestId]).toEqual([
      429,
      "RATE_LIMITED",
      "chậm lại",
      15,
      "r",
    ]);
  });

  it("falls back to INTERNAL when the body is not an ErrorResponse", async () => {
    const error = await toApiError(new Response("<html>502</html>", { status: 502 }));
    expect([error.code, error.retryAfter]).toEqual(["INTERNAL", undefined]);
  });
});

describe("mapErrorToUi (PRD_FRONTEND 10.6)", () => {
  it.each<[ErrorCode, string]>([
    ["INVALID_CREDENTIALS", "Tên đăng nhập hoặc mật khẩu không đúng."],
    ["USERNAME_TAKEN", "Tên đăng nhập đã được sử dụng."],
    ["INVALID_STATE", "Câu trả lời chưa hoàn tất."],
    ["NOT_FOUND", "Cuộc trò chuyện không còn tồn tại."],
  ])("%s → %s", (code, message) => {
    expect(mapErrorToUi(apiError(code))).toMatchObject({ message });
  });

  it("puts USERNAME_TAKEN under the username field", () => {
    expect(mapErrorToUi(apiError("USERNAME_TAKEN", 409))).toMatchObject({ kind: "inline", field: "username" });
  });

  it("keeps Retry-After for RATE_LIMITED and BUSY, with the optional eta", () => {
    expect(mapErrorToUi(apiError("RATE_LIMITED", 429, { retryAfter: 15 }))).toMatchObject({ retryAfter: 15 });
    expect(mapErrorToUi(apiError("BUSY", 503, { retryAfter: 10 }))).toMatchObject({
      message: "Hệ thống đang bận, vui lòng thử lại sau 10 giây.",
    });
    expect(mapErrorToUi(apiError("BUSY", 503, { retryAfter: 10, details: { eta_seconds: 42 } }))).toMatchObject({
      message: "Hệ thống đang bận (ước tính chờ 42 giây), vui lòng thử lại sau 10 giây.",
    });
  });

  it("retries ENGINE_NOT_READY once, ignores 401, logs VALIDATION_ERROR fields", () => {
    expect(mapErrorToUi(apiError("ENGINE_NOT_READY", 503, { retryAfter: 5 }))).toMatchObject({ retryOnce: true });
    expect(mapErrorToUi(apiError("UNAUTHORIZED", 401))).toEqual({ kind: "none" });
    const log = vi.spyOn(console, "error").mockImplementation(() => {});
    expect(mapErrorToUi(apiError("VALIDATION_ERROR", 422, { details: { fields: [] } }))).toMatchObject({
      kind: "toast",
    });
    expect(log).toHaveBeenCalled();
    log.mockRestore();
  });

  it("file errors of a question go under the composer with the server's sentence (contract 4.7, v2.3.0)", () => {
    const e = new ApiError(
      410,
      { code: "ATTACHMENT_EXPIRED", message: "Tệp đã quá 24 giờ.", request_id: "r" },
      undefined,
    );
    expect(mapErrorToUi(e)).toEqual({ kind: "inline", message: "Tệp đã quá 24 giờ." });
  });

  it("network errors and INTERNAL give the generic toast, with the request id when known", () => {
    expect(mapErrorToUi(new TypeError("Failed to fetch"))).toEqual({
      kind: "toast",
      message: "Đã có lỗi xảy ra. Vui lòng thử lại.",
    });
    expect(mapErrorToUi(apiError("INTERNAL", 500))).toMatchObject({ message: expect.stringContaining("req-1") });
  });
});
