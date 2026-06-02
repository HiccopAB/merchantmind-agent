export type DataSource = "live" | "mock";

export type ApiResult<T> = {
  data: T;
  source: DataSource;
  error?: string;
};

export type DatasetStatus = {
  source: "olist" | "demo";
  requested_source: string;
  source_dir: string;
  loaded_at: string;
  tables: Record<string, number>;
  olist_available: boolean;
  missing_olist_files: string[];
  fallback_used: boolean;
};

export type RiskProduct = {
  product_id: string;
  product_name: string;
  category: string;
  revenue: number;
  units_sold: number;
  average_review_score: number;
  negative_review_rate: number;
  stock_qty: number;
  risk_score: number;
};

export type PendingAction = {
  id: string;
  priority: "high" | "medium" | "low";
  title: string;
  source: string;
  reason: string;
};

export type DashboardMetrics = {
  total_revenue: number;
  total_orders: number;
  average_order_value: number;
  average_review_score: number;
  negative_review_rate: number;
  delayed_delivery_rate: number;
  high_risk_products: RiskProduct[];
  pending_actions: PendingAction[];
};

export type RevenuePoint = {
  date: string;
  revenue: number;
};

export type CategoryRevenue = {
  category: string;
  revenue: number;
};

export type CauseShare = {
  name: string;
  value: number;
  key?: string;
  count?: number;
  evidence?: Record<string, unknown>;
};

export type DashboardData = DashboardMetrics & {
  revenue_trend: RevenuePoint[];
  top_categories: CategoryRevenue[];
  negative_review_causes: CauseShare[];
  executive_summary: string[];
  data_source: DataSource;
};

export type RiskLevel = "High" | "Medium" | "Low";
export type Priority = "High" | "Medium" | "Low";

export type ProductDiagnosis = {
  id: string;
  category: string;
  product: string;
  revenue: string;
  orders: number;
  avg_score: number;
  negative_review_rate: number;
  risk_level: RiskLevel;
  suggested_action: string;
  evidence?: {
    product_id?: string;
    revenue_value?: number;
    units_sold?: number;
    orders?: number;
    review_count?: number;
    negative_review_count?: number;
    store_average_score?: number;
    is_high_sales?: boolean;
    is_high_sales_low_score?: boolean;
    is_high_sales_high_score?: boolean;
    stock_qty?: number;
    reorder_point?: number;
    negative_keywords?: string[];
    sample_order_ids?: string[];
  };
};

export type ReviewAnalysis = {
  causes: CauseShare[];
  keywords: string[];
  typical_reviews: Array<{
    id: string;
    product: string;
    score: number;
    cause: string;
    comment: string;
    evidence?: {
      order_id?: string;
      product_id?: string;
      matched_keywords?: string[];
    };
  }>;
  attribution: string[];
  reply_template: string;
  keyword_evidence?: Array<{ keyword: string; count: number }>;
  evidence?: Record<string, unknown>;
};

export type CustomerSegment = {
  id: string;
  segment: string;
  users: number;
  definition: string;
  suggested_action: string;
  evidence?: {
    sample_customer_ids?: string[];
    avg_recency_days?: number;
    avg_frequency?: number;
    avg_monetary?: number;
    avg_monetary_cny?: number;
  };
};

export type Recommendation = {
  id: string;
  type: string;
  target: string;
  reason: string;
  source_agent: string;
  priority: Priority;
  score?: number;
  evidence?: Record<string, unknown>;
};

export type ImageInsight = {
  id: string;
  image: string;
  image_url?: string;
  product: string;
  quality_score: number;
  issue: string;
  issues?: string[];
  suggested_action: string;
  suggestion?: string;
  metrics?: {
    blur_score?: number;
    brightness?: number;
    contrast?: number;
    width?: number;
    height?: number;
    phash?: string | null;
    duplicate_of?: string | null;
    duplicate_distance?: number | null;
    text_status?: string;
    ocr_available?: boolean;
    ocr_engine?: string;
    ocr_text_area_ratio?: number;
    ocr_word_count?: number;
    ocr_confidence?: number | null;
    ocr_text_sample?: string;
    ocr_error?: string | null;
    [key: string]: unknown;
  };
  source?: "demo" | "uploaded" | string;
};

