"use client";

import { useEffect, useMemo, useState } from "react";
import {
  AlertTriangle,
  Banknote,
  ClipboardList,
  PackageCheck,
  ReceiptText,
  Star,
  Truck,
  WalletCards,
} from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Line,
  LineChart,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

import { ChartCard } from "@/components/ChartCard";
import { DataSourceBadge } from "@/components/DataSourceBadge";
import { MetricCard } from "@/components/MetricCard";
import { StateBlock } from "@/components/StateBlock";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { fetchDashboard } from "@/lib/api";
import { formatCny, formatCnyAxis } from "@/lib/currency";
import type { DashboardData, DataSource } from "@/lib/types";

const pieColors = ["#0f766e", "#f59e0b", "#ef4444", "#38bdf8", "#64748b"];

function formatPercent(value: number) {
  return `${(value * 100).toFixed(1)}%`;
}

export default function DashboardPage() {
  const [dashboard, setDashboard] = useState<DashboardData | null>(null);
  const [source, setSource] = useState<DataSource>();
  const [error, setError] = useState<string>();
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let active = true;

    async function loadDashboard() {
      setLoading(true);
      const result = await fetchDashboard();
      if (!active) {
        return;
      }
      setDashboard(result.data);
      setSource(result.source);
      setError(result.error);
      setLoading(false);
    }

    loadDashboard();

    return () => {
      active = false;
    };
  }, []);

  const metricCards = useMemo(() => {
    if (!dashboard) {
      return [];
    }

    return [
      {
        label: "总销售额",
        value: formatCny(dashboard.total_revenue),
        helper: "来自 /api/dashboard",
        icon: Banknote,
        tone: "primary" as const,
      },
      {
        label: "总订单数",
        value: dashboard.total_orders.toLocaleString(),
        helper: "Demo 订单聚合",
        icon: ReceiptText,
        tone: "sky" as const,
      },
      {
        label: "平均客单价",
        value: formatCny(dashboard.average_order_value),
        helper: "销售额 / 订单数",
        icon: WalletCards,
        tone: "primary" as const,
      },
      {
        label: "平均评分",
        value: dashboard.average_review_score.toFixed(2),
        helper: "reviews.csv 聚合",
        icon: Star,
        tone: "amber" as const,
      },
      {
        label: "差评率",
        value: formatPercent(dashboard.negative_review_rate),
        helper: "review_score <= 2",
        icon: AlertTriangle,
        tone: "rose" as const,
      },
      {
        label: "延迟配送率",
        value: formatPercent(dashboard.delayed_delivery_rate),
        helper: "实际送达晚于预计送达",
        icon: Truck,
        tone: "amber" as const,
      },
      {
        label: "高风险商品",
        value: dashboard.high_risk_products.length.toString(),
        helper: "低评分与高差评商品",
        icon: PackageCheck,
        tone: "rose" as const,
      },
      {
        label: "待处理行动",
        value: dashboard.pending_actions.length.toString(),
        helper: "Decision Agent 输出",
        icon: ClipboardList,
        tone: "sky" as const,
      },
    ];
  }, [dashboard]);

  const hasDashboard = Boolean(dashboard && dashboard.total_orders > 0);

  return (
    <div className="space-y-6">
      <div className="flex justify-end">
        <DataSourceBadge source={source} error={error} />
      </div>

      {loading ? (
        <StateBlock title="正在加载经营总览..." description="正在请求 GET /api/dashboard。" />
      ) : null}

      {!loading && error ? (
        <StateBlock
          title="接口请求失败，已切换到 Mock Fallback"
          description="页面仍可演示，但右上角会标记当前数据来源。"
        />
      ) : null}

      {!loading && !hasDashboard ? (
        <StateBlock title="暂无经营总览数据" description="请先加载 Demo 数据或检查后端数据文件。" />
      ) : null}

      {dashboard && hasDashboard ? (
        <>
          <section className="grid gap-4 md:grid-cols-2 xl:grid-cols-4">
            {metricCards.map((metric) => (
              <MetricCard key={metric.label} {...metric} />
            ))}
          </section>

          <section className="grid gap-6 xl:grid-cols-[1.35fr_1fr]">
            <ChartCard title="销售趋势" description="基于后端总销售额派生的 Demo 周趋势">
              <div className="h-72">
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart data={dashboard.revenue_trend}>
                    <CartesianGrid strokeDasharray="3 3" vertical={false} />
                    <XAxis dataKey="date" tickLine={false} axisLine={false} />
                    <YAxis tickFormatter={(value) => formatCnyAxis(Number(value))} tickLine={false} axisLine={false} />
                    <Tooltip formatter={(value) => formatCny(Number(value))} />
                    <Line type="monotone" dataKey="revenue" stroke="#0f766e" strokeWidth={3} dot={{ r: 4 }} />
                  </LineChart>
                </ResponsiveContainer>
              </div>
            </ChartCard>

            <ChartCard title="高风险类目销售额" description="来自 /api/dashboard 的 high_risk_products">
              <div className="h-72">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={dashboard.top_categories}>
                    <CartesianGrid strokeDasharray="3 3" vertical={false} />
                    <XAxis dataKey="category" tickLine={false} axisLine={false} />
                    <YAxis tickFormatter={(value) => formatCnyAxis(Number(value))} tickLine={false} axisLine={false} />
                    <Tooltip formatter={(value) => formatCny(Number(value))} />
                    <Bar dataKey="revenue" radius={[8, 8, 0, 0]} fill="#0f766e" />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </ChartCard>
          </section>

          <section className="grid gap-6 xl:grid-cols-[0.9fr_1.1fr]">
            <ChartCard title="差评与配送风险" description="由 Dashboard 指标派生，用于快速定位风险">
              <div className="h-72">
                <ResponsiveContainer width="100%" height="100%">
                  <PieChart>
                    <Pie
                      data={dashboard.negative_review_causes}
                      dataKey="value"
                      nameKey="name"
                      innerRadius={62}
                      outerRadius={96}
                      paddingAngle={3}
                    >
                      {dashboard.negative_review_causes.map((entry, index) => (
                        <Cell key={entry.name} fill={pieColors[index % pieColors.length]} />
                      ))}
                    </Pie>
                    <Tooltip formatter={(value) => `${Number(value).toFixed(1)}%`} />
                  </PieChart>
                </ResponsiveContainer>
              </div>
              <div className="grid gap-2 text-sm text-muted-foreground">
                {dashboard.negative_review_causes.map((cause, index) => (
                  <div key={cause.name} className="flex items-center justify-between gap-3">
                    <span className="flex items-center gap-2">
                      <span
                        className="h-2.5 w-2.5 rounded-full"
                        style={{ backgroundColor: pieColors[index % pieColors.length] }}
                      />
                      {cause.name}
                    </span>
                    <span className="font-semibold text-foreground">{cause.value}%</span>
                  </div>
                ))}
              </div>
            </ChartCard>

            <Card>
              <CardHeader>
                <CardTitle>AI 经营摘要</CardTitle>
                <p className="text-sm text-muted-foreground">基于后端结构化指标生成，不直接编造数据。</p>
              </CardHeader>
              <CardContent>
                <div className="space-y-4">
                  {dashboard.executive_summary.map((item) => (
                    <div key={item} className="rounded-2xl bg-muted/50 p-4 text-sm leading-6 text-muted-foreground">
                      {item}
                    </div>
                  ))}
                </div>
              </CardContent>
            </Card>
          </section>
        </>
      ) : null}
    </div>
  );
}
