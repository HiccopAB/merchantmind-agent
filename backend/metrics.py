from __future__ import annotations

from typing import Any

import pandas as pd

from currency import source_to_cny
from data_loader import DataStore, get_data


ACTIVE_ORDER_STATUSES = {"delivered", "shipped", "processing", "approved", "invoiced"}


def _safe_divide(numerator: float, denominator: float) -> float:
    return float(numerator / denominator) if denominator else 0.0


def _active_orders(store: DataStore) -> pd.DataFrame:
    return store.orders[store.orders["order_status"].isin(ACTIVE_ORDER_STATUSES)]


def _active_order_items(store: DataStore) -> pd.DataFrame:
    active_order_ids = set(_active_orders(store)["order_id"])
    return store.order_items[store.order_items["order_id"].isin(active_order_ids)].copy()


def _line_revenue(items: pd.DataFrame) -> pd.Series:
    return items["quantity"] * items["unit_price"] - items["discount"] + items["freight_value"]


def _order_revenue(store: DataStore) -> pd.DataFrame:
    items = _active_order_items(store)
    if items.empty:
        return pd.DataFrame(columns=["order_id", "revenue"])

    items["line_revenue"] = _line_revenue(items)
    return (
        items.groupby("order_id", as_index=False)["line_revenue"]
        .sum()
        .rename(columns={"line_revenue": "revenue"})
    )


def _product_revenue(store: DataStore) -> pd.DataFrame:
    items = _active_order_items(store)
    if items.empty:
        return pd.DataFrame(
            columns=["product_id", "product_name", "category", "revenue", "units_sold", "order_count"]
        )

    items["line_revenue"] = _line_revenue(items)
    sales = (
        items.groupby("product_id", as_index=False)
        .agg(
            revenue=("line_revenue", "sum"),
            units_sold=("quantity", "sum"),
            order_count=("order_id", "nunique"),
        )
        .merge(store.products[["product_id", "product_name", "category"]], on="product_id", how="left")
    )
    return sales


def total_revenue(store: DataStore) -> float:
    revenue = _order_revenue(store)["revenue"].sum()
    return source_to_cny(float(revenue))


def total_orders(store: DataStore) -> int:
    return int(len(_active_orders(store)))


def average_order_value(store: DataStore) -> float:
    return round(_safe_divide(total_revenue(store), total_orders(store)), 2)


def average_review_score(store: DataStore) -> float:
    if store.reviews.empty:
        return 0.0
    return round(float(store.reviews["review_score"].mean()), 2)


def negative_review_rate(store: DataStore) -> float:
    if store.reviews.empty:
        return 0.0
    return round(_safe_divide(int((store.reviews["review_score"] <= 2).sum()), len(store.reviews)), 4)


def delayed_delivery_rate(store: DataStore) -> float:
    delivered = store.orders[store.orders["order_status"] == "delivered"].dropna(
        subset=["delivered_date", "promised_delivery_date"]
    )
    if delivered.empty:
        return 0.0
    delayed = int((delivered["delivered_date"] > delivered["promised_delivery_date"]).sum())
    return round(_safe_divide(delayed, len(delivered)), 4)


