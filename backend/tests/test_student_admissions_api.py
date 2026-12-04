from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.admissions_student_demo import seed_demo_admissions
from app.api.deps import get_db
from app.core.security import create_access_token
from app.db.db import Base
from app.main import app
from app.models.user import User


@pytest.fixture
def student_admissions_client() -> Generator[tuple[TestClient, dict[str, str]], None, None]:
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    test_session = sessionmaker(bind=engine, autoflush=False)
    with test_session() as db:
        db.add(
            User(
                id=101,
                email="amel@example.test",
                login_id="20240001",
                role="student",
                is_active=True,
            )
        )
        db.add(
            User(
                id=102,
                email="registrar@example.test",
                login_id="registrar01",
                role="registrar",
                is_active=True,
            )
        )
        db.commit()
        seed_demo_admissions(db)

    def override_get_db():
        with test_session() as db:
            yield db

    app.dependency_overrides[get_db] = override_get_db
    headers = {
        "Authorization": f"Bearer {create_access_token(101, 'student')}",
    }
    try:
        with TestClient(app) as client:
            yield client, headers
    finally:
        app.dependency_overrides.pop(get_db, None)
        engine.dispose()


def test_student_application_page_data_is_seeded_and_editable(student_admissions_client):
    client, headers = student_admissions_client
    programs = client.get("/api/v1/admissions/programs", headers=headers)
    application = client.get("/api/v1/admissions/me/application", headers=headers)

    assert programs.status_code == 200
    assert {program["id"] for program in programs.json()} == {
        "admissions-cs-l1",
        "admissions-civil-l1",
        "admissions-management-l1",
        "admissions-data-m1",
    }
    assert application.status_code == 200
    assert application.json()["status"] == "draft"
    assert application.json()["student"]["firstName"] == "Amel"
    assert application.json()["programName"] == "Computer Science"

    updated = application.json()
    updated["student"]["address"] = "Updated demo address"
    saved = client.put(
        "/api/v1/admissions/me/application",
        headers=headers,
        json={
            "programId": updated["programId"],
            "student": updated["student"],
            "academic": updated["academic"],
        },
    )
    assert saved.status_code == 200
    assert saved.json()["student"]["address"] == "Updated demo address"

    submitted = client.post(
        "/api/v1/admissions/me/application/submit",
        headers=headers,
    )
    assert submitted.status_code == 200
    assert submitted.json()["status"] == "submitted"
    assert submitted.json()["reference"]

    locked = client.put(
        "/api/v1/admissions/me/application",
        headers=headers,
        json={
            "programId": updated["programId"],
            "student": updated["student"],
            "academic": updated["academic"],
        },
    )
    assert locked.status_code == 409


def test_student_application_endpoints_require_student_role(student_admissions_client):
    client, _ = student_admissions_client
    registrar_headers = {
        "Authorization": f"Bearer {create_access_token(102, 'registrar')}",
    }

    programs = client.get("/api/v1/admissions/programs", headers=registrar_headers)
    application = client.get(
        "/api/v1/admissions/me/application",
        headers=registrar_headers,
    )

    assert programs.status_code == 403
    assert application.status_code == 403


def test_submit_requires_a_complete_application(student_admissions_client):
    client, headers = student_admissions_client
    blank_application = {
        "programId": "",
        "student": {
            "firstName": "",
            "lastName": "",
            "sex": "",
            "birthDate": "",
            "birthPlace": "",
            "nationality": "",
            "phone": "",
            "address": "",
        },
        "academic": {
            "baccalaureateYear": None,
            "baccalaureateStream": "",
            "baccalaureateAverage": None,
            "previousInstitution": None,
            "previousDegree": None,
        },
    }
    saved = client.put(
        "/api/v1/admissions/me/application",
        headers=headers,
        json=blank_application,
    )
    submitted = client.post(
        "/api/v1/admissions/me/application/submit",
        headers=headers,
    )

    assert saved.status_code == 200
    assert saved.json()["student"]["birthDate"] is None
    assert submitted.status_code == 422
    assert (
        "student.firstName"
        in submitted.json()["error"]["details"]
    )
