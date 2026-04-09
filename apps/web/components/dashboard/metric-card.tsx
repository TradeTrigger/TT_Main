import { Card } from "@/components/shared/card";

export function MetricCard({
  label,
  value,
  helper
}: {
  label: string;
  value: string;
  helper: string;
}) {
  return (
    <Card className="rounded-[18px] bg-[color:var(--bg-deep)] p-4">
      <p className="section-eyebrow">
        {label}
      </p>
      <p className="mt-3 text-[28px] font-bold leading-none tracking-[-0.04em] md:text-[32px]">
        {value}
      </p>
      <p className="keep-korean mt-2 text-[13px] leading-6 text-[color:var(--text-muted)] md:text-sm">
        {helper}
      </p>
    </Card>
  );
}
