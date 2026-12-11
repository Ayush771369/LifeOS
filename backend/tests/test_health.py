"""Tests for health endpoint, SQLite pragmas, schema versioning, and error handling."""

from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import text

from app.core.config import Settings
from app.core.database import UTCDateTime
from app.core.exceptions import ConflictError, NotFoundError, SchemaVersionError, ValidationError
from app.main import create_app


def test_health_endpoint_reports_sqlite_pragmas(client: TestClient) -> None:
    response = client.get("/api/v1/health")

    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "ok"
    assert payload["database"] == "ok"
    assert payload["foreign_keys_enabled"] is True
    assert payload["journal_mode"].lower() == "wal"


def test_schema_version_is_recorded_and_guarded(tmp_path: Path) -> None:
    db_path = tmp_path / "versioned.db"
    settings_v1 = Settings(
        app_env="test",
        database_url=f"sqlite:///{db_path.as_posix()}",
        schema_version=1,
    )
    app_v1 = create_app(settings_v1)

    with TestClient(app_v1) as client_v1:
        assert client_v1.get("/api/v1/health").status_code == 200
        with app_v1.state.engine.connect() as conn:
            version = conn.execute(text("PRAGMA user_version")).scalar_one()
            assert version == 1

    settings_v2 = Settings(
        app_env="test",
        database_url=f"sqlite:///{db_path.as_posix()}",
        schema_version=2,
    )
    app_v2 = create_app(settings_v2)

    with pytest.raises(SchemaVersionError, match="does not match expected version"):
        with TestClient(app_v2):
            pass


def test_utc_datetime_type_decorator_roundtrip_and_naive_guard() -> None:
    utc_type = UTCDateTime()
    ist = timezone(timedelta(hours=5, minutes=30))
    aware_ist = datetime(2026, 12, 8, 15, 30, 0, 123456, tzinfo=ist)

    serialized = utc_type.process_bind_param(aware_ist, dialect=None)
    assert serialized == "2026-12-08 10:00:00.123456"

    restored = utc_type.process_result_value(serialized, dialect=None)
    assert restored == datetime(2026, 12, 8, 10, 0, 0, 123456, tzinfo=timezone.utc)
    assert restored.tzinfo == timezone.utc

    with pytest.raises(ValueError, match="timezone-aware"):
        utc_type.process_bind_param(datetime(2026, 12, 8, 10, 0, 0), dialect=None)


def test_domain_exception_handlers_return_structured_json(app: FastAPI) -> None:
    @app.get("/api/v1/_test/not-found")
    def raise_not_found() -> None:
        raise NotFoundError("Project not found.")

    @app.get("/api/v1/_test/conflict")
    def raise_conflict() -> None:
        raise ConflictError("Project is already archived.")

    @app.get("/api/v1/_test/validation")
    def raise_validation() -> None:
        raise ValidationError("Invalid filter value.")

    with TestClient(app) as client:
        r404 = client.get("/api/v1/_test/not-found")
        assert r404.status_code == 404
        assert r404.json() == {"detail": "Project not found.", "code": "not_found"}

        r409 = client.get("/api/v1/_test/conflict")
        assert r409.status_code == 409
        assert r409.json() == {"detail": "Project is already archived.", "code": "conflict"}

        r422 = client.get("/api/v1/_test/validation")
        assert r422.status_code == 422
        assert r422.json() == {"detail": "Invalid filter value.", "code": "validation_error"}
