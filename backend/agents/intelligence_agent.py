from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

import pandas as pd

from agents.customer_agent import customer_segments
from agents.decision_agent import get_actions
from agents.image_insight_agent import image_analysis
from agents.recommendation_agent import recommendations
from agents.review_analyst_agent import review_analysis
from agents.sales_analyst_agent import product_diagnosis
from currency import format_cny, format_source_as_cny
from data_loader import DataStore


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _line_items(store: DataStore) -> pd.DataFrame:
    items = store.order_items.merge(
        store.products[["product_id", "product_name", "category"]],
        on="product_id",
        how="left",
    )
    items["quantity"] = pd.to_numeric(items.get("quantity", 1), errors="coerce").fillna(1)
    items["unit_price"] = pd.to_numeric(items.get("unit_price", 0), errors="coerce").fillna(0)
    items["discount"] = pd.to_numeric(items.get("discount", 0), errors="coerce").fillna(0)
    items["line_revenue"] = (items["quantity"] * items["unit_price"] - items["discount"]).clip(lower=0)
    return items


def _category_timeseries(store: DataStore) -> pd.DataFrame:
    orders = store.orders[["order_id", "order_date"]].copy()
    orders["order_date"] = pd.to_datetime(orders["order_date"], errors="coerce")
    items = _line_items(store).merge(orders, on="order_id", how="left")
    items = items.dropna(subset=["order_date"])
    if items.empty:
        return pd.DataFrame(columns=["category", "period", "revenue", "orders"])
    items["period"] = items["order_date"].dt.to_period("M").astype(str)
    return (
        items.groupby(["category", "period"], as_index=False)
        .agg(revenue=("line_revenue", "sum"), orders=("order_id", "nunique"))
        .sort_values(["category", "period"])
    )


def _knowledge_graph(store: DataStore, products: list[dict[str, Any]], reviews: dict[str, Any]) -> dict[str, Any]:
    top_products = products[:8]
    causes = reviews.get("causes", [])[:5]
    segments = customer_segments(store)
    recs = recommendations(store)[:5]

    nodes: list[dict[str, Any]] = []
    edges: list[dict[str, Any]] = []

    for product in top_products:
        product_id = product.get("evidence", {}).get("product_id") or product["id"]
        nodes.append(
            {
                "id": f"product:{product_id}",
                "type": "product",
                "label": product["product"],
                "metric": product["revenue"],
                "risk": product["risk_level"],
            }
        )
        nodes.append({"id": f"category:{product['category']}", "type": "category", "label": product["category"]})
        edges.append(
            {
                "source": f"product:{product_id}",
                "target": f"category:{product['category']}",
                "relation": "belongs_to",
                "evidence": f"订单 {product['orders']} 单，评分 {product['avg_score']}，差评率 {product['negative_review_rate']:.1%}",
            }
        )
        if product["risk_level"] in {"High", "Medium"}:
            edges.append(
                {
                    "source": f"product:{product_id}",
                    "target": "risk:product_quality",
                    "relation": "risk_signal",
                    "evidence": product["suggested_action"],
                }
            )

    for cause in causes:
        nodes.append({"id": f"review:{cause['key']}", "type": "review_cause", "label": cause["name"], "metric": f"{cause['value']}%"})
        edges.append(
            {
                "source": f"review:{cause['key']}",
                "target": "risk:customer_experience",
                "relation": "drives",
                "evidence": f"{cause['count']} 条低分评价命中该归因",
            }
        )

    for segment in segments:
        nodes.append({"id": f"segment:{segment['id']}", "type": "customer_segment", "label": segment["segment"], "metric": segment["users"]})

    for rec in recs:
        nodes.append({"id": f"strategy:{rec['id']}", "type": "strategy", "label": rec["type"], "metric": rec["priority"]})
        edges.append(
            {
                "source": f"strategy:{rec['id']}",
                "target": "outcome:growth",
                "relation": "optimizes",
                "evidence": rec["reason"],
            }
        )

    return {
        "summary": "将商品、评价、广告与用户分群抽象为可检索的经营实体，形成从风险信号到行动策略的证据链。",
        "nodes": nodes[:30],
        "edges": edges[:40],
        "evidence_chains": [
            {
                "question": "为什么某些商品需要优先优化？",
                "chain": ["商品销量/销售额", "评分与差评率", "评价关键词", "图片质量", "行动建议"],
            },
            {
                "question": "哪些策略适合转化为行动任务？",
                "chain": ["推荐分", "利润/库存约束", "用户分群", "执行优先级", "任务状态"],
            },
        ],
    }


