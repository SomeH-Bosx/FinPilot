from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(BACKEND_ROOT / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_env: str = "development"
    enable_demo_apis: bool = True

    database_path: str = str(BACKEND_ROOT / "data" / "finpilot.db")

    llm_provider: Literal["ollama", "dashscope", "deepseek"] = "ollama"

    ollama_base_url: str = "http://127.0.0.1:11434"
    ollama_model: str = "qwen3.5:2b"

    dashscope_api_key: str = ""
    dashscope_model: str = "qwen-turbo"
    dashscope_base_url: str = (
        "https://dashscope.aliyuncs.com/compatible-mode/v1"
    )

    deepseek_api_key: str = ""
    deepseek_model: str = "deepseek-chat"
    deepseek_base_url: str = "https://api.deepseek.com"

    wechat_app_id: str = ""
    wechat_app_secret: str = ""
    auth_secret: str = "dev-insecure-change-me-in-production"


@lru_cache
def get_settings() -> Settings:
    return Settings()
