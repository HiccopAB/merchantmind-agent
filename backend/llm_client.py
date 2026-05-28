from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Any

from llm_settings import get_llm_settings


MOCK_MESSAGE = "Mock insight: 已基于后端结构化指标完成分析。配置 API Key 后，这里会切换为真实模型总结。"


@dataclass(frozen=True)
class LLMClient:
    provider: str
    api_key: str | None
    model: str = "mock-merchantmind"
    base_url: str = ""
    temperature: float = 0.2

    def generate(self, prompt: str, context: dict[str, Any] | None = None) -> str:
        if not self.api_key:
            return MOCK_MESSAGE

        if self.provider in {"openai", "deepseek", "openai_compatible"}:
            return self._generate_openai_compatible(prompt, context)
        if self.provider == "gemini":
            return "Gemini 配置已保存；当前版本先保留 mock fallback，后续可接 Gemini REST 接口。"
        return "Mock insight: 当前 provider 未启用真实调用。"

    def _endpoint(self) -> str:
        if self.base_url:
            return self.base_url.rstrip("/")
        if self.provider == "deepseek":
            return "https://api.deepseek.com"
        return "https://api.openai.com/v1"

    def _generate_openai_compatible(self, prompt: str, context: dict[str, Any] | None = None) -> str:
        body = {
            "model": self.model,
            "temperature": self.temperature,
            "messages": [
                {
                    "role": "system",
                    "content": (
                        "你是 MerchantMind Agent 的经营分析总结器。只能基于输入的结构化证据回答，"
                        "不要编造不存在的数据。"
                    ),
                },
                {
                    "role": "user",
                    "content": json.dumps({"prompt": prompt, "context": context or {}}, ensure_ascii=False),
                },
            ],
        }
        request = urllib.request.Request(
            f"{self._endpoint()}/chat/completions",
            data=json.dumps(body, ensure_ascii=False).encode("utf-8"),
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=30) as response:
                payload = json.loads(response.read().decode("utf-8"))
            return payload["choices"][0]["message"]["content"]
        except (urllib.error.URLError, KeyError, IndexError, json.JSONDecodeError) as exc:
            return f"Mock insight: LLM 调用失败，已回退到本地总结。错误：{exc}"


def get_llm_client() -> LLMClient:
    settings = get_llm_settings(include_secret=True)
    provider = str(settings.get("provider") or os.getenv("MERCHANTMIND_LLM_PROVIDER", "mock"))
    api_key = (
        settings.get("api_key")
        or os.getenv("OPENAI_API_KEY")
        or os.getenv("GEMINI_API_KEY")
        or os.getenv("DEEPSEEK_API_KEY")
    )
    if not api_key:
        provider = "mock"
    return LLMClient(
        provider=provider,
        api_key=api_key,
        model=str(settings.get("model") or "mock-merchantmind"),
        base_url=str(settings.get("base_url") or ""),
        temperature=float(settings.get("temperature") or 0.2),
    )
