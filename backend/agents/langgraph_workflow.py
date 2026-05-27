from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, TypedDict

from analysis_cache import (
    cached_actions,
    cached_customers,
    cached_dashboard,
    cached_images,
    cached_products,
    cached_recommendations,
    cached_reviews,
)
from data_loader import DataStore
from llm_client import get_llm_client


class MerchantMindState(TypedDict, total=False):
    dataset: dict[str, Any]
    dashboard: dict[str, Any]
    products: list[dict[str, Any]]
    reviews: dict[str, Any]
    customers: list[dict[str, Any]]
    images: list[dict[str, Any]]
    recommendations: list[dict[str, Any]]
    actions: list[dict[str, Any]]
    executive_summary: str
    report_outline: list[str]
    trace: list[str]


def _append_trace(state: MerchantMindState, step: str) -> MerchantMindState:
    trace = list(state.get("trace", []))
    trace.append(step)
    return {**state, "trace": trace}


def _data_cleaner_node(store: DataStore):
    def node(state: MerchantMindState) -> MerchantMindState:
        next_state = _append_trace(state, "Data Cleaner Agent")
        next_state["dataset"] = {
            "source": store.source,
            "loaded_at": store.loaded_at,
            "source_dir": str(store.source_dir),
            "tables": store.row_counts(),
        }
        return next_state

    return node


def _sales_node(store: DataStore):
    def node(state: MerchantMindState) -> MerchantMindState:
        next_state = _append_trace(state, "Sales Analyst Agent")
        next_state["dashboard"] = cached_dashboard(store)
        next_state["products"] = cached_products(store)
        return next_state

    return node


def _review_node(store: DataStore):
    def node(state: MerchantMindState) -> MerchantMindState:
        next_state = _append_trace(state, "Review Analyst Agent")
        next_state["reviews"] = cached_reviews(store)
        return next_state

    return node


def _customer_node(store: DataStore):
    def node(state: MerchantMindState) -> MerchantMindState:
        next_state = _append_trace(state, "Customer Agent")
        next_state["customers"] = cached_customers(store)
        return next_state

    return node


def _image_node(store: DataStore):
    def node(state: MerchantMindState) -> MerchantMindState:
        next_state = _append_trace(state, "Image Insight Agent")
        next_state["images"] = cached_images()
        return next_state

    return node


def _recommendation_node(store: DataStore):
    def node(state: MerchantMindState) -> MerchantMindState:
        next_state = _append_trace(state, "Recommendation Agent")
        next_state["recommendations"] = cached_recommendations(store)
        return next_state

    return node


def _decision_node(store: DataStore):
    def node(state: MerchantMindState) -> MerchantMindState:
        next_state = _append_trace(state, "Decision Agent")
        next_state["actions"] = cached_actions(store)
        return next_state

    return node


def _report_node(store: DataStore):
    def node(state: MerchantMindState) -> MerchantMindState:
        next_state = _append_trace(state, "Report Agent")
        dashboard = next_state.get("dashboard", {})
        products = next_state.get("products", [])
        reviews = next_state.get("reviews", {})
        actions = next_state.get("actions", [])
        top_product = products[0]["product"] if products else "暂无商品"
        top_cause = reviews.get("causes", [{}])[0].get("name", "暂无差评原因") if reviews else "暂无差评原因"
        summary = get_llm_client().generate(
            "请用中文生成 3 句话经营摘要。",
            {
                "dataset": next_state.get("dataset"),
                "dashboard": dashboard,
                "top_product": top_product,
                "top_review_cause": top_cause,
                "action_count": len(actions),
            },
        )
        next_state["executive_summary"] = summary
        next_state["report_outline"] = [
            "本周经营摘要",
            "核心指标",
            "商品诊断",
            "差评归因",
            "用户分层",
            "推荐策略",
            "图片问题",
            "下周行动计划",
        ]
        return next_state

    return node


def _run_fallback_graph(store: DataStore) -> MerchantMindState:
    state: MerchantMindState = {"trace": []}
    for node_factory in [
        _data_cleaner_node,
        _sales_node,
        _review_node,
        _customer_node,
        _image_node,
        _recommendation_node,
        _decision_node,
        _report_node,
    ]:
        state = node_factory(store)(state)
    return state


def run_merchantmind_graph(store: DataStore) -> dict[str, Any]:
    used_langgraph = False
    try:
        from langgraph.graph import END, StateGraph

        workflow = StateGraph(MerchantMindState)
        workflow.add_node("data_cleaner", _data_cleaner_node(store))
        workflow.add_node("sales", _sales_node(store))
        workflow.add_node("review", _review_node(store))
        workflow.add_node("customer", _customer_node(store))
        workflow.add_node("image", _image_node(store))
        workflow.add_node("recommendation", _recommendation_node(store))
        workflow.add_node("decision", _decision_node(store))
        workflow.add_node("report", _report_node(store))

        workflow.set_entry_point("data_cleaner")
        workflow.add_edge("data_cleaner", "sales")
        workflow.add_edge("sales", "review")
        workflow.add_edge("review", "customer")
        workflow.add_edge("customer", "image")
        workflow.add_edge("image", "recommendation")
        workflow.add_edge("recommendation", "decision")
        workflow.add_edge("decision", "report")
        workflow.add_edge("report", END)

        state = workflow.compile().invoke({"trace": []})
        used_langgraph = True
    except ImportError:
        state = _run_fallback_graph(store)

    return {
        "engine": "langgraph" if used_langgraph else "sequential_fallback",
        "ran_at": datetime.now(timezone.utc).isoformat(),
        "trace": state.get("trace", []),
        "dataset": state.get("dataset", {}),
        "executive_summary": state.get("executive_summary", ""),
        "report_outline": state.get("report_outline", []),
        "evidence_counts": {
            "products": len(state.get("products", [])),
            "review_causes": len(state.get("reviews", {}).get("causes", [])),
            "customer_segments": len(state.get("customers", [])),
            "images": len(state.get("images", [])),
            "recommendations": len(state.get("recommendations", [])),
            "actions": len(state.get("actions", [])),
        },
    }


def langgraph_status() -> dict[str, Any]:
    try:
        import langgraph

        version = getattr(langgraph, "__version__", "installed")
        return {"installed": True, "version": version, "workflow": "MerchantMindStateGraph"}
    except ImportError:
        return {
            "installed": False,
            "version": None,
            "workflow": "sequential_fallback",
            "install_command": "pip install langgraph langchain-core",
        }
