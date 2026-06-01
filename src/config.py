from __future__ import annotations

from pathlib import Path
from typing import Literal

from pydantic import Field, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parent.parent

LLMProvider = Literal["groq", "ollama", "mock"]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=PROJECT_ROOT / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
        populate_by_name=True,
    )

    hf_dataset_id: str = Field(
        default="ManikaSaini/zomato-restaurant-recommendation",
        alias="HF_DATASET_ID",
    )
    data_path: Path = Field(
        default=PROJECT_ROOT / "data" / "restaurants.parquet",
        alias="DATA_PATH",
    )

    # LLM
    llm_provider: LLMProvider = Field(default="groq", alias="LLM_PROVIDER")
    llm_api_key: str | None = Field(default=None, alias="LLM_API_KEY")
    llm_model: str = Field(default="llama-3.1-8b-instant", alias="LLM_MODEL")
    llm_timeout_seconds: float = Field(default=30.0, alias="LLM_TIMEOUT_SECONDS")
    llm_max_retries: int = Field(default=3, alias="LLM_MAX_RETRIES")
    llm_retry_backoff_seconds: float = Field(
        default=2.0, alias="LLM_RETRY_BACKOFF_SECONDS"
    )
    ollama_base_url: str = Field(
        default="http://localhost:11434", alias="OLLAMA_BASE_URL"
    )

    # Application
    max_candidates: int = Field(default=30, alias="MAX_CANDIDATES")
    default_top_k: int = Field(default=5, alias="DEFAULT_TOP_K")
    schema_version: int = Field(default=1, alias="SCHEMA_VERSION")
    budget_low_max: int = Field(default=500, alias="BUDGET_LOW_MAX")
    budget_medium_max: int = Field(default=1500, alias="BUDGET_MEDIUM_MAX")

    # Logging & sanitization
    log_level: str = Field(default="INFO", alias="LOG_LEVEL")
    additional_max_length: int = Field(default=200, alias="ADDITIONAL_MAX_LENGTH")
    additional_max_tags: int = Field(default=10, alias="ADDITIONAL_MAX_TAGS")

    @field_validator("data_path", mode="before")
    @classmethod
    def resolve_data_path(cls, value: object) -> object:
        if isinstance(value, str):
            path = Path(value)
            if not path.is_absolute():
                return PROJECT_ROOT / path
            return path
        return value

    @field_validator("max_candidates", "default_top_k", "llm_max_retries")
    @classmethod
    def must_be_positive(cls, value: int) -> int:
        if value < 1:
            raise ValueError("must be >= 1")
        return value

    @field_validator("llm_timeout_seconds")
    @classmethod
    def must_be_positive_float(cls, value: float) -> float:
        if value <= 0:
            raise ValueError("must be > 0")
        return value

    @field_validator("llm_retry_backoff_seconds")
    @classmethod
    def must_be_non_negative_float(cls, value: float) -> float:
        if value < 0:
            raise ValueError("must be >= 0")
        return value

    @model_validator(mode="after")
    def validate_paths(self) -> Settings:
        if self.data_path.exists() and self.data_path.is_dir():
            raise ValueError(f"DATA_PATH must be a file, not a directory: {self.data_path}")
        return self

    def ensure_data_dir(self) -> None:
        self.data_path.parent.mkdir(parents=True, exist_ok=True)

    def validate_llm_config(self, provider: LLMProvider | None = None) -> None:
        """Validate provider-specific requirements. Call before LLM usage."""
        selected = provider or self.llm_provider

        if selected == "groq" and not self.llm_api_key:
            raise ValueError(
                "LLM_API_KEY is required when LLM_PROVIDER=groq. "
                "Set it in .env or switch to LLM_PROVIDER=ollama for local development."
            )

        if selected not in ("groq", "ollama", "mock"):
            raise ValueError(
                f"Unsupported LLM_PROVIDER '{selected}'. Use groq, ollama, or mock."
            )

    def redacted_dict(self) -> dict:
        """Settings snapshot safe for logs (secrets redacted)."""
        data = self.model_dump()
        if data.get("llm_api_key"):
            data["llm_api_key"] = "***REDACTED***"
        return data


_settings: Settings | None = None


def get_settings() -> Settings:
    global _settings
    if _settings is None:
        _settings = Settings()
    return _settings


def reset_settings() -> None:
    """Reset cached settings (for tests)."""
    global _settings
    _settings = None
