import { Card, CardHeader } from "@/components/shared/card";
import { WeeklyReplayClient } from "@/components/replay/weekly-replay-client";

export default function ReplayPage() {
  return (
    <div className="space-y-6">
      <Card>
        <CardHeader
          eyebrow="Weekly Replay"
          title="최근 7거래일 추론 리플레이"
          description="각 날짜 장전 시점에 볼 수 있었던 미국 뉴스와 시장 반응만으로 다시 추론하고, 실제 다음 한국장에서 어떻게 반영됐는지 비교합니다."
        />
      </Card>
      <WeeklyReplayClient />
    </div>
  );
}
