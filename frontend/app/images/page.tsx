"use client";

import { ChangeEvent, useEffect, useState } from "react";
import { Upload } from "lucide-react";

import { Badge } from "@/components/Badge";
import { DataSourceBadge } from "@/components/DataSourceBadge";
import { StateBlock } from "@/components/StateBlock";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { API_BASE_URL, fetchImageAnalysis, uploadProductImages } from "@/lib/api";
import type { DataSource, ImageInsight } from "@/lib/types";

function scoreTone(score: number) {
  if (score < 55) {
    return "red" as const;
  }
  if (score < 70) {
    return "yellow" as const;
  }
  return "green" as const;
}

function imageSrc(row: ImageInsight) {
  if (!row.image_url) {
    return undefined;
  }
  return row.image_url.startsWith("http") ? row.image_url : `${API_BASE_URL}${row.image_url}`;
}

function formatRatio(value?: number) {
  if (typeof value !== "number") {
    return "-";
  }
  return `${(value * 100).toFixed(1)}%`;
}

function renderEvidence(row: ImageInsight) {
  const metrics = row.metrics;
  if (!metrics) {
    return row.source ?? "-";
  }

  return (
    <div className="space-y-1">
      <p>
        清晰度 {metrics.blur_score ?? "-"} / 亮度 {metrics.brightness ?? "-"} / 对比度 {metrics.contrast ?? "-"}
      </p>
      <p>
        OCR {metrics.ocr_available ? "已启用" : "降级估计"} · 文字占比 {formatRatio(metrics.ocr_text_area_ratio)} ·
        词数 {metrics.ocr_word_count ?? 0}
      </p>
      {metrics.ocr_text_sample ? <p className="max-w-md truncate">文本：{metrics.ocr_text_sample}</p> : null}
      {!metrics.ocr_available && metrics.ocr_error ? (
        <p className="max-w-md truncate">OCR 未启用：{metrics.ocr_error}</p>
      ) : null}
    </div>
  );
}

export default function ImagesPage() {
  const [rows, setRows] = useState<ImageInsight[]>([]);
  const [source, setSource] = useState<DataSource>();
  const [error, setError] = useState<string>();
  const [loading, setLoading] = useState(true);
  const [uploading, setUploading] = useState(false);
  const [uploadMessage, setUploadMessage] = useState<string>();

  async function loadImages() {
    setLoading(true);
    const result = await fetchImageAnalysis();
    setRows(result.data);
    setSource(result.source);
    setError(result.error);
    setLoading(false);
  }

  useEffect(() => {
    loadImages();
  }, []);

  async function handleUpload(event: ChangeEvent<HTMLInputElement>) {
    const files = event.target.files;
    if (!files?.length) {
      return;
    }

    setUploading(true);
    setUploadMessage(undefined);

    try {
      const result = await uploadProductImages(files);
      setUploadMessage(`已上传 ${result.count} 张图片，正在刷新分析结果。`);
      await loadImages();
    } catch (uploadError) {
      setUploadMessage(uploadError instanceof Error ? uploadError.message : "图片上传失败");
    } finally {
      setUploading(false);
      event.target.value = "";
    }
  }

  return (
    <div className="space-y-6">
      <div className="flex justify-end">
        <DataSourceBadge source={source} error={error} />
      </div>

      <Card>
        <CardHeader>
          <CardTitle>上传商品图片</CardTitle>
          <p className="text-sm text-muted-foreground">上传后会调用 POST /api/upload/images，并刷新 GET /api/images/analysis。</p>
        </CardHeader>
        <CardContent className="flex flex-col gap-4 md:flex-row md:items-center md:justify-between">
          <label className="inline-flex cursor-pointer items-center gap-2 rounded-xl bg-primary px-4 py-2 text-sm font-semibold text-primary-foreground shadow-sm">
            <Upload className="h-4 w-4" aria-hidden="true" />
            {uploading ? "上传中..." : "上传商品图片"}
            <input className="hidden" type="file" multiple accept="image/*" onChange={handleUpload} />
          </label>
          <Button variant="outline" onClick={loadImages} disabled={loading || uploading}>
            刷新分析
          </Button>
          {uploadMessage ? <p className="text-sm text-muted-foreground">{uploadMessage}</p> : null}
        </CardContent>
      </Card>

      {loading ? (
        <StateBlock title="正在加载图片分析..." description="正在请求 GET /api/images/analysis。" />
      ) : null}

      {!loading && error ? (
        <StateBlock title="接口请求失败，已切换到 Mock Fallback" description="图片质量表仍会展示演示数据。" />
      ) : null}

      {!loading && rows.length === 0 ? (
        <StateBlock title="暂无图片分析数据" description="可上传商品图片，或检查后端 Image Insight Agent。" />
      ) : null}

      {!loading && rows.length > 0 ? (
        <Card>
          <CardContent className="p-0">
            <div className="overflow-x-auto">
              <table className="w-full min-w-[900px] border-collapse text-sm">
                <thead>
                  <tr className="border-b border-border bg-muted/50 text-left text-xs uppercase tracking-wide text-muted-foreground">
                    <th className="px-6 py-4 font-semibold">图片</th>
                    <th className="px-6 py-4 font-semibold">商品</th>
                    <th className="px-6 py-4 font-semibold">质量分</th>
                    <th className="px-6 py-4 font-semibold">问题</th>
                    <th className="px-6 py-4 font-semibold">建议动作</th>
                    <th className="px-6 py-4 font-semibold">算法证据</th>
                  </tr>
                </thead>
                <tbody>
                  {rows.map((row) => (
                    <tr key={row.id} className="border-b border-border last:border-0">
                      <td className="px-6 py-5">
                        {imageSrc(row) ? (
                          <img
                            src={imageSrc(row)}
                            alt={row.image}
                            className="h-16 w-24 rounded-xl border border-border object-cover"
                          />
                        ) : (
                          <div className="flex h-16 w-24 items-center justify-center rounded-xl bg-muted text-xs font-semibold text-muted-foreground">
                            {row.image}
                          </div>
                        )}
                        <p className="mt-2 max-w-28 truncate text-xs text-muted-foreground">{row.image}</p>
                      </td>
                      <td className="px-6 py-5 font-semibold">{row.product}</td>
                      <td className="px-6 py-5">
                        <Badge tone={scoreTone(row.quality_score)}>{row.quality_score}</Badge>
                      </td>
                      <td className="px-6 py-5 text-muted-foreground">
                        {(row.issues?.length ? row.issues : [row.issue]).join(" / ")}
                      </td>
                      <td className="px-6 py-5 text-muted-foreground">{row.suggestion ?? row.suggested_action}</td>
                      <td className="px-6 py-5 text-xs leading-5 text-muted-foreground">{renderEvidence(row)}</td>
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
