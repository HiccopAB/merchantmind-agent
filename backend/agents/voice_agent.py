from __future__ import annotations

from typing import Any

from analysis_cache import (
    cached_actions,
    cached_customers,
    cached_dashboard,
    cached_products,
    cached_recommendations,
    cached_reviews,
)
from currency import format_cny
from data_loader import DataStore
from llm_client import get_llm_client
from llm_guardrails import guard_user_query, safety_voice_response
from rag.product_rag import search_product_rag


VOICE_SYSTEM_PROMPT = """
你是 MerchantMind Agent 的语音经营助手，不是闲聊机器人。
回答必须基于后端已经计算出的结构化经营证据，以及商品 RAG 知识库检索到的商品证据。
不要编造订单、金额、评分、差评原因、商品名称或建议。
回答风格适合语音播报：先给结论，再给 2-3 条证据，最后给下一步动作。
如果问题超出经营分析范围，请提醒用户回到销售、商品、差评、用户、图片、推荐和行动任务。
"""


def _detect_voice_intent(query: str) -> str:
    normalized = query.strip().lower()
    if any(word in normalized for word in ["高风险", "风险商品", "评分低", "差评高", "销量高但评分低", "商品"]):
        return "product_risk"
    if any(word in normalized for word in ["差评", "评价", "投诉", "原因"]):
        return "review_causes"
    if any(word in normalized for word in ["推广", "投放", "下周", "推荐卖", "适合卖"]):
        return "promotion"
    if any(word in normalized for word in ["用户", "会员", "复购", "沉睡", "召回"]):
        return "customers"
    if any(word in normalized for word in ["行动", "任务", "该做什么", "做什么", "优先做", "最优先"]):
        return "actions"
    return "summary"


def _evidence(metric: str, value: str, insight: str) -> dict[str, str]:
    return {"metric": metric, "value": value, "insight": insight}


def _rag_evidence(store: DataStore, query: str) -> list[dict[str, str]]:
    rag = search_product_rag(store, query, top_k=3)
    evidence: list[dict[str, str]] = []
    for item in rag["results"]:
        metadata = item.get("metadata", {})
        product = str(metadata.get("product") or "未知商品")
        value = (
            f"{metadata.get('revenue', '-')}"
            f" / {metadata.get('orders', 0)} 单"
            f" / {metadata.get('avg_score', 0)} 分"
        )
        insight = (
            f"类目：{metadata.get('category', '-')}; "
            f"差评率：{float(metadata.get('negative_review_rate', 0)):.1%}; "
            f"检索分：{item.get('rerank_score', item.get('score', 0))}"
        )
        evidence.append(_evidence(product, value, insight))
    return evidence


def _summary(store: DataStore, query: str) -> dict[str, Any]:
    dashboard = cached_dashboard(store)
    reviews = cached_reviews(store)
    products = cached_products(store)
    top_product = products[0] if products else None
    top_cause = reviews["causes"][0] if reviews.get("causes") else None
    evidence = [
        _evidence("总销售额", format_cny(dashboard["total_revenue"]), "来自订单明细聚合。"),
        _evidence("订单数", f"{dashboard['total_orders']:,}", "来自有效订单统计。"),
        _evidence("平均评分", str(dashboard["average_review_score"]), "来自评价表 review_score 均值。"),
    ]
    if top_product:
        evidence.append(_evidence("销售最高商品", top_product["product"], f"销售额 {top_product['revenue']}。"))
    if top_cause:
        evidence.append(_evidence("主要差评原因", top_cause["name"], f"占差评 {top_cause['value']}%。"))
    evidence.extend(_rag_evidence(store, query))
    return {
        "answer": (
            f"当前经营概况是：总销售额 {format_cny(dashboard['total_revenue'])}，"
            f"订单数 {dashboard['total_orders']:,}，平均评分 {dashboard['average_review_score']}。"
            f"差评率为 {dashboard['negative_review_rate']:.1%}，配送延迟率为 {dashboard['delayed_delivery_rate']:.1%}。"
        ),
        "evidence": evidence,
        "suggested_actions": ["先查看高风险商品", "复盘主要差评原因", "把高优先级任务加入行动中心"],
    }


def _product_risk(store: DataStore, query: str) -> dict[str, Any]:
    products = cached_products(store)
    risky = [item for item in products if item["risk_level"] in {"High", "Medium"}][:5]
    rag_evidence = _rag_evidence(store, query)
    if not risky and not rag_evidence:
        return {
            "answer": "当前没有明显高风险商品，可以继续观察评分和差评率变化。",
            "evidence": [],
            "suggested_actions": ["保持监控高销量商品评分", "继续积累评价数据"],
        }
    leader = risky[0] if risky else None
    evidence = [
        _evidence(
            item["product"],
            f"{item['revenue']} / {item['orders']} 单 / {item['avg_score']} 分",
            f"风险等级 {item['risk_level']}，差评率 {item['negative_review_rate']:.1%}。",
        )
        for item in risky
    ]
    evidence.extend(rag_evidence)
    if leader:
        answer = (
            f"最需要优先处理的是 {leader['product']}。"
            f"它的销售额是 {leader['revenue']}，订单数 {leader['orders']}，"
            f"平均评分 {leader['avg_score']}，差评率 {leader['negative_review_rate']:.1%}。"
        )
    else:
        answer = "商品知识库已经检索到相关商品，请优先查看证据中的低评分或高差评商品。"
    return {
        "answer": answer,
        "evidence": evidence,
        "suggested_actions": ["检查商品主图和详情页描述", "查看该商品低分评价", "暂缓放大广告预算"],
    }


