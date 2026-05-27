from __future__ import annotations

from threading import RLock
from time import perf_counter
from typing import Any, Callable

from data_loader import DataStore, get_data


_LOCK = RLock()
_CACHE: dict[tuple[str, str], Any] = {}
_TIMINGS: dict[tuple[str, str], float] = {}


def _store_key(store: DataStore) -> str:
    return f"{store.source}:{store.loaded_at}"


def clear_analysis_cache() -> None:
    with _LOCK:
        _CACHE.clear()
        _TIMINGS.clear()


def clear_cached_items(*names: str, store: DataStore | None = None) -> None:
    store_prefix = _store_key(store) if store else None
    wanted = set(names)
    with _LOCK:
        for key in list(_CACHE):
            key_store, key_name = key
            if (store_prefix is None or key_store == store_prefix) and key_name in wanted:
                _CACHE.pop(key, None)
                _TIMINGS.pop(key, None)


def cached_value(name: str, store: DataStore, producer: Callable[[], Any]) -> Any:
    key = (_store_key(store), name)
    with _LOCK:
        if key in _CACHE:
            return _CACHE[key]

    started = perf_counter()
    value = producer()
    elapsed = perf_counter() - started

    with _LOCK:
        _CACHE[key] = value
        _TIMINGS[key] = elapsed
    return value


def cached_dashboard(store: DataStore) -> dict[str, Any]:
    from metrics import dashboard_metrics

    return cached_value("dashboard", store, lambda: dashboard_metrics(store))


def cached_products(store: DataStore) -> list[dict[str, Any]]:
    from agents.sales_analyst_agent import product_diagnosis

    return cached_value("products", store, lambda: product_diagnosis(store, limit=50))


def cached_reviews(store: DataStore) -> dict[str, Any]:
    from agents.review_analyst_agent import review_analysis

    return cached_value("reviews", store, lambda: review_analysis(store))


def cached_customers(store: DataStore) -> list[dict[str, Any]]:
    from agents.customer_agent import customer_segments

    return cached_value("customers", store, lambda: customer_segments(store))


def cached_recommendations(store: DataStore) -> list[dict[str, Any]]:
    from agents.recommendation_agent import recommendations

    return cached_value("recommendations", store, lambda: recommendations(store))


def cached_images() -> list[dict[str, Any]]:
    from agents.image_insight_agent import image_analysis

    store = get_data()
    return cached_value("images", store, image_analysis)


def cached_actions(store: DataStore) -> list[dict[str, Any]]:
    from agents.decision_agent import get_actions

    return cached_value("actions", store, lambda: get_actions(store))


def cached_report(store: DataStore) -> dict[str, str]:
    from agents.report_agent import generate_report

    return cached_value("report", store, lambda: generate_report(store))


def warm_analysis_cache(store: DataStore | None = None) -> dict[str, float]:
    current_store = store or get_data()
    cached_dashboard(current_store)
    cached_products(current_store)
    cached_reviews(current_store)
    cached_customers(current_store)
    cached_recommendations(current_store)
    cached_images()
    cached_actions(current_store)

    store_prefix = _store_key(current_store)
    with _LOCK:
        return {
            name: round(seconds, 3)
            for (key_store, name), seconds in _TIMINGS.items()
            if key_store == store_prefix
        }


def cache_status(store: DataStore | None = None) -> dict[str, Any]:
    current_store = store or get_data()
    store_prefix = _store_key(current_store)
    with _LOCK:
        items = {
            name: {"warm_seconds": round(_TIMINGS.get((store_prefix, name), 0.0), 3)}
            for key_store, name in _CACHE
            if key_store == store_prefix
        }
    return {
        "source": current_store.source,
        "loaded_at": current_store.loaded_at,
        "items": items,
        "warmed": sorted(items),
    }
