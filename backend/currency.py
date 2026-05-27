from __future__ import annotations


# Demo display rate. Olist source prices are in BRL; the app displays them in CNY
# without calling an external exchange-rate service so the project stays offline.
BRL_TO_CNY_RATE = 1.30


def source_to_cny(amount: float | int) -> float:
    return round(float(amount) * BRL_TO_CNY_RATE, 2)


def format_cny(amount: float | int) -> str:
    return f"¥{float(amount):,.2f}"


def format_source_as_cny(amount: float | int) -> str:
    return format_cny(source_to_cny(amount))
