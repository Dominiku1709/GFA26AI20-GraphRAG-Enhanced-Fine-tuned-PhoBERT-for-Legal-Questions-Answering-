// Floating panel to pick the mock scenario (PRD_FRONTEND 10.9.4). Mounted only by the MSW branch of main.tsx.
import { FlaskConical } from "lucide-react";
import { useId, useState } from "react";

import { Button } from "@/components/ui/button";

import { resetDb } from "./db";
import { currentScenario, type Scenario, SCENARIOS, setScenario } from "./scenarios";

export function ScenarioPanel() {
  const [open, setOpen] = useState(false);
  const [scenario, setLocal] = useState<Scenario>(currentScenario);
  const selectId = useId();
  const fromUrl = new URLSearchParams(location.search).has("scenario");

  return (
    <div className="fixed bottom-3 left-3 z-[100] flex flex-col items-start gap-2">
      {open && (
        <div className="flex w-64 flex-col gap-3 border bg-surface p-3 text-base shadow-lg">
          <label htmlFor={selectId} className="group-label text-fg-muted">
            Kịch bản mock
          </label>
          <select
            id={selectId}
            value={scenario}
            disabled={fromUrl}
            onChange={(e) => {
              const next = e.target.value as Scenario;
              setScenario(next);
              setLocal(next);
            }}
            className="h-10 border bg-bg px-2 font-mono text-[15px]"
          >
            {SCENARIOS.map((s) => (
              <option key={s} value={s}>
                {s}
              </option>
            ))}
          </select>
          {fromUrl && <p className="text-[15px] text-fg-muted">Đang dùng kịch bản trên URL (?scenario=).</p>}
          <Button
            variant="secondary"
            size="sm"
            onClick={() => {
              resetDb();
              location.reload();
            }}
          >
            Xoá dữ liệu mock
          </Button>
        </div>
      )}
      <Button
        variant="icon"
        className="border bg-surface shadow-md"
        aria-label="Kịch bản mock"
        aria-expanded={open}
        onClick={() => setOpen((v) => !v)}
      >
        <FlaskConical aria-hidden="true" className="size-5" />
      </Button>
    </div>
  );
}
