from fastapi.testclient import TestClient
from pydantic import SecretStr

from app.assistant.context import build_site_context
from app.core.config import settings
from app.core.security import create_access_token
from app.main import app


def test_context_endpoint_requires_authentication():
    with TestClient(app) as client:
        response = client.get("/api/v1/assistant/context")

    assert response.status_code == 401


def test_context_endpoint_contains_only_route_and_schema_metadata():
    token = create_access_token(1, "sys_admin")
    headers = {"Authorization": f"Bearer {token}"}

    with TestClient(app) as client:
        response = client.get("/api/v1/assistant/context", headers=headers)

    assert response.status_code == 200
    context = response.json()
    assert context["frontends"][0]["routes"][0]["path"] == "/"
    assert context["frontends"][1]["basePath"] == "/staff/"
    core_tables = {table["name"]: table for table in context["databases"][0]["tables"]}
    renovation_tables = {
        table["name"]: table for table in context["databases"][1]["tables"]
    }
    assert "password_hash" in {column["name"] for column in core_tables["users"]["columns"]}
    assert "project_id" in {
        foreign_key["column"]
        for foreign_key in renovation_tables["renovation_project_assignments"]["foreignKeys"]
    }
    assert "database records" in context["dataPolicy"]
    assert "rows" not in context
    assert "sampleData" not in context


def test_context_endpoint_is_available_to_student_role():
    token = create_access_token(1, "student")
    headers = {"Authorization": f"Bearer {token}"}

    with TestClient(app) as client:
        response = client.get("/api/v1/assistant/context", headers=headers)

    assert response.status_code == 200
    assert response.json()["frontends"][0]["name"] == "Academic portal"


def test_chat_endpoint_requires_authentication():
    with TestClient(app) as client:
        response = client.post(
            "/api/v1/assistant/chat",
            json={"messages": [{"role": "user", "content": "What pages are available?"}]},
        )

    assert response.status_code == 401


def test_chat_requires_gemini_key(monkeypatch):
    monkeypatch.setattr(settings, "GEMINI_API_KEY", None)
    token = create_access_token(1, "sys_admin")
    headers = {"Authorization": f"Bearer {token}"}

    with TestClient(app) as client:
        response = client.post(
            "/api/v1/assistant/chat",
            headers=headers,
            json={"messages": [{"role": "user", "content": "What pages are available?"}]},
        )

    assert response.status_code == 503
    assert "GEMINI_API_KEY" in response.json()["error"]["message"]


def test_chat_sends_server_generated_context_to_gemini(monkeypatch):
    import app.api.v1.endpoints.assistant as assistant_endpoint

    class MockResponse:
        is_error = False

        def json(self):
            return {
                "candidates": [
                    {"content": {"parts": [{"text": "The portal has a dashboard."}]}}
                ]
            }

    class MockAsyncClient:
        def __init__(self, timeout):
            assert timeout == 25

        async def __aenter__(self):
            return self

        async def __aexit__(self, exc_type, exc_value, traceback):
            return None

        async def post(self, url, *, headers, json):
            assert url.endswith(f"/models/{settings.GEMINI_MODEL}:generateContent")
            assert headers["x-goog-api-key"] == "test-key"
            prompt = json["systemInstruction"]["parts"][0]["text"]
            assert "renovation_projects" in prompt
            assert "database records" in prompt
            assert json["contents"][-1] == {
                "role": "user",
                "parts": [{"text": "What pages are available?"}],
            }
            return MockResponse()

    monkeypatch.setattr(settings, "GEMINI_API_KEY", SecretStr("test-key"))
    monkeypatch.setattr(assistant_endpoint.httpx, "AsyncClient", MockAsyncClient)
    token = create_access_token(1, "sys_admin")
    headers = {"Authorization": f"Bearer {token}"}

    with TestClient(app) as client:
        response = client.post(
            "/api/v1/assistant/chat",
            headers=headers,
            json={"messages": [{"role": "user", "content": "What pages are available?"}]},
        )

    assert response.status_code == 200
    assert response.json() == {"reply": "The portal has a dashboard."}
