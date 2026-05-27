"use client";

import { useEffect, useState } from "react";

import { DataSourceBadge } from "@/components/DataSourceBadge";
import { StateBlock } from "@/components/StateBlock";
import { Card, CardContent } from "@/components/ui/card";
import { fetchCustomerSegments } from "@/lib/api";
import { formatCnyDetailed } from "@/lib/currency";
import type { CustomerSegment, DataSource } from "@/lib/types";

export default function CustomersPage() {
  const [segments, setSegments] = useState<CustomerSegment[]>([]);
  const [source, setSource] = useState<DataSource>();
  const [error, setError] = useState<string>();
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let active = true;

    async function loadSegments() {
      setLoading(true);
      const result = await fetchCustomerSegments();
      if (!active) {
        return;
      }
      setSegments(result.data);
      setSource(result.source);
      setError(result.error);
      setLoading(false);
    }

    loadSegments();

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
        <StateBlock title="正在加载用户分层..." description="正在请求 GET /api/customers/segments。" />
      ) : null}

      {!loading && error ? (
        <StateBlock title="接口请求失败，已切换到 Mock Fallback" description="RFM 分层仍会展示演示数据。" />
      ) : null}

      {!loading && segments.length === 0 ? (
        <StateBlock title="暂无用户分层数据" description="请确认 customers.csv 与 orders.csv 中存在客户订单记录。" />
      ) : null}

      {!loading && segments.length > 0 ? (
        <Card>
          <CardContent className="p-0">
            <div className="overflow-x-auto">
              <table className="w-full min-w-[920px] border-collapse text-sm">
                <thead>
                  <tr className="border-b border-border bg-muted/50 text-left text-xs uppercase tracking-wide text-muted-foreground">
                    <th className="px-6 py-4 font-semibold">用户分层</th>
                    <th className="px-6 py-4 font-semibold">用户数</th>
                    <th className="px-6 py-4 font-semibold">定义</th>
                    <th className="px-6 py-4 font-semibold">建议动作</th>
                    <th className="px-6 py-4 font-semibold">证据</th>
                  </tr>
                </thead>
                <tbody>
                  {segments.map((segment) => (
                    <tr key={segment.id} className="border-b border-border last:border-0">
                      <td className="px-6 py-5 font-semibold text-foreground">{segment.segment}</td>
                      <td className="px-6 py-5">{segment.users.toLocaleString()}</td>
                      <td className="px-6 py-5 text-muted-foreground">{segment.definition}</td>
                      <td className="px-6 py-5 text-muted-foreground">{segment.suggested_action}</td>
                      <td className="px-6 py-5 text-xs leading-5 text-muted-foreground">
                        <p>最近购买：{segment.evidence?.avg_recency_days ?? "-"} 天</p>
                        <p>平均频次：{segment.evidence?.avg_frequency ?? "-"}</p>
                        <p>
                          平均金额：
                          {typeof segment.evidence?.avg_monetary_cny === "number"
                            ? formatCnyDetailed(segment.evidence.avg_monetary_cny)
                            : "-"}
                        </p>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </CardContent>
        </Card>
      ) : null}
    </div>
  );
}
