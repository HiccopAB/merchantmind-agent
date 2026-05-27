"use client";

import { useEffect, useState } from "react";

import { DataSourceBadge } from "@/components/DataSourceBadge";
import { RecommendationCard } from "@/components/RecommendationCard";
import { StateBlock } from "@/components/StateBlock";
import { fetchRecommendations } from "@/lib/api";
import type { DataSource, Recommendation } from "@/lib/types";

export default function RecommendationsPage() {
  const [items, setItems] = useState<Recommendation[]>([]);
  const [source, setSource] = useState<DataSource>();
  const [error, setError] = useState<string>();
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let active = true;

    async function loadRecommendations() {
      setLoading(true);
      const result = await fetchRecommendations();
      if (!active) {
        return;
      }
      setItems(result.data);
      setSource(result.source);
      setError(result.error);
      setLoading(false);
    }

    loadRecommendations();

    return () => {
      active = false;
    };
  }, []);

  return (
    <div className="space-y-6">
      <div className="flex justify-end">
        <DataSourceBadge source={source} error={error} />
      </div>

      {loading ? (
        <StateBlock title="正在加载推荐中心..." description="正在请求 GET /api/recommendations。" />
      ) : null}

      {!loading && error ? (
        <StateBlock title="接口请求失败，已切换到 Mock Fallback" description="推荐卡片仍会展示演示数据。" />
      ) : null}

      {!loading && items.length === 0 ? (
        <StateBlock title="暂无推荐数据" description="请检查 Recommendation Agent 是否生成了推荐。" />
      ) : null}

      {!loading && items.length > 0 ? (
        <section className="grid gap-5 xl:grid-cols-2">
          {items.map((item, index) => (
            <RecommendationCard key={item.id} item={item} index={index} />
          ))}
        </section>
      ) : null}
    </div>
  );
}
