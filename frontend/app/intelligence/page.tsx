"use client";

import { useEffect, useState } from "react";
import { Activity, Bot, GitBranch, ImageIcon, Loader2, Mic, Target, TrendingUp } from "lucide-react";

import { Badge } from "@/components/Badge";
import { DataSourceBadge } from "@/components/DataSourceBadge";
import { StateBlock } from "@/components/StateBlock";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { fetchIntelligenceCenter } from "@/lib/api";
import type { DataSource, IntelligenceCenter } from "@/lib/types";

function valueText(value: unknown) {
  if (value === null || value === undefined) return "-";
  if (typeof value === "object") return JSON.stringify(value);
  return String(value);
}

function FeatureCard({
  title,
  icon: Icon,
  summary,
}: {
  title: string;
  icon: typeof GitBranch;
  summary: string;
}) {
  return (
    <Card>
      <CardHeader>
        <div className="flex items-center gap-3">
          <div className="flex h-10 w-10 items-center justify-center rounded-2xl bg-primary/10 text-primary">
            <Icon className="h-5 w-5" aria-hidden="true" />
          </div>
          <CardTitle>{title}</CardTitle>
        </div>
      </CardHeader>
      <CardContent>
        <p className="text-sm leading-6 text-muted-foreground">{summary}</p>
      </CardContent>
    </Card>
  );
}

