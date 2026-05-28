from __future__ import annotations

import json
import os
from pathlib import Path
from threading import RLock
from typing import Any, Literal


BASE_DIR = Path(__file__).resolve().parent
CONFIG_DIR = BASE_DIR / "config"
CONFIG_PATH = CONFIG_DIR / "rag_settings.json"

RAGBackend = Literal["local", "milvus"]

DEFAULT_SETTINGS: dict[str, Any] = {
    "backend": "local",
    "milvus_uri": "",
    "embedding_model": "local-hash-embedding-384",
    "reranker_model": "bge-reranker-v2-m3",
    "reranker_base_url": "",
}

_LOCK = RLock()


def _masked(api_key: str | None) -> str | None:
    if not api_key:
        return None
    if len(api_key) <= 8:
        return "*" * len(api_key)
    return f"{api_key[:4]}...{api_key[-4:]}"


def _read_file_settings() -> dict[str, Any]:
    if not CONFIG_PATH.exists():
        return {}
    try:
        return json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return {}


def get_rag_settings(include_secret: bool = False) -> dict[str, Any]:
    with _LOCK:
        file_settings = _read_file_settings()

    backend = str(os.getenv("MERCHANTMIND_RAG_BACKEND") or file_settings.get("backend") or DEFAULT_SETTINGS["backend"])
    milvus_uri = str(os.getenv("MERCHANTMIND_MILVUS_URI") or file_settings.get("milvus_uri") or "")
    embedding_model = str(
        os.getenv("MERCHANTMIND_EMBEDDING_MODEL")
        or file_settings.get("embedding_model")
        or DEFAULT_SETTINGS["embedding_model"]
    )
    reranker_model = str(
        os.getenv("MERCHANTMIND_RERANKER_MODEL")
        or file_settings.get("reranker_model")
        or DEFAULT_SETTINGS["reranker_model"]
    )
    reranker_base_url = str(
        os.getenv("MERCHANTMIND_RERANKER_BASE_URL")
        or file_settings.get("reranker_base_url")
        or ""
    )
    reranker_api_key = str(
        os.getenv("MERCHANTMIND_RERANKER_API_KEY")
        or file_settings.get("reranker_api_key")
        or ""
    )

    payload = {
        "backend": "milvus" if backend == "milvus" or milvus_uri else "local",
        "milvus_uri": milvus_uri,
        "embedding_model": embedding_model,
        "reranker_model": reranker_model,
        "reranker_base_url": reranker_base_url,
        "reranker_configured": bool(reranker_base_url and reranker_api_key),
        "reranker_api_key_masked": _masked(reranker_api_key),
        "config_path": str(CONFIG_PATH),
    }
    if include_secret:
        payload["reranker_api_key"] = reranker_api_key
    return payload


def save_rag_settings(settings: dict[str, Any]) -> dict[str, Any]:
    backend = str(settings.get("backend") or DEFAULT_SETTINGS["backend"])
    milvus_uri = str(settings.get("milvus_uri") or "").strip()
    embedding_model = str(settings.get("embedding_model") or DEFAULT_SETTINGS["embedding_model"]).strip()
    reranker_model = str(settings.get("reranker_model") or DEFAULT_SETTINGS["reranker_model"]).strip()
    reranker_base_url = str(settings.get("reranker_base_url") or "").strip()
    reranker_api_key = str(settings.get("reranker_api_key") or "").strip()

    with _LOCK:
        existing = _read_file_settings()
        if not reranker_api_key:
            reranker_api_key = str(existing.get("reranker_api_key") or "")
        CONFIG_DIR.mkdir(parents=True, exist_ok=True)
        CONFIG_PATH.write_text(
            json.dumps(
                {
                    "backend": "milvus" if backend == "milvus" else "local",
                    "milvus_uri": milvus_uri,
                    "embedding_model": embedding_model,
                    "reranker_model": reranker_model,
                    "reranker_base_url": reranker_base_url,
                    "reranker_api_key": reranker_api_key,
                },
                ensure_ascii=False,
                indent=2,
            ),
            encoding="utf-8",
        )
    return get_rag_settings(include_secret=False)

