from __future__ import annotations

import hashlib
import json
import math
import os
import re
import urllib.error
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from threading import RLock
from typing import Any

import pandas as pd

from currency import format_cny
from data_loader import BASE_DIR, DataStore
from llm_settings import get_llm_settings
from llm_guardrails import guard_retrieved_text, guard_user_query
from rag_settings import get_rag_settings


VECTOR_DIMENSION = 384
COLLECTION_NAME = "merchantmind_products"
RAG_DIR = BASE_DIR / "data" / "rag"
MILVUS_LITE_PATH = RAG_DIR / f"merchantmind_milvus_{os.getpid()}.db"

_CJK_RE = re.compile(r"[\u4e00-\u9fff]")
_WORD_RE = re.compile(r"[a-zA-Z0-9_]+")
_LOCK = RLock()
_PRODUCT_INDEX: ProductRAGIndex | None = None


@dataclass(frozen=True)
class ProductRAGDocument:
    id: str
    product_id: str
    product: str
    category: str
    text: str
    metadata: dict[str, Any]
    vector: list[float]


def _tokenize(text: str) -> list[str]:
    normalized = str(text or "").lower()
    tokens = _WORD_RE.findall(normalized)
    chars = _CJK_RE.findall(normalized)
    tokens.extend(chars)
    tokens.extend("".join(chars[index : index + 2]) for index in range(max(0, len(chars) - 1)))
    return [token for token in tokens if token.strip()]


def _hash_embedding(text: str, dimension: int = VECTOR_DIMENSION) -> list[float]:
    vector = [0.0] * dimension
    tokens = _tokenize(text)
    if not tokens:
        return vector

    for token in tokens:
        digest = hashlib.blake2b(token.encode("utf-8"), digest_size=8).digest()
        index = int.from_bytes(digest[:4], "little") % dimension
        sign = 1.0 if digest[4] % 2 == 0 else -1.0
        vector[index] += sign

    norm = math.sqrt(sum(value * value for value in vector))
    if norm == 0:
        return vector
    return [value / norm for value in vector]


def _cosine(left: list[float], right: list[float]) -> float:
    if not left or not right:
        return 0.0
    return sum(a * b for a, b in zip(left, right))


def _safe_float(value: Any, default: float = 0.0) -> float:
    try:
        if pd.isna(value):
            return default
        return float(value)
    except (TypeError, ValueError):
        return default


def _safe_int(value: Any, default: int = 0) -> int:
    try:
        if pd.isna(value):
            return default
        return int(value)
    except (TypeError, ValueError):
        return default


def _prepare_product_frame(store: DataStore) -> pd.DataFrame:
    products = store.products.copy()
    if "product_id" not in products.columns:
        return pd.DataFrame()

    base = products[["product_id", "product_name", "category"]].drop_duplicates("product_id")

    items = store.order_items.copy()
    if not items.empty and {"order_id", "product_id"}.issubset(items.columns):
        items["quantity"] = pd.to_numeric(items.get("quantity", 1), errors="coerce").fillna(1)
        items["unit_price"] = pd.to_numeric(items.get("unit_price", 0), errors="coerce").fillna(0)
        items["discount"] = pd.to_numeric(items.get("discount", 0), errors="coerce").fillna(0)
        items["revenue_value"] = (items["quantity"] * items["unit_price"] - items["discount"]).clip(lower=0)
        sales = (
            items.groupby("product_id", as_index=False)
            .agg(
                revenue_value=("revenue_value", "sum"),
                orders=("order_id", "nunique"),
                units_sold=("quantity", "sum"),
            )
        )
        base = base.merge(sales, on="product_id", how="left")

    reviews = store.reviews.copy()
    if not reviews.empty and "product_id" in reviews.columns:
        reviews["review_score"] = pd.to_numeric(reviews.get("review_score", 0), errors="coerce")
        reviews["is_negative"] = reviews["review_score"] <= 2
        review_stats = (
            reviews.groupby("product_id", as_index=False)
            .agg(
                avg_score=("review_score", "mean"),
                review_count=("review_score", "count"),
                negative_review_count=("is_negative", "sum"),
            )
        )
        base = base.merge(review_stats, on="product_id", how="left")

    fill_values = {
        "revenue_value": 0.0,
        "orders": 0,
        "units_sold": 0,
        "avg_score": 0.0,
        "review_count": 0,
        "negative_review_count": 0,
    }
    for column, value in fill_values.items():
        if column not in base.columns:
            base[column] = value
        base[column] = base[column].fillna(value)

    base["negative_review_rate"] = base.apply(
        lambda row: _safe_float(row["negative_review_count"]) / _safe_float(row["review_count"], 1.0)
        if _safe_float(row["review_count"]) > 0
        else 0.0,
        axis=1,
    )
    return base.sort_values(["revenue_value", "orders"], ascending=False)


