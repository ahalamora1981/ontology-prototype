"""Configuration loader reading ontology-prototype/.env (supports OPENCODE_GO_* variables)."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlparse

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DOMAINS_DIR = PROJECT_ROOT / "domains"
BACKEND_DIR = PROJECT_ROOT / "backend"
DATA_DIR = BACKEND_DIR / "data"
CACHE_DIR = BACKEND_DIR / ".cache"

load_dotenv(PROJECT_ROOT / ".env", override=False)


def _derive_systemone_url(base_url: str) -> str:
    """Derive TypeSafe System One endpoint from OPENCODE_GO_BASE_URL if not explicitly overridden."""
    explicit = os.getenv("OPENCODE_GO_DECISION_URL", "").strip()
    if explicit:
        return explicit.rstrip("/")
    parsed = urlparse(base_url)
    origin = f"{parsed.scheme}://{parsed.netloc}" if parsed.scheme and parsed.netloc else "https://opencode.ai"
    return f"{origin}/inference/systemone/v1/systemone"


@dataclass(frozen=True)
class Settings:
    llm_base_url: str
    llm_api_key: str
    llm_model: str
    decision_url: str
    decision_model: str
    embedding_base_url: str
    embedding_api_key: str
    embedding_model: str
    embedding_dimensions: int
    llm_temperature: float
    llm_timeout_seconds: float
    app_access_pin: str = ""
    user_agent: str = "ontology-prototype/1.0"

    @classmethod
    def from_env(cls) -> "Settings":
        base_url = (
            os.getenv("OPENCODE_GO_BASE_URL")
            or os.getenv("LLM_BASE_URL")
            or "https://opencode.ai/inference/openai/v1"
        ).strip().rstrip("/")
        api_key = (
            os.getenv("OPENCODE_GO_API_KEY")
            or os.getenv("LLM_API_KEY")
            or ""
        ).strip()
        llm_model = (
            os.getenv("OPENCODE_GO_LLM_MODEL")
            or os.getenv("LLM_MODEL")
            or "opencode-go/deepseek-v4.1-flash"
        ).strip()
        decision_model = (
            os.getenv("OPENCODE_GO_DECISION_MODEL")
            or os.getenv("DECISION_MODEL")
            or "opencode-go/jev-1.16"
        ).strip()
        emb_base = (
            os.getenv("EMBEDDING_BASE_URL")
            or base_url
        ).strip().rstrip("/")
        emb_key = (
            os.getenv("EMBEDDING_API_KEY")
            or api_key
        ).strip()
        emb_model = (
            os.getenv("OPENCODE_GO_EMBEDDING_MODEL")
            or os.getenv("EMBEDDING_MODEL")
            or "opencode-go/qwen3-embedding-8b"
        ).strip()

        return cls(
            llm_base_url=base_url,
            llm_api_key=api_key,
            llm_model=llm_model,
            decision_url=_derive_systemone_url(base_url),
            decision_model=decision_model,
            embedding_base_url=emb_base,
            embedding_api_key=emb_key,
            embedding_model=emb_model,
            embedding_dimensions=int(os.getenv("EMBEDDING_DIMENSIONS", "512")),
            llm_temperature=float(os.getenv("LLM_TEMPERATURE", "0.1")),
            llm_timeout_seconds=float(os.getenv("LLM_TIMEOUT_SECONDS", "60")),
            app_access_pin=os.getenv("APP_ACCESS_PIN", "").strip(),
        )


settings = Settings.from_env()
