import { cn } from "./cn";

const variantMap = {
  default: "bg-[rgba(30,215,96,0.16)] text-[color:var(--primary)]",
  ok: "bg-[rgba(30,215,96,0.16)] text-[color:var(--ok)]",
  warn: "bg-[rgba(255,164,43,0.16)] text-[color:var(--warn)]",
  danger: "bg-[rgba(243,114,127,0.16)] text-[color:var(--danger)]"
} as const;

export function Badge({
  children,
  variant = "default"
}: {
  children: React.ReactNode;
  variant?: keyof typeof variantMap;
}) {
  return (
    <span
      className={cn(
        "ui-pill inline-flex items-center px-3 py-1 text-[11px] font-semibold tracking-[0.02em]",
        variantMap[variant]
      )}
    >
      {children}
    </span>
  );
}