def build_product_documents(store: DataStore) -> list[ProductRAGDocument]:
    frame = _prepare_product_frame(store)
    documents: list[ProductRAGDocument] = []
    for _, row in frame.iterrows():
        product_id = str(row.get("product_id") or "")
        if not product_id:
            continue

        product = str(row.get("product_name") or product_id)
        category = str(row.get("category") or "未分类")
        revenue_value = _safe_float(row.get("revenue_value"))
        orders = _safe_int(row.get("orders"))
        avg_score = _safe_float(row.get("avg_score"))
        negative_rate = _safe_float(row.get("negative_review_rate"))
        review_count = _safe_int(row.get("review_count"))
        negative_count = _safe_int(row.get("negative_review_count"))
        units_sold = _safe_int(row.get("units_sold"))

        risk_hint = "高销量低评分风险" if orders >= 20 and avg_score and avg_score < 3.9 else "常规商品"
        promotion_hint = "适合推广" if orders >= 20 and avg_score >= 4.2 and negative_rate <= 0.12 else "需观察"
        text = (
            f"商品：{product}。商品ID：{product_id}。类目：{category}。"
            f"销售额：{format_cny(revenue_value)}。订单数：{orders}。销量：{units_sold}。"
            f"平均评分：{avg_score:.2f}。评价数：{review_count}。差评数：{negative_count}。"
            f"差评率：{negative_rate:.1%}。风险判断：{risk_hint}。推广判断：{promotion_hint}。"
        )
        metadata = {
            "product_id": product_id,
            "product": product,
            "category": category,
            "revenue_value": round(revenue_value, 2),
            "revenue": format_cny(revenue_value),
            "orders": orders,
            "units_sold": units_sold,
            "avg_score": round(avg_score, 2),
            "review_count": review_count,
            "negative_review_count": negative_count,
            "negative_review_rate": round(negative_rate, 4),
            "risk_hint": risk_hint,
            "promotion_hint": promotion_hint,
        }
        documents.append(
            ProductRAGDocument(
                id=hashlib.md5(product_id.encode("utf-8")).hexdigest(),
                product_id=product_id,
                product=product,
                category=category,
                text=text,
                metadata=metadata,
                vector=_hash_embedding(text),
            )
        )
    return documents


class ProductVectorStore:
    backend = "local"

    def rebuild(self, documents: list[ProductRAGDocument]) -> None:
        raise NotImplementedError

    def search(self, query: str, top_k: int) -> list[dict[str, Any]]:
        raise NotImplementedError


class LocalProductVectorStore(ProductVectorStore):
    backend = "local_hash_vector"

    def __init__(self) -> None:
        self._documents: list[ProductRAGDocument] = []

    def rebuild(self, documents: list[ProductRAGDocument]) -> None:
        self._documents = documents

    def search(self, query: str, top_k: int) -> list[dict[str, Any]]:
        query_vector = _hash_embedding(query)
        scored = [
            {
                "score": round(_cosine(query_vector, doc.vector), 6),
                "text": guard_retrieved_text(doc.text)["sanitized_text"],
                "metadata": doc.metadata,
            }
            for doc in self._documents
        ]
        return sorted(scored, key=lambda item: item["score"], reverse=True)[:top_k]