def _review_causes(store: DataStore, query: str) -> dict[str, Any]:
    reviews = cached_reviews(store)
    causes = reviews.get("causes", [])[:5]
    if not causes:
        return {"answer": "当前没有可用差评归因数据。", "evidence": [], "suggested_actions": []}
    top = causes[0]
    evidence = [
        _evidence(cause["name"], f"{cause['value']}% / {cause['count']} 条", "来自 1-2 星低分评价关键词归因。")
        for cause in causes
    ]
    evidence.extend(_rag_evidence(store, query))
    return {
        "answer": (
            f"当前差评最主要原因是 {top['name']}，占差评 {top['value']}%。"
            f"系统共识别 {reviews.get('evidence', {}).get('negative_reviews', 0)} 条低分评价。"
        ),
        "evidence": evidence,
        "suggested_actions": ["按差评原因建立处理队列", "更新客服回复模板", "把高频问题同步到商品详情页"],
    }


def _promotion(store: DataStore, query: str) -> dict[str, Any]:
    recommendations = cached_recommendations(store)
    promo = next((item for item in recommendations if "推广" in item["type"]), recommendations[0] if recommendations else None)
    if not promo:
        return {"answer": "当前没有可用推广推荐。", "evidence": [], "suggested_actions": []}
    evidence = [
        _evidence("推荐类型", promo["type"], "来自 Recommendation Agent。"),
        _evidence("推荐分", str(promo.get("score", "-")), f"优先级 {promo['priority']}。"),
    ]
    evidence.extend(_rag_evidence(store, query))
    return {
        "answer": f"建议优先推广 {promo['target']}。原因是：{promo['reason']}",
        "evidence": evidence,
        "suggested_actions": ["生成广告语", "检查库存和差评率", "小额预算先测试投放"],
    }


def _customers(store: DataStore, query: str) -> dict[str, Any]:
    segments = cached_customers(store)
    evidence = [
        _evidence(item["segment"], f"{item['users']:,} 人", item["suggested_action"])
        for item in segments
    ]
    sleeping = next((item for item in segments if item["id"] == "sleeping_users"), None)
    answer = "当前用户分层已完成。"
    if sleeping:
        answer = f"沉睡用户有 {sleeping['users']:,} 人，建议执行：{sleeping['suggested_action']}。"
    return {
        "answer": answer,
        "evidence": evidence,
        "suggested_actions": ["为沉睡用户生成召回券", "给高价值用户推新品", "对价格敏感用户做满减组合"],
    }


def _actions(store: DataStore, query: str) -> dict[str, Any]:
    actions = cached_actions(store)[:5]
    if not actions:
        return {"answer": "当前没有待处理行动任务。", "evidence": [], "suggested_actions": []}
    first = actions[0]
    evidence = [
        _evidence(item["title"], item["priority"], item["reason"])
        for item in actions
    ]
    evidence.extend(_rag_evidence(store, query))
    return {
        "answer": f"当前最优先的任务是：{first['title']}。原因是：{first['reason']}",
        "evidence": evidence,
        "suggested_actions": ["打开行动中心处理高优先级任务", "先接受最关键任务", "生成执行文案"],
    }


def voice_business_query(store: DataStore, query: str) -> dict[str, Any]:
    guard = guard_user_query(query)
    if guard["decision"] == "block":
        return safety_voice_response(query, guard)

    query = str(guard["sanitized_text"])
    intent = _detect_voice_intent(query)
    handlers = {
        "summary": _summary,
        "product_risk": _product_risk,
        "review_causes": _review_causes,
        "promotion": _promotion,
        "customers": _customers,
        "actions": _actions,
    }
    result = handlers[intent](store, query)
    rag_context = search_product_rag(store, query, top_k=5)

    llm_summary = get_llm_client().generate(
        VOICE_SYSTEM_PROMPT,
        {
            "query": query,
            "intent": intent,
            "answer": result["answer"],
            "evidence": result["evidence"],
            "suggested_actions": result["suggested_actions"],
            "rag_context": rag_context["results"],
        },
    )
    answer = result["answer"] if llm_summary.startswith("Mock insight") else llm_summary

    return {
        "query": query,
        "intent": intent,
        "answer": answer,
        "evidence": result["evidence"],
        "suggested_actions": result["suggested_actions"],
        "system_prompt": VOICE_SYSTEM_PROMPT.strip(),
        "rag_context": rag_context["results"],
    }
