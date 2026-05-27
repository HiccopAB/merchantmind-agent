import { RiskBadge } from "@/components/Badge";
import { Card, CardContent } from "@/components/ui/card";
import type { ProductDiagnosis } from "@/lib/types";

export function RiskTable({ rows }: { rows: ProductDiagnosis[] }) {
  return (
    <Card>
      <CardContent className="p-0">
        <div className="overflow-x-auto">
          <table className="w-full min-w-[900px] border-collapse text-sm">
            <thead>
              <tr className="border-b border-border bg-muted/50 text-left text-xs uppercase tracking-wide text-muted-foreground">
                <th className="px-6 py-4 font-semibold">类目 / 商品</th>
                <th className="px-6 py-4 font-semibold">销售额</th>
                <th className="px-6 py-4 font-semibold">订单数</th>
                <th className="px-6 py-4 font-semibold">平均评分</th>
                <th className="px-6 py-4 font-semibold">差评率</th>
                <th className="px-6 py-4 font-semibold">风险等级</th>
                <th className="px-6 py-4 font-semibold">建议动作</th>
                <th className="px-6 py-4 font-semibold">证据</th>
              </tr>
            </thead>
            <tbody>
              {rows.map((row) => (
                <tr key={row.id} className="border-b border-border last:border-0">
                  <td className="px-6 py-5">
                    <p className="font-semibold text-foreground">{row.category}</p>
                    <p className="mt-1 text-xs text-muted-foreground">{row.product}</p>
                  </td>
                  <td className="px-6 py-5 font-semibold">{row.revenue}</td>
                  <td className="px-6 py-5">{row.orders.toLocaleString()}</td>
                  <td className="px-6 py-5">{row.avg_score.toFixed(1)}</td>
                  <td className="px-6 py-5">{(row.negative_review_rate * 100).toFixed(1)}%</td>
                  <td className="px-6 py-5">
                    <RiskBadge level={row.risk_level} />
                  </td>
                  <td className="px-6 py-5 text-muted-foreground">{row.suggested_action}</td>
                  <td className="px-6 py-5 text-xs leading-5 text-muted-foreground">
                    <p>评价数：{row.evidence?.review_count ?? "-"}</p>
                    <p>差评数：{row.evidence?.negative_review_count ?? "-"}</p>
                    <p>销量标记：{row.evidence?.is_high_sales ? "高销量" : "普通销量"}</p>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </CardContent>
    </Card>
  );
}
