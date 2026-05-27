"use client";

import { useEffect, useState } from "react";
import { Copy, Download, RefreshCw } from "lucide-react";

import { DataSourceBadge } from "@/components/DataSourceBadge";
import { ReportPreview } from "@/components/ReportPreview";
import { StateBlock } from "@/components/StateBlock";
import { Button } from "@/components/ui/button";
import { generateReport } from "@/lib/api";
import type { DataSource } from "@/lib/types";

export default function ReportPage() {
  const [markdown, setMarkdown] = useState("");
  const [source, setSource] = useState<DataSource>();
  const [error, setError] = useState<string>();
  const [loading, setLoading] = useState(true);
  const [message, setMessage] = useState<string>();

  async function loadReport() {
    setLoading(true);
    setMessage(undefined);
    const result = await generateReport();
    setMarkdown(result.data.markdown);
    setSource(result.source);
    setError(result.error);
    setLoading(false);
  }

  useEffect(() => {
    loadReport();
  }, []);

  async function copyMarkdown() {
    await navigator.clipboard.writeText(markdown);
    setMessage("报告 Markdown 已复制。");
  }

  function exportMarkdown() {
    const blob = new Blob([markdown], { type: "text/markdown;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = "merchantmind-report.md";
    link.click();
    URL.revokeObjectURL(url);
    setMessage("已生成 merchantmind-report.md。");
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-3 md:flex-row md:items-center md:justify-between">
        <div className="flex flex-wrap gap-2">
          <Button onClick={loadReport} disabled={loading}>
            <RefreshCw className="h-4 w-4" aria-hidden="true" />
            生成报告
          </Button>
          <Button variant="outline" onClick={copyMarkdown} disabled={!markdown}>
            <Copy className="h-4 w-4" aria-hidden="true" />
            复制 Markdown
          </Button>
          <Button variant="secondary" onClick={exportMarkdown} disabled={!markdown}>
            <Download className="h-4 w-4" aria-hidden="true" />
            导出 .md
          </Button>
        </div>
        <DataSourceBadge source={source} error={error} />
      </div>

      {message ? <StateBlock title={message} /> : null}

      {loading ? (
        <StateBlock title="正在生成经营报告..." description="正在请求 POST /api/report/generate。" />
      ) : null}

      {!loading && error ? (
        <StateBlock title="接口请求失败，已切换到 Mock Fallback" description="报告预览仍可用于演示。" />
      ) : null}

      {!loading && !markdown ? (
        <StateBlock title="暂无报告内容" description="请点击生成报告，或检查 Report Agent 输出。" />
      ) : null}

      {!loading && markdown ? <ReportPreview markdown={markdown} /> : null}
    </div>
  );
}
