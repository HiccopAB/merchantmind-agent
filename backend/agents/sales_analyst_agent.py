from __future__ import annotations

from typing import Any

import pandas as pd

from currency import format_source_as_cny, source_to_cny
from data_loader import DataStore


ACTIVE_ORDER_STATUSES = {"delivered", "shipped", "processing", "approved", "invoiced"}


def _line_items(store: DataStore) -> pd.DataFrame:
    active_orders = store.orders[store.orders["order_status"].isin(ACTIVE_ORDER_STATUSES)]
    items = store.order_items.merge(
        active_orders[["order_id", "customer_id", "order_date"]],
        on="order_id",
        how="inner",
    )
    if items.empty:
        return items

    items = items.merge(
        store.products[["product_id", "product_name", "category"]],
        on="product_id",
        how="left",
    )
    items["line_revenue"] = (
        items["quantity"] * items["unit_price"] - items["discount"] + items["freight_value"]
    )
    return items


def _review_stats(store: DataStore) -> pd.DataFrame:
    reviews = store.reviews.dropna(subset=["product_id"]).copy()
    if reviews.empty:
        return pd.DataFrame(
            columns=["product_id", "avg_score", "review_count", "negative_review_count"]
        )
    return reviews.groupby("product_id", as_index=False).agg(
        avg_score=("review_score", "mean"),
        review_count=("review_id", "count"),
        negative_review_count=("review_score", lambda scores: int((scores <= 2).sum())),
    )


def _risk_level(is_high_sales: bool, avg_score: float, negative_review_rate: float) -> str:
    if (is_high_sales and avg_score < 3.8) or negative_review_rate >= 0.3:
        return "High"
    if avg_score < 4.1 or negative_review_rate >= 0.18:
        return "Medium"
    return "Low"


def _suggested_action(risk_level: str, is_high_sales_high_score: bool) -> str:
    if risk_level == "High":
        return "优先排查详情页图片、商品描述、包装和配送承诺"
    if risk_level == "Medium":
        return "复盘低分评论，优化履约成本或包装说明"
    if is_high_sales_high_score:
        return "保持投放，可作为下周重点推广对象"
    return "继续观察，维持基础运营节奏"


def _keyword_evidence(reviews: pd.DataFrame) -> list[str]:
    keywords = [
        "late",
        "delayed",
        "atraso",
        "demora",
        "broken",
        "quebrado",
        "damaged",
        "different",
        "diferente",
        "photo",
        "foto",
        "quality",
        "qualidade",
    ]
    evidence: list[str] = []
    for text in reviews["review_comment"].fillna("").head(8):
        lowered = str(text).lower()
        evidence.extend(keyword for keyword in keywords if keyword in lowered)
    return sorted(set(evidence))


def product_diagnosis(store: DataStore, limit: int = 50) -> list[dict[str, Any]]:
    items = _line_items(store)
    if items.empty:
        return []

    sales = items.groupby(["product_id", "product_name", "category"], as_index=False).agg(
        revenue_value=("line_revenue", "sum"),
        orders=("order_id", "nunique"),
        units_sold=("quantity", "sum"),
        avg_discount=("discount", "mean"),
    )

    review_stats = _review_stats(store)
    inventory = store.inventory[["product_id", "stock_qty", "reorder_point"]]
    diagnosis = sales.merge(review_stats, on="product_id", how="left").merge(
        inventory, on="product_id", how="left"
    )

    store_avg_score = float(store.reviews["review_score"].mean()) if len(store.reviews) else 0.0
    diagnosis["avg_score"] = diagnosis["avg_score"].fillna(store_avg_score)
    diagnosis["review_count"] = diagnosis["review_count"].fillna(0).astype(int)
    diagnosis["negative_review_count"] = diagnosis["negative_review_count"].fillna(0).astype(int)
    diagnosis["stock_qty"] = diagnosis["stock_qty"].fillna(999).astype(int)
    diagnosis["reorder_point"] = diagnosis["reorder_point"].fillna(0).astype(int)
    diagnosis["negative_review_rate"] = diagnosis.apply(
        lambda row: (
            float(row["negative_review_count"] / row["review_count"])
            if row["review_count"]
            else 0.0
        ),
        axis=1,
    )

    revenue_threshold = float(diagnosis["revenue_value"].quantile(0.75))
    order_threshold = float(diagnosis["orders"].quantile(0.75))

    rows: list[dict[str, Any]] = []
    sorted_diagnosis = diagnosis.sort_values("revenue_value", ascending=False).head(limit)
    for _, row in sorted_diagnosis.iterrows():
        is_high_sales = bool(row["revenue_value"] >= revenue_threshold or row["orders"] >= order_threshold)
        is_high_sales_low_score = bool(is_high_sales and row["avg_score"] < store_avg_score)
        is_high_sales_high_score = bool(is_high_sales and row["avg_score"] >= max(4.2, store_avg_score))
        risk_level = _risk_level(is_high_sales, float(row["avg_score"]), float(row["negative_review_rate"]))

        product_reviews = store.reviews[store.reviews["product_id"] == row["product_id"]]
        negative_reviews = product_reviews[product_reviews["review_score"] <= 2]

        rows.append(
            {
                "id": str(row["product_id"]),
                "category": str(row["category"]),
                "product": str(row["product_name"]),
                "revenue": format_source_as_cny(float(row["revenue_value"])),
                "orders": int(row["orders"]),
                "avg_score": round(float(row["avg_score"]), 2),
                "negative_review_rate": round(float(row["negative_review_rate"]), 4),
                "risk_level": risk_level,
                "suggested_action": _suggested_action(risk_level, is_high_sales_high_score),
                "evidence": {
                    "product_id": str(row["product_id"]),
                    "revenue_value": round(float(row["revenue_value"]), 2),
                    "revenue_cny_value": source_to_cny(float(row["revenue_value"])),
                    "units_sold": int(row["units_sold"]),
                    "orders": int(row["orders"]),
                    "review_count": int(row["review_count"]),
                    "negative_review_count": int(row["negative_review_count"]),
                    "store_average_score": round(store_avg_score, 2),
                    "is_high_sales": is_high_sales,
                    "is_high_sales_low_score": is_high_sales_low_score,
                    "is_high_sales_high_score": is_high_sales_high_score,
                    "stock_qty": int(row["stock_qty"]),
                    "reorder_point": int(row["reorder_point"]),
                    "negative_keywords": _keyword_evidence(negative_reviews),
                    "sample_order_ids": (
                        items[items["product_id"] == row["product_id"]]["order_id"]
                        .drop_duplicates()
                        .head(5)
                        .tolist()
                    ),
                },
            }
        )
    return rows
