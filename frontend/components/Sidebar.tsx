"use client";

import {
  Boxes,
  BrainCircuit,
  ClipboardList,
  FileText,
  ImageIcon,
  LayoutDashboard,
  Lightbulb,
  Mic,
  MessageSquareWarning,
  Search,
  Settings,
  Users,
} from "lucide-react";
import Link from "next/link";
import { usePathname } from "next/navigation";

import { cn } from "@/lib/utils";

const navItems = [
  { href: "/dashboard", label: "经营总览", caption: "Dashboard", icon: LayoutDashboard },
  { href: "/intelligence", label: "智能决策", caption: "Intelligence Center", icon: BrainCircuit },
  { href: "/search", label: "经营搜索", caption: "Business Search", icon: Search },
  { href: "/voice", label: "语音助手", caption: "Voice Agent", icon: Mic },
  { href: "/products", label: "商品诊断", caption: "Products", icon: Boxes },
  { href: "/reviews", label: "差评分析", caption: "Reviews", icon: MessageSquareWarning },
  { href: "/customers", label: "用户分层", caption: "Customers", icon: Users },
  { href: "/recommendations", label: "推荐中心", caption: "Recommendations", icon: Lightbulb },
  { href: "/images", label: "图片分析", caption: "Image Insight", icon: ImageIcon },
  { href: "/actions", label: "行动中心", caption: "Action Center", icon: ClipboardList },
  { href: "/report", label: "经营报告", caption: "Report", icon: FileText },
  { href: "/settings", label: "Agent 设置", caption: "LLM / RAG / LangGraph", icon: Settings },
];

export function Sidebar() {
  const pathname = usePathname();

  return (
    <aside className="fixed inset-y-0 left-0 z-40 hidden w-72 flex-col bg-slate-950 text-white lg:flex">
      <div className="flex h-24 items-center gap-3 border-b border-white/10 px-6">
        <img src="/merchantmind-icon.svg" alt="MerchantMind Agent" className="h-11 w-11 rounded-2xl" />
        <div>
          <p className="text-base font-semibold">MerchantMind Agent</p>
          <p className="text-xs text-slate-400">商家智能经营决策助手</p>
        </div>
      </div>

      <nav className="flex-1 space-y-1 overflow-y-auto px-4 py-5">
        {navItems.map((item) => {
          const Icon = item.icon;
          const active = pathname === item.href || (pathname === "/" && item.href === "/dashboard");

          return (
            <Link
              key={item.href}
              href={item.href}
              className={cn(
                "group flex items-center gap-3 rounded-2xl px-3 py-3 text-sm transition-colors",
                active
                  ? "bg-white text-slate-950 shadow-lg shadow-black/20"
                  : "text-slate-300 hover:bg-white/10 hover:text-white",
              )}
            >
              <Icon className="h-5 w-5 shrink-0" aria-hidden="true" />
              <span className="min-w-0">
                <span className="block truncate font-semibold">{item.label}</span>
                <span
                  className={cn(
                    "block truncate text-xs",
                    active ? "text-slate-500" : "text-slate-500 group-hover:text-slate-300",
                  )}
                >
                  {item.caption}
                </span>
              </span>
            </Link>
          );
        })}
      </nav>

      <div className="border-t border-white/10 p-5">
        <div className="rounded-2xl bg-white/10 p-4">
          <p className="text-sm font-semibold">本地数据集</p>
          <p className="mt-1 text-xs leading-5 text-slate-400">
            优先读取 Olist CSV；缺失时自动回退到 Demo 数据。
          </p>
        </div>
      </div>
    </aside>
  );
}