def _predictive_agent(store: DataStore, products: list[dict[str, Any]], reviews: dict[str, Any]) -> dict[str, Any]:
    series = _category_timeseries(store)
    forecasts: list[dict[str, Any]] = []
    if not series.empty:
        for category, group in series.groupby("category"):
            group = group.sort_values("period").tail(4)
            if group.empty:
                continue
            revenues = group["revenue"].astype(float).tolist()
            last = revenues[-1]
            prev = revenues[-2] if len(revenues) > 1 else last
            trend = (last - prev) / prev if prev else 0.0
            forecast = max(0.0, last * (1 + trend * 0.6))
            forecasts.append(
                {
                    "category": str(category),
                    "last_period_revenue": format_source_as_cny(last),
                    "next_period_forecast": format_source_as_cny(forecast),
                    "trend": round(trend, 4),
                    "confidence": "High" if len(revenues) >= 4 else "Medium",
                }
            )
    forecasts = sorted(forecasts, key=lambda item: item["next_period_forecast"], reverse=True)[:6]

    risk_products = [
        {
            "product": item["product"],
            "risk_score": round(item["negative_review_rate"] * 55 + max(0, 4.2 - item["avg_score"]) * 18 + min(item["orders"] / 50, 12), 2),
            "signal": f"评分 {item['avg_score']}，差评率 {item['negative_review_rate']:.1%}，订单 {item['orders']} 单",
        }
        for item in products
        if item["risk_level"] in {"High", "Medium"}
    ][:6]

    stock_risks = [
        {
            "product": item["product"],
            "risk": "High" if item.get("evidence", {}).get("stock_qty", 999) <= item.get("evidence", {}).get("reorder_point", 0) else "Medium",
            "stock_qty": item.get("evidence", {}).get("stock_qty"),
            "reorder_point": item.get("evidence", {}).get("reorder_point"),
        }
        for item in products
        if item.get("evidence", {}).get("stock_qty", 999) <= item.get("evidence", {}).get("reorder_point", 0) + 10
    ][:6]

    top_cause = reviews.get("causes", [{}])[0] if reviews.get("causes") else {}
    roi_signals = [
        {
            "target": item["product"],
            "estimated_roi": round(max(0.8, item["avg_score"] * 0.45 + (1 - item["negative_review_rate"]) * 1.1), 2),
            "budget_signal": "Scale" if item["avg_score"] >= 4.2 and item["negative_review_rate"] <= 0.12 else "Hold",
        }
        for item in products[:8]
    ]

    return {
        "summary": "融合订单时序、评价情绪、库存与投放信号，输出销量预测、差评预警、缺货风险和 ROI 评估。",
        "sales_forecast": forecasts,
        "review_risk": risk_products,
        "stock_risk": stock_risks,
        "roi_estimation": roi_signals,
        "top_negative_signal": top_cause,
    }


