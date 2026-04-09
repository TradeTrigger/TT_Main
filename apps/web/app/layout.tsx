import type { Metadata } from "next";
import "./globals.css";
import { AppShell } from "@/components/layout/app-shell";

export const metadata: Metadata = {
  title: "K-테마 리서치 허브",
  description:
    "미국 이벤트를 기반으로 다음 영업일 한국 증시 테마와 주도주를 추론하는 개인용 크로스마켓 리서치 플랫폼"
};

export default function RootLayout({
  children
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="ko">
      <body>
        <AppShell>{children}</AppShell>
      </body>
    </html>
  );
}
