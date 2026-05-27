from __future__ import annotations

from typing import Any

import pandas as pd

from currency import source_to_cny
from data_loader import DataStore


ACTIVE_ORDER_STATUSES = {"delivered", "shipped", "processing", "approved", "invoiced"}


def _order_revenue(store: DataStore) -> pd.DataFrame:
    active_orders = store.orders[store.orders["order_status"].isin(ACTIVE_ORDER_STATUSES)]
    items = store.order_items.merge(
        active_orders[["order_id", "customer_id", "order_date"]],
        on="order_id",
        how="inner",
    )
    if items.empty:
        return pd.DataFrame(
            columns=["order_id", "customer_id", "order_date", "order_amount", "discount_amount"]
        )

    items["line_revenue"] = (
        items["quantity"] * items["unit_price"] - items["discount"] + items["freight_value"]
    )
    return (
        items.groupby(["order_id", "customer_id", "order_date"], as_index=False)
        .agg(order_amount=("line_revenue", "sum"), discount_amount=("discount", "sum"))
    )


def _segment_summary(
    segment_id: str,
    segment_name: str,
    members: pd.DataFrame,
    definition: str,
    suggested_action: str,
) -> dict[str, Any]:
    sample_customers = members["customer_id"].head(6).tolist() if not members.empty else []
    return {
        "id": segment_id,
        "segment": segment_name,
        "users": int(len(members)),
        "definition": definition,
        "suggested_action": suggested_action,
        "evidence": {
            "sample_customer_ids": sample_customers,
            "avg_recency_days": (
                round(float(members["recency_days"].mean()), 2) if not members.empty else 0.0
            ),
            "avg_frequency": (
                round(float(members["frequency"].mean()), 2) if not members.empty else 0.0
            ),
            "avg_monetary": (
                round(float(members["monetary"].mean()), 2) if not members.empty else 0.0
            ),
            "avg_monetary_cny": (
                source_to_cny(float(members["monetary"].mean())) if not members.empty else 0.0
            ),
        },
    }


def customer_segments(store: DataStore) -> list[dict[str, Any]]:
    orders = _order_revenue(store)
    if orders.empty:
        return []

    observation_date = orders["order_date"].max() + pd.Timedelta(days=1)
    customer_rfm = orders.groupby("customer_id", as_index=False).agg(
        last_order_date=("order_date", "max"),
        first_order_date=("order_date", "min"),
        frequency=("order_id", "nunique"),
        monetary=("order_amount", "sum"),
        avg_order_value=("order_amount", "mean"),
        total_discount=("discount_amount", "sum"),
    )
    customer_rfm["recency_days"] = (
        observation_date - customer_rfm["last_order_date"]
    ).dt.days
    customer_rfm["customer_age_days"] = (
        observation_date - customer_rfm["first_order_date"]
    ).dt.days
    customer_rfm["discount_rate"] = customer_rfm.apply(
        lambda row: float(row["total_discount"] / row["monetary"]) if row["monetary"] else 0.0,
        axis=1,
    )

    monetary_q75 = float(customer_rfm["monetary"].quantile(0.75))
    recency_q75 = float(customer_rfm["recency_days"].quantile(0.75))
    aov_q40 = float(customer_rfm["avg_order_value"].quantile(0.40))
    discount_q75 = float(customer_rfm["discount_rate"].quantile(0.75))

    high_value = customer_rfm[
        (customer_rfm["monetary"] >= monetary_q75)
        | ((customer_rfm["frequency"] >= 2) & (customer_rfm["recency_days"] <= recency_q75))
    ]
    sleeping = customer_rfm[
        (customer_rfm["recency_days"] >= recency_q75) & (customer_rfm["frequency"] <= 2)
    ]
    new_users = customer_rfm[customer_rfm["customer_age_days"] <= 14]
    if discount_q75 > 0:
        price_sensitive = customer_rfm[
            (customer_rfm["discount_rate"] >= discount_q75)
            | (customer_rfm["avg_order_value"] <= aov_q40)
        ]
    else:
        price_sensitive = customer_rfm[customer_rfm["avg_order_value"] <= aov_q40]

    return [
        _segment_summary(
            "high_value_users",
            "高价值用户",
            high_value,
            "最近购买、高频或高金额，按 RFM 金额上四分位识别",
            "会员券 + 新品优先体验",
        ),
        _segment_summary(
            "sleeping_users",
            "沉睡用户",
            sleeping,
            "最近一次购买距离观察日较久，且购买频次不高",
            "召回券 + 限时折扣",
        ),
        _segment_summary(
            "new_users",
            "新用户",
            new_users,
            "首次购买距离观察日 14 天以内",
            "首购后关怀 + 组合推荐",
        ),
        _segment_summary(
            "price_sensitive_users",
            "价格敏感用户",
            price_sensitive,
            "折扣率处于上四分位，或平均订单金额偏低",
            "满减券 + 捆绑销售",
        ),
    ]
