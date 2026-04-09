import { ArrowRight } from "lucide-react";
import { cn } from "./cn";

export function SectionList({
  items,
  className
}: {
  items: Array<{
    title: string;
    subtitle?: string;
    meta?: string;
  }>;
  className?: string;
}) {
  return (
    <div className={cn("space-y-3", className)}>
      {items.length ? (
        items.map((item) => (
          <div
            key={`${item.title}-${item.meta ?? ""}`}
            className="flex items-start justify-between gap-4 rounded-[18px] border border-[color:var(--border)] bg-[color:var(--surface-white)] px-4 py-4"
          >
            <div className="space-y-1">
              <p className="keep-korean text-[15px] font-semibold leading-[1.45] md:text-[16px]">
                {item.title}
              </p>
              {item.subtitle ? (
                <p className="keep-korean text-[13px] leading-6 text-[color:var(--text-muted)] md:text-[14px]">
                  {item.subtitle}
                </p>
              ) : null}
            </div>
            <div className="flex shrink-0 items-center gap-2 text-[11px] text-[color:var(--text-muted)] md:text-xs">
              {item.meta ? <span>{item.meta}</span> : null}
              <ArrowRight size={14} />
            </div>
          </div>
        ))
      ) : (
        <div className="rounded-[18px] border border-dashed border-[color:var(--border)] px-4 py-6 text-sm text-[color:var(--text-muted)]">
          아직 표시할 데이터가 없습니다. 수집 작업과 분석 작업을 먼저 실행해 주세요.
        </div>
      )}
    </div>
  );
}
