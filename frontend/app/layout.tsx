import type { Metadata } from "next";

import { AppShell } from "@/components/AppShell";

import "../styles/globals.css";

export const metadata: Metadata = {
  title: "MerchantMind Agent",
  description: "基于 Demo 数据的商家智能经营决策助手。",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="zh-CN">
      <body>
        <AppShell>{children}</AppShell>
      </body>
    </html>
  );
}
