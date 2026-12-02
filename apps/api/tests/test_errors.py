from __future__ import annotations

import logging

from fastapi import FastAPI
from fastapi.testclient import TestClient

from nexora_api.core.logging import redact_sensitive
from nexora_core.errors import ErrorCode, NexoraError


def test_domain_error_maps_to_http_status(app: FastAPI, client: TestClient) -> None:
    @app.get("/api/v1/_test/too-large")
    def _too_large() -> None:
        raise NexoraError(
            code=ErrorCode.FILE_TOO_LARGE,
            title="El archivo es demasiado grande",
            detail="El máximo es 25 MB.",
            extra={"max_bytes": 26214400, "actual_bytes": 43000000},
        )

    response = client.get("/api/v1/_test/too-large")

    assert response.status_code == 413
    assert response.headers["content-type"] == "application/problem+json"
    body = response.json()
    assert body["code"] == "FILE_TOO_LARGE"
    assert body["max_bytes"] == 26214400
    assert body["request_id"] == response.headers["x-request-id"]


def test_validation_errors_are_problem_details(app: FastAPI, client: TestClient) -> None:
    @app.get("/api/v1/_test/validated")
    def _validated(q: int) -> dict[str, int]:
        return {"q": q}

    response = client.get("/api/v1/_test/validated")

    assert response.status_code == 422
    body = response.json()
    assert body["code"] == "VALIDATION_ERROR"
    assert body["errors"][0]["loc"] == ["query", "q"]


def test_method_not_allowed_uses_problem_details(client: TestClient) -> None:
    response = client.post("/api/v1/health/live")

    assert response.status_code == 405
    assert response.json()["code"] == "METHOD_NOT_ALLOWED"


def test_server_side_domain_error_maps_to_500(app: FastAPI, client: TestClient) -> None:
    @app.get("/api/v1/_test/processing")
    def _processing() -> None:
        raise NexoraError(
            code=ErrorCode.PROCESSING_FAILED,
            title="No se pudo procesar",
            detail="El documento no se pudo generar.",
        )

    response = client.get("/api/v1/_test/processing")

    assert response.status_code == 500
    assert response.json()["code"] == "PROCESSING_FAILED"


def test_unhandled_errors_do_not_leak_details(app: FastAPI, client: TestClient) -> None:
    @app.get("/api/v1/_test/crash")
    def _crash() -> None:
        raise RuntimeError("secreto interno que no debe salir")

    response = client.get("/api/v1/_test/crash")

    assert response.status_code == 500
    body = response.json()
    assert body["code"] == "INTERNAL_ERROR"
    assert "secreto interno" not in response.text
    assert body["detail"] == "No se pudo completar la operación. Inténtalo de nuevo."


def test_log_redaction_removes_sensitive_keys() -> None:
    event = {
        "event": "document.analyzed",
        "text": "contenido del contrato",
        "content": b"bytes",
        "field_values": {"nif": "12345678Z"},
        "filename": "contrato.pdf",
        "duration_ms": 12,
    }

    result = redact_sensitive(logging.getLogger("test"), "info", event)

    assert result["text"] == "[redacted]"
    assert result["content"] == "[redacted]"
    assert result["field_values"] == "[redacted]"
    assert result["filename"] == "[redacted]"
    assert result["duration_ms"] == 12
    assert result["event"] == "document.analyzed"
