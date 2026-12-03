from fastapi.testclient import TestClient

from app.core.security import create_access_token
from app.main import app


def test_renovation_health_is_available_from_main_api():
    with TestClient(app) as client:
        response = client.get("/api/v1/renovation/health")

    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "module": "renovation",
        "database": "ok",
    }


def test_main_identity_token_authorizes_renovation_api():
    token = create_access_token(1, "sys_admin")
    student_token = create_access_token(2, "student")
    headers = {"Authorization": f"Bearer {token}"}

    with TestClient(app) as client:
        unauthenticated_response = client.get("/api/v1/renovation/dashboard")
        forbidden_response = client.get(
            "/api/v1/renovation/dashboard",
            headers={"Authorization": f"Bearer {student_token}"},
        )
        response = client.get(
            "/api/v1/renovation/dashboard/summary",
            headers=headers,
        )
        dashboard_response = client.get(
            "/api/v1/renovation/dashboard",
            headers=headers,
        )
        filters_response = client.get(
            "/api/v1/renovation/filters",
            headers=headers,
        )

    assert unauthenticated_response.status_code == 401
    assert forbidden_response.status_code == 403
    assert response.status_code == 200
    assert dashboard_response.status_code == 200
    dashboard = dashboard_response.json()
    assert set(dashboard["totals"]) == {
        "projects",
        "planned",
        "active",
        "paused",
        "completed",
        "cancelled",
        "contractors",
        "activeContractors",
        "averageProgress",
    }
    assert all(
        isinstance(dashboard[key], list)
        for key in ("byStatus", "progressByProject", "updatesTrend", "recentProjects", "recentUpdates")
    )
    assert filters_response.status_code == 200
    assert set(filters_response.json()) == {"locations", "contractors", "projects", "activities"}


def test_renovation_frontend_list_routes_are_available_with_camel_case_filters():
    token = create_access_token(1, "sys_admin")
    headers = {"Authorization": f"Bearer {token}"}
    paths = (
        "/api/v1/renovation/assignments?page=1&page_size=5&project_id=1&current=true",
        "/api/v1/renovation/progress-updates?page=1&page_size=5&project_id=1&phase=structural",
        "/api/v1/renovation/documents?page=1&page_size=5&project_id=1&category=plan",
        "/api/v1/renovation/projects?page=1&page_size=5&location=North%20Campus&start_from=2026-01-01",
    )

    with TestClient(app) as client:
        responses = [client.get(path, headers=headers) for path in paths]

    assert all(response.status_code == 200 for response in responses)
    assert all(
        set(response.json()) == {"items", "total", "page", "page_size"}
        for response in responses
    )
