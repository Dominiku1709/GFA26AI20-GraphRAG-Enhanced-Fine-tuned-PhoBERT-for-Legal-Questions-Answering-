import { expect, it } from "vitest";

import { groupOf } from "./groups";

it("groups by calendar day in Vietnam time (UTC+7), not UTC", () => {
  const today = "2026-11-16";
  expect(groupOf("2026-11-15T17:30:00Z", today)).toBe("Hôm nay"); // 00:30 on the 16th in Vietnam
  expect(groupOf("2026-11-15T16:30:00Z", today)).toBe("Hôm qua"); // 23:30 on the 15th
  expect(groupOf("2026-11-09T10:00:00Z", today)).toBe("7 ngày trước");
  expect(groupOf("2026-11-08T10:00:00Z", today)).toBe("Cũ hơn");
});
