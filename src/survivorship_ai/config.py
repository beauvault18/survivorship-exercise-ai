"""Application configuration loaded from environment and YAML files."""

from __future__ import annotations

from pathlib import Path
from functools import lru_cache

import yaml
from pydantic_settings import BaseSettings
from pydantic import Field


PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
CONFIGS_DIR = PROJECT_ROOT / "configs"
DATA_DIR = PROJECT_ROOT / "data"


class Settings(BaseSettings):
    """Environment-based settings (loaded from .env)."""

    # Embedding
    embedding_provider: str = Field(default="local", description="'openai' or 'local'")
    embedding_model: str = Field(default="sentence-transformers/all-MiniLM-L6-v2")
    openai_api_key: str = Field(default="")

    # Vector DB
    vector_db: str = Field(default="chroma", description="'chroma', 'weaviate', 'pinecone'")
    chroma_path: str = Field(default="data/chroma")

    # LLM
    llm_provider: str = Field(default="openai", description="'openai' or 'anthropic'")
    llm_model: str = Field(default="gpt-4o")
    anthropic_api_key: str = Field(default="")

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8", "extra": "ignore"}


@lru_cache
def get_settings() -> Settings:
    return Settings()


def load_sources_config() -> dict:
    """Load configs/sources.yaml."""
    path = CONFIGS_DIR / "sources.yaml"
    with open(path) as f:
        return yaml.safe_load(f)


def load_filters_config() -> dict:
    """Load configs/filters.yaml."""
    path = CONFIGS_DIR / "filters.yaml"
    with open(path) as f:
        return yaml.safe_load(f)
