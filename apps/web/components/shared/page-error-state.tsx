import { Card, CardHeader } from "@/components/shared/card";

export function PageErrorState({
  eyebrow,
  title,
  description,
  message
}: {
  eyebrow: string;
  title: string;
  description: string;
  message: string;
}) {
  return (
    <Card>
      <CardHeader eyebrow={eyebrow} title={title} description={description} />
      <div className="rounded-[20px] border border-dashed border-[color:var(--border)] bg-[color:var(--bg-muted)] px-5 py-5 text-[14px] text-[color:var(--text-muted)]">
        <p className="font-semibold text-white">오류 메시지</p>
        <p className="keep-korean mt-2 leading-6">{message}</p>
      </div>
    </Card>
  );
}
