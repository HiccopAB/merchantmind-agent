from __future__ import annotations

from pathlib import Path
from typing import Literal

from fastapi import FastAPI, File, HTTPException, Query, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from agents.decision_agent import generate_action_copy, set_action_status
from agents.image_insight_agent import save_uploaded_images
from agents.intelligence_agent import intelligence_center
from agents.langgraph_workflow import langgraph_status, run_merchantmind_graph
from agents.search_agent import search_business
from agents.voice_agent import voice_business_query
from analysis_cache import (
    cache_status,
    cached_actions,
    cached_customers,
    cached_dashboard,
    cached_images,
    cached_products,
    cached_recommendations,
    cached_report,
    cached_reviews,
    clear_analysis_cache,
    clear_cached_items,
    warm_analysis_cache,
)
from data_loader import dataset_status, get_data, reload_dataset, reload_demo_data
from llm_settings import get_llm_settings, save_llm_settings
from llm_guardrails import scan_text, security_policy
from rag.product_rag import product_rag_status, rebuild_product_rag, search_product_rag
from rag_settings import get_rag_settings, save_rag_settings
from schemas import (
    ActionItem,
    AgentWorkflowResponse,
    CustomerSegmentItem,
    DashboardResponse,
    DatasetLoadResponse,
    DatasetStatusResponse,
    DemoLoadResponse,
    HealthResponse,
    ImageInsightItem,
    ImageUploadResponse,
    LLMSettingsRequest,
    LLMSettingsResponse,
    ProductDiagnosisItem,
    ProductRAGSearchRequest,
    ProductRAGSearchResponse,
    ProductRAGStatusResponse,
    RAGSettingsRequest,
    RAGSettingsResponse,
    RecommendationItem,
    ReportResponse,
    ReviewAnalysisResponse,
    SearchRequest,
    SearchResponse,
    VoiceQueryRequest,
    VoiceQueryResponse,
)


app = FastAPI(title="MerchantMind Agent API", version="0.2.0")

BASE_DIR = Path(__file__).resolve().parent
DEMO_IMAGE_DIR = BASE_DIR / "data" / "demo" / "images"
UPLOAD_IMAGE_DIR = BASE_DIR / "data" / "uploads" / "images"
DEMO_IMAGE_DIR.mkdir(parents=True, exist_ok=True)
UPLOAD_IMAGE_DIR.mkdir(parents=True, exist_ok=True)

app.mount("/static/demo-images", StaticFiles(directory=DEMO_IMAGE_DIR), name="demo_images")
app.mount("/static/upload-images", StaticFiles(directory=UPLOAD_IMAGE_DIR), name="upload_images")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://localhost:3010",
        "http://127.0.0.1:3010",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def preload_current_dataset() -> None:
    store = get_data()
    timings = warm_analysis_cache(store)
    print(f"MerchantMind cache warmed for {store.source}: {timings}")


def _dataset_message(requested_source: str, actual_source: str, missing_files: list[str]) -> str:
    if actual_source == "olist":
        return "Olist CSV data loaded."
    if requested_source == "olist" and missing_files:
        return "Olist CSV files are missing; demo fallback data loaded."
    if requested_source == "auto" and missing_files:
        return "Olist CSV files not found; demo fallback data loaded."
    return "Demo CSV data loaded."


@app.get("/health", response_model=HealthResponse)
def health() -> HealthResponse:
    store = get_data()
    return HealthResponse(status="ok", demo_loaded=store.source == "demo", source=store.source, tables=store.row_counts())


@app.post("/api/demo/load", response_model=DemoLoadResponse)
def load_demo() -> DemoLoadResponse:
    store = reload_demo_data()
    clear_analysis_cache()
    warm_analysis_cache(store)
    return DemoLoadResponse(
        status="ok",
        message="Demo CSV data loaded.",
        source=store.source,
        tables=store.row_counts(),
    )


@app.post("/api/dataset/load", response_model=DatasetLoadResponse)
def load_dataset_endpoint(
    source: Literal["auto", "olist", "demo"] = Query("auto"),
) -> DatasetLoadResponse:
    store = reload_dataset(source)
    clear_analysis_cache()
    warm_analysis_cache(store)
    missing = list(store.missing_olist_files)
    return DatasetLoadResponse(
        status="ok",
        message=_dataset_message(source, store.source, missing),
        requested_source=source,
        source=store.source,
        fallback_used=store.source == "demo" and source in {"auto", "olist"} and bool(missing),
        missing_olist_files=missing,
        tables=store.row_counts(),
    )


@app.get("/api/dataset/status", response_model=DatasetStatusResponse)
def dataset_status_endpoint() -> DatasetStatusResponse:
    return DatasetStatusResponse(**dataset_status())


@app.get("/api/cache/status")
def cache_status_endpoint() -> dict[str, object]:
    return cache_status(get_data())


@app.get("/api/settings/llm", response_model=LLMSettingsResponse)
def llm_settings_endpoint() -> LLMSettingsResponse:
    return LLMSettingsResponse(**get_llm_settings(include_secret=False))


@app.post("/api/settings/llm", response_model=LLMSettingsResponse)
def save_llm_settings_endpoint(request: LLMSettingsRequest) -> LLMSettingsResponse:
    return LLMSettingsResponse(**save_llm_settings(request.model_dump()))


