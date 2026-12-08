from pathlib import Path

import pytest
from cryptography.fernet import Fernet

from app.core.config import Settings

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATASET_PATH = PROJECT_ROOT / "data" / "Tender_Report_Question_Dataset.xlsx"


@pytest.fixture
def settings() -> Settings:
    return Settings(
        _env_file=None,
        jwt_secret="test-secret-that-is-at-least-32-characters",
        mongodb_uri="mongodb://localhost:27017",
        file_encryption_key=Fernet.generate_key().decode(),
        malware_scan_required=False,
        llm_base_url="https://llm.example.test/v1",
        llm_api_key="test-key",
        llm_model="test-chat",
        embedding_model="test-embed",
    )


@pytest.fixture
def dataset_path() -> Path:
    if not DATASET_PATH.exists():
        pytest.skip("question workbook not present")
    return DATASET_PATH