export type ActionTask = {
  id: string;
  priority: Priority;
  title: string;
  reason: string;
  source_agents?: string[];
  source_agent?: string;
  status: "Open" | "Accepted" | "Ignored" | "Draft";
  created_at?: string;
  generated_copy?: string | null;
  evidence?: Record<string, unknown>;
};

export type SearchEvidence = {
  metric: string;
  value: string;
  insight: string;
};

export type SearchResult = {
  query: string;
  intent: string;
  answer: string;
  evidence: SearchEvidence[];
  suggested_actions: string[];
};

export type VoiceQueryResult = SearchResult & {
  system_prompt: string;
  rag_context?: ProductRAGHit[];
};

export type ProductRAGHit = {
  score?: number;
  rerank_score?: number;
  text: string;
  metadata: {
    product_id?: string;
    product?: string;
    category?: string;
    revenue?: string;
    revenue_value?: number;
    orders?: number;
    units_sold?: number;
    avg_score?: number;
    review_count?: number;
    negative_review_count?: number;
    negative_review_rate?: number;
    risk_hint?: string;
    promotion_hint?: string;
  };
};

export type ProductRAGStatus = {
  dataset_source: string;
  dataset_loaded_at: string;
  documents: number;
  vector_backend: string;
  milvus_collection?: string | null;
  embedding: string;
  reranker: string;
  reranker_configured: boolean;
  error?: string | null;
};

export type ProductRAGSearchResult = {
  query: string;
  top_k: number;
  backend: string;
  reranker: string;
  results: ProductRAGHit[];
};

export type ReportData = {
  markdown: string;
};

export type ImageUploadResult = {
  saved: string[];
  skipped: string[];
  count: number;
};

export type LLMProvider = "mock" | "openai" | "deepseek" | "gemini" | "openai_compatible";

export type LLMSettings = {
  provider: LLMProvider;
  model: string;
  base_url: string;
  temperature: number;
  configured: boolean;
  api_key_masked?: string | null;
  config_path: string;
};

export type LLMSettingsInput = {
  provider: LLMProvider;
  model: string;
  base_url: string;
  api_key: string;
  temperature: number;
};

export type RAGSettings = {
  backend: "local" | "milvus";
  milvus_uri: string;
  embedding_model: string;
  reranker_model: string;
  reranker_base_url: string;
  reranker_configured: boolean;
  reranker_api_key_masked?: string | null;
  config_path: string;
};

export type RAGSettingsInput = {
  backend: "local" | "milvus";
  milvus_uri: string;
  embedding_model: string;
  reranker_model: string;
  reranker_base_url: string;
  reranker_api_key: string;
};

export type AgentWorkflowResult = {
  engine: string;
  ran_at: string;
  trace: string[];
  dataset: Record<string, unknown>;
  executive_summary: string;
  report_outline: string[];
  evidence_counts: Record<string, number>;
};

export type IntelligenceCenter = {
  generated_at: string;
  dataset: {
    source: string;
    tables: Record<string, number>;
  };
  executive_summary: string[];
  knowledge_graph: {
    summary: string;
    nodes: Array<{ id: string; type: string; label: string; metric?: string | number; risk?: string }>;
    edges: Array<{ source: string; target: string; relation: string; evidence: string }>;
    evidence_chains: Array<{ question: string; chain: string[] }>;
  };
  predictive_agent: {
    summary: string;
    sales_forecast: Array<Record<string, unknown>>;
    review_risk: Array<Record<string, unknown>>;
    stock_risk: Array<Record<string, unknown>>;
    roi_estimation: Array<Record<string, unknown>>;
    top_negative_signal?: Record<string, unknown>;
  };
  automation_flow: {
    summary: string;
    voice_entrypoints: string[];
    workflow: Array<Record<string, unknown>>;
    automation_rules: Array<Record<string, unknown>>;
  };
  decision_agent: {
    summary: string;
    strategy_ranking: Array<Record<string, unknown>>;
    coupon_policy: Array<Record<string, unknown>>;
    guardrails: string[];
  };
  multimodal: {
    summary: string;
    image_issues: ImageInsight[];
  };
};
