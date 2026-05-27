from __future__ import annotations

from typing import Any

from data_loader import DataStore


def delayed_regions(store: DataStore, limit: int = 5) -> list[dict[str, Any]]:
    delivered = store.orders[store.orders["order_status"] == "delivered"].dropna(
        subset=["delivered_date", "promised_delivery_date"]
    )
    if delivered.empty:
        return []

    merged = delivered.merge(store.customers[["customer_id", "state", "city"]], on="customer_id", how="left")
    merged["is_delayed"] = merged["delivered_date"] > merged["promised_delivery_date"]
    grouped = (
        merged.groupby("state", as_index=False)
        .agg(orders=("order_id", "count"), delayed_orders=("is_delayed", "sum"))
        .sort_values(["delayed_orders", "orders"], ascending=False)
    )
    grouped["delay_rate"] = grouped["delayed_orders"] / grouped["orders"]
    grouped = grouped.sort_values(["delay_rate", "delayed_orders"], ascending=False).head(limit)

    return [
        {
            "state": str(row["state"]),
            "orders": int(row["orders"]),
            "delayed_orders": int(row["delayed_orders"]),
            "delay_rate": round(float(row["delay_rate"]), 4),
        }
        for _, row in grouped.iterrows()
    ]
