"""HTTP tests for the pre-tender routes: auth, roles, status codes, the Module 2 stage gate and the workflow.

The app is built with create_app() but its lifespan is not run, so the container is composed from the
in-memory fakes. No MongoDB or network is needed.
"""

import asyncio
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.core.security import create_access_token
from app.main import create_app
from app.models.domain import Role
from app.services.audit import AuditService
from app.services.ingestion.file_vault import FileVault
from app.services.pretender.service import PreTenderService, run_id_from_job
from app.services.reporting.output import OutputWriter
from app.services.tenders import TenderService
from tests.fakes import FakeAuditRepo, FakeGridFSBucket, FakeStore, FakeTenderRepo
from tests.fakes_pretender import (
    FakeAnswerRepo,
    FakeBankRepo,
    FakeOllama,
    FakeProjectRepo,
    FakeQueue,
    FakeReportRepo,
    FakeRunRepo,
    PreStore,
)
from tests.test_pretender import NIT_LINES, _docx, _settings


def _build(tmp_path, settings: Settings | None = None):  # noqa: ANN001, ANN201
    settings = settings or _settings()
    pre_store = PreStore()
    fake_store = FakeStore()
    queue = FakeQueue(pre_store)
    audit = AuditService(FakeAuditRepo(fake_store))
    vault = FileVault(FakeGridFSBucket(), settings.file_encryption_key.get_secret_value())
    pretender = PreTenderService(
        settings=settings,
        projects=FakeProjectRepo(pre_store),
        runs=FakeRunRepo(pre_store),
        answers=FakeAnswerRepo(pre_store),
        reports=FakeReportRepo(pre_store),
        banks=FakeBankRepo(pre_store),
        vault=vault,
        gateway=FakeOllama(),
        audit=audit,
        queue=queue,
        output=OutputWriter(tmp_path / "output"),
    )
    asyncio.run(pretender.ensure_default_bank())
    tenders = TenderService(
        tenders=FakeTenderRepo(fake_store),
        vault=vault,
        settings=settings,
        audit=audit,
        queue=queue,
        projects=FakeProjectRepo(pre_store),
    )
    app = create_app(settings)
    app.state.container = SimpleNamespace(settings=settings, pretender=pretender, tenders=tenders, jobs=queue)
    return app, pre_store


def _token(settings: Settings, username: str, role: Role) -> dict[str, str]:
    return {"Authorization": f"Bearer {create_access_token(username=username, role=role, settings=settings)}"}


@pytest.fixture()
def env(tmp_path):  # noqa: ANN001, ANN201
    settings = _settings()
    app, store = _build(tmp_path, settings)
    return SimpleNamespace(
        client=TestClient(app),
        app=app,
        settings=settings,
        store=store,
        analyst=_token(settings, "analyst1", Role.ANALYST),
        other=_token(settings, "analyst2", Role.ANALYST),
        reviewer=_token(settings, "reviewer1", Role.REVIEWER),
        admin=_token(settings, "admin", Role.ADMIN),
    )


DOCX_TYPE = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"


def _create_project(env, name: str = "Mahad Colony Phase 2") -> str:  # noqa: ANN001
    response = env.client.post("/api/v1/projects", json={"name": name}, headers=env.analyst)
    assert response.status_code == 201, response.text
    return response.json()["id"]


def _upload(env, project_id: str, headers: dict[str, str] | None = None):  # noqa: ANN001
    return env.client.post(
        f"/api/v1/projects/{project_id}/pre-tender/documents",
        files=[("files", ("NIT.docx", _docx(NIT_LINES), DOCX_TYPE))],
        headers=headers or env.analyst,
    )


def test_routes_require_a_token(env):
    assert env.client.get("/api/v1/projects").status_code == 401


def test_reviewers_can_read_but_not_create_projects(env):
    assert env.client.get("/api/v1/projects", headers=env.reviewer).status_code == 200
    assert env.client.post("/api/v1/projects", json={"name": "No"}, headers=env.reviewer).status_code == 403


def test_end_to_end_flow_over_http(env):
    project_id = _create_project(env)
    upload = _upload(env, project_id)
    assert upload.status_code == 200 and upload.json()["files"][0]["name"] == "NIT.docx"

    run = env.client.post(f"/api/v1/projects/{project_id}/pre-tender/analysis", headers=env.analyst)
    assert run.status_code == 202 and run.json()["status"] == "queued"
    assert env.store.jobs == [f"pretender:{run.json()['id']}"]

    # The worker runs the queued job; here the service is called directly with the queued run.
    asyncio.run(env.app.state.container.pretender.run_analysis(run_id_from_job(env.store.jobs[0])))

    detail = env.client.get(f"/api/v1/projects/{project_id}/pre-tender/analysis", headers=env.analyst).json()
    assert detail["run"]["status"] == "done"
    assert len(detail["answers"]) == 51
    assert detail["snapshot"]["headline"]

    pdf = env.client.get(f"/api/v1/projects/{project_id}/pre-tender/report?format=pdf", headers=env.analyst)
    assert pdf.status_code == 200 and pdf.content.startswith(b"%PDF")
    assert pdf.headers["content-disposition"].endswith('.pdf"')
    js = env.client.get(f"/api/v1/projects/{project_id}/pre-tender/report?format=json", headers=env.analyst)
    assert js.status_code == 200 and js.json()["project_name"] == "Mahad Colony Phase 2"

    decided = env.client.post(
        f"/api/v1/projects/{project_id}/decision",
        json={"decision": "participate", "reason": "Scope fits"},
        headers=env.analyst,
    )
    assert decided.status_code == 200 and decided.json()["stage"] == "tender"


