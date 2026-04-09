"use client";

import { Card, CardHeader } from "@/components/shared/card";

export default function PagesError({
  error,
  reset
}: {
  error: Error & { digest?: string };
  reset: () => void;
}) {
  return (
    <div className="space-y-6">
      <Card>
        <CardHeader
          eyebrow="Application Error"
          title="페이지를 표시하는 중 문제가 발생했습니다"
          description="데이터 응답이 지연되었거나 일시적인 렌더링 오류가 발생했습니다."
        />
        <div className="space-y-4 rounded-[20px] border border-dashed border-[color:var(--border)] bg-[color:var(--bg-muted)] px-5 py-5 text-[14px] text-[color:var(--text-muted)]">
          <p className="font-semibold text-white">오류 메시지</p>
          <p className="keep-korean leading-6">{error.message}</p>
          <button
            type="button"
            onClick={() => reset()}
            className="ui-pill bg-[#1ed760] px-4 py-2 text-[13px] font-semibold text-[#121212] transition hover:bg-[#3be477]"
          >
            다시 시도
          </button>
        </div>
      </Card>
    </div>
  );
}