class MilvusProductVectorStore(ProductVectorStore):
    backend = "milvus"

    def __init__(self) -> None:
        try:
            from pymilvus import MilvusClient
        except ImportError as exc:
            raise RuntimeError("pymilvus is not installed") from exc

        RAG_DIR.mkdir(parents=True, exist_ok=True)
        settings = get_rag_settings(include_secret=True)
        uri = os.getenv("MERCHANTMIND_MILVUS_URI") or str(settings.get("milvus_uri") or "") or str(MILVUS_LITE_PATH)
        self.client = MilvusClient(uri=uri)
        self.uri = uri

    def rebuild(self, documents: list[ProductRAGDocument]) -> None:
        if self.client.has_collection(COLLECTION_NAME):
            self.client.drop_collection(COLLECTION_NAME)
        index_params = self.client.prepare_index_params()
        index_params.add_index(field_name="vector", index_type="FLAT", metric_type="COSINE")
        self.client.create_collection(
            collection_name=COLLECTION_NAME,
            dimension=VECTOR_DIMENSION,
            primary_field_name="id",
            id_type="string",
            vector_field_name="vector",
            metric_type="COSINE",
            index_params=index_params,
            auto_id=False,
            max_length=64,
        )
        rows = [
            {
                "id": doc.id,
                "vector": doc.vector,
                "text": doc.text,
                "metadata": json.dumps(doc.metadata, ensure_ascii=False),
            }
            for doc in documents
        ]
        if str(self.uri).endswith(".db"):
            self.client.insert(collection_name=COLLECTION_NAME, data=rows)
            return

        for index in range(0, len(rows), 1000):
            self.client.insert(collection_name=COLLECTION_NAME, data=rows[index : index + 1000])

    def search(self, query: str, top_k: int) -> list[dict[str, Any]]:
        results = self.client.search(
            collection_name=COLLECTION_NAME,
            data=[_hash_embedding(query)],
            limit=top_k,
            output_fields=["text", "metadata"],
        )
        hits = results[0] if results else []
        normalized: list[dict[str, Any]] = []
        for hit in hits:
            entity = hit.get("entity", {}) if isinstance(hit, dict) else {}
            metadata = entity.get("metadata", "{}")
            if isinstance(metadata, str):
                try:
                    metadata = json.loads(metadata)
                except json.JSONDecodeError:
                    metadata = {}
            normalized.append(
                {
                    "score": round(float(hit.get("distance", 0.0)), 6) if isinstance(hit, dict) else 0.0,
                    "text": entity.get("text", ""),
                    "metadata": metadata,
                }
            )
        return normalized


