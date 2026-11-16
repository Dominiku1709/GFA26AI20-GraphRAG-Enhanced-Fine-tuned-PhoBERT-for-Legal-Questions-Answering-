import { Button } from "@/components/ui/button";

/** PRD_FRONTEND 9.10: "Không tải được dữ liệu." + "Thử lại". */
export function LoadError({ onRetry }: { onRetry: () => void }) {
  return (
    <div role="alert" className="flex flex-col items-center gap-3 py-6 text-center">
      <p className="text-[17px] text-fg-2">Không tải được dữ liệu.</p>
      <Button variant="secondary" size="sm" onClick={onRetry}>
        Thử lại
      </Button>
    </div>
  );
}
