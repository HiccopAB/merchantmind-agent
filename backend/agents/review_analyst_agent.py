from __future__ import annotations

from collections import Counter
from typing import Any

from data_loader import DataStore


CAUSE_KEYWORDS: dict[str, list[str]] = {
    "delivery_delay": [
        "late",
        "delay",
        "delayed",
        "shipping",
        "delivery",
        "tracking",
        "atraso",
        "atrasado",
        "demora",
        "demorado",
        "entrega",
        "prazo",
        "correio",
        "transportadora",
    ],
    "product_mismatch": [
        "different",
        "picture",
        "photo",
        "color",
        "texture",
        "described",
        "diferente",
        "foto",
        "imagem",
        "cor",
        "tamanho",
        "descricao",
        "errado",
    ],
    "package_damage": [
        "broken",
        "damaged",
        "crushed",
        "package",
        "box",
        "scratches",
        "quebrado",
        "quebrada",
        "danificado",
        "avariado",
        "embalagem",
        "pacote",
        "amassado",
    ],
    "quality_issue": [
        "faulty",
        "stopped",
        "battery",
        "charging",
        "flicker",
        "blurry",
        "dim",
        "weak",
        "defeito",
        "ruim",
        "qualidade",
        "funciona",
        "bateria",
        "carregador",
        "fraco",
    ],
    "service_issue": [
        "service",
        "response",
        "support",
        "refund",
        "atendimento",
        "suporte",
        "resposta",
        "reembolso",
        "troca",
    ],
    "price_issue": ["price", "expensive", "cost", "discount", "preco", "caro", "custo", "desconto"],
}

CAUSE_LABELS = {
    "delivery_delay": "配送延迟",
    "product_mismatch": "商品不符",
    "package_damage": "包装破损",
    "quality_issue": "质量问题",
    "service_issue": "服务问题",
    "price_issue": "价格问题",
    "other": "其他",
}

CAUSE_COMMENT_TEMPLATES = {
    "delivery_delay": "用户反馈配送体验未达预期，重点问题集中在到货延迟、物流跟踪或承诺时效。",
    "product_mismatch": "用户反馈商品与页面展示或描述存在差异，需要复核主图、规格和详情页表达。",
    "package_damage": "用户反馈包裹或商品到货时存在破损，需要复盘包装保护和运输环节。",
    "quality_issue": "用户反馈商品质量、功能或耐用性不符合预期，需要优先排查品控问题。",
    "service_issue": "用户反馈售后、响应或退款体验不佳，需要优化客服处理链路。",
    "price_issue": "用户反馈价格、优惠或成本感知存在问题，需要复盘价格策略和活动表达。",
    "other": "用户给出低分评价，但文字信息较少，建议结合订单、商品和物流记录进一步排查。",
}


def _classify_review(text: str) -> tuple[str, list[str]]:
    lowered = text.lower()
    matches: list[tuple[str, int, list[str]]] = []
    for cause, keywords in CAUSE_KEYWORDS.items():
        hit_keywords = [keyword for keyword in keywords if keyword in lowered]
        if hit_keywords:
            matches.append((cause, len(hit_keywords), hit_keywords))
    if not matches:
        return "other", []
    matches.sort(key=lambda item: item[1], reverse=True)
    return matches[0][0], matches[0][2]


def _display_comment(store: DataStore, item: dict[str, Any]) -> str:
    original = str(item.get("comment") or "").strip()
    if store.source != "olist":
        return original[:500] or "用户未填写文字评论。"

    keywords = item.get("matched_keywords", [])
    keyword_text = "、".join(keywords) if keywords else "无明确关键词"
    base = CAUSE_COMMENT_TEMPLATES.get(item["cause"], CAUSE_COMMENT_TEMPLATES["other"])
    if original:
        return f"{base} 识别关键词：{keyword_text}。"
    return f"{base} 该评价未填写详细文字，系统依据低评分将其纳入差评样本。"


def review_analysis(store: DataStore, max_typical_reviews: int = 8) -> dict[str, Any]:
    negative_reviews = store.reviews[store.reviews["review_score"] <= 2].copy()
    total_negative = len(negative_reviews)
    if negative_reviews.empty:
        return {
            "causes": [],
            "keywords": [],
            "keyword_evidence": [],
            "typical_reviews": [],
            "attribution": ["当前数据集中没有 1-2 星差评。"],
            "reply_template": "您好，感谢您的反馈。我们会持续关注商品体验并优化服务。",
            "evidence": {"total_reviews": len(store.reviews), "negative_reviews": 0},
        }

    classified = []
    keyword_counter: Counter[str] = Counter()
    for _, row in negative_reviews.iterrows():
        text = f"{row.get('review_title', '')} {row.get('review_comment', '')}"
        cause, keywords = _classify_review(text)
        keyword_counter.update(keywords)
        classified.append(
            {
                "review_id": row["review_id"],
                "order_id": row["order_id"],
                "product_id": row["product_id"],
                "score": int(row["review_score"]),
                "comment": row.get("review_comment", ""),
                "cause": cause,
                "matched_keywords": keywords,
            }
        )

    cause_counter = Counter(item["cause"] for item in classified)
    causes = [
        {
            "name": CAUSE_LABELS[cause],
            "key": cause,
            "value": round(count / total_negative * 100, 2),
            "count": count,
            "evidence": {
                "matched_keywords": sorted(
                    {
                        keyword
                        for item in classified
                        if item["cause"] == cause
                        for keyword in item["matched_keywords"]
                    }
                )[:12],
            },
        }
        for cause, count in cause_counter.most_common(7)
    ]

    product_lookup = store.products.set_index("product_id")["product_name"].to_dict()
    typical_reviews = []
    for index, item in enumerate(classified[:max_typical_reviews]):
        product_id = str(item["product_id"])
        typical_reviews.append(
            {
                "id": f"{item['review_id']}-{product_id}-{index}",
                "product": str(product_lookup.get(item["product_id"], item["product_id"])),
                "score": item["score"],
                "cause": CAUSE_LABELS[item["cause"]],
                "comment": _display_comment(store, item),
                "evidence": {
                    "order_id": str(item["order_id"]),
                    "product_id": product_id,
                    "matched_keywords": item["matched_keywords"],
                    "original_comment": str(item.get("comment") or "")[:300],
                },
            }
        )

    top_causes = [CAUSE_LABELS[cause] for cause, _ in cause_counter.most_common(3)]
    attribution = [
        f"共识别 {total_negative} 条 1-2 星差评，占全部评价 {total_negative / len(store.reviews):.1%}。",
        f"主要归因集中在：{'、'.join(top_causes)}。",
        "建议先处理重复出现的关键词，再把典型评论同步到商品、物流和客服动作中。",
    ]

    return {
        "causes": causes,
        "keywords": [keyword for keyword, _ in keyword_counter.most_common(10)],
        "keyword_evidence": [
            {"keyword": keyword, "count": count}
            for keyword, count in keyword_counter.most_common(12)
        ],
        "typical_reviews": typical_reviews,
        "attribution": attribution,
        "reply_template": (
            "您好，非常抱歉这次体验没有达到预期。我们已经记录该订单中涉及的配送、商品或包装问题，"
            "并会反馈给相关环节。后续我们会优化发货时效、商品描述和物流跟踪提醒，感谢您的反馈。"
        ),
        "evidence": {
            "dataset_source": store.source,
            "total_reviews": int(len(store.reviews)),
            "negative_reviews": int(total_negative),
            "cause_counts": dict(cause_counter),
            "keyword_counts": dict(keyword_counter),
        },
    }
