import {
  mockActions,
  mockCustomerSegments,
  mockDashboard,
  mockImages,
  mockProducts,
  mockRecommendations,
  mockReport,
  mockReviewAnalysis,
  mockSearchResult,
} from "@/lib/mock-data";
import { formatCny } from "@/lib/currency";
import type {
  ActionTask,
  ApiResult,
  CauseShare,
  CustomerSegment,
  DashboardData,
  DashboardMetrics,
  DataSource,
  DatasetStatus,
  ImageInsight,
  ImageUploadResult,
  IntelligenceCenter,
  AgentWorkflowResult,
  LLMSettings,
  LLMSettingsInput,
  ProductDiagnosis,
  ProductRAGSearchResult,
  ProductRAGStatus,
  RAGSettings,
  RAGSettingsInput,
  Recommendation,
  ReportData,
  ReviewAnalysis,
  SearchResult,
  VoiceQueryResult,
} from "@/lib/types";

const API_BASE_URL = process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://127.0.0.1:8010";
const apiResultCache = new Map<string, Promise<ApiResult<unknown>> | ApiResult<unknown>>();

async function requestJson<T>(path: string, options?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE_URL}${path}`, {
    headers: {
      Accept: "application/json",
      "Content-Type": "application/json",
      ...(options?.headers ?? {}),
    },
    cache: "no-store",
    ...options,
  });

  if (!response.ok) {
    throw new Error(`${path} request failed with ${response.status}`);
  }

  return response.json();
}

function errorMessage(error: unknown) {
  return error instanceof Error ? error.message : "Unknown API error";
}

async function withFallback<T>(
  request: () => Promise<T>,
  fallback: T,
): Promise<ApiResult<T>> {
  try {
    return { data: await request(), source: "live" };
  } catch (error) {
    return { data: fallback, source: "mock", error: errorMessage(error) };
  }
}

async function cachedApiResult<T>(
  key: string,
  producer: () => Promise<ApiResult<T>>,
): Promise<ApiResult<T>> {
  const cached = apiResultCache.get(key);
  if (cached) {
    return cached as Promise<ApiResult<T>>;
  }

  const pending = producer()
    .then((result) => {
      if (result.source === "live") {
        apiResultCache.set(key, result as ApiResult<unknown>);
      } else {
        apiResultCache.delete(key);
      }
      return result;
    })
    .catch((error) => {
      apiResultCache.delete(key);
      throw error;
    });

  apiResultCache.set(key, pending as Promise<ApiResult<unknown>>);
  return pending;
}

function clearApiResultCache(keys?: string[]) {
  if (!keys) {
    apiResultCache.clear();
    return;
  }
  keys.forEach((key) => apiResultCache.delete(key));
}

function roundCurrency(value: number) {
  return Math.round(value * 100) / 100;
}

function deriveRevenueTrend(totalRevenue: number) {
  const weights = [0.1, 0.12, 0.11, 0.15, 0.14, 0.18, 0.2];
  const dates = ["周一", "周二", "周三", "周四", "周五", "周六", "周日"];
  return weights.map((weight, index) => ({
    date: dates[index],
    revenue: roundCurrency(totalRevenue * weight),
  }));
}

function deriveTopCategories(apiData: DashboardMetrics) {
  const categories = apiData.high_risk_products.map((product) => ({
    category: product.category,
    revenue: product.revenue,
  }));

  if (categories.length > 0) {
    return categories.sort((a, b) => b.revenue - a.revenue).slice(0, 5);
  }

  return [{ category: "全店", revenue: apiData.total_revenue }];
}

function deriveReviewCauses(apiData: DashboardMetrics): CauseShare[] {
  const negative = Math.round(apiData.negative_review_rate * 100);
  const delayed = Math.round(apiData.delayed_delivery_rate * 100);
  return [
    { name: "差评订单", value: negative },
    { name: "配送延迟", value: delayed },
    { name: "其他问题", value: Math.max(0, negative - delayed) },
  ].filter((item) => item.value > 0);
}

function deriveExecutiveSummary(apiData: DashboardMetrics) {
  const risky = apiData.high_risk_products[0];
  const summary = [
    `当前总销售额为 ${formatCny(apiData.total_revenue)}，共 ${apiData.total_orders.toLocaleString()} 个订单。`,
    `全店平均评分为 ${apiData.average_review_score.toFixed(2)}，差评率为 ${(apiData.negative_review_rate * 100).toFixed(1)}%。`,
    `配送延迟率为 ${(apiData.delayed_delivery_rate * 100).toFixed(1)}%，需要关注履约承诺与地区物流表现。`,
  ];

  if (risky) {
    summary.unshift(
      `${risky.category} 风险最高，销售额 ${formatCny(risky.revenue)}，评分 ${risky.average_review_score.toFixed(1)}，建议优先处理。`,
    );
  }

  return summary;
}

function mergeDashboard(apiData: DashboardMetrics, source: DataSource): DashboardData {
  return {
    ...apiData,
    revenue_trend: deriveRevenueTrend(apiData.total_revenue),
    top_categories: deriveTopCategories(apiData),
    negative_review_causes: deriveReviewCauses(apiData),
    executive_summary: deriveExecutiveSummary(apiData),
    data_source: source,
  };
}

export async function fetchDatasetStatus(): Promise<DatasetStatus> {
  return requestJson<DatasetStatus>("/api/dataset/status");
}

export async function loadDataset(source: "auto" | "olist" | "demo"): Promise<DatasetStatus> {
  clearApiResultCache();
  await requestJson(`/api/dataset/load?source=${source}`, { method: "POST" });
  return fetchDatasetStatus();
}

export async function fetchDashboard(): Promise<ApiResult<DashboardData>> {
  return cachedApiResult("dashboard", async () => {
    try {
      const data = await requestJson<DashboardMetrics>("/api/dashboard");
      return { data: mergeDashboard(data, "live"), source: "live" };
    } catch (error) {
      return { data: { ...mockDashboard, data_source: "mock" }, source: "mock", error: errorMessage(error) };
    }
  });
}

export async function fetchProductDiagnosis(): Promise<ApiResult<ProductDiagnosis[]>> {
  return cachedApiResult(
    "products",
    () => withFallback(() => requestJson<ProductDiagnosis[]>("/api/products/diagnosis"), mockProducts),
  );
}

export async function fetchReviewAnalysis(): Promise<ApiResult<ReviewAnalysis>> {
  return cachedApiResult(
    "reviews",
    () => withFallback(() => requestJson<ReviewAnalysis>("/api/reviews/analysis"), mockReviewAnalysis),
  );
}

export async function fetchCustomerSegments(): Promise<ApiResult<CustomerSegment[]>> {
  return cachedApiResult(
    "customers",
    () => withFallback(() => requestJson<CustomerSegment[]>("/api/customers/segments"), mockCustomerSegments),
  );
}

export async function searchBusiness(query: string): Promise<ApiResult<SearchResult>> {
  return withFallback(
    () =>
      requestJson<SearchResult>("/api/search", {
        method: "POST",
        body: JSON.stringify({ query }),
      }),
    {
      ...mockSearchResult,
      query: query || mockSearchResult.query,
    },
  );
}

export async function queryVoiceAgent(query: string): Promise<ApiResult<VoiceQueryResult>> {
  return withFallback(
    () =>
      requestJson<VoiceQueryResult>("/api/voice/query", {
        method: "POST",
        body: JSON.stringify({ query }),
      }),
    {
      ...mockSearchResult,
      query: query || mockSearchResult.query,
      system_prompt: "Mock fallback voice prompt.",
      rag_context: [],
    },
  );
}

export async function fetchProductRAGStatus(): Promise<ProductRAGStatus> {
  return requestJson<ProductRAGStatus>("/api/rag/products/status");
}

export async function rebuildProductRAG(): Promise<ProductRAGStatus> {
  return requestJson<ProductRAGStatus>("/api/rag/products/rebuild", { method: "POST" });
}

export async function searchProductRAG(query: string, topK = 5): Promise<ProductRAGSearchResult> {
  return requestJson<ProductRAGSearchResult>("/api/rag/products/search", {
    method: "POST",
    body: JSON.stringify({ query, top_k: topK }),
  });
}

export async function fetchRecommendations(): Promise<ApiResult<Recommendation[]>> {
  return cachedApiResult(
    "recommendations",
    () => withFallback(() => requestJson<Recommendation[]>("/api/recommendations"), mockRecommendations),
  );
}

export async function fetchIntelligenceCenter(): Promise<ApiResult<IntelligenceCenter>> {
  return withFallback(
    () => requestJson<IntelligenceCenter>("/api/intelligence/center"),
    {
      generated_at: new Date().toISOString(),
      dataset: { source: "mock", tables: {} },
      executive_summary: [
        "经营知识图谱与 Agentic RAG 已连接商品、评价、广告和用户分群证据。",
        "预测型 Agent 已输出销量、差评、库存和 ROI 四类前瞻风险。",
        "自动化任务流把语音查询和 Agent 建议转化为可跟踪行动。",
        "Decision Agent 对推荐、优惠券和广告投放策略进行约束排序。",
      ],
      knowledge_graph: {
        summary: "Mock 经营知识图谱",
        nodes: [],
        edges: [],
        evidence_chains: [],
      },
      predictive_agent: {
        summary: "Mock 预测型 Agent",
        sales_forecast: [],
        review_risk: [],
        stock_risk: [],
        roi_estimation: [],
      },
      automation_flow: {
        summary: "Mock 自动化任务流",
        voice_entrypoints: ["经营总览", "高风险商品"],
        workflow: [],
        automation_rules: [],
      },
      decision_agent: {
        summary: "Mock Decision Agent",
        strategy_ranking: [],
        coupon_policy: [],
        guardrails: [],
      },
      multimodal: {
        summary: "Mock 多模态图片分析",
        image_issues: [],
      },
    },
  );
}

export async function fetchImageAnalysis(): Promise<ApiResult<ImageInsight[]>> {
  return cachedApiResult(
    "images",
    () => withFallback(() => requestJson<ImageInsight[]>("/api/images/analysis"), mockImages),
  );
}

export async function uploadProductImages(files: FileList | File[]): Promise<ImageUploadResult> {
  const formData = new FormData();
  Array.from(files).forEach((file) => formData.append("files", file));

  const response = await fetch(`${API_BASE_URL}/api/upload/images`, {
    method: "POST",
    body: formData,
  });

  if (!response.ok) {
    throw new Error(`Image upload failed with ${response.status}`);
  }

  clearApiResultCache(["images", "actions", "report"]);
  return response.json();
}

export async function fetchActions(): Promise<ApiResult<ActionTask[]>> {
  return cachedApiResult("actions", () => withFallback(() => requestJson<ActionTask[]>("/api/actions"), mockActions));
}

export async function acceptAction(actionId: string): Promise<ActionTask> {
  const result = await requestJson<ActionTask>(`/api/actions/${actionId}/accept`, { method: "POST" });
  clearApiResultCache(["actions", "report"]);
  return result;
}

export async function ignoreAction(actionId: string): Promise<ActionTask> {
  const result = await requestJson<ActionTask>(`/api/actions/${actionId}/ignore`, { method: "POST" });
  clearApiResultCache(["actions", "report"]);
  return result;
}

export async function generateActionCopy(actionId: string): Promise<ActionTask> {
  const result = await requestJson<ActionTask>(`/api/actions/${actionId}/generate-copy`, { method: "POST" });
  clearApiResultCache(["actions", "report"]);
  return result;
}

export async function generateReport(): Promise<ApiResult<ReportData>> {
  return cachedApiResult(
    "report",
    () =>
      withFallback(
        () =>
          requestJson<ReportData>("/api/report/generate", {
            method: "POST",
            body: JSON.stringify({ format: "markdown" }),
          }),
        mockReport,
      ),
  );
}

export function warmFrontendData() {
  void Promise.allSettled([
    fetchDashboard(),
    fetchProductDiagnosis(),
    fetchReviewAnalysis(),
    fetchCustomerSegments(),
    fetchRecommendations(),
    fetchImageAnalysis(),
    fetchActions(),
  ]);
}

export async function fetchLLMSettings(): Promise<LLMSettings> {
  return requestJson<LLMSettings>("/api/settings/llm");
}

export async function saveLLMSettings(settings: LLMSettingsInput): Promise<LLMSettings> {
  return requestJson<LLMSettings>("/api/settings/llm", {
    method: "POST",
    body: JSON.stringify(settings),
  });
}

export async function fetchRAGSettings(): Promise<RAGSettings> {
  return requestJson<RAGSettings>("/api/settings/rag");
}

export async function saveRAGSettings(settings: RAGSettingsInput): Promise<RAGSettings> {
  return requestJson<RAGSettings>("/api/settings/rag", {
    method: "POST",
    body: JSON.stringify(settings),
  });
}

export async function fetchAgentWorkflowStatus(): Promise<Record<string, unknown>> {
  return requestJson<Record<string, unknown>>("/api/agent/workflow/status");
}

export async function runAgentWorkflow(): Promise<AgentWorkflowResult> {
  return requestJson<AgentWorkflowResult>("/api/agent/workflow/run", { method: "POST" });
}

export { API_BASE_URL };
