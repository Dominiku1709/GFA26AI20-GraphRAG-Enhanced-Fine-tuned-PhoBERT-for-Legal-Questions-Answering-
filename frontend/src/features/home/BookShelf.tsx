import { cn } from "@/lib/utils";

import { HOME_DOCUMENTS } from "./content";

// Spine sizes from the mockup (docs/design/LegalQA-ThuVienLuat/*/01-trang-chu.html), in px at full size.
const SIZES: [width: number, height: number][] = [
  [58, 340],
  [58, 352],
  [30, 262],
  [34, 288],
  [30, 250],
  [30, 272],
  [32, 296],
  [30, 258],
  [30, 280],
  [30, 246],
  [30, 268],
  [26, 226],
];
const LAW_COLORS = ["bg-spine-1", "bg-spine-2"];
const GUIDE_COLORS = ["bg-spine-3", "bg-spine-4", "bg-spine-5", "bg-spine-6"];
const SHELF_HEIGHT = 360;

/** The 12 documents as books on a shelf (PRD_FRONTEND 9.11). Decorative drawing with one text alternative. */
export function BookShelf() {
  const label = `Kệ sách gồm ${HOME_DOCUMENTS.length} cuốn: hai cuốn lớn là Luật Bảo vệ dữ liệu cá nhân và Luật An ninh mạng, mười cuốn nhỏ là các nghị định và thông tư hướng dẫn`;
  let guide = 0;
  return (
    <div role="img" aria-label={label} className="flex w-full max-w-[500px] min-w-0 flex-col">
      {/* Heights are percentages of the shelf so the drawing scales with the width on small screens. */}
      <div className="flex aspect-[500/360] items-end gap-[1%] px-[2.8%]">
        {HOME_DOCUMENTS.map((d, i) => {
          const [w, h] = SIZES[i] ?? [30, 250];
          const law = d.kind === "law";
          const color = law ? LAW_COLORS[i] : GUIDE_COLORS[guide++ % GUIDE_COLORS.length];
          return (
            <div
              key={d.number}
              aria-hidden="true"
              style={{ flexGrow: w, height: `${(h / SHELF_HEIGHT) * 100}%` }}
              className={cn(
                "flex min-w-0 basis-0 items-center justify-center overflow-hidden",
                color,
                law ? "border-y-[6px] border-leather-gold" : "border-t-[3px] border-gold",
              )}
            >
              <span
                className={cn(
                  "rotate-180 whitespace-nowrap [writing-mode:vertical-rl]",
                  law
                    ? "font-display text-[clamp(9px,2.6vw,16px)] font-bold tracking-[0.06em] text-leather-fg-strong"
                    : "text-[clamp(7px,1.9vw,12px)] text-leather-fg",
                )}
              >
                {d.spine}
              </span>
            </div>
          );
        })}
      </div>
      <div className="h-3.5 border-t-2 border-leather-border bg-shelf shadow-[0_10px_24px_rgb(0_0_0/0.45)]" />
      <p className="mt-3.5 text-center text-[15px] text-leather-muted italic">
        {HOME_DOCUMENTS.length} văn bản trên kệ, nối với nhau bằng đồ thị dẫn chiếu
      </p>
    </div>
  );
}
