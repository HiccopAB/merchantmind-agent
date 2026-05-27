from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from agents.customer_agent import customer_segments
from agents.image_insight_agent import image_analysis
from agents.logistics_agent import delayed_regions
from agents.recommendation_agent import recommendations
from agents.review_analyst_agent import review_analysis
from agents.sales_analyst_agent import product_diagnosis
from data_loader import DataStore


_ACTION_STATUS: dict[str, str] = {}
_ACTION_COPY: dict[str, str] = {}


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _priority_from_risk(risk_level: str) -> str:
    if risk_level == "High":
        return "High"
    if risk_level == "Medium":
        return "Medium"
    return "Low"


def _action(
    action_id: str,
    priority: str,
    title: str,
    reason: str,
    source_agents: list[str],
    evidence: dict[str, Any] | None = None,
) -> dict[str, Any]:
    return {
        "id": action_id,
        "priority": priority,
        "title": title,
        "reason": reason,
        "source_agents": source_agents,
        "source_agent": " + ".join(source_agents),
        "status": _ACTION_STATUS.get(action_id, "Open"),
        "created_at": _now(),
        "generated_copy": _ACTION_COPY.get(action_id),
        "evidence": evidence or {},
    }


def _logistics_actions(store: DataStore) -> list[dict[str, Any]]:
    actions = []
    for row in delayed_regions(store, limit=3):
        if row["delay_rate"] < 0.25:
            continue
        state = row["state"]
        actions.append(
            _action(
                f"logistics-delay-{state.lower()}",
                "High" if row["delay_rate"] >= 0.4 else "Medium",
                f"调整 {state} 地区配送承诺",
                (
                    f"{state} 地区延迟配送率为 {row['delay_rate']:.1%}，"
                    f"共 {row['delayed_orders']}/{row['orders']} 单延迟。"
                ),
                ["Logistics Agent"],
                row,
            )
        )
    return actions


def build_actions(store: DataStore) -> list[dict[str, Any]]:
    actions: list[dict[str, Any]] = []

    for product in product_diagnosis(store, limit=50):
        if product["risk_level"] in {"High", "Medium"}:
            actions.append(
                _action(
                    f"product-{product['id']}-diagnosis",
                    _priority_from_risk(product["risk_level"]),
                    f"优化 {product['product']} 商品页和履约承诺",
                    (
                        f"订单数 {product['orders']}，平均评分 {product['avg_score']}，"
                        f"差评率 {product['negative_review_rate']:.1%}。"
                    ),
                    ["Sales Analyst Agent", "Review Analyst Agent"],
                    product["evidence"],
                )
            )

    reviews = review_analysis(store)
    if reviews["causes"]:
        top_cause = reviews["causes"][0]
        actions.append(
            _action(
                "review-top-cause",
                "High" if top_cause["value"] >= 35 else "Medium",
                f"建立「{top_cause['name']}」差评处理队列",
                f"{top_cause['name']} 占差评 {top_cause['value']}%，涉及 {top_cause['count']} 条低分评价。",
                ["Review Analyst Agent", "Customer Service Agent"],
                top_cause,
            )
        )

    for segment in customer_segments(store):
        if segment["id"] == "sleeping_users" and segment["users"] > 0:
            actions.append(
                _action(
                    "customer-sleeping-recall",
                    "Medium",
                    "为沉睡用户生成召回券活动",
                    f"{segment['segment']} 有 {segment['users']} 人，建议执行：{segment['suggested_action']}。",
                    ["Customer Agent", "Marketing Agent"],
                    segment["evidence"],
                )
            )

    for recommendation in recommendations(store):
        actions.append(
            _action(
                f"recommendation-{recommendation['id']}",
                recommendation["priority"],
                recommendation["type"],
                recommendation["reason"],
                recommendation["source_agent"].split(" + "),
                recommendation["evidence"],
            )
        )

    for image in image_analysis():
        if image["quality_score"] < 70 or image["issues"]:
            actions.append(
                _action(
                    f"image-{image['id']}",
                    "High" if image["quality_score"] < 50 else "Medium",
                    f"优化图片 {image['image']}",
                    f"图片质量分 {image['quality_score']}，问题：{image['issue']}。",
                    ["Image Insight Agent"],
                    image["metrics"],
                )
            )

    actions.extend(_logistics_actions(store))

    deduped: dict[str, dict[str, Any]] = {}
    for item in actions:
        deduped[item["id"]] = item

    priority_rank = {"High": 0, "Medium": 1, "Low": 2}
    return sorted(
        deduped.values(),
        key=lambda item: (priority_rank.get(item["priority"], 3), item["id"]),
    )


def get_actions(store: DataStore) -> list[dict[str, Any]]:
    return build_actions(store)


def set_action_status(store: DataStore, action_id: str, status: str) -> dict[str, Any]:
    actions = build_actions(store)
    if action_id not in {item["id"] for item in actions}:
        raise KeyError(action_id)
    _ACTION_STATUS[action_id] = status
    return next(item for item in build_actions(store) if item["id"] == action_id)


def generate_action_copy(store: DataStore, action_id: str) -> dict[str, Any]:
    actions = build_actions(store)
    action = next((item for item in actions if item["id"] == action_id), None)
    if action is None:
        raise KeyError(action_id)
    copy = (
        f"【{action['title']}】\n"
        f"原因：{action['reason']}\n"
        "建议今天完成责任人确认，明天同步首轮优化结果。"
    )
    _ACTION_COPY[action_id] = copy
    return next(item for item in build_actions(store) if item["id"] == action_id)
