// Client-side checks matching RegisterRequest / LoginRequest of the contract (PRD_FRONTEND 9.3).
import { z } from "zod";

// No `Function("")` probe: the CSP has no 'unsafe-eval' (PRD_FRONTEND 11.3), so the probe logged a violation.
z.config({ jitless: true });

export const registerSchema = z
  .object({
    // The server also trims and lowercases; doing it here lets "NguyenVanA" pass the pattern.
    username: z
      .string()
      .trim()
      .toLowerCase()
      .regex(/^[a-z0-9._]{3,32}$/, "Tên đăng nhập không hợp lệ."),
    password: z.string().min(8, "Mật khẩu tối thiểu 8 ký tự.").max(128, "Mật khẩu tối đa 128 ký tự."),
    confirm: z.string(),
  })
  .refine((v) => v.password === v.confirm, { path: ["confirm"], message: "Mật khẩu nhập lại không khớp." });

export const loginSchema = z.object({
  username: z.string().trim().min(1, "Nhập tên đăng nhập.").max(64, "Tên đăng nhập quá dài."),
  password: z.string().min(1, "Nhập mật khẩu.").max(256, "Mật khẩu quá dài."),
});
