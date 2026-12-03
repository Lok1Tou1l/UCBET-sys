from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.security import create_access_token
from app.db.db import Base, get_db
from app.main import create_app
from app.student_records_demo import DEMO_STUDENTS, seed_demo_student_records


def make_client():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    test_sessions = sessionmaker(bind=engine, autoflush=False)
    with test_sessions() as db:
        assert seed_demo_student_records(db) == len(DEMO_STUDENTS)

    application = create_app()

    def override_get_db():
        with test_sessions() as db:
            yield db

    application.dependency_overrides[get_db] = override_get_db
    return TestClient(application), engine


def auth_headers(role: str) -> dict[str, str]:
    token = create_access_token(1, role)
    return {"Authorization": f"Bearer {token}"}


def test_student_list_filters_and_detail_match_frontend_contract():
    client, engine = make_client()
    headers = auth_headers("registrar")
    try:
        filters_response = client.get("/api/v1/records/filters", headers=headers)
        dashboard_response = client.get("/api/v1/records/dashboard", headers=headers)
        results_response = client.get(
            "/api/v1/records/results",
            params={"academicYear": "2025/2026", "page": 1, "pageSize": 1},
            headers=headers,
        )
        list_response = client.get(
            "/api/v1/records/students",
            params={"page": 1, "pageSize": 2, "sort": "name", "dir": "asc"},
            headers=headers,
        )
        search_response = client.get(
            "/api/v1/records/students",
            params={
                "q": "Yacine",
                "academicYear": "2025/2026",
                "programId": "prg-si-l1",
                "specialtyId": "sp-si",
                "level": "L1",
                "enrollmentStatus": "enrolled",
            },
            headers=headers,
        )
        detail_response = client.get(
            f"/api/v1/records/students/{DEMO_STUDENTS[0].id}",
            headers=headers,
        )
        missing_response = client.get("/api/v1/records/students/1", headers=headers)

        assert filters_response.status_code == 200
        assert filters_response.json()["academicYears"] == [
            "2025/2026",
            "2024/2025",
            "2023/2024",
        ]

        assert dashboard_response.status_code == 200
        dashboard = dashboard_response.json()
        assert dashboard["totals"]["students"] == len(DEMO_STUDENTS)
        assert dashboard["totals"]["enrolled"] == 2
        assert len(dashboard["recentlyUpdated"]) == len(DEMO_STUDENTS)

        assert results_response.status_code == 200
        results = results_response.json()
        assert results["summary"]["rows"] == 2
        assert results["page"]["total"] == 2
        assert results["page"]["pageSize"] == 1
        assert len(results["page"]["items"]) == 1
        assert results["page"]["items"][0]["studentId"] in {"20250001", "20250002"}

        assert list_response.status_code == 200
        page = list_response.json()
        assert page["total"] == len(DEMO_STUDENTS)
        assert page["pageSize"] == 2
        assert len(page["items"]) == 2
        assert page["items"][0]["studentId"] == "20250001"

        assert search_response.status_code == 200
        assert [item["name"] for item in search_response.json()["items"]] == ["Yacine Haddad"]

        assert detail_response.status_code == 200
        student_file = detail_response.json()
        assert student_file["profile"]["studentId"] == "20250001"
        assert student_file["current"]["programName"] == "Licence in Information Systems"
        assert student_file["enrollments"][0]["enrollmentStatus"] == "enrolled"
        assert student_file["rules"]["status"] == "provisional"
        assert missing_response.status_code == 404
    finally:
        client.close()
        engine.dispose()


def test_student_records_are_restricted_to_registrar_and_department_head():
    client, engine = make_client()
    try:
        unauthenticated = client.get("/api/v1/records/students")
        response = client.get(
            "/api/v1/records/students",
            headers=auth_headers("student"),
        )
        assert unauthenticated.status_code == 401
        assert response.status_code == 403
    finally:
        client.close()
        engine.dispose()


def test_demo_student_seed_is_idempotent():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    sessions = sessionmaker(bind=engine, autoflush=False)
    try:
        with sessions() as db:
            assert seed_demo_student_records(db) == len(DEMO_STUDENTS)
        with sessions() as db:
            assert seed_demo_student_records(db) == 0
    finally:
        engine.dispose()