def test_module_2_upload_is_refused_until_participate(env):
    project_id = _create_project(env)
    docs = [("files", ("Tender.docx", _docx(NIT_LINES), DOCX_TYPE))]
    locked = env.client.post(
        "/api/v1/tenders", files=docs, data={"project_id": project_id}, headers=env.analyst
    )
    assert locked.status_code == 409
    assert "locked" in locked.json()["error"]["message"]
    # Without a project the existing Module 2 flow is unchanged and accepted.
    assert env.client.post("/api/v1/tenders", files=docs, headers=env.analyst).status_code == 202


def test_another_analyst_gets_403_and_unknown_project_gets_404(env):
    project_id = _create_project(env)
    assert env.client.get(f"/api/v1/projects/{project_id}", headers=env.other).status_code == 403
    assert env.client.get("/api/v1/projects/does-not-exist", headers=env.analyst).status_code == 404


def test_analysis_before_documents_is_a_validation_error(env):
    project_id = _create_project(env)
    assert (
        env.client.post(f"/api/v1/projects/{project_id}/pre-tender/analysis", headers=env.analyst).status_code
        == 422
    )


def test_report_before_any_run_is_404(env):
    project_id = _create_project(env)
    assert (
        env.client.get(f"/api/v1/projects/{project_id}/pre-tender/report", headers=env.analyst).status_code
        == 404
    )


def test_only_admins_can_publish_the_question_bank(env):
    body = {"questions": [{"id": "PT-X01", "section": "A. Test", "question": "Name?", "answer_type": "Text"}]}
    assert (
        env.client.post("/api/v1/pre-tender/question-bank", json=body, headers=env.analyst).status_code == 403
    )
    published = env.client.post("/api/v1/pre-tender/question-bank", json=body, headers=env.admin)
    assert published.status_code == 201 and published.json()["version"] == 2
    assert env.client.get("/api/v1/pre-tender/question-bank", headers=env.admin).json()["version"] == 2


def test_decision_rules_over_http(env):
    project_id = _create_project(env)
    early = env.client.post(
        f"/api/v1/projects/{project_id}/decision", json={"decision": "participate"}, headers=env.analyst
    )
    assert early.status_code == 409
    bad = env.client.post(
        f"/api/v1/projects/{project_id}/decision", json={"decision": "maybe"}, headers=env.analyst
    )
    assert bad.status_code == 422


def test_another_analysts_snapshot_is_not_visible(env):
    project_id = _create_project(env)
    response = env.client.get(f"/api/v1/projects/{project_id}/pre-tender/report", headers=env.other)
    assert response.status_code == 403


def test_analysis_before_the_first_run_is_an_empty_200_not_an_error(env):
    project_id = _create_project(env)
    response = env.client.get(f"/api/v1/projects/{project_id}/pre-tender/analysis", headers=env.analyst)
    assert response.status_code == 200
    assert response.json() is None


def test_run_response_exposes_stage_and_progress(env):
    project_id = _create_project(env)
    _upload(env, project_id)
    run = env.client.post(f"/api/v1/projects/{project_id}/pre-tender/analysis", headers=env.analyst).json()
    assert run["stage"] == "queued" and run["progress"] == 0

    asyncio.run(env.app.state.container.pretender.run_analysis(run_id_from_job(env.store.jobs[0])))
    detail = env.client.get(f"/api/v1/projects/{project_id}/pre-tender/analysis", headers=env.analyst).json()
    assert detail["run"]["stage"] == "done" and detail["run"]["progress"] == 100


def test_delete_with_a_wrong_name_is_rejected_and_nothing_is_removed(env):
    project_id = _create_project(env)
    response = env.client.request(
        "DELETE", f"/api/v1/projects/{project_id}", json={"confirm_name": "wrong name"}, headers=env.analyst
    )
    assert response.status_code == 422
    assert env.client.get(f"/api/v1/projects/{project_id}", headers=env.analyst).status_code == 200


def test_delete_with_the_exact_name_removes_the_project(env):
    project_id = _create_project(env)
    _upload(env, project_id)
    response = env.client.request(
        "DELETE",
        f"/api/v1/projects/{project_id}",
        json={"confirm_name": "Mahad Colony Phase 2"},
        headers=env.analyst,
    )
    assert response.status_code == 200 and response.json() == {"deleted": project_id}
    assert env.client.get(f"/api/v1/projects/{project_id}", headers=env.analyst).status_code == 404
    assert env.client.get("/api/v1/projects", headers=env.analyst).json() == []


def test_another_analyst_cannot_delete_the_project(env):
    project_id = _create_project(env)
    response = env.client.request(
        "DELETE",
        f"/api/v1/projects/{project_id}",
        json={"confirm_name": "Mahad Colony Phase 2"},
        headers=env.other,
    )
    assert response.status_code == 403
    assert env.client.get(f"/api/v1/projects/{project_id}", headers=env.analyst).status_code == 200
