"use client";

import { useEffect, useState } from "react";
import { Database, RefreshCw, Upload, WandSparkles } from "lucide-react";
import { usePathname } from "next/navigation";

import { Button } from "@/components/ui/button";
import { fetchDatasetStatus, loadDataset } from "@/lib/api";
import type { DatasetStatus } from "@/lib/types";

const pageTitles: Record<string, { title: string; eyebrow: string }> = {
  "/": { title: "经营总览", eyebrow: "商家经营驾驶舱" },
  "/dashboard": { title: "经营总览", eyebrow: "商家经营驾驶舱" },
  "/intelligence": { title: "智能决策", eyebrow: "Agentic RAG、预测 Agent 与自动化任务流" },
  "/search": { title: "经营搜索", eyebrow: "基于证据的大模型经营检索" },
  "/voice": { title: "语音助手", eyebrow: "基于知识库与经营证据的语音 Agent" },
  "/products": { title: "商品诊断", eyebrow: "类目与 SKU 风险扫描" },
  "/reviews": { title: "差评分析", eyebrow: "低分评论归因分析" },
  "/customers": { title: "用户分层", eyebrow: "简化 RFM 用户运营策略" },
  "/recommendations": { title: "推荐中心", eyebrow: "Agent 生成的增长建议" },
  "/images": { title: "图片分析", eyebrow: "商品图片质量监控" },
  "/actions": { title: "行动中心", eyebrow: "来自 Agent 的可执行任务" },
  "/report": { title: "经营报告", eyebrow: "Markdown 经营报告预览" },
  "/settings": { title: "Agent 设置", eyebrow: "LangGraph、RAG 与大模型接口" },
};

function datasetLabel(status?: DatasetStatus) {
  if (!status) {
    return "检测中";
  }
  if (status.source === "olist") {
    return "Olist 中文化数据";
  }
  return status.fallback_used ? "Demo CSV（Olist 缺失，已回退）" : "Demo CSV";
}

export function Header() {
  const pathname = usePathname();
  const meta = pageTitles[pathname] ?? pageTitles["/dashboard"];
  const [dataset, setDataset] = useState<DatasetStatus>();
  const [loadingDataset, setLoadingDataset] = useState(false);

  async function refreshDatasetStatus() {
    try {
      setDataset(await fetchDatasetStatus());
    } catch {
      setDataset(undefined);
    }
  }

  async function switchDataset(source: "olist" | "demo") {
    setLoadingDataset(true);
    try {
      const next = await loadDataset(source);
      setDataset(next);
      window.location.reload();
    } finally {
      setLoadingDataset(false);
    }
  }

  useEffect(() => {
    refreshDatasetStatus();
  }, []);

  return (
    <header className="sticky top-0 z-30 border-b border-border bg-background/85 backdrop-blur-xl">
      <div className="flex min-h-24 flex-col gap-4 px-5 py-4 md:flex-row md:items-center md:justify-between lg:px-8">
        <div>
          <p className="text-sm font-semibold text-primary">{meta.eyebrow}</p>
          <h1 className="mt-1 text-2xl font-semibold tracking-normal text-foreground md:text-3xl">
            {meta.title}
          </h1>
        </div>

        <div className="flex flex-wrap items-center gap-3">
          <div className="inline-flex h-10 items-center gap-2 rounded-xl border border-border bg-card px-3 text-sm font-medium text-muted-foreground shadow-sm">
            <Database className="h-4 w-4 text-primary" aria-hidden="true" />
            当前数据集：{datasetLabel(dataset)}
          </div>
          <Button variant="secondary" size="default" onClick={() => switchDataset("olist")} disabled={loadingDataset}>
            <WandSparkles className="h-4 w-4" aria-hidden="true" />
            使用 Olist 数据
          </Button>
          <Button variant="outline" size="default" onClick={() => switchDataset("demo")} disabled={loadingDataset}>
            <RefreshCw className="h-4 w-4" aria-hidden="true" />
            使用 Demo 数据
          </Button>
          <Button variant="outline" size="default" disabled>
            <Upload className="h-4 w-4" aria-hidden="true" />
            上传 CSV
          </Button>
        </div>
      </div>
    </header>
  );
}
