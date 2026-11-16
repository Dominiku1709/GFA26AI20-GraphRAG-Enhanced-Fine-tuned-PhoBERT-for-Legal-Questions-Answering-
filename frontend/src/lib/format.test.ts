import { expect, it } from "vitest";

import { formatDate, formatInt, formatMs, formatScore, formatSeconds, vnDay } from "./format";

// PRD_FRONTEND 10.8.
it("formats dates as dd/MM/yyyy in Vietnam time", () => {
  expect(formatDate("2026-08-19")).toBe("19/08/2026");
  expect(formatDate("2026-08-18T18:30:00Z")).toBe("19/08/2026"); // 01:30 on the 19th in Vietnam
  expect(vnDay("2026-08-18T18:30:00Z")).toBe("2026-08-19");
});

it("formats numbers the Vietnamese way", () => {
  expect(formatSeconds(10703.5)).toBe("10,7 giây");
  expect(formatMs(20.8)).toBe("20,8 ms");
  expect(formatInt(2459)).toBe("2.459");
  expect(formatScore(0.18)).toBe("0,18");
});
