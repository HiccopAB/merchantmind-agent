from __future__ import annotations

import json
import os
from pathlib import Path
from threading import RLock
from typing import Any, Literal


BASE_DIR = Path(__file__).resolve().parent
CONFIG_DIR = BASE_DIR / "config"
CONFIG_PATH = CONFIG_DIR / "llm_settings.json"

Provider = Literal["mock", "openai", "deepseek", "gemini", "openai_compatible"]

DEFAULT_SETTINGS: dict[str, Any] = {
    "provider": "mock",
    "model": "mock-merchantmind",
    "base_url": "",
    "temperature": 0.2,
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


def _env_api_key(provider: str) -> str | None:
    if provider == "openai":
        return os.getenv("OPENAI_API_KEY")
    if provider == "deepseek":
        return os.getenv("DEEPSEEK_API_KEY")
    if provider == "gemini":
        return os.getenv("GEMINI_API_KEY")
    return os.getenv("OPENAI_API_KEY") or os.getenv("DEEPSEEK_API_KEY") or os.getenv("GEMINI_API_KEY")


def get_llm_settings(include_secret: bool = False) -> dict[str, Any]:
    with _LOCK:
        file_settings = _read_file_settings()

    provider = str(
        os.getenv("MERCHANTMIND_LLM_PROVIDER")
        or file_settings.get("provider")
        or DEFAULT_SETTINGS["provider"]
    )
    model = str(os.getenv("MERCHANTMIND_LLM_MODEL") or file_settings.get("model") or DEFAULT_SETTINGS["model"])
    base_url = str(os.getenv("MERCHANTMIND_LLM_BASE_URL") or file_settings.get("base_url") or "")
    api_key = _env_api_key(provider) or file_settings.get("api_key") or ""
    temperature = float(file_settings.get("temperature", DEFAULT_SETTINGS["temperature"]))

    configured = bool(api_key) and provider != "mock"
    payload = {
        "provider": provider if configured else "mock",
        "model": model,
        "base_url": base_url,
        "temperature": temperature,
        "configured": configured,
        "api_key_masked": _masked(api_key),
        "config_path": str(CONFIG_PATH),
    }
    if include_secret:
        payload["api_key"] = api_key
    return payload


def save_llm_settings(settings: dict[str, Any]) -> dict[str, Any]:
    provider = str(settings.get("provider") or "mock")
    model = str(settings.get("model") or DEFAULT_SETTINGS["model"])
    base_url = str(settings.get("base_url") or "")
    temperature = float(settings.get("temperature", DEFAULT_SETTINGS["temperature"]))
    api_key = str(settings.get("api_key") or "").strip()

    with _LOCK:
        existing = _read_file_settings()
        if not api_key:
            api_key = str(existing.get("api_key") or "")
        CONFIG_DIR.mkdir(parents=True, exist_ok=True)
        CONFIG_PATH.write_text(
            json.dumps(
                {
                    "provider": provider,
                    "model": model,
                    "base_url": base_url,
                    "temperature": temperature,
                    "api_key": api_key,
                },
                ensure_ascii=False,
                indent=2,
            ),
            encoding="utf-8",
        )
    return get_llm_settings(include_secret=False)
