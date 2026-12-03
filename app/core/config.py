"""Application configuration loaded from environment variables / .env."""

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field, SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # --- Application -------------------------------------------------------
    app_env: Literal["dev", "test", "prod"] = "dev"
    app_name: str = "Arecon Tender Analysis"
    log_level: str = "INFO"

    # --- Authentication ----------------------------------------------------
    jwt_secret: SecretStr
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 60
    login_rate_limit_per_minute: int = 10

    # --- MongoDB Atlas -----------------------------------------------------
    mongodb_uri: SecretStr
    mongodb_db_name: str = "tender_analysis"
    # Separate, read-only Atlas user for the security-layer broker (least privilege).
    # Falls back to mongodb_uri when unset (POC only; must be set in production).
    mongodb_broker_uri: SecretStr | None = None

    # --- LLM gateway (any OpenAI-compatible endpoint, e.g. apinex) ---------
    llm_base_url: str = ""
    llm_api_key: SecretStr | None = None
    llm_model: str = ""
    # Embeddings run on a separate endpoint (local Ollama by default, OpenAI-compatible API).
    embedding_base_url: str = "http://localhost:11434/v1"
    embedding_api_key: SecretStr | None = None  # optional; Ollama needs no key
    embedding_model: str = "nomic-embed-text:latest"
    llm_timeout_seconds: float = 60.0
    llm_json_mode: bool = True
    llm_concurrency: int = 5
    llm_max_calls_per_job: int = 6000

    # --- Storage & upload security (Gate 0) --------------------------------
    output_dir: Path = Path("output")  # decrypted reports and analysis, one folder per tender
    file_encryption_key: SecretStr
    max_upload_mb: int = 50
    allowed_extensions: list[str] = Field(default_factory=lambda: ["pdf", "docx", "xlsx"])
    clamav_host: str | None = None
    clamav_port: int = 3310
    malware_scan_required: bool = True

    # --- OCR ---------------------------------------------------------------
    ocr_enabled: bool = False
    ocr_min_confidence: float = 60.0
    tesseract_cmd: str | None = None

    # --- Indexing & retrieval ----------------------------------------------
    chunk_words: int = 180
    chunk_overlap_words: int = 30
    retrieval_top_k: int = 6
    max_excerpt_chars: int = 6000
    answerability_min_score: float = 0.25
    quote_match_threshold: int = 90

    # --- Pre-tender analysis (Module 1) ------------------------------------
    # Model for pre-tender calls only. Ollama's default context is short, so use a model variant created
    # with a larger num_ctx (see docs/pretender-module.md). Unset = LLM_MODEL.
    pretender_llm_model: str | None = None
    pretender_max_documents: int = 10
    # A bid deadline this many days away or less is flagged as urgent (open decision for Arecon).
    pretender_urgent_days: int = 7

    # --- Question generation (Gate 1) --------------------------------------
    generated_questions_per_domain: int = 50
    # Optional cap on bank questions answered per tender (None = all). POC uses 20.
    question_bank_limit: int | None = None
    duplicate_similarity: float = 0.85

    # --- Masking (minimise & redact) ---------------------------------------
    mask_client_names: list[str] = Field(default_factory=list)

    # --- Report branding (template in app/services/reporting/templates) ---
    report_organisation: str = "Kiaratech Solutions"
    report_classification: str = "Strictly Confidential"
    # Logo on the cover. Unset = bundled Kiaratech logo. Do not use client or consultant logos.
    report_logo_path: Path | None = None

    @model_validator(mode="after")
    def _check_security_settings(self) -> "Settings":
        if len(self.jwt_secret.get_secret_value()) < 32:
            raise ValueError("JWT_SECRET must be at least 32 characters")
        if not 0 < self.answerability_min_score < 1:
            raise ValueError("ANSWERABILITY_MIN_SCORE must be between 0 and 1")
        if self.chunk_overlap_words >= self.chunk_words:
            raise ValueError("CHUNK_OVERLAP_WORDS must be smaller than CHUNK_WORDS")
        return self

    @property
    def max_upload_bytes(self) -> int:
        return self.max_upload_mb * 1024 * 1024


@lru_cache
def get_settings() -> Settings:
    return Settings()  # type: ignore[call-arg]
