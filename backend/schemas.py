from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel


class HealthResponse(BaseModel):
    status: str
    demo_loaded: bool
    source: str
    tables: dict[str, int]


class DemoLoadResponse(BaseModel):
    status: str
    message: str
    source: str = "demo"
    tables: dict[str, int]


class DatasetLoadResponse(BaseModel):
    status: str
    message: str
    requested_source: Literal["auto", "olist", "demo"]
    source: Literal["olist", "demo"]
    fallback_used: bool
    missing_olist_files: list[str]
    tables: dict[str, int]


class DatasetStatusResponse(BaseModel):
    source: Literal["olist", "demo"]
    requested_source: str
    source_dir: str
    loaded_at: str
    tables: dict[str, int]
    olist_available: bool
    missing_olist_files: list[str]
    fallback_used: bool


class RiskProduct(BaseModel):
    product_id: str
    product_name: str
    category: str
    revenue: float
    units_sold: int
    average_review_score: float
    negative_review_rate: float
    stock_qty: int
    risk_score: float


class PendingAction(BaseModel):
    id: str
    priority: Literal["high", "medium", "low"]
    title: str
    source: str
    reason: str


class DashboardResponse(BaseModel):
    total_revenue: float
    total_orders: int
    average_order_value: float
    average_review_score: float
    negative_review_rate: float
    delayed_delivery_rate: float
    high_risk_products: list[RiskProduct]
    pending_actions: list[PendingAction]


class ProductDiagnosisItem(BaseModel):
    id: str
    category: str
    product: str
    revenue: str
    orders: int
    avg_score: float
    negative_review_rate: float
    risk_level: Literal["High", "Medium", "Low"]
    suggested_action: str
    evidence: dict[str, Any]


class ReviewCause(BaseModel):
    name: str
    key: str
    value: float
    count: int
    evidence: dict[str, Any]


class TypicalReview(BaseModel):
    id: str
    product: str
    score: int
    cause: str
    comment: str
    evidence: dict[str, Any]


class ReviewAnalysisResponse(BaseModel):
    causes: list[ReviewCause]
    keywords: list[str]
    keyword_evidence: list[dict[str, Any]] = []
    typical_reviews: list[TypicalReview]
    attribution: list[str]
    reply_template: str
    evidence: dict[str, Any]


class CustomerSegmentItem(BaseModel):
    id: str
    segment: str
    users: int
    definition: str
    suggested_action: str
    evidence: dict[str, Any]


class SearchRequest(BaseModel):
    query: str


class SearchEvidence(BaseModel):
    metric: str
    value: str
    insight: str


class SearchResponse(BaseModel):
    query: str
    intent: str
    answer: str
    evidence: list[SearchEvidence]
    suggested_actions: list[str]


class VoiceQueryRequest(BaseModel):
    query: str


class VoiceQueryResponse(BaseModel):
    query: str
    intent: str
    answer: str
    evidence: list[SearchEvidence]
    suggested_actions: list[str]
    system_prompt: str
    rag_context: list[dict[str, Any]] = []


class ProductRAGSearchRequest(BaseModel):
    query: str
    top_k: int = 5


class ProductRAGSearchResponse(BaseModel):
    query: str
    top_k: int
    backend: str
    reranker: str
    results: list[dict[str, Any]]


class ProductRAGStatusResponse(BaseModel):
    dataset_source: str
    dataset_loaded_at: str
    documents: int
    vector_backend: str
    milvus_collection: str | None = None
    embedding: str
    reranker: str
    reranker_configured: bool
    error: str | None = None


class RecommendationItem(BaseModel):
    id: str
    type: str
    target: str
    reason: str
    source_agent: str
    priority: Literal["High", "Medium", "Low"]
    score: float
    evidence: dict[str, Any]


class ImageInsightItem(BaseModel):
    id: str
    image: str
    image_url: str | None = None
    product: str
    quality_score: float
    issue: str
    issues: list[str]
    suggested_action: str
    suggestion: str
    metrics: dict[str, Any]
    source: str


class ImageUploadResponse(BaseModel):
    saved: list[str]
    skipped: list[str]
    count: int


class ActionItem(BaseModel):
    id: str
    priority: Literal["High", "Medium", "Low"]
    title: str
    reason: str
    source_agents: list[str]
    source_agent: str
    status: Literal["Open", "Accepted", "Ignored", "Draft"]
    created_at: str
    generated_copy: str | None = None
    evidence: dict[str, Any]


class ReportResponse(BaseModel):
    markdown: str


class LLMSettingsResponse(BaseModel):
    provider: str
    model: str
    base_url: str
    temperature: float
    configured: bool
    api_key_masked: str | None = None
    config_path: str


class LLMSettingsRequest(BaseModel):
    provider: Literal["mock", "openai", "deepseek", "gemini", "openai_compatible"] = "mock"
    model: str = "mock-merchantmind"
    base_url: str = ""
    api_key: str = ""
    temperature: float = 0.2


class RAGSettingsResponse(BaseModel):
    backend: Literal["local", "milvus"]
    milvus_uri: str
    embedding_model: str
    reranker_model: str
    reranker_base_url: str
    reranker_configured: bool
    reranker_api_key_masked: str | None = None
    config_path: str


class RAGSettingsRequest(BaseModel):
    backend: Literal["local", "milvus"] = "local"
    milvus_uri: str = ""
    embedding_model: str = "local-hash-embedding-384"
    reranker_model: str = "bge-reranker-v2-m3"
    reranker_base_url: str = ""
    reranker_api_key: str = ""


class AgentWorkflowResponse(BaseModel):
    engine: str
    ran_at: str
    trace: list[str]
    dataset: dict[str, Any]
    executive_summary: str
    report_outline: list[str]
    evidence_counts: dict[str, int]
