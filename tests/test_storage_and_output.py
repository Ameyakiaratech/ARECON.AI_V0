import asyncio
from pathlib import Path

import pytest

from app.core.errors import LLMNotConfiguredError
from app.services.ai.gateway import CallBudget, LLMGateway, apply_embedding_prefix
from app.services.ingestion.file_vault import FileVault, VaultError
from app.services.reporting.output import OutputWriter, folder_name_for
from tests.fakes import FakeGridFSBucket


def test_nomic_model_gets_task_prefixes_and_other_models_do_not():
    assert apply_embedding_prefix("nomic-embed-text:latest", "bid security", "document") == (
        "search_document: bid security"
    )
    assert apply_embedding_prefix("nomic-embed-text", "who is the employer?", "query") == (
        "search_query: who is the employer?"
    )
    assert apply_embedding_prefix("text-embedding-3-small", "hello", "query") == "hello"


def test_call_budget_stops_runaway_jobs():
    budget = CallBudget(2)
    budget.consume()
    budget.consume()
    with pytest.raises(Exception, match="budget"):
        budget.consume()


def test_embedding_gateway_needs_no_api_key_for_ollama(settings):
    local = settings.model_copy(
        update={"embedding_api_key": None, "embedding_base_url": "http://localhost:11434/v1"}
    )
    gateway = LLMGateway(local)
    assert gateway._require_embedding() == {}  # no Authorization header for local Ollama
    asyncio.run(gateway.close())


def test_chat_gateway_needs_no_key_for_local_ollama(settings):
    local = settings.model_copy(
        update={"llm_api_key": None, "llm_base_url": "http://localhost:11434/v1", "llm_model": "qwen2.5:3b"}
    )
    gateway = LLMGateway(local)
    assert gateway._require_chat() == {}  # no Authorization header for local Ollama
    asyncio.run(gateway.close())


def test_chat_gateway_refuses_to_run_without_a_model(settings):
    unconfigured = settings.model_copy(update={"llm_model": ""})
    gateway = LLMGateway(unconfigured)
    with pytest.raises(LLMNotConfiguredError, match="LLM_MODEL"):
        gateway._require_chat()
    asyncio.run(gateway.close())


def test_vault_round_trip_is_encrypted_at_rest(settings):
    bucket = FakeGridFSBucket()
    vault = FileVault(bucket, settings.file_encryption_key.get_secret_value())
    file_id = asyncio.run(
        vault.put("notice.pdf", b"%PDF-1.4 secret tender text", kind="tender_document", tender_id="T1")
    )
    assert b"secret tender text" not in bucket.files[file_id]
    assert asyncio.run(vault.get(file_id)) == b"%PDF-1.4 secret tender text"


def test_vault_rejects_malformed_ids_and_wrong_keys(settings):
    from cryptography.fernet import Fernet

    bucket = FakeGridFSBucket()
    vault = FileVault(bucket, settings.file_encryption_key.get_secret_value())
    file_id = asyncio.run(vault.put("a.pdf", b"data", kind="tender_document", tender_id="T1"))
    other = FileVault(bucket, Fernet.generate_key().decode())
    with pytest.raises(VaultError):
        asyncio.run(other.get(file_id))
    with pytest.raises(VaultError):
        asyncio.run(vault.get("not-an-object-id"))


def test_tender_names_become_safe_folder_names():
    assert folder_name_for("Mahad Colony / Birla: Opus?") == "Mahad Colony _ Birla_ Opus"
    assert folder_name_for("   ...   ") == "tender"
    assert len(folder_name_for("x" * 300)) <= 80


def test_output_folder_collisions_get_an_id_suffix(tmp_path: Path):
    writer = OutputWriter(tmp_path)
    first = writer.choose_folder("Notice", "abcdef12-0000")
    assert first == "Notice"
    writer.write(first, {"report_v1.pdf": b"x"})
    second = writer.choose_folder("Notice", "99999999-1111")
    assert second == "Notice_99999999"


def test_output_writer_refuses_to_escape_its_root(tmp_path: Path):
    writer = OutputWriter(tmp_path / "output")
    with pytest.raises(ValueError):
        writer.write("../../escape", {"x.txt": b"x"})