def _automation_flow(store: DataStore) -> dict[str, Any]:
    actions = get_actions(store)[:8]
    flow = []
    for index, action in enumerate(actions, start=1):
        flow.append(
            {
                "step": index,
                "action_id": action["id"],
                "title": action["title"],
                "priority": action["priority"],
                "source_agents": action["source_agents"],
                "status": action["status"],
                "owner": "运营负责人" if action["priority"] == "High" else "品类运营",
                "sla": "24h" if action["priority"] == "High" else "72h",
                "next_tool": "Generate Copy" if "Review" in action["source_agent"] or "Marketing" in action["source_agent"] else "Accept / Assign",
            }
        )
    return {
        "summary": "把 Agent 结论转成可执行任务流，覆盖语音查询、策略生成、行动拆解、任务派发和状态追踪。",
        "voice_entrypoints": ["经营总览", "高风险商品", "差评原因", "下周推广", "今日优先任务"],
        "workflow": flow,
        "automation_rules": [
            {"trigger": "高销量低评分", "route": "商品优化任务", "target": "商品页、主图、履约承诺"},
            {"trigger": "差评原因占比上升", "route": "客服与详情页任务", "target": "回复模板、FAQ、差评复盘"},
            {"trigger": "沉睡用户规模上升", "route": "召回任务", "target": "优惠券、短信/私域文案"},
        ],
    }


def _decision_optimizer(store: DataStore, products: list[dict[str, Any]]) -> dict[str, Any]:
    recs = recommendations(store)
    decisions = []
    for rec in recs:
        evidence = rec.get("evidence", {})
        conversion = min(0.35, 0.05 + float(rec.get("score", 0)) / 400)
        profit = float(evidence.get("revenue_value", 0) or 0) * 0.18
        inventory_penalty = 0.0
        if evidence.get("stock_qty") is not None and evidence.get("reorder_point") is not None:
            inventory_penalty = 0.15 if evidence["stock_qty"] <= evidence["reorder_point"] else 0.0
        feedback_penalty = 0.18 if float(evidence.get("negative_review_rate", 0) or 0) > 0.2 else 0.0
        policy_score = rec["score"] * 0.45 + conversion * 100 + min(profit / 1000, 25) - inventory_penalty * 100 - feedback_penalty * 100
        decisions.append(
            {
                "strategy": rec["type"],
                "target": rec["target"],
                "policy_score": round(policy_score, 2),
                "recommendation": "Scale" if policy_score >= 70 else "Test" if policy_score >= 45 else "Hold",
                "basis": ["转化率信号", "利润空间", "库存约束", "用户反馈"],
                "reason": rec["reason"],
            }
        )

    coupon_candidates = [
        {
            "segment": item["segment"],
            "policy": "召回券" if item["id"] == "sleeping_users" else "会员券" if item["id"] == "high_value_users" else "阶梯满减",
            "expected_effect": "提升复购" if item["id"] == "sleeping_users" else "提升客单价",
            "users": item["users"],
        }
        for item in customer_segments(store)
    ]

    return {
        "summary": "Decision Agent 基于转化率、利润、库存和用户反馈，对推荐、优惠券与广告投放进行策略排序。",
        "strategy_ranking": sorted(decisions, key=lambda item: item["policy_score"], reverse=True),
        "coupon_policy": coupon_candidates,
        "guardrails": ["低库存不放大投放", "高差评商品不进入主推池", "低评分商品先优化再扩量", "高价值用户优先新品权益"],
    }


def intelligence_center(store: DataStore) -> dict[str, Any]:
    products = product_diagnosis(store, limit=50)
    reviews = review_analysis(store)
    images = image_analysis()
    return {
        "generated_at": _now(),
        "dataset": {"source": store.source, "tables": store.row_counts()},
        "executive_summary": [
            "经营知识图谱与 Agentic RAG 已连接商品、评价、广告和用户分群证据。",
            "预测型 Agent 已输出销量、差评、库存和 ROI 四类前瞻风险。",
            "自动化任务流把语音查询和 Agent 建议转化为可跟踪行动。",
            "Decision Agent 对推荐、优惠券和广告投放策略进行约束排序。",
        ],
        "knowledge_graph": _knowledge_graph(store, products, reviews),
        "predictive_agent": _predictive_agent(store, products, reviews),
        "automation_flow": _automation_flow(store),
        "decision_agent": _decision_optimizer(store, products),
        "multimodal": {
            "summary": "商品图诊断用于识别低质主图、重复图和图文不一致风险，减少转化损失和差评风险。",
            "image_issues": images[:8],
        },
    }

