import Link from "next/link";
import { Activity, Database, Gauge, LayoutGrid, ShieldAlert, Sparkles } from "lucide-react";
import { cn } from "@/components/shared/cn";
import { RoutePrefetch } from "@/components/layout/route-prefetch";

const navItems = [
  { href: "/dashboard", label: "대시보드", icon: LayoutGrid },
  { href: "/events", label: "이벤트 탐색기", icon: Activity },
  { href: "/themes", label: "한국 테마 보드", icon: Sparkles },
  { href: "/replay", label: "리플레이 랩", icon: Gauge },
  { href: "/evaluation", label: "평가 센터", icon: Database },
  { href: "/admin", label: "관리자", icon: ShieldAlert }
];

export function AppShell({ children }: { children: React.ReactNode }) {
  return (
    <div className="page-shell">
      <RoutePrefetch />
      <div className="mx-auto grid min-h-[calc(100vh-28px)] max-w-[1480px] gap-4 xl:grid-cols-[280px_minmax(0,1fr)]">
        <aside className="glass gold-shadow flex flex-col justify-between rounded-[24px] border border-[color:var(--border)] px-5 py-5">
          <div className="space-y-8">
            <div className="space-y-4">
              <div className="ui-pill inline-flex items-center gap-2 bg-[rgba(30,215,96,0.12)] px-3 py-2">
                <span className="block h-2.5 w-2.5 rounded-full bg-[#1ed760]" />
                <span className="text-[11px] font-semibold uppercase tracking-[0.16em] text-[#1ed760]">
                  Signal Live
                </span>
              </div>
              <div className="space-y-3">
                <p className="section-eyebrow">Personal Research OS</p>
                <h1 className="display-title keep-korean text-[30px] md:text-[34px]">
                  미국 이벤트에서
                  <br />
                  내일 한국장 힌트를 찾습니다
                </h1>
              </div>
              <p className="keep-korean text-[13px] leading-6 text-[color:var(--text-muted)] md:text-sm">
                미국 정책, 기업, 매크로 이벤트를 수집하고 실제 시장 반응으로 검증한 뒤 한국 시장의 다음 영업일 테마와
                주도주 후보를 빠르게 점검합니다.
              </p>
            </div>
            <nav className="space-y-2">
              {navItems.map((item) => {
                const Icon = item.icon;
                return (
                  <Link
                    key={item.href}
                    href={item.href}
                    prefetch
                    className={cn(
                      "ui-pill flex items-center gap-3 px-4 py-3 text-[14px] font-medium transition",
                      "bg-[rgba(255,255,255,0.02)] text-[color:var(--text-muted)] hover:bg-[rgba(255,255,255,0.06)] hover:text-white"
                    )}
                  >
                    <span className="ui-pill flex h-8 w-8 items-center justify-center bg-[rgba(255,255,255,0.06)]">
                      <Icon size={16} />
                    </span>
                    <span className="keep-korean">{item.label}</span>
                  </Link>
                );
              })}
            </nav>
          </div>
          <div className="ink-panel gold-shadow rounded-[20px] px-4 py-4">
            <p className="section-eyebrow text-[rgba(255,255,255,0.62)]">Daily Workflow</p>
            <div className="mt-3 grid gap-2">
              <div className="rounded-2xl bg-[rgba(255,255,255,0.06)] px-3 py-2">
                <p className="text-[11px] uppercase tracking-[0.14em] text-[rgba(255,255,255,0.56)]">Premarket</p>
                <p className="mt-1 text-[18px] font-semibold">08:00</p>
              </div>
              <div className="rounded-2xl bg-[rgba(255,255,255,0.06)] px-3 py-2">
                <p className="text-[11px] uppercase tracking-[0.14em] text-[rgba(255,255,255,0.56)]">Intraday</p>
                <p className="mt-1 text-[18px] font-semibold">09:15</p>
              </div>
              <div className="rounded-2xl bg-[rgba(255,255,255,0.06)] px-3 py-2">
                <p className="text-[11px] uppercase tracking-[0.14em] text-[rgba(255,255,255,0.56)]">Close</p>
                <p className="mt-1 text-[18px] font-semibold">15:45</p>
              </div>
            </div>
            <p className="keep-korean mt-3 text-[13px] leading-6 text-[rgba(255,255,255,0.7)]">
              프리마켓, 장중, 마감 후 흐름을 하나의 작업 체인으로 연결합니다.
            </p>
          </div>
        </aside>
        <main className="space-y-6">{children}</main>
      </div>
    </div>
  );
}
