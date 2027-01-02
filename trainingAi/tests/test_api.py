from pathlib import Path
import shutil
from fastapi.testclient import TestClient
from ai_req_workflow.api.app import app, PROJECT_ROOT, RUNS


def test_api_workflow_writes_to_backend_target(tmp_path: Path):
    (tmp_path / "app.py").write_text(
        "def health():\n    return {'status': 'ok'}\n",
        encoding="utf-8",
    )
    (tmp_path / "test_app.py").write_text(
        "from app import health\n\n"
        "def test_health():\n"
        "    assert health() == {'status': 'ok'}\n",
        encoding="utf-8",
    )
    client = TestClient(app)
    response = client.post(
        "/api/workflows",
        files={
            "requirement": (
                "requirement.md",
                b"Build a normalize_requirement function.",
                "text/markdown",
            )
        },
        data={"target_root": str(tmp_path)},
    )
    assert response.status_code == 200, response.text
    payload = response.json()
    run_id = payload["run_id"]
    assert payload["status"] == "waiting_for_user"
    assert payload["interrupt"]["kind"] == "requirement_review"
    assert payload["interrupt"]["requirement_analysis"]["evidence"]
    assert payload["interrupt"]["codebase_analysis"]["evidence"]

    response = client.post(
        f"/api/workflows/{run_id}/resume",
        json={"decision": "approve"},
    )
    assert response.status_code == 200, response.text
    payload = response.json()
    assert payload["interrupt"]["kind"] == "clarification"

    response = client.post(
        f"/api/workflows/{run_id}/resume",
        json={
            "answers": {
                "framework": "python",
                "test_command": "pytest",
            }
        },
    )
    assert response.status_code == 200, response.text
    payload = response.json()
    assert payload["interrupt"]["kind"] == "proposal_review"
    assert payload["interrupt"]["evidence"]

    response = client.post(
        f"/api/workflows/{run_id}/resume",
        json={"decision": "approve"},
    )
    assert response.status_code == 200, response.text
    payload = response.json()
    assert payload["interrupt"]["kind"] == "code_review"
    assert payload["interrupt"]["evidence"]
    assert payload["interrupt"]["change_rationale"]
    assert any(
        item["kind"] == "verification"
        for item in payload["interrupt"]["evidence"]
    )

    response = client.post(
        f"/api/workflows/{run_id}/resume",
        json={"decision": "approve"},
    )
    assert response.status_code == 200, response.text
    payload = response.json()
    assert payload["status"] == "completed"
    assert (tmp_path / "solution.py").is_file()
    assert (tmp_path / "test_solution.py").is_file()
    assert payload["review"]["verification"]["passed"]
    requirement_file = PROJECT_ROOT / "requirements" / f"api_{run_id}.md"
    requirement_file.unlink(missing_ok=True)
    shutil.rmtree(PROJECT_ROOT / ".staging" / run_id, ignore_errors=True)


def test_api_gemini_requires_environment_key(tmp_path: Path, monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    client = TestClient(app)
    response = client.post(
        "/api/workflows",
        files={
            "requirement": (
                "requirement.md",
                b"Build a simple endpoint.",
                "text/markdown",
            )
        },
        data={
            "target_root": str(tmp_path),
            "provider_name": "gemini",
        },
    )
    assert response.status_code == 400
    assert "GEMINI_API_KEY" in response.json()["detail"]


def test_api_accepts_gemini_key_from_request(tmp_path: Path, monkeypatch):
    captured = {}

    def fake_create_provider(
        name,
        ollama_url,
        ollama_model,
        gemini_url,
        gemini_model,
        gemini_api_key=None,
    ):
        captured["api_key"] = gemini_api_key
        from ai_req_workflow.providers.demo import DemoProvider
        return DemoProvider()

    monkeypatch.setattr(
        "ai_req_workflow.api.app.create_provider",
        fake_create_provider,
    )
    client = TestClient(app)
    response = client.post(
        "/api/workflows",
        files={
            "requirement": (
                "requirement.md",
                b"Build a simple endpoint.",
                "text/markdown",
            )
        },
        data={
            "target_root": str(tmp_path),
            "provider_name": "gemini",
            "gemini_api_key": "request-key",
        },
    )

    assert response.status_code == 200, response.text
    assert captured["api_key"] == "request-key"
    payload = response.json()
    assert "request-key" not in Path(payload["trace"]).read_text(encoding="utf-8")
    run_id = payload["run_id"]
    (PROJECT_ROOT / "requirements" / f"api_{run_id}.md").unlink(missing_ok=True)
    shutil.rmtree(PROJECT_ROOT / ".staging" / run_id, ignore_errors=True)


def test_api_accepts_backend_source_file_uri(tmp_path: Path):
    (tmp_path / "app.py").write_text(
        "def health():\n    return {'status': 'ok'}\n",
        encoding="utf-8",
    )
    client = TestClient(app)
    response = client.post(
        "/api/workflows",
        files={
            "requirement": (
                "requirement.md",
                b"Build a normalize_requirement function.",
                "text/markdown",
            )
        },
        data={"source_link": tmp_path.as_uri()},
    )

    assert response.status_code == 200, response.text
    assert response.json()["target_root"] == str(tmp_path.resolve())


def test_api_resume_reconstructs_graph_after_process_restart(tmp_path: Path):
    (tmp_path / "app.py").write_text(
        "def health():\n    return {'status': 'ok'}\n",
        encoding="utf-8",
    )
    client = TestClient(app)
    response = client.post(
        "/api/workflows",
        files={
            "requirement": (
                "requirement.md",
                b"Build a normalize_requirement function.",
                "text/markdown",
            )
        },
        data={"target_root": str(tmp_path)},
    )
    assert response.status_code == 200, response.text
    run_id = response.json()["run_id"]

    RUNS.clear()
    resumed = client.post(
        f"/api/workflows/{run_id}/resume",
        json={"decision": "approve"},
    )
    assert resumed.status_code == 200, resumed.text
    assert resumed.json()["interrupt"]["kind"] == "clarification"

    requirement_file = PROJECT_ROOT / "requirements" / f"api_{run_id}.md"
    requirement_file.unlink(missing_ok=True)
    shutil.rmtree(PROJECT_ROOT / ".staging" / run_id, ignore_errors=True)
