from datetime import date, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory

from fastapi.testclient import TestClient

from app.core.security import create_access_token
from app.main import app
from app.modules.renovation.db.base import Base as RenovationBase
from app.modules.renovation.db.session import Database
from app.modules.renovation.services.storage import FileStorage


def test_renovation_frontend_workflows_use_backend_contracts():
    original_database = app.state.database
    original_storage = app.state.storage
    with TemporaryDirectory() as temp_dir:
        database_path = Path(temp_dir) / "renovation-test.db"
        database = Database(f"sqlite:///{database_path.as_posix()}")
        RenovationBase.metadata.create_all(database.engine)
        app.state.database = database
        app.state.storage = FileStorage(Path(temp_dir) / "uploads", 10 * 1024 * 1024)
        headers = {"Authorization": f"Bearer {create_access_token(1, 'sys_admin')}"}

        try:
            with TestClient(app) as client:
                contractor_response = client.post(
                    "/api/v1/renovation/contractors",
                    headers=headers,
                    json={
                        "company_name": "Integration Works",
                        "registration_number": "TEST-REN-001",
                        "contact_name": "Demo Contact",
                        "email": "contact@example.com",
                        "phone": "+213 555 123 456",
                        "address": "Test Campus",
                        "city": "Test City",
                        "specialty": "Structural works",
                    },
                )
                assert contractor_response.status_code == 201, contractor_response.text
                contractor = contractor_response.json()

                project_response = client.post(
                    "/api/v1/renovation/projects",
                    headers=headers,
                    json={
                        "title": "Integration Project",
                        "building": "Test Building",
                        "location": "Test Campus",
                        "planned_start_date": date.today().isoformat(),
                        "planned_end_date": (date.today() + timedelta(days=30)).isoformat(),
                        "contractor_id": contractor["id"],
                    },
                )
                assert project_response.status_code == 201
                project_id = project_response.json()["id"]

                activated = client.post(
                    f"/api/v1/renovation/projects/{project_id}/status",
                    headers=headers,
                    json={"status": "active"},
                )
                assert activated.status_code == 200
                progress = client.post(
                    f"/api/v1/renovation/projects/{project_id}/progress",
                    headers=headers,
                    json={
                        "percent": 25,
                        "phase": "structural",
                        "reported_at": date.today().isoformat(),
                        "note": "Foundation work is underway.",
                    },
                )
                assert progress.status_code == 201

                project = client.get(
                    f"/api/v1/renovation/projects/{project_id}",
                    headers=headers,
                )
                contractors = client.get(
                    "/api/v1/renovation/contractors?page=1&page_size=5",
                    headers=headers,
                )
                assignments = client.get(
                    "/api/v1/renovation/assignments?project_id="
                    f"{project_id}&current=true&page=1&page_size=5",
                    headers=headers,
                )
                updates = client.get(
                    "/api/v1/renovation/progress-updates?project_id="
                    f"{project_id}&phase=structural&page=1&page_size=5",
                    headers=headers,
                )
                uploaded = client.post(
                    f"/api/v1/renovation/projects/{project_id}/documents",
                    headers=headers,
                    files={"file": ("plan.pdf", b"%PDF-1.4\nDemo file", "application/pdf")},
                    data={"category": "plan"},
                )
                assert uploaded.status_code == 201
                document_id = uploaded.json()["id"]
                documents = client.get(
                    f"/api/v1/renovation/documents?project_id={project_id}&category=plan",
                    headers=headers,
                )
                downloaded = client.get(
                    f"/api/v1/renovation/projects/{project_id}/documents/{document_id}/download",
                    headers=headers,
                )

            assert project.status_code == 200
            assert project.json()["progress_percent"] == 25
            assert project.json()["last_progress_at"]
            assert "paused" in project.json()["allowed_statuses"]
            contractor_item = contractors.json()["items"][0]
            assert contractor_item["project_count"] == 1
            assert contractor_item["active_project_count"] == 1
            assert assignments.json()["total"] == 1
            assert assignments.json()["items"][0]["project_title"] == "Integration Project"
            assert updates.json()["total"] == 1
            assert updates.json()["items"][0]["project_status"] == "active"
            assert documents.json()["total"] == 1
            assert documents.json()["items"][0]["project_title"] == "Integration Project"
            assert downloaded.status_code == 200
            assert downloaded.content.startswith(b"%PDF-1.4")
        finally:
            app.state.database = original_database
            app.state.storage = original_storage
            database.dispose()
