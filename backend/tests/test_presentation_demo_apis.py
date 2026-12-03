from copy import deepcopy

from fastapi.testclient import TestClient

from app.api.v1.endpoints import admissions_demo
from app.core.security import create_access_token
from app.main import app
from app.modules.renovation.api.deps import get_current_principal
from app.modules.renovation.core.security import Principal


def test_admissions_presentation_endpoints_return_synthetic_data():
    app.dependency_overrides[get_current_principal] = lambda: Principal(
        user_id="99",
        roles=frozenset({"registrar"}),
    )
    try:
        with TestClient(app) as client:
            dashboard = client.get("/api/v1/admissions/dashboard")
            filters = client.get("/api/v1/admissions/filters")
            applications = client.get(
                "/api/v1/admissions/applications",
                params={"status": "under_review", "page": 1, "pageSize": 1},
            )
            detail = client.get("/api/v1/admissions/applications/APP-2026-0001")
            decisions = client.get("/api/v1/admissions/decisions")
            registrations = client.get("/api/v1/admissions/registrations")
            certificate = client.get("/api/v1/admissions/registrations/REG-0003/certificate")

        assert dashboard.status_code == 200
        assert dashboard.json()["totals"]["total"] == 8
        assert len(dashboard.json()["trend"]) == 6
        assert filters.status_code == 200
        assert filters.json()["programs"]
        assert applications.status_code == 200
        assert applications.json()["total"] == 2
        assert len(applications.json()["items"]) == 1
        assert detail.status_code == 200
        assert detail.json()["documents"]
        assert decisions.status_code == 200
        assert decisions.json()["items"]
        assert registrations.status_code == 200
        assert registrations.json()["items"]
        assert certificate.status_code == 200
        assert certificate.content.startswith(b"%PDF-1.4")
    finally:
        app.dependency_overrides.pop(get_current_principal, None)


def test_admissions_accepts_shared_dev_tokens_only_for_authorized_roles():
    original_settings = app.state.settings
    app.state.settings = original_settings.model_copy(update={"auth_dev_login_enabled": True})
    try:
        with TestClient(app) as client:
            registrar = client.post(
                "/api/v1/renovation/auth/dev-token",
                json={"user_id": "demo-registrar", "roles": ["registrar"], "name": "Demo Registrar"},
            )
            student = client.post(
                "/api/v1/renovation/auth/dev-token",
                json={"user_id": "demo-student", "roles": ["student"], "name": "Demo Student"},
            )
            registrar_headers = {"Authorization": f"Bearer {registrar.json()['access_token']}"}
            student_headers = {"Authorization": f"Bearer {student.json()['access_token']}"}
            registrar_dashboard = client.get(
                "/api/v1/admissions/dashboard",
                headers=registrar_headers,
            )
            student_dashboard = client.get(
                "/api/v1/admissions/dashboard",
                headers=student_headers,
            )

        assert registrar.status_code == 200
        assert registrar_dashboard.status_code == 200
        assert student.status_code == 200
        assert student_dashboard.status_code == 403
    finally:
        app.state.settings = original_settings


def test_records_presentation_catalog_endpoints_return_linked_structure():
    headers = {
        "Authorization": f"Bearer {create_access_token(1, 'registrar')}"
    }
    with TestClient(app) as client:
        hierarchy = client.get("/api/v1/records/hierarchy", headers=headers)
        programs = client.get(
            "/api/v1/records/programs",
            params={"q": "Information Systems", "pageSize": 5},
            headers=headers,
        )
        structure = client.get(
            "/api/v1/records/programs/prg-si-l1/structure",
            params={"versionId": "prg-si-l1-v2"},
            headers=headers,
        )
        subjects = client.get(
            "/api/v1/records/subjects",
            params={"programId": "prg-si-l1", "versionId": "prg-si-l1-v2"},
            headers=headers,
        )

    assert hierarchy.status_code == 200
    assert hierarchy.json()[0]["children"]
    assert programs.status_code == 200
    assert programs.json()["total"] == 1
    assert structure.status_code == 200
    assert structure.json()["semesters"]
    assert structure.json()["semesters"][0]["ues"][0]["subjects"]
    assert subjects.status_code == 200
    assert subjects.json()["items"]


def test_admissions_demo_actions_update_the_presentation_state():
    original_applications = deepcopy(admissions_demo._APPLICATIONS)
    original_decisions = deepcopy(admissions_demo._DECISIONS)
    original_registrations = deepcopy(admissions_demo._REGISTRATIONS)
    app.dependency_overrides[get_current_principal] = lambda: Principal(
        user_id="99",
        roles=frozenset({"registrar"}),
    )
    try:
        with TestClient(app) as client:
            started = client.post("/api/v1/admissions/applications/APP-2026-0001/start-review")
            accepted = client.post(
                "/api/v1/admissions/applications/APP-2026-0001/accept",
                json={"comment": "Presentation demo approval"},
            )
            registrations = client.get("/api/v1/admissions/registrations")

        assert started.status_code == 200
        assert started.json()["status"] == "under_review"
        assert accepted.status_code == 200
        assert accepted.json()["status"] == "accepted"
        assert registrations.status_code == 200
        assert registrations.json()["total"] == len(original_registrations) + 1
    finally:
        admissions_demo._APPLICATIONS[:] = original_applications
        admissions_demo._DECISIONS[:] = original_decisions
        admissions_demo._REGISTRATIONS[:] = original_registrations
        app.dependency_overrides.pop(get_current_principal, None)


def test_presentation_fixtures_are_disabled_in_production():
    original_settings = app.state.settings
    app.state.settings = original_settings.model_copy(update={"environment": "production"})
    app.dependency_overrides[get_current_principal] = lambda: Principal(
        user_id="99",
        roles=frozenset({"registrar"}),
    )
    headers = {"Authorization": f"Bearer {create_access_token(1, 'registrar')}"}
    try:
        with TestClient(app) as client:
            admissions = client.get("/api/v1/admissions/dashboard")
            records = client.get("/api/v1/records/programs", headers=headers)

        assert admissions.status_code == 404
        assert records.status_code == 404
    finally:
        app.state.settings = original_settings
        app.dependency_overrides.pop(get_current_principal, None)
