from __future__ import annotations

from agents.customer_agent import customer_segments
from agents.decision_agent import get_actions
from agents.image_insight_agent import image_analysis
from agents.recommendation_agent import recommendations
from agents.review_analyst_agent import review_analysis
from agents.sales_analyst_agent import product_diagnosis
from currency import format_cny
from data_loader import DataStore
from metrics import dashboard_metrics


def generate_report(store: DataStore) -> dict[str, str]:
    dashboard = dashboard_metrics(store)
    products = product_diagnosis(store, limit=50)
    reviews = review_analysis(store)
    segments = customer_segments(store)
    recs = recommendations(store)
    images = image_analysis()
    actions = get_actions(store)

    risky_products = [item for item in products if item["risk_level"] == "High"][:5]
    promotion_products = [
        item for item in products if item["avg_score"] >= 4.0 and item["negative_review_rate"] <= 0.2
    ][:5]
    top_cause = reviews["causes"][0] if reviews["causes"] else None
    image_issues = [item for item in images if image_has_issue(item)][:4]

    markdown = [
        "# MerchantMind Agent 本周经营报告",
        "",
        f"> 当前数据源：{store.source}；数据目录：`{store.source_dir}`。",
        "",
        "## 1. 本周经营摘要",
        (
            f"本周数据集显示：总销售额为 {format_cny(dashboard['total_revenue'])}，"
            f"总订单数 {dashboard['total_orders']}，平均客单价 {format_cny(dashboard['average_order_value'])}，"
            f"平均评分 {dashboard['average_review_score']}。当前差评率为 "
            f"{dashboard['negative_review_rate']:.1%}，延迟配送率为 {dashboard['delayed_delivery_rate']:.1%}。"
        ),
        "",
        "## 2. 核心指标",
        f"- Total Revenue：{format_cny(dashboard['total_revenue'])}",
        f"- Total Orders：{dashboard['total_orders']}",
        f"- Average Order Value：{format_cny(dashboard['average_order_value'])}",
        f"- Average Review Score：{dashboard['average_review_score']}",
        f"- Negative Review Rate：{dashboard['negative_review_rate']:.1%}",
        f"- Delayed Delivery Rate：{dashboard['delayed_delivery_rate']:.1%}",
        "",
        "## 3. 商品诊断",
    ]

    if risky_products:
        for product in risky_products:
            markdown.append(
                f"- {product['product']}：风险 {product['risk_level']}，订单 {product['orders']}，"
                f"评分 {product['avg_score']}，差评率 {product['negative_review_rate']:.1%}。"
            )
    else:
        markdown.append("- 当前没有明显高风险商品。")

    markdown.extend(["", "## 4. 差评归因"])
    if top_cause:
        markdown.append(
            f"- 主要差评原因是 {top_cause['name']}，占差评 {top_cause['value']}%，"
            f"命中关键词：{'、'.join(top_cause['evidence'].get('matched_keywords', [])) or '暂无'}。"
        )
    markdown.append(f"- 客服回复模板：{reviews['reply_template']}")

    markdown.extend(["", "## 5. 用户分层"])
    for segment in segments:
        markdown.append(
            f"- {segment['segment']}：{segment['users']} 人；建议：{segment['suggested_action']}。"
        )

    markdown.extend(["", "## 6. 推荐策略"])
    for rec in recs[:5]:
        markdown.append(f"- [{rec['priority']}] {rec['type']}：{rec['target']}。{rec['reason']}")

    markdown.extend(["", "## 7. 图片问题"])
    if image_issues:
        for image in image_issues:
            markdown.append(
                f"- {image['image']}：质量分 {image['quality_score']}，问题：{image['issue']}，"
                f"建议：{image['suggested_action']}"
            )
    else:
        markdown.append("- 当前图片质量整体正常。")

    markdown.extend(["", "## 8. 下周行动计划"])
    for action in actions[:8]:
        markdown.append(
            f"- [{action['priority']}] {action['title']}：{action['reason']} "
            f"来源：{' + '.join(action['source_agents'])}。"
        )

    if promotion_products:
        markdown.extend(["", "## 9. 可推广商品池"])
        for product in promotion_products:
            markdown.append(
                f"- {product['product']}：评分 {product['avg_score']}，差评率 {product['negative_review_rate']:.1%}。"
            )

    return {"markdown": "\n".join(markdown)}


def image_has_issue(image: dict[str, object]) -> bool:
    return bool(image.get("quality_score", 100) < 70 or image.get("issues"))
