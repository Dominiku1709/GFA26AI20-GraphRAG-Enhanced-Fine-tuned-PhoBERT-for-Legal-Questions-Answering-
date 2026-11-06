import * as React from "react";
import { cva, type VariantProps } from "class-variance-authority";
import { Slot } from "radix-ui";

import { cn } from "@/lib/utils";

// Variants of PRD_FRONTEND 8.4. Icon buttons are at least 44 × 44 px (8.2).
const buttonVariants = cva(
  "inline-flex shrink-0 items-center justify-center gap-2 rounded-control text-sm font-semibold whitespace-nowrap transition-colors disabled:pointer-events-none [&_svg]:pointer-events-none [&_svg]:shrink-0 [&_svg:not([class*='size-'])]:size-4",
  {
    variants: {
      variant: {
        primary:
          "bg-accent-solid text-accent-solid-fg hover:brightness-110 disabled:bg-disabled disabled:text-disabled-fg",
        secondary: "border border-border-strong bg-surface text-fg hover:bg-surface-2 disabled:opacity-60",
        ghost: "text-fg-2 hover:bg-surface-2 hover:text-fg disabled:opacity-60",
        icon: "size-11 text-fg-muted hover:bg-surface-2 hover:text-fg disabled:opacity-60",
        "danger-ghost": "text-danger hover:bg-danger-soft disabled:opacity-60",
      },
      size: {
        default: "h-11 px-4",
        sm: "h-9 px-3 text-[13px]",
        none: "",
      },
    },
    compoundVariants: [{ variant: "icon", className: "p-0" }],
    defaultVariants: { variant: "primary", size: "default" },
  },
);

function Button({
  className,
  variant = "primary",
  size,
  asChild = false,
  ...props
}: React.ComponentProps<"button"> & VariantProps<typeof buttonVariants> & { asChild?: boolean }) {
  const Comp = asChild ? Slot.Root : "button";
  const resolvedSize = size ?? (variant === "icon" ? "none" : "default");
  return (
    <Comp
      data-slot="button"
      data-variant={variant}
      className={cn(buttonVariants({ variant, size: resolvedSize, className }))}
      {...props}
    />
  );
}

export { Button, buttonVariants };
