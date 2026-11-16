import { expect, it } from "vitest";

import { reasonSentence } from "./reason";

const where: Record<string, string> = { "A.D12.K4": "khoản 4 Điều 12 NĐ 332/2026", "A.D3": "Điều 3 NĐ 332/2026" };
const locate = (id: string) => where[id];

it("fills {seed} with the readable location", () => {
  expect(reasonSentence({ seed: "A.D12.K4", direction: "outgoing", via: null }, locate)).toBe(
    "Được khoản 4 Điều 12 NĐ 332/2026 dẫn chiếu tới",
  );
});

it("shows the raw id while the location is not loaded", () => {
  expect(reasonSentence({ seed: "A.D99", direction: "sibling", via: null }, locate)).toBe("Cùng Điều với A.D99");
});

it("2-hop: {via} is a unit; concept: {via} is the concept itself", () => {
  expect(reasonSentence({ seed: "A.D12.K4", direction: "incoming_2hop", via: "A.D3" }, locate)).toBe(
    "Dẫn chiếu tới khoản 4 Điều 12 NĐ 332/2026 (2 bước, qua Điều 3 NĐ 332/2026)",
  );
  expect(reasonSentence({ seed: "A.D12.K4", direction: "concept", via: "dữ liệu cá nhân" }, locate)).toBe(
    "Định nghĩa / nhắc tới khái niệm dữ liệu cá nhân trong câu hỏi",
  );
});
