"use client";

import { useEffect, useState } from "react";
import { MessageSquareWarning, Quote } from "lucide-react";

import { Badge } from "@/components/Badge";
import { DataSourceBadge } from "@/components/DataSourceBadge";
import { StateBlock } from "@/components/StateBlock";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { fetchReviewAnalysis } from "@/lib/api";
import type { DataSource, ReviewAnalysis } from "@/lib/types";

export default function ReviewsPage() {
  const [analysis, setAnalysis] = useState<ReviewAnalysis | null>(null);
  const [source, setSource] = useState<DataSource>();
  const [error, setError] = useState<string>();
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let active = true;

    async function loadReviews() {
      setLoading(true);
      const result = await fetchReviewAnalysis();
      if (!active) {
        return;
      }
      setAnalysis(result.data);
      setSource(result.source);
      setError(result.error);
      setLoading(false);
    }

    loadReviews();

    return () => {
      active = false;
    };
  }, []);

  const hasData = Boolean(
    analysis &&
      (analysis.causes.length > 0 ||
        analysis.keywords.length > 0 ||
        analysis.typical_reviews.length > 0),
  );

  return (
    <div className="space-y-6">
      <div className="flex justify-end">
        <DataSourceBadge source={source} error={error} />
      </div>

      {loading ? (
        <StateBlock title="正在加载差评分析..." description="正在请求 GET /api/reviews/analysis。" />
      ) : null}

      {!loading && error ? (
        <StateBlock title="接口请求失败，已切换到 Mock Fallback" description="差评原因和客服模板仍可展示。" />
      ) : null}

      {!loading && !hasData ? (
        <StateBlock title="暂无差评分析数据" description="请确认 reviews.csv 中存在低分评论。" />
      ) : null}

      {analysis && hasData ? (
        <>
          <section className="grid gap-6 xl:grid-cols-[1fr_0.9fr]">
            <Card>
              <CardHeader>
                <CardTitle>差评原因占比</CardTitle>
                <p className="text-sm text-muted-foreground">Review Analyst Agent 依据关键词归因。</p>
              </CardHeader>
              <CardContent className="space-y-4">
                {analysis.causes.map((cause) => (
                  <div key={cause.key ?? cause.name} className="space-y-2">
                    <div className="flex items-center justify-between gap-3 text-sm">
                      <span className="font-medium">{cause.name}</span>
                      <span className="text-muted-foreground">
                        {cause.value.toFixed(1)}%{typeof cause.count === "number" ? ` / ${cause.count} 条` : ""}
                      </span>
                    </div>
                    <div className="h-2 rounded-full bg-muted">
                      <div
                        className="h-2 rounded-full bg-primary"
                        style={{ width: `${Math.min(cause.value, 100)}%` }}
                      />
                    </div>
                    {cause.evidence ? (
                      <p className="text-xs text-muted-foreground">
                        证据：{Object.values(cause.evidence).flat().join("、")}
                      </p>
                    ) : null}
                  </div>
                ))}
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle>差评关键词</CardTitle>
                <p className="text-sm text-muted-foreground">用于支撑归因，不作为 LLM 自由发挥。</p>
              </CardHeader>
              <CardContent>
                <div className="flex flex-wrap gap-2">
                  {analysis.keywords.map((keyword) => (
                    <Badge key={keyword} tone="neutral">
                      {keyword}
                    </Badge>
                  ))}
                </div>
                {analysis.keyword_evidence?.length ? (
                  <div className="mt-5 grid gap-2 text-sm text-muted-foreground">
                    {analysis.keyword_evidence.map((item) => (
                      <div key={item.keyword} className="flex items-center justify-between gap-3">
                        <span>{item.keyword}</span>
                        <span className="font-semibold text-foreground">{item.count}</span>
                      </div>
                    ))}
                  </div>
                ) : null}
              </CardContent>
            </Card>
          </section>

          <section className="grid gap-6 xl:grid-cols-[1.1fr_0.9fr]">
            <Card>
              <CardHeader>
                <CardTitle>典型评论</CardTitle>
              </CardHeader>
              <CardContent className="space-y-4">
                {analysis.typical_reviews.map((review, index) => (
                  <div
                    key={`${review.id}-${review.evidence?.product_id ?? review.product}-${index}`}
                    className="rounded-2xl bg-muted/50 p-4"
                  >
                    <div className="flex flex-wrap items-center gap-2">
                      <Badge tone="red">{review.score} 星</Badge>
                      <Badge tone="yellow">{review.cause}</Badge>
                      <span className="text-sm font-semibold">{review.product}</span>
                    </div>
                    <p className="mt-3 text-sm leading-6 text-muted-foreground">{review.comment}</p>
                    {review.evidence?.matched_keywords?.length ? (
                      <p className="mt-2 text-xs text-muted-foreground">
                        匹配关键词：{review.evidence.matched_keywords.join("、")}
                      </p>
                    ) : null}
                  </div>
                ))}
              </CardContent>
            </Card>

            <div className="space-y-6">
              <Card>
                <CardHeader>
                  <CardTitle className="flex items-center gap-2">
                    <MessageSquareWarning className="h-4 w-4" aria-hidden="true" />
                    Agent 归因
                  </CardTitle>
                </CardHeader>
                <CardContent className="space-y-3">
                  {analysis.attribution.map((item) => (
                    <p key={item} className="rounded-2xl bg-muted/50 p-4 text-sm leading-6 text-muted-foreground">
                      {item}
                    </p>
                  ))}
                </CardContent>
              </Card>

              <Card>
                <CardHeader>
                  <CardTitle className="flex items-center gap-2">
                    <Quote className="h-4 w-4" aria-hidden="true" />
                    客服回复模板
                  </CardTitle>
                </CardHeader>
                <CardContent>
                  <p className="rounded-2xl bg-slate-950 p-5 text-sm leading-7 text-slate-100">
                    {analysis.reply_template}
                  </p>
                </CardContent>
              </Card>
            </div>
          </section>
        </>
      ) : null}
    </div>
  );
}
