import { expect, it } from "vitest";

import type { Meta } from "@/api/types";

import meta from "../../../contract/examples/meta.json";

import { checkPick } from "./pickCheck";

const limits = (meta as unknown as Meta).attachments!; // 5 per message, 20 per conversation, 10 MB
const file = (name: string, type: string, mb = 1) => new File([new Uint8Array(mb * 1024 * 1024)], name, { type });

it("keeps JPEG / PNG / PDF up to max_mb and says why the others were left out", () => {
  const { accepted, notice } = checkPick(
    [file("a.png", "image/png"), file("b.docx", "application/msword"), file("c.pdf", "application/pdf", 11)],
    limits,
    0,
    0,
  );
  expect(accepted.map((f) => f.name)).toEqual(["a.png"]);
  expect(notice).toBe("“b.docx” không phải JPEG, PNG, PDF. “c.pdf” lớn hơn 10 MB.");
});

it("stops at the per-message and per-conversation counts", () => {
  const six = Array.from({ length: 6 }, (_, i) => file(`${i}.jpg`, "image/jpeg", 0));
  expect(checkPick(six, limits, 3, 3)).toMatchObject({ notice: "Mỗi lần gửi tối đa 5 tệp." });
  expect(checkPick(six, limits, 3, 3).accepted).toHaveLength(2);
  expect(checkPick(six, limits, 0, 19)).toMatchObject({ notice: "Mỗi hội thoại tối đa 20 tệp." });
  expect(checkPick(six, limits, 0, 19).accepted).toHaveLength(1);
  expect(checkPick(six.slice(0, 2), limits, 0, 0).notice).toBeUndefined();
});
