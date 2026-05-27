from __future__ import annotations

from itertools import combinations
from typing import Any

from agents.customer_agent import customer_segments
from agents.sales_analyst_agent import product_diagnosis
from currency import format_source_as_cny
from data_loader import DataStore


def _priority(score: float) -> str:
    if score >= 75:
        return "High"
    if score >= 45:
        return "Medium"
    return "Low"


def _recommendation(
    rec_id: str,
    rec_type: str,
    target: str,
    reason: str,
    source_agent: str,
    score: float,
    evidence: dict[str, Any],
) -> dict[str, Any]:
    return {
        "id": rec_id,
        "type": rec_type,
        "target": target,
        "reason": reason,
        "source_agent": source_agent,
        "priority": _priority(score),
        "score": round(float(score), 2),
        "evidence": evidence,
    }


def _line_items_with_products(store: DataStore):
    items = store.order_items.merge(
        store.products[["product_id", "product_name", "category"]],
        on="product_id",
        how="left",
    )
    items["line_revenue"] = (
        items["quantity"] * items["unit_price"] - items["discount"] + items["freight_value"]
    )
    return items


def _promotion_recommendation(products: list[dict[str, Any]]) -> dict[str, Any]:
    candidates = [
        item
        for item in products
        if item["avg_score"] >= 4.0 and item["negative_review_rate"] <= 0.2
    ] or products
    candidate = max(
        candidates,
        key=lambda item: (
            item["evidence"].get("revenue_value", 0) * 0.4
            + item["orders"] * 5
            + item["avg_score"] * 18
            - item["negative_review_rate"] * 80
        ),
    )
    score = (
        min(candidate["evidence"].get("revenue_value", 0) / 250, 45)
        + candidate["avg_score"] * 8
        + (1 - candidate["negative_review_rate"]) * 25
    )
    return _recommendation(
        "rec-product-promotion",
        "商品推广推荐",
        candidate["product"],
        (
            f"{candidate['product']} 销售额 {candidate['revenue']}，平均评分 {candidate['avg_score']}，"
            f"差评率 {candidate['negative_review_rate']:.1%}，适合继续投放。"
        ),
        "Recommendation Agent",
        score,
        {
            "orders": candidate["orders"],
            "销售额": candidate["revenue"],
            "avg_score": candidate["avg_score"],
            "negative_review_rate": candidate["negative_review_rate"],
        },
    )


def _optimization_recommendation(products: list[dict[str, Any]]) -> dict[str, Any]:
    risky = [item for item in products if item["risk_level"] == "High"] or products
    candidate = max(
        risky,
        key=lambda item: (
            item["negative_review_rate"] * 80
            + max(0, 4.5 - item["avg_score"]) * 20
            + item["orders"] * 2
        ),
    )
    score = (
        candidate["negative_review_rate"] * 55
        + max(0, 5 - candidate["avg_score"]) * 15
        + min(candidate["orders"] * 2, 30)
    )
    return _recommendation(
        "rec-product-optimization",
        "商品优化推荐",
        candidate["product"],
        (
            f"{candidate['product']} 订单数 {candidate['orders']}，平均评分 {candidate['avg_score']}，"
            f"差评率 {candidate['negative_review_rate']:.1%}，建议优先优化商品页、包装和履约承诺。"
        ),
        "Sales Analyst Agent + Review Analyst Agent",
        score,
        {
            "risk_level": candidate["risk_level"],
            "orders": candidate["orders"],
            "negative_review_count": candidate["evidence"].get("negative_review_count"),
            "negative_keywords": candidate["evidence"].get("negative_keywords", []),
        },
    )


def _recall_recommendation(store: DataStore) -> dict[str, Any]:
    segments = customer_segments(store)
    sleeping = next((item for item in segments if item["id"] == "sleeping_users"), None)
    if sleeping is None:
        sleeping = {
            "segment": "沉睡用户",
            "users": 0,
            "suggested_action": "继续积累用户订单数据",
            "evidence": {},
        }
    score = min(sleeping["users"] * 0.8, 80) + 10
    return _recommendation(
        "rec-customer-recall",
        "用户召回推荐",
        sleeping["segment"],
        (
            f"{sleeping['segment']} 当前有 {sleeping['users']} 人，"
            f"建议执行：{sleeping['suggested_action']}。"
        ),
        "Customer Agent + Marketing Agent",
        score,
        sleeping["evidence"],
    )


def _bundle_recommendation(store: DataStore) -> dict[str, Any]:
    items = _line_items_with_products(store)
    pair_counts: dict[tuple[str, str], int] = {}
    pair_revenue: dict[tuple[str, str], float] = {}
    for _, group in items.groupby("order_id"):
        categories = sorted(set(group["category"].dropna().astype(str)))
        for pair in combinations(categories, 2):
            pair_counts[pair] = pair_counts.get(pair, 0) + 1
            pair_revenue[pair] = pair_revenue.get(pair, 0.0) + float(group["line_revenue"].sum())
    if pair_counts:
        pair = max(pair_counts, key=lambda key: (pair_counts[key], pair_revenue[key]))
        score = min(pair_counts[pair] * 8 + pair_revenue[pair] / 500, 85)
        target = f"{pair[0]} + {pair[1]}"
        evidence = {"co_orders": pair_counts[pair], "组合销售额": format_source_as_cny(pair_revenue[pair])}
    else:
        top_categories = (
            items.groupby("category", as_index=False)
            .agg(revenue=("line_revenue", "sum"), orders=("order_id", "nunique"))
            .sort_values("revenue", ascending=False)
            .head(2)
        )
        categories = top_categories["category"].tolist()
        target = " + ".join(categories) if categories else "Top categories"
        score = 45
        evidence = {
            "co_orders": 0,
            "组合销售额": (
                format_source_as_cny(float(top_categories["revenue"].sum()))
                if not top_categories.empty
                else "¥0.00"
            ),
        }
    return _recommendation(
        "rec-bundle-sales",
        "捆绑销售推荐",
        target,
        f"{target} 在订单中存在组合销售机会，可设计满减套装提升客单价。",
        "Recommendation Agent",
        score,
        evidence,
    )


def _content_recommendation(products: list[dict[str, Any]]) -> dict[str, Any]:
    candidate = max(
        products,
        key=lambda item: (
            item["negative_review_rate"] * 50
            + item["evidence"].get("revenue_value", 0) / 300
            + (1 if item["risk_level"] == "High" else 0) * 25
        ),
    )
    score = min(candidate["evidence"].get("revenue_value", 0) / 400, 50) + candidate["negative_review_rate"] * 45
    return _recommendation(
        "rec-content-production",
        "内容生产推荐",
        candidate["product"],
        (
            f"{candidate['product']} 同时具备销售价值和口碑风险，适合生成更清晰的标题、广告语、"
            "短视频/小红书种草方向和主图卖点说明。"
        ),
        "Marketing Agent + Image Insight Agent",
        score,
        {
            "content_directions": ["真实尺寸与材质说明", "使用场景对比", "低分评论 FAQ", "广告短标题"],
            "negative_keywords": candidate["evidence"].get("negative_keywords", []),
            "avg_score": candidate["avg_score"],
        },
    )


def recommendations(store: DataStore) -> list[dict[str, Any]]:
    products = product_diagnosis(store, limit=50)
    if not products:
        return []
    recs = [
        _promotion_recommendation(products),
        _optimization_recommendation(products),
        _recall_recommendation(store),
        _bundle_recommendation(store),
        _content_recommendation(products),
    ]
    return sorted(recs, key=lambda item: item["score"], reverse=True)
