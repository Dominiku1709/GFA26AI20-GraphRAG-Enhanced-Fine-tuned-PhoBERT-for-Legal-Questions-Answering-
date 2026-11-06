import { Monitor, Moon, Sun } from "lucide-react";

import { Button } from "@/components/ui/button";
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuRadioGroup,
  DropdownMenuRadioItem,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu";
import { THEME_LABELS } from "@/lib/labels";
import type { ThemeMode } from "@/lib/theme";
import { useThemeStore } from "@/stores/theme";

const ICONS = { light: Sun, dark: Moon, system: Monitor } as const;
const MODES: ThemeMode[] = ["light", "dark", "system"];

export function ThemeToggle() {
  const mode = useThemeStore((s) => s.mode);
  const setMode = useThemeStore((s) => s.setMode);
  const Icon = ICONS[mode];

  return (
    <DropdownMenu>
      <DropdownMenuTrigger asChild>
        <Button variant="icon" aria-label={`Chế độ hiển thị: ${THEME_LABELS[mode]}`}>
          <Icon aria-hidden="true" className="size-[18px]" />
        </Button>
      </DropdownMenuTrigger>
      <DropdownMenuContent align="end" className="min-w-44">
        <DropdownMenuRadioGroup value={mode} onValueChange={(v) => setMode(v as ThemeMode)}>
          {MODES.map((m) => {
            const ItemIcon = ICONS[m];
            return (
              <DropdownMenuRadioItem key={m} value={m} className="gap-2">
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
