"""Bid Query: contractor pre-bid query validation, workbook generation and the download endpoint."""

import io
import zipfile
from datetime import UTC, datetime
from types import SimpleNamespace

import openpyxl
import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from app.core.security import create_access_token
from app.main import create_app
from app.models.domain import Role
from app.schemas.bid_query import MAX_QUERIES, ContractorQueryRequest
from app.services.audit import AuditService
from app.services.bid_queries.contractor import build_contractor_workbook, build_filename
from tests.fakes import FakeAuditRepo, FakeStore
from tests.test_pretender import _settings


def _request(**overrides) -> dict:
    body = {
        "project_name": "SVKM's Sheth MA School at Andheri, Mumbai",
        "client_name": "Shri Vile Parle Kelawani Mandal",
        "work_name": "Civil work",
        "vendor_name": "Acme Builders Pvt Ltd",
        "queries": [
            {
                "description": "Eligibility criteria",
                "topic": "Similar work experience",
                "reference": "NIT clause 4.2, page 12",
                "tender_text": "The bidder shall have completed similar work.",
                "query": "Is a work order from a private client acceptable as experience?",
            }
        ],
    }
    body.update(overrides)
    return body


def _load(content: bytes):
    return openpyxl.load_workbook(io.BytesIO(content)).active


# -- validation -----------------------------------------------------------------------------------


def test_a_valid_request_is_accepted_and_trimmed():
    body = _request(vendor_name="   Acme Builders Pvt Ltd   ")
    parsed = ContractorQueryRequest.model_validate(body)
    assert parsed.vendor_name == "Acme Builders Pvt Ltd"
    assert len(parsed.queries) == 1


def test_a_query_needs_a_topic_and_a_query_text():
    body = _request()
    body["queries"][0]["query"] = "   "
    with pytest.raises(ValidationError):
        ContractorQueryRequest.model_validate(body)
    body = _request()
    body["queries"][0]["topic"] = ""
    with pytest.raises(ValidationError):
        ContractorQueryRequest.model_validate(body)


def test_optional_fields_may_be_blank():
    body = _request()
    body["queries"][0].update(description="", reference="", tender_text="")
    assert ContractorQueryRequest.model_validate(body).queries[0].reference == ""


def test_the_form_needs_at_least_one_and_at_most_the_limit_of_queries():
    with pytest.raises(ValidationError):
        ContractorQueryRequest.model_validate(_request(queries=[]))
    too_many = [_request()["queries"][0]] * (MAX_QUERIES + 1)
    with pytest.raises(ValidationError):
        ContractorQueryRequest.model_validate(_request(queries=too_many))


def test_control_characters_are_rejected():
    body = _request(vendor_name="Acme\x00Builders")
    with pytest.raises(ValidationError):
        ContractorQueryRequest.model_validate(body)


def test_unknown_fields_are_rejected():
    body = _request(unexpected="value")
    with pytest.raises(ValidationError):
        ContractorQueryRequest.model_validate(body)


def test_length_limits_are_enforced():
    body = _request()
    body["queries"][0]["query"] = "x" * 2001
    with pytest.raises(ValidationError):
        ContractorQueryRequest.model_validate(body)


# -- workbook -------------------------------------------------------------------------------------


def test_the_workbook_keeps_the_template_header_and_fills_the_values():
    workbook = ContractorQueryRequest.model_validate(_request())
    sheet = _load(build_contractor_workbook(workbook))
    assert sheet.title == "PRE-BID QUERY"
    assert sheet["A1"].value == "Project\t: SVKM's Sheth MA School at Andheri, Mumbai"
    assert sheet["B2"].value == "Shri Vile Parle Kelawani Mandal"
    assert sheet["B3"].value == "Civil work"
    assert sheet["C4"].value == "Acme Builders Pvt Ltd"
    assert sheet["A6"].value == "Sr. No."
    assert sheet["G6"].value == "Client Response"


def test_each_query_is_written_in_the_template_columns_and_the_client_response_is_left_blank():
    parsed = ContractorQueryRequest.model_validate(_request())
    sheet = _load(build_contractor_workbook(parsed))
    assert sheet["A8"].value == 1
    assert sheet["B8"].value == "Eligibility criteria"
    assert sheet["C8"].value == "Similar work experience"
    assert sheet["D8"].value == "NIT clause 4.2, page 12"
    assert sheet["E8"].value == "The bidder shall have completed similar work."
    assert sheet["F8"].value == "Is a work order from a private client acceptable as experience?"
    assert sheet["G8"].value is None


