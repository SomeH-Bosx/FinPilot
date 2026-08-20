from __future__ import annotations

from functools import lru_cache

from app.core.config import Settings, get_settings
from app.llm.base import LLMProvider
from app.llm.dashscope import DashScopeProvider
from app.llm.deepseek import DeepSeekProvider
from app.llm.ollama import OllamaProvider


def build_provider(settings: Settings | None = None) -> LLMProvider:
    cfg = settings or get_settings()
    if cfg.llm_provider == "ollama":
        return OllamaProvider(
            base_url=cfg.ollama_base_url,
            model=cfg.ollama_model,
        )
    if cfg.llm_provider == "dashscope":
        return DashScopeProvider(
            base_url=cfg.dashscope_base_url,
            api_key=cfg.dashscope_api_key,
            model=cfg.dashscope_model,
        )
    if cfg.llm_provider == "deepseek":
        return DeepSeekProvider(
            base_url=cfg.deepseek_base_url,
            api_key=cfg.deepseek_api_key,
            model=cfg.deepseek_model,
        )
    raise ValueError(f"Unsupported LLM_PROVIDER: {cfg.llm_provider}")


@lru_cache
def get_provider() -> LLMProvider:
    return build_provider()


def reset_provider_cache() -> None:
    get_provider.cache_clear()
    get_settings.cache_clear()
