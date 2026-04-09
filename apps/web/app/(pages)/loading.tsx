import { Card } from "@/components/shared/card";

export default function PagesLoading() {
  return (
    <div className="space-y-6">
      <Card className="overflow-hidden rounded-[24px] p-0">
        <div className="animate-pulse space-y-4 px-6 py-7 lg:px-8 lg:py-8">
          <div className="h-4 w-28 rounded-full bg-[rgba(255,255,255,0.08)]" />
          <div className="h-12 max-w-3xl rounded-[18px] bg-[rgba(255,255,255,0.08)]" />
          <div className="h-5 max-w-2xl rounded-full bg-[rgba(255,255,255,0.06)]" />
          <div className="flex flex-wrap gap-3">
            <div className="h-9 w-28 rounded-[18px] bg-[rgba(255,255,255,0.06)]" />
            <div className="h-9 w-24 rounded-[18px] bg-[rgba(255,255,255,0.06)]" />
            <div className="h-9 w-32 rounded-[18px] bg-[rgba(255,255,255,0.06)]" />
          </div>
        </div>
      </Card>

      <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-4">
        {Array.from({ length: 4 }).map((_, index) => (
          <Card
            key={index}
            className="animate-pulse rounded-[20px] bg-[color:var(--bg-muted)] p-5"
          >
            <div className="h-4 w-24 rounded-full bg-[rgba(255,255,255,0.08)]" />
            <div className="mt-4 h-8 w-20 rounded-[14px] bg-[rgba(255,255,255,0.12)]" />
            <div className="mt-4 h-4 w-36 rounded-full bg-[rgba(255,255,255,0.06)]" />
          </Card>
        ))}
      </div>

      <div className="grid gap-6 xl:grid-cols-2">
        {Array.from({ length: 2 }).map((_, index) => (
          <Card
            key={index}
            className="animate-pulse rounded-[24px] bg-[color:var(--bg-muted)] p-5"
          >
            <div className="h-4 w-28 rounded-full bg-[rgba(255,255,255,0.08)]" />
            <div className="mt-4 space-y-3">
              <div className="h-16 rounded-[18px] bg-[rgba(255,255,255,0.06)]" />
              <div className="h-16 rounded-[18px] bg-[rgba(255,255,255,0.06)]" />
              <div className="h-16 rounded-[18px] bg-[rgba(255,255,255,0.06)]" />
            </div>
          </Card>
        ))}
      </div>
    </div>
  );
}
