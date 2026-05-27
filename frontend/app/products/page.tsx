"use client";

import { useEffect, useState } from "react";

import { DataSourceBadge } from "@/components/DataSourceBadge";
import { RiskTable } from "@/components/RiskTable";
import { StateBlock } from "@/components/StateBlock";
import { fetchProductDiagnosis } from "@/lib/api";
import type { DataSource, ProductDiagnosis } from "@/lib/types";

export default function ProductsPage() {
  const [rows, setRows] = useState<ProductDiagnosis[]>([]);
  const [source, setSource] = useState<DataSource>();
  const [error, setError] = useState<string>();
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let active = true;

    async function loadProducts() {
      setLoading(true);
      const result = await fetchProductDiagnosis();
      if (!active) {
        return;
      }
      setRows(result.data);
      setSource(result.source);
      setError(result.error);
      setLoading(false);
    }

    loadProducts();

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
        <StateBlock title="正在加载商品诊断..." description="正在请求 GET /api/products/diagnosis。" />
      ) : null}

      {!loading && error ? (
        <StateBlock title="接口请求失败，已切换到 Mock Fallback" description="商品诊断表仍可用于演示。" />
      ) : null}

      {!loading && rows.length === 0 ? (
        <StateBlock title="暂无商品诊断数据" description="请确认 Demo 数据已加载，或检查后端 products diagnosis 接口。" />
      ) : null}

      {!loading && rows.length > 0 ? <RiskTable rows={rows} /> : null}
    </div>
  );
}
