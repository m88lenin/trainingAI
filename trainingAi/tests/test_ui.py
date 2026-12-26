from fastapi.testclient import TestClient
from ai_req_workflow.api.app import app


def test_ui_routes_are_available():
    client = TestClient(app)
    root = client.get("/", follow_redirects=False)
    assert root.status_code in {307, 308}
    assert root.headers["location"] == "/ui/"

    ui = client.get("/ui/")
    assert ui.status_code == 200
    assert "Requirement-to-Code Review Console" in ui.text

    script = client.get("/ui/app.js")
    assert script.status_code == 200
    assert "api/workflows" in script.text
    assert "source_link" in script.text
    assert "gemini_api_key" in script.text
    assert "syncProviderKeyField" in script.text
    assert "renderEvidence" in script.text
    assert "collectEvidence" in script.text
    assert "Backend project source link" in ui.text
    assert "Gemini API key" in ui.text