class BGEReranker:
    def __init__(self) -> None:
        settings = get_llm_settings(include_secret=True)
        rag_settings = get_rag_settings(include_secret=True)
        self.base_url = (
            os.getenv("MERCHANTMIND_RERANKER_BASE_URL")
            or str(rag_settings.get("reranker_base_url") or "")
            or str(settings.get("base_url") or "")
        )
        self.api_key = (
            os.getenv("MERCHANTMIND_RERANKER_API_KEY")
            or str(rag_settings.get("reranker_api_key") or "")
            or str(settings.get("api_key") or "")
        )
        self.model = (
            os.getenv("MERCHANTMIND_RERANKER_MODEL")
            or str(rag_settings.get("reranker_model") or "")
            or "bge-reranker-v2-m3"
        )
        self.enabled = bool(self.base_url and self.api_key)
        self.last_error: str | None = None

    def rerank(self, query: str, candidates: list[dict[str, Any]], top_k: int) -> list[dict[str, Any]]:
        safe_candidates = []
        for candidate in candidates:
            guard = guard_retrieved_text(str(candidate.get("text") or ""))
            next_candidate = dict(candidate)
            next_candidate["text"] = guard["sanitized_text"]
            if guard["findings"]:
                next_candidate["security"] = {
                    "risk_level": guard["risk_level"],
                    "categories": guard["categories"],
                }
            safe_candidates.append(next_candidate)
        candidates = safe_candidates

        if not self.enabled or not candidates:
            return self._local_rerank(query, candidates, top_k)

        body = {
            "model": self.model,
            "query": query,
            "documents": [item["text"] for item in candidates],
            "top_n": top_k,
        }
        request = urllib.request.Request(
            f"{self.base_url.rstrip('/')}/rerank",
            data=json.dumps(body, ensure_ascii=False).encode("utf-8"),
            headers={"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=30) as response:
                payload = json.loads(response.read().decode("utf-8"))
            ranked = payload.get("results") or payload.get("data") or []
            output: list[dict[str, Any]] = []
            for rank, item in enumerate(ranked[:top_k]):
                index = int(item.get("index", rank))
                if 0 <= index < len(candidates):
                    candidate = dict(candidates[index])
                    candidate["rerank_score"] = item.get("relevance_score", item.get("score"))
                    output.append(candidate)
            return output or self._local_rerank(query, candidates, top_k)
        except (urllib.error.URLError, TimeoutError, ValueError, KeyError, json.JSONDecodeError) as exc:
            self.last_error = str(exc)
            return self._local_rerank(query, candidates, top_k)

    def _local_rerank(self, query: str, candidates: list[dict[str, Any]], top_k: int) -> list[dict[str, Any]]:
        query_tokens = set(_tokenize(query))
        for candidate in candidates:
            text_tokens = set(_tokenize(candidate.get("text", "")))
            overlap = len(query_tokens & text_tokens)
            candidate["rerank_score"] = round(candidate.get("score", 0.0) + overlap * 0.02, 6)
        return sorted(candidates, key=lambda item: item.get("rerank_score", item.get("score", 0.0)), reverse=True)[:top_k]


class ProductRAGIndex:
    def __init__(self, store: DataStore) -> None:
        self.store_source = store.source
        self.store_loaded_at = store.loaded_at
        self.documents = build_product_documents(store)
        self.error: str | None = None
        self.vector_store: ProductVectorStore
        rag_settings = get_rag_settings(include_secret=False)
        wants_milvus = rag_settings.get("backend") == "milvus" or bool(rag_settings.get("milvus_uri"))
        if wants_milvus:
            try:
                self.vector_store = MilvusProductVectorStore()
            except RuntimeError as exc:
                self.error = str(exc)
                self.vector_store = LocalProductVectorStore()
            except Exception as exc:  # Milvus can fail when local lite storage is unavailable.
                self.error = str(exc)
                self.vector_store = LocalProductVectorStore()
        else:
            self.vector_store = LocalProductVectorStore()
        try:
            self.vector_store.rebuild(self.documents)
        except Exception as exc:
            self.error = f"{self.error}; {exc}" if self.error else str(exc)
            self.vector_store = LocalProductVectorStore()
            self.vector_store.rebuild(self.documents)
        self.reranker = BGEReranker()

    def search(self, query: str, top_k: int = 5) -> list[dict[str, Any]]:
        candidates = self.vector_store.search(query, max(top_k * 4, top_k))
        return self.reranker.rerank(query, candidates, top_k)

    def status(self) -> dict[str, Any]:
        return {
            "dataset_source": self.store_source,
            "dataset_loaded_at": self.store_loaded_at,
            "documents": len(self.documents),
            "vector_backend": self.vector_store.backend,
            "milvus_collection": COLLECTION_NAME if self.vector_store.backend == "milvus" else None,
            "embedding": "local_hash_embedding_384",
            "reranker": self.reranker.model if self.reranker.enabled else "local_keyword_rerank_fallback",
            "reranker_configured": self.reranker.enabled,
            "error": self.error or self.reranker.last_error,
        }


def ensure_product_rag(store: DataStore, force: bool = False) -> ProductRAGIndex:
    global _PRODUCT_INDEX
    with _LOCK:
        if (
            force
            or _PRODUCT_INDEX is None
            or _PRODUCT_INDEX.store_loaded_at != store.loaded_at
            or _PRODUCT_INDEX.store_source != store.source
        ):
            _PRODUCT_INDEX = ProductRAGIndex(store)
        return _PRODUCT_INDEX


def rebuild_product_rag(store: DataStore) -> dict[str, Any]:
    return ensure_product_rag(store, force=True).status()


def product_rag_status(store: DataStore) -> dict[str, Any]:
    return ensure_product_rag(store, force=False).status()


def search_product_rag(store: DataStore, query: str, top_k: int = 5) -> dict[str, Any]:
    guard = guard_user_query(query)
    if guard["decision"] == "block":
        return {
            "query": guard["sanitized_text"],
            "top_k": top_k,
            "backend": "security_guardrail",
            "reranker": "security_guardrail",
            "results": [],
            "security": guard,
        }

    query = str(guard["sanitized_text"])
    index = ensure_product_rag(store, force=False)
    results = index.search(query, top_k=top_k)
    return {
        "query": query,
        "top_k": top_k,
        "backend": index.vector_store.backend,
        "reranker": index.reranker.model if index.reranker.enabled else "local_keyword_rerank_fallback",
        "results": results,
    }
