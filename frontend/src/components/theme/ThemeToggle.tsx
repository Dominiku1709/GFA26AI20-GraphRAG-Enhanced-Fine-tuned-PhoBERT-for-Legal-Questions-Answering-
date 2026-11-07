import { Monitor, Moon, Sun } from "lucide-react";

import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuRadioGroup,
  DropdownMenuRadioItem,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu";
import { THEME_LABELS } from "@/lib/labels";
import type { ThemeMode } from "@/lib/theme";
import { cn } from "@/lib/utils";
import { useThemeStore } from "@/stores/theme";

const ICONS = { light: Sun, dark: Moon, system: Monitor } as const;
const MODES: ThemeMode[] = ["light", "dark", "system"];

const TRIGGER = {
  // TopBar of the app: gold-bordered pill with icon + label (8.3).
  pill: "min-h-10 gap-2 rounded-full border border-gold px-3.5 text-[15px] text-fg hover:bg-surface-2",
  // Home page and login/register header: 44 px round icon button.
  round: "size-11 justify-center rounded-full border border-gold-strong text-fg hover:bg-surface-2",
  // Inside the leather LeftNav drawer on mobile.
  leather:
    "min-h-11 gap-2 rounded-full border border-leather-border px-3.5 text-[15px] text-leather-fg hover:bg-leather-active-bg",
} as const;

/** PRD_FRONTEND 8.3: dropdown with Sáng / Tối / Theo hệ thống. */
export function ThemeToggle({ variant = "round" }: { variant?: keyof typeof TRIGGER }) {
  const mode = useThemeStore((s) => s.mode);
  const setMode = useThemeStore((s) => s.setMode);
  const Icon = ICONS[mode];

  return (
    <DropdownMenu>
      <DropdownMenuTrigger
        aria-label={`Chế độ hiển thị: ${THEME_LABELS[mode]}`}
        className={cn("inline-flex shrink-0 items-center font-serif", TRIGGER[variant])}
      >
        <Icon aria-hidden="true" className="size-[17px]" />
        {variant !== "round" && <span aria-hidden="true">{THEME_LABELS[mode]}</span>}
      </DropdownMenuTrigger>
      <DropdownMenuContent align="end" className="min-w-48">
        <DropdownMenuRadioGroup value={mode} onValueChange={(v) => setMode(v as ThemeMode)}>
          {MODES.map((m) => {
            const ItemIcon = ICONS[m];
            return (
              <DropdownMenuRadioItem key={m} value={m} className="min-h-10 gap-2 text-base">
                <ItemIcon aria-hidden="true" className="size-4" />
                {THEME_LABELS[m]}
              </DropdownMenuRadioItem>
            );
          })}
        </DropdownMenuRadioGroup>
      </DropdownMenuContent>
    </DropdownMenu>
  );
}
