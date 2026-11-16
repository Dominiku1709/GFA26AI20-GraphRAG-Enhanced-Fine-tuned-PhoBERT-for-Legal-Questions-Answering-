import { describe, expect, it } from "vitest";

import { loginSchema, registerSchema } from "./schemas";

describe("registerSchema (contract RegisterRequest)", () => {
  const ok = { username: "  NguyenVanA ", password: "12345678", confirm: "12345678" };

  it("trims and lowercases the username before checking it", () => {
    expect(registerSchema.parse(ok).username).toBe("nguyenvana");
  });

  it.each(["ab", "a".repeat(33), "nguyễn", "nguyen van", "nguyen-van"])("rejects username %j", (username) => {
    expect(registerSchema.safeParse({ ...ok, username }).success).toBe(false);
  });

  it("accepts dots and underscores", () => {
    expect(registerSchema.safeParse({ ...ok, username: "nguyen.van_a1" }).success).toBe(true);
  });

  it("needs 8–128 characters and a matching confirmation", () => {
    expect(registerSchema.safeParse({ ...ok, password: "1234567", confirm: "1234567" }).success).toBe(false);
    expect(registerSchema.safeParse({ ...ok, password: "x".repeat(129), confirm: "x".repeat(129) }).success).toBe(
      false,
    );
    const mismatch = registerSchema.safeParse({ ...ok, confirm: "87654321" });
    expect(mismatch.error?.issues[0]?.path).toEqual(["confirm"]);
  });
});

describe("loginSchema", () => {
  it("only requires both fields", () => {
    expect(loginSchema.safeParse({ username: " a ", password: "x" }).data?.username).toBe("a");
    expect(loginSchema.safeParse({ username: "  ", password: "x" }).success).toBe(false);
  });
});