export default function IntelligencePage() {
  const [data, setData] = useState<IntelligenceCenter | null>(null);
  const [source, setSource] = useState<DataSource>();
  const [error, setError] = useState<string>();
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    async function load() {
      setLoading(true);
      const response = await fetchIntelligenceCenter();
      setData(response.data);
      setSource(response.source);
      setError(response.error);
      setLoading(false);
    }
    load();
  }, []);

  if (loading) {
    return <StateBlock title="正在加载智能决策中心..." description="正在请求 GET /api/intelligence/center。" />;
  }

  if (!data) {
    return <StateBlock title="暂无智能决策数据" description="请先确认后端服务已启动。" />;
  }

  return (
    <div className="space-y-6">
      <div className="flex justify-end">
        <DataSourceBadge source={source} error={error} />
      </div>

      <section className="grid gap-4 md:grid-cols-2 xl:grid-cols-4">
        <FeatureCard title="Agentic RAG" icon={GitBranch} summary={data.knowledge_graph.summary} />
        <FeatureCard title="预测型 Agent" icon={TrendingUp} summary={data.predictive_agent.summary} />
        <FeatureCard title="自动化任务流" icon={Mic} summary={data.automation_flow.summary} />
        <FeatureCard title="Decision Agent" icon={Target} summary={data.decision_agent.summary} />
      </section>

      <Card>
        <CardHeader>
          <CardTitle>经营决策摘要</CardTitle>
        </CardHeader>
        <CardContent className="grid gap-3 md:grid-cols-2">
          {data.executive_summary.map((item) => (
            <div key={item} className="rounded-2xl bg-muted/45 p-4 text-sm leading-6 text-muted-foreground">
              {item}
            </div>
          ))}
        </CardContent>
      </Card>

      <section className="grid gap-6 xl:grid-cols-[1.05fr_0.95fr]">
        <Card>
          <CardHeader>
            <CardTitle>经营知识图谱与证据链</CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="grid gap-3 md:grid-cols-3">
              <div className="rounded-2xl bg-muted/45 p-4">
                <p className="text-2xl font-semibold">{data.knowledge_graph.nodes.length}</p>
                <p className="text-sm text-muted-foreground">经营实体</p>
              </div>
              <div className="rounded-2xl bg-muted/45 p-4">
                <p className="text-2xl font-semibold">{data.knowledge_graph.edges.length}</p>
                <p className="text-sm text-muted-foreground">证据关系</p>
              </div>
              <div className="rounded-2xl bg-muted/45 p-4">
                <p className="text-2xl font-semibold">{data.dataset.source}</p>
                <p className="text-sm text-muted-foreground">当前数据源</p>
              </div>
            </div>
            <div className="space-y-3">
              {data.knowledge_graph.evidence_chains.map((chain) => (
                <div key={chain.question} className="rounded-2xl border border-border p-4">
                  <p className="font-semibold text-foreground">{chain.question}</p>
                  <div className="mt-3 flex flex-wrap gap-2">
                    {chain.chain.map((step) => (
                      <Badge key={step} tone="blue">{step}</Badge>
                    ))}
                  </div>
                </div>
              ))}
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>预测型 Agent 输出</CardTitle>
          </CardHeader>
          <CardContent className="space-y-3">
            {data.predictive_agent.sales_forecast.slice(0, 5).map((item, index) => (
              <div key={`${valueText(item.category)}-${index}`} className="rounded-2xl bg-muted/45 p-4 text-sm">
                <div className="flex items-center justify-between gap-3">
                  <p className="font-semibold text-foreground">{valueText(item.category)}</p>
                  <Badge tone={Number(item.trend ?? 0) >= 0 ? "green" : "yellow"}>{valueText(item.confidence)}</Badge>
                </div>
                <p className="mt-2 text-muted-foreground">下期预测：{valueText(item.next_period_forecast)}</p>
                <p className="mt-1 text-xs text-muted-foreground">最近一期：{valueText(item.last_period_revenue)}</p>
              </div>
            ))}
          </CardContent>
        </Card>
      </section>

      <section className="grid gap-6 xl:grid-cols-3">
        <Card>
          <CardHeader>
            <div className="flex items-center gap-2">
              <Activity className="h-5 w-5 text-primary" />
              <CardTitle>差评 / 库存 / ROI 风险</CardTitle>
            </div>
          </CardHeader>
          <CardContent className="space-y-3">
            {data.predictive_agent.review_risk.slice(0, 4).map((item, index) => (
              <div key={`${valueText(item.product)}-${index}`} className="rounded-2xl bg-muted/45 p-4 text-sm">
                <p className="font-semibold text-foreground">{valueText(item.product)}</p>
                <p className="mt-1 text-muted-foreground">{valueText(item.signal)}</p>
                <p className="mt-1 text-xs text-muted-foreground">风险分：{valueText(item.risk_score)}</p>
              </div>
            ))}
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <div className="flex items-center gap-2">
              <Bot className="h-5 w-5 text-primary" />
              <CardTitle>自动化任务流</CardTitle>
            </div>
          </CardHeader>
          <CardContent className="space-y-3">
            {data.automation_flow.workflow.slice(0, 5).map((item) => (
              <div key={valueText(item.action_id)} className="rounded-2xl bg-muted/45 p-4 text-sm">
                <div className="flex items-center justify-between gap-3">
                  <p className="font-semibold text-foreground">{valueText(item.title)}</p>
                  <Badge tone={item.priority === "High" ? "red" : "yellow"}>{valueText(item.priority)}</Badge>
                </div>
                <p className="mt-2 text-xs text-muted-foreground">负责人：{valueText(item.owner)} / SLA：{valueText(item.sla)}</p>
              </div>
            ))}
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <div className="flex items-center gap-2">
              <ImageIcon className="h-5 w-5 text-primary" />
              <CardTitle>多模态商品图风险</CardTitle>
            </div>
          </CardHeader>
          <CardContent className="space-y-3">
            <p className="text-sm leading-6 text-muted-foreground">{data.multimodal.summary}</p>
            {data.multimodal.image_issues.slice(0, 4).map((item) => (
              <div key={item.id} className="rounded-2xl bg-muted/45 p-4 text-sm">
                <div className="flex items-center justify-between gap-3">
                  <p className="font-semibold text-foreground">{item.product}</p>
                  <Badge tone={item.quality_score < 60 ? "red" : "yellow"}>{item.quality_score}</Badge>
                </div>
                <p className="mt-1 text-muted-foreground">{item.issue}</p>
              </div>
            ))}
          </CardContent>
        </Card>
      </section>

      <Card>
        <CardHeader>
          <CardTitle>Decision Agent 策略排序</CardTitle>
        </CardHeader>
        <CardContent className="space-y-3">
          {data.decision_agent.strategy_ranking.slice(0, 6).map((item, index) => (
            <div key={`${valueText(item.strategy)}-${index}`} className="grid gap-3 rounded-2xl bg-muted/45 p-4 text-sm md:grid-cols-[1fr_1fr_auto] md:items-center">
              <div>
                <p className="font-semibold text-foreground">{valueText(item.strategy)}</p>
                <p className="mt-1 text-muted-foreground">{valueText(item.target)}</p>
              </div>
              <p className="text-muted-foreground">{valueText(item.reason)}</p>
              <Badge tone={item.recommendation === "Scale" ? "green" : item.recommendation === "Test" ? "yellow" : "red"}>
                {valueText(item.recommendation)} / {valueText(item.policy_score)}
              </Badge>
            </div>
          ))}
        </CardContent>
      </Card>

      {loading ? (
        <div className="fixed bottom-6 right-6 rounded-full bg-card px-4 py-2 text-sm shadow-lg">
          <Loader2 className="mr-2 inline h-4 w-4 animate-spin" />
          刷新中
        </div>
      ) : null}
    </div>
  );
}
