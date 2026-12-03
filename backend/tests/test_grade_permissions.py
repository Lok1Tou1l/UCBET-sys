from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.api.deps import get_db
from app.api.v1.endpoints.grades import router
from app.core.security import create_access_token
from app.db.db import Base
from app.models.models import Assessment, Student, Subject
from app.models.user import User


def build_client() -> TestClient:
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    Base.metadata.create_all(engine)
    session_factory = sessionmaker(bind=engine)
    with session_factory() as session:
        session.add_all(
            [
                User(id=1, email="student@example.test", login_id="student", role="student"),
                User(id=2, email="teacher@example.test", login_id="teacher", role="teacher"),
                User(id=3, email="head@example.test", login_id="head", role="dept_head"),
                Subject(id=1, name="Mathematics"),
                Student(id=10, full_name="Test Student"),
            ]
        )
        session.flush()
        session.add(Assessment(id=1, subject_id=1, type="exam", weight=100, max_score=20))
        session.commit()

    app = FastAPI()
    app.include_router(router)

    def override_db():
        with session_factory() as session:
            yield session

    app.dependency_overrides[get_db] = override_db
    return TestClient(app)


def auth(user_id: int, role: str) -> dict[str, str]:
    token = create_access_token(user_id, role)
    return {"Authorization": f"Bearer {token}"}


def test_only_teachers_can_enter_and_submit_grades():
    client = build_client()
    grade = {"assessment_id": 1, "student_id": 10, "value": 15}

    assert client.post("/grades", json=grade, headers=auth(1, "student")).status_code == 403
    response = client.post("/grades", json=grade, headers=auth(2, "teacher"))
    assert response.status_code == 201
    grade_id = response.json()["id"]

    assert client.post(f"/grades/{grade_id}/submit", headers=auth(3, "dept_head")).status_code == 403
    assert client.post(f"/grades/{grade_id}/submit", headers=auth(2, "teacher")).status_code == 200


def test_only_department_head_can_validate_submitted_grades():
    client = build_client()
    response = client.post(
        "/grades",
        json={"assessment_id": 1, "student_id": 10, "value": 15},
        headers=auth(2, "teacher"),
    )
    grade_id = response.json()["id"]
    client.post(f"/grades/{grade_id}/submit", headers=auth(2, "teacher"))

    assert client.post(f"/grades/{grade_id}/validate", headers=auth(2, "teacher")).status_code == 403
    assert client.post(f"/grades/{grade_id}/validate", headers=auth(3, "dean")).status_code == 200
