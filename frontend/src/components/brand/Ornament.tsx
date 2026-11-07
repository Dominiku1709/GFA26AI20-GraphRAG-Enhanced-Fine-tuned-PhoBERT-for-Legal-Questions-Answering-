import { cn } from "@/lib/utils";

/** Divider under centred headings: two gold rules, a gold diamond and a burgundy dot (PRD_FRONTEND 8.2). */
export function Ornament({ className }: { className?: string }) {
  return (
    <svg viewBox="0 0 200 16" width="200" height="16" aria-hidden="true" className={cn("shrink-0", className)}>
      <line x1="10" y1="8" x2="84" y2="8" stroke="var(--gold)" strokeWidth="1" />
      <line x1="116" y1="8" x2="190" y2="8" stroke="var(--gold)" strokeWidth="1" />
      <rect x="94" y="2" width="12" height="12" transform="rotate(45 100 8)" fill="none" stroke="var(--gold)" />
      <circle cx="100" cy="8" r="2.2" fill="var(--accent-solid)" />
    </svg>
  );
}