@app.get("/api/settings/rag", response_model=RAGSettingsResponse)
def rag_settings_endpoint() -> RAGSettingsResponse:
    return RAGSettingsResponse(**get_rag_settings(include_secret=False))


@app.post("/api/settings/rag", response_model=RAGSettingsResponse)
def save_rag_settings_endpoint(request: RAGSettingsRequest) -> RAGSettingsResponse:
    return RAGSettingsResponse(**save_rag_settings(request.model_dump()))


@app.get("/api/agent/workflow/status")
def agent_workflow_status() -> dict[str, object]:
    return langgraph_status()


@app.get("/api/security/policy")
def security_policy_endpoint() -> dict[str, object]:
    return security_policy()


@app.post("/api/security/scan")
def security_scan_endpoint(request: dict[str, str]) -> dict[str, object]:
    return scan_text(request.get("text", ""), surface=request.get("surface", "user_input"))


@app.post("/api/agent/workflow/run", response_model=AgentWorkflowResponse)
def agent_workflow_run() -> AgentWorkflowResponse:
    return AgentWorkflowResponse(**run_merchantmind_graph(get_data()))


@app.get("/api/dashboard", response_model=DashboardResponse)
def dashboard() -> DashboardResponse:
    return DashboardResponse(**cached_dashboard(get_data()))


@app.get("/api/products/diagnosis", response_model=list[ProductDiagnosisItem])
def products_diagnosis() -> list[ProductDiagnosisItem]:
    return [ProductDiagnosisItem(**item) for item in cached_products(get_data())]


@app.get("/api/reviews/analysis", response_model=ReviewAnalysisResponse)
def reviews_analysis() -> ReviewAnalysisResponse:
    return ReviewAnalysisResponse(**cached_reviews(get_data()))


@app.get("/api/customers/segments", response_model=list[CustomerSegmentItem])
def customers_segments() -> list[CustomerSegmentItem]:
    return [CustomerSegmentItem(**item) for item in cached_customers(get_data())]


@app.post("/api/search", response_model=SearchResponse)
def search(request: SearchRequest) -> SearchResponse:
    return SearchResponse(**search_business(get_data(), request.query))


@app.post("/api/voice/query", response_model=VoiceQueryResponse)
def voice_query(request: VoiceQueryRequest) -> VoiceQueryResponse:
    return VoiceQueryResponse(**voice_business_query(get_data(), request.query))


@app.get("/api/rag/products/status", response_model=ProductRAGStatusResponse)
def product_rag_status_endpoint() -> ProductRAGStatusResponse:
    return ProductRAGStatusResponse(**product_rag_status(get_data()))


@app.post("/api/rag/products/rebuild", response_model=ProductRAGStatusResponse)
def product_rag_rebuild_endpoint() -> ProductRAGStatusResponse:
    return ProductRAGStatusResponse(**rebuild_product_rag(get_data()))


@app.post("/api/rag/products/search", response_model=ProductRAGSearchResponse)
def product_rag_search_endpoint(request: ProductRAGSearchRequest) -> ProductRAGSearchResponse:
    return ProductRAGSearchResponse(**search_product_rag(get_data(), request.query, request.top_k))


@app.get("/api/recommendations", response_model=list[RecommendationItem])
def recommendation_center() -> list[RecommendationItem]:
    return [RecommendationItem(**item) for item in cached_recommendations(get_data())]


@app.get("/api/intelligence/center")
def intelligence_center_endpoint() -> dict[str, object]:
    return intelligence_center(get_data())


@app.post("/api/upload/images", response_model=ImageUploadResponse)
async def upload_images(files: list[UploadFile] = File(...)) -> ImageUploadResponse:
    result = await save_uploaded_images(files)
    clear_cached_items("images", "actions", "report", store=get_data())
    warm_analysis_cache(get_data())
    return ImageUploadResponse(**result)


@app.get("/api/images/analysis", response_model=list[ImageInsightItem])
def images_analysis() -> list[ImageInsightItem]:
    return [ImageInsightItem(**item) for item in cached_images()]


@app.get("/api/actions", response_model=list[ActionItem])
def action_center() -> list[ActionItem]:
    return [ActionItem(**item) for item in cached_actions(get_data())]


@app.post("/api/actions/{action_id}/accept", response_model=ActionItem)
def accept_action(action_id: str) -> ActionItem:
    try:
        item = set_action_status(get_data(), action_id, "Accepted")
        clear_cached_items("actions", "report", store=get_data())
        return ActionItem(**item)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Action not found") from exc


@app.post("/api/actions/{action_id}/ignore", response_model=ActionItem)
def ignore_action(action_id: str) -> ActionItem:
    try:
        item = set_action_status(get_data(), action_id, "Ignored")
        clear_cached_items("actions", "report", store=get_data())
        return ActionItem(**item)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Action not found") from exc


@app.post("/api/actions/{action_id}/generate-copy", response_model=ActionItem)
def action_copy(action_id: str) -> ActionItem:
    try:
        item = generate_action_copy(get_data(), action_id)
        clear_cached_items("actions", "report", store=get_data())
        return ActionItem(**item)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Action not found") from exc


@app.post("/api/report/generate", response_model=ReportResponse)
def report_generate() -> ReportResponse:
    return ReportResponse(**cached_report(get_data()))
