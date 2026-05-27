"use client";

import { FormEvent, useState } from "react";
import { Search } from "lucide-react";

import { Badge } from "@/components/Badge";
import { DataSourceBadge } from "@/components/DataSourceBadge";
import { StateBlock } from "@/components/StateBlock";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { searchBusiness } from "@/lib/api";
import type { DataSource, SearchResult } from "@/lib/types";

const examples = [
  "找出销量高但评分低的商品",
  "差评主要原因是什么",
  "适合下周推广的商品",
  "本周经营摘要",
];

export function SearchPanel() {
  const [query, setQuery] = useState("");
  const [result, setResult] = useState<SearchResult | null>(null);
  const [source, setSource] = useState<DataSource>();
  const [error, setError] = useState<string>();
  const [loading, setLoading] = useState(false);

  async function runSearch(nextQuery: string) {
    const trimmed = nextQuery.trim();
    if (!trimmed || loading) {
      return;
    }

    setLoading(true);
    setError(undefined);

    try {
      const response = await searchBusiness(trimmed);
      setResult(response.data);
      setSource(response.source);
      setError(response.error);
    } catch (searchError) {
      setError(searchError instanceof Error ? searchError.message : "搜索请求失败");
      setResult(null);
      setSource(undefined);
    } finally {
      setLoading(false);
    }
  }

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    runSearch(query);
  }

  return (
    <div className="space-y-6">
      <div className="flex justify-end">
        <DataSourceBadge source={source} error={error} />
      </div>

      <Card>
        <CardHeader>
          <CardTitle>经营问题搜索</CardTitle>
          <p className="text-sm text-muted-foreground">
            输入自然语言问题，Search Agent 会先识别 intent，再基于后端结构化证据回答。
          </p>
        </CardHeader>
        <CardContent className="space-y-4">
          <form onSubmit={handleSubmit} className="flex flex-col gap-3 md:flex-row">
            <div className="relative flex-1">
              <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" />
              <Input
                value={query}
                onChange={(event) => setQuery(event.target.value)}
                placeholder="例如：找出销量高但评分低的商品"
                className="pl-9"
              />
            </div>
            <Button type="submit" disabled={loading || !query.trim()}>
              {loading ? "搜索中..." : "搜索"}
            </Button>
          </form>

          <div className="flex flex-wrap gap-2">
            {examples.map((example) => (
              <button
                key={example}
                type="button"
                className="rounded-full bg-muted px-3 py-1.5 text-xs font-semibold text-muted-foreground transition-colors hover:bg-primary/10 hover:text-primary"
                onClick={() => {
                  setQuery(example);
                  runSearch(example);
                }}
                disabled={loading}
              >
                {example}
              </button>
            ))}
          </div>
        </CardContent>
      </Card>

      {loading ? <StateBlock title="正在搜索经营证据..." description="正在请求 POST /api/search。" /> : null}

      {!loading && error ? (
        <StateBlock title="接口请求失败，已切换到 Mock Fallback" description="搜索结果仍会显示演示答案。" />
      ) : null}

      {!loading && !result ? (
        <StateBlock title="等待经营问题" description="输入问题后，页面会真实调用 POST /api/search；不会默认写死搜索结果。" />
      ) : null}

      {!loading && result ? (
        <>
          <Card>
            <CardHeader>
              <div className="flex flex-wrap items-center gap-3">
                <CardTitle>Agent Answer</CardTitle>
                <Badge tone="blue">{result.intent}</Badge>
              </div>
              <p className="text-sm text-muted-foreground">查询：{result.query}</p>
            </CardHeader>
            <CardContent>
              <p className="text-sm leading-7 text-muted-foreground">{result.answer}</p>
            </CardContent>
          </Card>

          <section className="grid gap-6 xl:grid-cols-[1.2fr_0.8fr]">
            <Card>
              <CardHeader>
                <CardTitle>Evidence</CardTitle>
              </CardHeader>
              <CardContent className="p-0">
                <div className="overflow-x-auto">
                  <table className="w-full min-w-[720px] border-collapse text-sm">
                    <thead>
                      <tr className="border-b border-border bg-muted/50 text-left text-xs uppercase tracking-wide text-muted-foreground">
                        <th className="px-6 py-4 font-semibold">指标</th>
                        <th className="px-6 py-4 font-semibold">数值</th>
                        <th className="px-6 py-4 font-semibold">洞察</th>
                      </tr>
                    </thead>
                    <tbody>
                      {result.evidence.map((item) => (
                        <tr key={`${item.metric}-${item.value}`} className="border-b border-border last:border-0">
                          <td className="px-6 py-5 font-semibold">{item.metric}</td>
                          <td className="px-6 py-5">{item.value}</td>
                          <td className="px-6 py-5 text-muted-foreground">{item.insight}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle>Suggested Actions</CardTitle>
              </CardHeader>
              <CardContent className="space-y-3">
                {result.suggested_actions.map((action) => (
                  <div key={action} className="rounded-2xl bg-muted/50 p-4 text-sm leading-6 text-muted-foreground">
                    {action}
                  </div>
                ))}
                <Button className="mt-2 w-full">加入行动中心</Button>
              </CardContent>
            </Card>
          </section>
        </>
      ) : null}
    </div>
  );
}
