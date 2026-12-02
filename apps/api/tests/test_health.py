from __future__ import annotations

import sys
from pathlib import Path

from fastapi.testclient import TestClient

from nexora_api.api.v1.health import _check_office
from nexora_api.core.config import Settings
from nexora_api.main import create_app


def test_live_returns_version(client: TestClient) -> None:
    response = client.get("/api/v1/health/live")

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "version": "0.1.0"}


def test_root_reports_service_identity(client: TestClient) -> None:
    response = client.get("/")

    assert response.status_code == 200
    body = response.json()
    assert body["name"] == "NEXORA Contract API"
    assert body["docs"] == "/api/docs"


def test_ready_reports_storage_and_skipped_office(client: TestClient) -> None:
    response = client.get("/api/v1/health/ready")

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["checks"]["storage"]["status"] == "ok"
    assert body["checks"]["office"]["status"] == "skipped"


def test_ready_degrades_when_storage_is_unavailable(tmp_path: Path) -> None:
    blocked = tmp_path / "not-a-directory"
    blocked.write_text("soy un archivo", encoding="utf-8")
    app = create_app(
        Settings(
            environment="test",
            storage_root=blocked,
            cors_origins=[],
            log_level="WARNING",
        )
    )

    with TestClient(app) as client:
        response = client.get("/api/v1/health/ready")

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "degraded"
    assert body["checks"]["storage"]["status"] == "error"
    # No se filtra la ruta del sistema en la respuesta
    assert str(tmp_path) not in response.text


def test_office_check_accepts_a_working_binary() -> None:
    result = _check_office(sys.executable)

    assert result.status == "ok"


def test_office_check_reports_a_missing_binary() -> None:
    result = _check_office("C:/ruta/que-no-existe/soffice.exe")

    assert result.status == "error"
    assert "no responde" in result.detail


def test_blank_office_binary_is_treated_as_not_configured() -> None:
    settings = Settings(environment="test", office_binary="   ")

    assert settings.office_binary is None


def test_request_id_is_generated_and_echoed(client: TestClient) -> None:
    response = client.get("/api/v1/health/live")

    request_id = response.headers.get("x-request-id")
    assert request_id
    assert len(request_id) == 32


def test_incoming_request_id_is_preserved_and_bounded(client: TestClient) -> None:
    response = client.get(
        "/api/v1/health/live",
        headers={"x-request-id": "a" * 200},
    )

    assert response.headers["x-request-id"] == "a" * 64


def test_not_found_uses_problem_details(client: TestClient) -> None:
    response = client.get("/api/v1/no-existe")

    assert response.status_code == 404
    assert response.headers["content-type"] == "application/problem+json"
    body = response.json()
    assert body["code"] == "NOT_FOUND"
    assert body["status"] == 404
    assert body["type"].endswith("/not-found")
    assert body["request_id"] == response.headers["x-request-id"]


def test_system_info_exposes_contract_limits(client: TestClient) -> None:
    response = client.get("/api/v1/system/info")

    assert response.status_code == 200
    body = response.json()
    assert body["authentication"] == "none"
    assert body["environment"] == "test"
    assert body["limits"]["max_upload_bytes"] == 26214400
    assert body["limits"]["allowed_extensions"] == [".docx", ".pdf"]
    assert body["limits"]["rejected_extensions"][".docm"]
    assert body["retention"]["original_grace_days"] == 30
    assert body["retention"]["tmp_hours"] == 24


def test_openapi_contract_is_published(client: TestClient) -> None:
    response = client.get("/api/openapi.json")

    assert response.status_code == 200
    schema = response.json()
    assert "/api/v1/health/live" in schema["paths"]
    assert "/api/v1/system/info" in schema["paths"]
    assert "SystemInfo" in schema["components"]["schemas"]