def high_risk_products(store: DataStore, limit: int = 5) -> list[dict[str, Any]]:
    sales = _product_revenue(store)
    if sales.empty:
        return []

    reviews = (
        store.reviews.dropna(subset=["product_id"])
        .groupby("product_id", as_index=False)
        .agg(
            average_review_score=("review_score", "mean"),
            review_count=("review_id", "count"),
            negative_review_count=("review_score", lambda scores: int((scores <= 2).sum())),
        )
    )
    products = sales.merge(reviews, on="product_id", how="left").merge(
        store.inventory[["product_id", "stock_qty", "reorder_point"]],
        on="product_id",
        how="left",
    )

    store_avg_score = average_review_score(store)
    products["average_review_score"] = products["average_review_score"].fillna(store_avg_score)
    products["review_count"] = products["review_count"].fillna(0).astype(int)
    products["negative_review_count"] = products["negative_review_count"].fillna(0).astype(int)
    products["stock_qty"] = products["stock_qty"].fillna(999).astype(int)
    products["reorder_point"] = products["reorder_point"].fillna(0).astype(int)
    products["negative_review_rate"] = products.apply(
        lambda row: _safe_divide(row["negative_review_count"], row["review_count"]),
        axis=1,
    )
    products["low_stock"] = products["stock_qty"] <= products["reorder_point"]
    products["risk_score"] = (
        (5 - products["average_review_score"]) * 20
        + products["negative_review_rate"] * 45
        + products["low_stock"].astype(int) * 15
    )

    risky = products[
        (products["review_count"] > 0)
        & (
            (products["average_review_score"] <= 3.5)
            | (products["negative_review_rate"] >= 0.25)
            | (products["low_stock"])
        )
    ].sort_values(["risk_score", "revenue"], ascending=[False, False])

    return [
        {
            "product_id": str(row["product_id"]),
            "product_name": str(row["product_name"]),
            "category": str(row["category"]),
            "revenue": source_to_cny(float(row["revenue"])),
            "units_sold": int(row["units_sold"]),
            "average_review_score": round(float(row["average_review_score"]), 2),
            "negative_review_rate": round(float(row["negative_review_rate"]), 4),
            "stock_qty": int(row["stock_qty"]),
            "risk_score": round(float(row["risk_score"]), 2),
        }
        for _, row in risky.head(limit).iterrows()
    ]


def pending_actions(store: DataStore) -> list[dict[str, Any]]:
    actions: list[dict[str, Any]] = []

    delayed_rate = delayed_delivery_rate(store)
    if delayed_rate >= 0.2:
        actions.append(
            {
                "id": "logistics-delay-review",
                "priority": "high",
                "title": "复盘高延迟配送地区",
                "source": "Logistics Agent",
                "reason": f"延迟配送率为 {delayed_rate:.1%}。",
            }
        )

    neg_rate = negative_review_rate(store)
    if neg_rate >= 0.2:
        actions.append(
            {
                "id": "review-negative-cluster",
                "priority": "high",
                "title": "排查差评高发主题",
                "source": "Review Analyst Agent",
                "reason": f"差评率为 {neg_rate:.1%}。",
            }
        )

    for product in high_risk_products(store, limit=3):
        actions.append(
            {
                "id": f"product-risk-{product['product_id']}",
                "priority": "medium",
                "title": f"诊断 {product['product_name']}",
                "source": "Decision Agent",
                "reason": (
                    f"风险分 {product['risk_score']}，平均评分 "
                    f"{product['average_review_score']}。"
                ),
            }
        )

    low_stock = store.inventory[store.inventory["stock_qty"] <= store.inventory["reorder_point"]]
    for _, row in low_stock.head(3).iterrows():
        actions.append(
            {
                "id": f"inventory-restock-{row['product_id']}",
                "priority": "medium",
                "title": f"补货 {row['product_id']}",
                "source": "Sales Analyst Agent",
                "reason": f"库存 {int(row['stock_qty'])} 已低于补货点 {int(row['reorder_point'])}。",
            }
        )

    pending_payments = store.payments[store.payments["payment_status"].isin(["pending", "failed"])]
    if not pending_payments.empty:
        actions.append(
            {
                "id": "payment-follow-up",
                "priority": "low",
                "title": "跟进待处理或失败支付",
                "source": "Data Cleaner Agent",
                "reason": f"{len(pending_payments)} 条支付记录需要处理。",
            }
        )

    return actions


def dashboard_metrics(store: DataStore | None = None) -> dict[str, Any]:
    current_store = store or get_data()
    return {
        "total_revenue": total_revenue(current_store),
        "total_orders": total_orders(current_store),
        "average_order_value": average_order_value(current_store),
        "average_review_score": average_review_score(current_store),
        "negative_review_rate": negative_review_rate(current_store),
        "delayed_delivery_rate": delayed_delivery_rate(current_store),
        "high_risk_products": high_risk_products(current_store),
        "pending_actions": pending_actions(current_store),
    }
