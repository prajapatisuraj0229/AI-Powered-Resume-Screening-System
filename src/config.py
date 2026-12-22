"""Application configuration loaded from environment variables."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import List, Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    """Typed, environment-driven application settings."""

    model_config = SettingsConfigDict(
        env_file=PROJECT_ROOT / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    # Application
    app_env: Literal["development", "staging", "production", "test"] = "development"
    app_host: str = "127.0.0.1"
    app_port: int = 8000
    streamlit_port: int = 8501
    api_base_url: str = "http://127.0.0.1:8000"
    log_level: str = "INFO"

    # File security
    max_upload_size_mb: float = Field(default=10.0, gt=0, le=50)
    max_batch_files: int = Field(default=25, ge=1, le=100)
    allowed_extensions: str = ".pdf,.docx,.txt"

    # Paths
    taxonomy_path: Path = PROJECT_ROOT / "data" / "skill_taxonomy.json"
    synthetic_resumes_dir: Path = PROJECT_ROOT / "data" / "synthetic_samples" / "resumes"
    synthetic_jds_dir: Path = PROJECT_ROOT / "data" / "synthetic_samples" / "job_descriptions"

    # Embeddings
    embedding_model_name: str = "sentence-transformers/all-MiniLM-L6-v2"
    enable_semantic_embeddings: bool = True

    # Default hybrid scoring weights (normalized at scoring time)
    weight_semantic: float = Field(default=0.45, ge=0.0, le=1.0)
    weight_required_skills: float = Field(default=0.40, ge=0.0, le=1.0)
    weight_evidence: float = Field(default=0.15, ge=0.0, le=1.0)

    # Optional LLM configuration
    llm_provider: Literal["none", "openai_compatible", "ollama"] = "none"
    allow_external_llm_transmission: bool = False
    llm_api_key: str = ""
    llm_base_url: str = "https://api.openai.com/v1"
    llm_model: str = "gpt-4o-mini"
    ollama_base_url: str = "http://127.0.0.1:11434"
    ollama_model: str = "llama3.2:3b"

    # Optional API authentication
    api_auth_enabled: bool = False
    api_auth_key: str = ""

    @property
    def max_upload_size_bytes(self) -> int:
        return int(self.max_upload_size_mb * 1024 * 1024)

    @property
    def allowed_extensions_set(self) -> set[str]:
        return {
            ext.strip().lower() if ext.strip().startswith(".") else f".{ext.strip().lower()}"
            for ext in self.allowed_extensions.split(",")
            if ext.strip()
        }

    @property
    def normalized_weights(self) -> dict[str, float]:
        total = self.weight_semantic + self.weight_required_skills + self.weight_evidence
        if total <= 0:
            return {"semantic": 0.45, "required_skills": 0.40, "evidence": 0.15}
        return {
            "semantic": round(self.weight_semantic / total, 4),
            "required_skills": round(self.weight_required_skills / total, 4),
            "evidence": round(self.weight_evidence / total, 4),
        }

    @property
    def external_llm_ready(self) -> bool:
        return (
            self.llm_provider == "openai_compatible"
            and self.allow_external_llm_transmission
            and bool(self.llm_api_key.strip())
        )

    @property
    def local_llm_ready(self) -> bool:
        return self.llm_provider == "ollama" and bool(self.ollama_base_url.strip())

    def sanitized_summary(self) -> dict[str, object]:
        """Return non-sensitive config summary safe for logs and /health."""
        return {
            "app_env": self.app_env,
            "max_upload_size_mb": self.max_upload_size_mb,
            "allowed_extensions": sorted(self.allowed_extensions_set),
            "embedding_model_name": self.embedding_model_name,
            "enable_semantic_embeddings": self.enable_semantic_embeddings,
            "llm_provider": self.llm_provider,
            "allow_external_llm_transmission": self.allow_external_llm_transmission,
            "llm_configured": self.external_llm_ready or self.local_llm_ready,
            "api_auth_enabled": self.api_auth_enabled,
        }


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached Settings instance."""
    return Settings()
