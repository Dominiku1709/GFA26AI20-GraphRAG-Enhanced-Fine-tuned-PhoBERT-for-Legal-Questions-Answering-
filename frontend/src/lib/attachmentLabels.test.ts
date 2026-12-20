import { expect, it } from "vitest";

import { chunkLabel } from "./attachmentLabels";

it("names a chunk id the way the contract shows it", () => {
  expect(chunkLabel("F1.P2.C3")).toBe("Tệp 1 · trang 2 · đoạn 3");
  expect(chunkLabel("F12.P10.C1")).toBe("Tệp 12 · trang 10 · đoạn 1");
});
