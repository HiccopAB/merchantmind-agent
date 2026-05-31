from __future__ import annotations

from typing import Any

from agents.logistics_agent import delayed_regions
from analysis_cache import cached_dashboard, cached_products, cached_reviews
from currency import format_cny
from data_loader import DataStore
from llm_guardrails import guard_user_query, safety_search_response


def detect_intent(query: str) -> str:
    normalized = query.strip().lower()

    if any(word in normalized for word in ["图片", "主图", "照片", "image", "photo"]):
        return "image_optimization_search"
    if any(word in normalized for word in ["物流", "配送", "送达", "延迟", "delay", "late"]) and any(
        word in normalized for word in ["地区", "城市", "州", "哪里", "严重", "region", "state"]
    ):
        return "logistics_delay_region_search"
    if any(word in normalized for word in ["差评原因", "差评主要", "差评归因", "差评", "review cause"]):
        return "review_cause_search"
    if (
        any(word in normalized for word in ["销量高", "高销量", "销售高", "高销售"])
        and any(word in normalized for word in ["评分低", "低评分", "差评", "低分"])
    ) or any(word in normalized for word in ["风险商品", "低评分商品"]):
        return "product_risk_search"
    if any(word in normalized for word in ["推广", "投放", "下周", "campaign", "promotion"]):
        return "promotion_candidate_search"
    if any(word in normalized for word in ["销量最高", "销售额最高", "卖得最好", "最高销量", "top sales", "best selling"]):
        return "top_sales_search"
    if any(word in normalized for word in ["摘要", "总结", "本周", "经营情况", "summary"]):
        return "weekly_summary_search"
    return "weekly_summary_search"


def _evidence(metric: str, value: str, insight: str) -> dict[str, str]:
    return {"metric": metric, "value": value, "insight": insight}


def _format_money(value: float) -> str:
    return format_cny(value)


def _top_products(store: DataStore) -> list[dict[str, Any]]:
    return cached_products(store)


def _top_sales(store: DataStore) -> dict[str, Any]:
    rows = sorted(_top_products(store), key=lambda item: item["evidence"]["revenue_value"], reverse=True)[:5]
    if not rows:
        return {"answer": "当前没有可用的商品销售数据。", "evidence": [], "suggested_actions": []}
    leader = rows[0]
    evidence = [
        _evidence(
            item["product"],
            f"{item['revenue']} / {item['orders']} 单 / {item['avg_score']} 分",
            f"类目 {item['category']}，售出 {item['evidence']['units_sold']} 件。",
        )
        for item in rows
    ]
    return {
        "answer": (
            f"当前 {store.source} 数据集中销售额最高的商品是 {leader['product']}，"
            f"销售额 {leader['revenue']}，订单数 {leader['orders']}，平均评分 {leader['avg_score']}。"
        ),
        "evidence": evidence,
        "suggested_actions": [
            f"继续观察 {leader['product']} 的库存和差评趋势，避免热销商品断货或口碑下滑。",
            "将销售额 Top 3 商品加入下周经营复盘。",
        ],
    }


def _product_risk(store: DataStore) -> dict[str, Any]:
    risky = [
        item
        for item in _top_products(store)
        if item["evidence"].get("is_high_sales_low_score") or item["risk_level"] == "High"
    ]
    risky = sorted(
        risky,
        key=lambda item: (
            item["negative_review_rate"],
            item["evidence"].get("revenue_value", 0),
        ),
        reverse=True,
    )[:6]
    if not risky:
        return {
            "answer": "当前没有明显的高销量低评分商品。",
            "evidence": [],
            "suggested_actions": ["继续监控高销量商品评分变化。"],
        }
    top = risky[0]
    evidence = [
        _evidence(
            item["product"],
            f"{item['revenue']} / {item['orders']} 单 / {item['avg_score']} 分",
            (
                f"差评率 {item['negative_review_rate']:.1%}，差评数 "
                f"{item['evidence'].get('negative_review_count', 0)}，关键词 "
                f"{'、'.join(item['evidence'].get('negative_keywords', [])) or '暂无'}。"
            ),
        )
        for item in risky
    ]
    return {
        "answer": (
            f"系统识别出 {len(risky)} 个高销量低评分或高风险商品，其中 {top['product']} 风险最高。"
            f"该商品销售额 {top['revenue']}、订单数 {top['orders']}，平均评分 {top['avg_score']}，"
            f"差评率 {top['negative_review_rate']:.1%}。建议优先排查详情页、主图、包装和配送承诺。"
        ),
        "evidence": evidence,
        "suggested_actions": [
            f"优先诊断 {top['product']} 的低分评论和商品页面表达。",
            "暂停高差评商品的新增广告预算，等待页面和履约问题修复。",
            "把高风险商品加入行动中心，分配给销售、差评和物流相关 Agent。",
        ],
    }


