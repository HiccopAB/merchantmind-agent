import type { Priority, RiskLevel } from "@/lib/types";
import { cn } from "@/lib/utils";

type Tone = "red" | "yellow" | "green" | "blue" | "neutral";

const toneClasses: Record<Tone, string> = {
  red: "bg-red-50 text-red-700 ring-red-200",
  yellow: "bg-amber-50 text-amber-700 ring-amber-200",
  green: "bg-emerald-50 text-emerald-700 ring-emerald-200",
  blue: "bg-sky-50 text-sky-700 ring-sky-200",
  neutral: "bg-slate-100 text-slate-700 ring-slate-200",
};

export function Badge({
  children,
  tone = "neutral",
  className,
}: {
  children: React.ReactNode;
  tone?: Tone;
  className?: string;
}) {
  return (
    <span
      className={cn(
        "inline-flex items-center rounded-full px-2.5 py-1 text-xs font-semibold ring-1 ring-inset",
        toneClasses[tone],
        className,
      )}
    >
      {children}
    </span>
  );
}

export function RiskBadge({ level }: { level: RiskLevel }) {
  const tone = level === "High" ? "red" : level === "Medium" ? "yellow" : "green";
  const label = level === "High" ? "高风险" : level === "Medium" ? "中风险" : "低风险";
  return <Badge tone={tone}>{label}</Badge>;
}

export function PriorityBadge({ priority }: { priority: Priority | string }) {
  const normalized = priority.toLowerCase();
  const tone = normalized === "high" ? "red" : normalized === "medium" ? "yellow" : "green";
  const label =
    normalized === "high" ? "高优先级" : normalized === "medium" ? "中优先级" : "低优先级";
  return <Badge tone={tone}>{label}</Badge>;
}
