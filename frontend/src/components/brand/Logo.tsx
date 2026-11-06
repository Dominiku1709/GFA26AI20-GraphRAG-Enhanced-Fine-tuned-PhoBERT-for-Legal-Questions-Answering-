import { cn } from "@/lib/utils";

// PRD_FRONTEND 8.5.
export function Logo({ size = 32, className }: { size?: number; className?: string }) {
  return (
    <svg viewBox="0 0 32 32" width={size} height={size} aria-hidden="true" className={cn("shrink-0", className)}>
      <rect width="32" height="32" rx="8" fill="var(--accent-solid)" />
      <path d="M10 21 L16 10 L22 21 Z" stroke="#fff" strokeWidth="1.6" fill="none" strokeLinejoin="round" />
      <circle cx="16" cy="10" r="3" fill="#fff" />
      <circle cx="10" cy="21" r="3" fill="#fff" />
      <circle cx="22" cy="21" r="3" fill="var(--logo-node-accent)" />
    </svg>
  );
}
