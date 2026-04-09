import { cn } from "./cn";

export function Card({
  className,
  children
}: {
  className?: string;
  children: React.ReactNode;
}) {
  return (
    <section
      className={cn(
        "glass gold-shadow rounded-[18px] border border-[color:var(--border)] p-5",
        className
      )}
    >
      {children}
    </section>
  );
}

export function CardHeader({
  eyebrow,
  title,
  description
}: {
  eyebrow?: string;
  title: string;
  description?: string;
}) {
  return (
    <div className="mb-4 space-y-2">
      {eyebrow ? (
        <p className="section-eyebrow">
          {eyebrow}
        </p>
      ) : null}
      <div className="space-y-1">
        <h2 className="keep-korean text-[22px] font-bold leading-[1.24] tracking-[-0.02em] md:text-[24px]">
          {title}
        </h2>
        {description ? (
          <p className="keep-korean max-w-3xl text-[14px] leading-6 text-[color:var(--text-muted)]">
            {description}
          </p>
        ) : null}
      </div>
    </div>
  );
}