def _review_causes(store: DataStore) -> dict[str, Any]:
    analysis = cached_reviews(store)
    causes = analysis["causes"]
    evidence = [
        _evidence(
            cause["name"],
            f"{cause['value']}% / {cause['count']} 条",
            f"命中关键词：{'、'.join(cause['evidence'].get('matched_keywords', [])) or '无明确关键词'}。",
        )
        for cause in causes
    ]
    top = causes[0] if causes else {"name": "暂无", "value": 0}
    return {
        "answer": (
            f"差评最主要原因是 {top['name']}，占差评 {top['value']}%。"
            f"系统共识别 {analysis['evidence']['negative_reviews']} 条 1-2 星差评，"
            "建议把重复出现的关键词同步到商品、物流和客服动作中。"
        ),
        "evidence": evidence,
        "suggested_actions": [
            "按差评原因建立处理队列，先处理占比最高的 1-2 个问题。",
            "将典型评论用于更新客服回复模板和商品详情页 FAQ。",
        ],
    }


def _logistics_delay_region(store: DataStore) -> dict[str, Any]:
    regions = delayed_regions(store, limit=5)
    if not regions:
        return {
            "answer": "当前没有可用于判断地区延迟的已送达订单。",
            "evidence": [],
            "suggested_actions": ["继续收集配送数据。"],
        }
    leader = regions[0]
    evidence = [
        _evidence(
            row["state"],
            f"{row['delayed_orders']}/{row['orders']} 单延迟",
            f"延迟率 {row['delay_rate']:.1%}。",
        )
        for row in regions
    ]
    return {
        "answer": (
            f"物流延迟最严重的地区是 {leader['state']}，延迟率 {leader['delay_rate']:.1%}，"
            f"共有 {leader['delayed_orders']}/{leader['orders']} 单晚于承诺时间送达。"
        ),
        "evidence": evidence,
        "suggested_actions": [
            f"调整 {leader['state']} 地区预计送达时间，避免过度承诺。",
            "复盘延迟订单的承运商、发货仓和履约节点。",
        ],
    }


def _promotion_candidates(store: DataStore) -> dict[str, Any]:
    rows = _top_products(store)
    candidates = [
        item
        for item in rows
        if item["avg_score"] >= 4.0 and item["negative_review_rate"] <= 0.2
    ]
    candidates = sorted(
        candidates,
        key=lambda item: (
            item["evidence"].get("is_high_sales_high_score", False),
            item["evidence"].get("revenue_value", 0),
        ),
        reverse=True,
    )[:5]
    if not candidates:
        candidates = sorted(rows, key=lambda item: item["avg_score"], reverse=True)[:5]
    if not candidates:
        return {"answer": "当前没有可用推广候选商品。", "evidence": [], "suggested_actions": []}
    leader = candidates[0]
    evidence = [
        _evidence(
            item["product"],
            f"{item['revenue']} / {item['avg_score']} 分",
            f"差评率 {item['negative_review_rate']:.1%}，订单数 {item['orders']}。",
        )
        for item in candidates
    ]
    return {
        "answer": (
            f"适合下周推广的优先商品是 {leader['product']}。它销售额 {leader['revenue']}、"
            f"平均评分 {leader['avg_score']}，差评率 {leader['negative_review_rate']:.1%}，具备较好的投放基础。"
        ),
        "evidence": evidence,
        "suggested_actions": [
            f"为 {leader['product']} 生成下周广告语和主推卖点。",
            "优先把预算投向评分稳定、差评率低的商品，避免放大口碑风险。",
        ],
    }