def test_more_queries_than_the_template_rows_extend_the_table_with_the_same_formatting():
    queries = [_request()["queries"][0] | {"topic": f"Topic {n}"} for n in range(25)]
    parsed = ContractorQueryRequest.model_validate(_request(queries=queries))
    sheet = _load(build_contractor_workbook(parsed))
    assert sheet["A32"].value == 25
    assert sheet["C32"].value == "Topic 24"
    assert sheet["F32"].border.left.style == sheet["F8"].border.left.style
    assert sheet["F32"].alignment.wrap_text == sheet["F8"].alignment.wrap_text


def test_text_that_looks_like_a_formula_is_stored_as_text():
    body = _request()
    body["queries"][0]["query"] = '=HYPERLINK("http://example.invalid","click")'
    body["queries"][0]["topic"] = "+1+1"
    sheet = _load(build_contractor_workbook(ContractorQueryRequest.model_validate(body)))
    assert sheet["F8"].value == '=HYPERLINK("http://example.invalid","click")'
    assert sheet["F8"].data_type == "s"
    assert sheet["C8"].value == "+1+1"
    assert sheet["C8"].data_type == "s"


def test_long_text_gets_a_taller_row_so_it_is_readable():
    body = _request()
    body["queries"][0]["query"] = "word " * 400
    sheet = _load(build_contractor_workbook(ContractorQueryRequest.model_validate(body)))
    assert sheet.row_dimensions[8].height > 100


def test_the_workbook_is_a_valid_zip_package():
    content = build_contractor_workbook(ContractorQueryRequest.model_validate(_request()))
    with zipfile.ZipFile(io.BytesIO(content)) as archive:
        assert archive.testzip() is None


def test_building_twice_gives_the_same_content_and_does_not_share_state():
    parsed = ContractorQueryRequest.model_validate(_request())
    first = _load(build_contractor_workbook(parsed))
    second = _load(build_contractor_workbook(parsed))
    assert first["F8"].value == second["F8"].value == parsed.queries[0].query
    assert first is not second


# -- file name ------------------------------------------------------------------------------------


def test_the_file_name_is_safe_and_dated():
    name = build_filename("Acme / Builders: <script>", datetime(2026, 10, 16, 10, 15, 0, tzinfo=UTC))
    assert name == "PRE-BID QUERIES - Acme _ Builders_ _script - 20261016-101500.xlsx"
    assert "/" not in name and "<" not in name


def test_an_empty_vendor_name_still_gives_a_usable_file_name():
    assert build_filename("...", datetime(2026, 1, 2, 3, 4, 5, tzinfo=UTC)).startswith(
        "PRE-BID QUERIES - Vendor - "
    )


# -- endpoint -------------------------------------------------------------------------------------


@pytest.fixture()
def client():
    settings = _settings()
    app = create_app(settings)
    store = FakeStore()
    app.state.container = SimpleNamespace(settings=settings, audit=AuditService(FakeAuditRepo(store)))
    return SimpleNamespace(
        http=TestClient(app),
        store=store,
        token={
            "Authorization": "Bearer "
            + create_access_token(username="analyst1", role=Role.ANALYST, settings=settings),
        },
    )


def test_the_endpoint_needs_a_token(client):
    response = client.http.post("/api/v1/bid-queries/contractor/workbook", json=_request())
    assert response.status_code == 401


def test_the_endpoint_returns_a_downloadable_workbook(client):
    response = client.http.post(
        "/api/v1/bid-queries/contractor/workbook", json=_request(), headers=client.token
    )
    assert response.status_code == 200
    assert response.headers["content-type"].startswith(
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
    assert response.headers["content-disposition"].startswith(
        'attachment; filename="PRE-BID QUERIES - Acme Builders Pvt Ltd - '
    )
    assert response.headers["cache-control"] == "no-store"
    assert response.content[:2] == b"PK"
    assert _load(response.content)["C4"].value == "Acme Builders Pvt Ltd"


def test_the_endpoint_rejects_an_invalid_form_with_a_validation_error(client):
    response = client.http.post(
        "/api/v1/bid-queries/contractor/workbook", json=_request(queries=[]), headers=client.token
    )
    assert response.status_code == 422


def test_the_endpoint_records_the_submission_in_the_audit_trail(client):
    client.http.post("/api/v1/bid-queries/contractor/workbook", json=_request(), headers=client.token)
    events = [entry["event"] for entry in client.store.audit]
    assert "bid_query.contractor_workbook" in events