def _image_optimization(store: DataStore) -> dict[str, Any]:
    candidates = [
        item
        for item in _top_products(store)
        if item["risk_level"] in {"High", "Medium"}
        or any(
            keyword in {"blurry", "different", "diferente", "foto", "photo"}
            for keyword in item["evidence"].get("negative_keywords", [])
        )
    ][:5]
    if not candidates:
        return {"answer": "当前没有明显需要优先优化图片的商品。", "evidence": [], "suggested_actions": []}
    leader = candidates[0]
    evidence = [
        _evidence(
            item["product"],
            f"风险 {item['risk_level']} / 评分 {item['avg_score']}",
            (
                f"差评关键词：{'、'.join(item['evidence'].get('negative_keywords', [])) or '暂无'}，"
                f"差评率 {item['negative_review_rate']:.1%}。"
            ),
        )
        for item in candidates
    ]
    return {
        "answer": (
            f"建议优先优化 {leader['product']} 的主图和详情页图片。它的风险等级为 {leader['risk_level']}，"
            f"平均评分 {leader['avg_score']}，图片或商品表达问题可能会放大差评。"
        ),
        "evidence": evidence,
        "suggested_actions": [
            f"替换 {leader['product']} 的主图，突出真实尺寸、材质和使用场景。",
            "对低评分商品增加实拍图、尺寸图和包装说明，减少商品不符预期。",
        ],
    }


def _weekly_summary(store: DataStore) -> dict[str, Any]:
    dashboard = cached_dashboard(store)
    products = _top_products(store)
    reviews = cached_reviews(store)
    top_product = max(products, key=lambda item: item["evidence"].get("revenue_value", 0)) if products else None
    risky = [item for item in products if item["risk_level"] == "High"]
    top_cause = reviews["causes"][0] if reviews["causes"] else {"name": "暂无", "value": 0}
    evidence = [
        _evidence("当前数据源", store.source, f"加载目录：{store.source_dir}。"),
        _evidence("总销售额", _format_money(dashboard["total_revenue"]), "来自订单明细聚合。"),
        _evidence("总订单数", str(dashboard["total_orders"]), "来自有效订单聚合。"),
        _evidence("平均评分", str(dashboard["average_review_score"]), "来自 review_score 均值。"),
        _evidence("主要差评原因", top_cause["name"], f"占差评 {top_cause['value']}%。"),
    ]
    if top_product:
        evidence.append(
            _evidence("最高销售商品", top_product["product"], f"销售额 {top_product['revenue']}，订单数 {top_product['orders']}。")
        )
    return {
        "answer": (
            f"本周经营摘要：当前使用 {store.source} 数据，总销售额 {format_cny(dashboard['total_revenue'])}，"
            f"总订单 {dashboard['total_orders']}，平均评分 {dashboard['average_review_score']}。"
            f"当前有 {len(risky)} 个高风险商品，主要差评原因是 {top_cause['name']}。"
        ),
        "evidence": evidence,
        "suggested_actions": [
            "优先处理高风险商品的差评和履约问题。",
            "将高评分、低差评商品加入下周推广候选池。",
            "把主要差评原因转成客服模板和商品页优化任务。",
        ],
    }


def search_business(store: DataStore, query: str) -> dict[str, Any]:
    guard = guard_user_query(query)
    if guard["decision"] == "block":
        return safety_search_response(query, guard)

    query = str(guard["sanitized_text"])
    intent = detect_intent(query)
    handlers = {
        "top_sales_search": _top_sales,
        "product_risk_search": _product_risk,
        "review_cause_search": _review_causes,
        "logistics_delay_region_search": _logistics_delay_region,
        "promotion_candidate_search": _promotion_candidates,
        "image_optimization_search": _image_optimization,
        "weekly_summary_search": _weekly_summary,
    }
    result = handlers[intent](store)
    return {
        "query": query,
        "intent": intent,
        "answer": result["answer"],
        "evidence": result["evidence"],
        "suggested_actions": result["suggested_actions"],
    }
