"""Tests for learning tracker: CRUD, summaries, filtering, and project FK integrity."""

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError


def test_create_get_update_and_delete_learning_session(client: TestClient) -> None:
    created = client.post(
        "/api/v1/learning-sessions",
        json={
            "topic": "  SQLAlchemy 2.0  ",
            "duration_minutes": 45,
            "notes": "   ",
            "session_date": "2026-12-08",
        },
    )

    assert created.status_code == 201
    body = created.json()
    assert body["topic"] == "SQLAlchemy 2.0"
    assert body["duration_minutes"] == 45
    assert body["notes"] is None
    assert body["session_date"] == "2026-12-08"

    fetched = client.get(f"/api/v1/learning-sessions/{body['id']}")
    assert fetched.status_code == 200
    assert fetched.json()["topic"] == "SQLAlchemy 2.0"

    updated = client.patch(
        f"/api/v1/learning-sessions/{body['id']}",
        json={"duration_minutes": 60, "notes": "Reviewed TypeDecorator"},
    )
    assert updated.status_code == 200
    assert updated.json()["duration_minutes"] == 60
    assert updated.json()["notes"] == "Reviewed TypeDecorator"

    deleted = client.delete(f"/api/v1/learning-sessions/{body['id']}")
    assert deleted.status_code == 204
    assert client.get(f"/api/v1/learning-sessions/{body['id']}").status_code == 404


def test_learning_validation_and_summary_totals(client: TestClient) -> None:
    assert (
        client.post(
            "/api/v1/learning-sessions",
            json={"topic": "Python", "duration_minutes": 0},
        ).status_code
        == 422
    )
    assert (
        client.post(
            "/api/v1/learning-sessions",
            json={"topic": "Python", "duration_minutes": 1500},
        ).status_code
        == 422
    )
    assert (
        client.post(
            "/api/v1/learning-sessions",
            json={"topic": "   ", "duration_minutes": 30},
        ).status_code
        == 422
    )

    client.post(
        "/api/v1/learning-sessions",
        json={"topic": "Python", "duration_minutes": 90, "session_date": "2026-12-07"},
    )
    client.post(
        "/api/v1/learning-sessions",
        json={"topic": "python", "duration_minutes": 45, "session_date": "2026-12-08"},
    )
    client.post(
        "/api/v1/learning-sessions",
        json={"topic": "React", "duration_minutes": 30, "session_date": "2026-12-08"},
    )

    # Case-insensitive topic matching via COLLATE NOCASE
    python_sessions = client.get("/api/v1/learning-sessions", params={"topic": "PYTHON"})
    assert python_sessions.status_code == 200
    assert len(python_sessions.json()) == 2

    overall = client.get("/api/v1/learning-sessions/summary").json()
    assert overall == {"total_sessions": 3, "total_minutes": 165, "total_hours": 2.75}

    dec8 = client.get(
        "/api/v1/learning-sessions/summary",
        params={"from_date": "2026-12-08", "to_date": "2026-12-08"},
    ).json()
    assert dec8 == {"total_sessions": 2, "total_minutes": 75, "total_hours": 1.25}


def test_learning_project_linking_archive_guard_and_on_delete_set_null(client: TestClient) -> None:
    project_id = client.post("/api/v1/projects", json={"name": "FastAPI Study"}).json()["id"]
    session_id = client.post(
        "/api/v1/learning-sessions",
        json={"topic": "Routing", "duration_minutes": 30, "project_id": project_id},
    ).json()["id"]

    assert client.post(f"/api/v1/projects/{project_id}/archive").status_code == 200
    blocked = client.post(
        "/api/v1/learning-sessions",
        json={"topic": "Blocked", "duration_minutes": 20, "project_id": project_id},
    )
    assert blocked.status_code == 409

    assert client.delete(f"/api/v1/projects/{project_id}").status_code == 204
    after_delete = client.get(f"/api/v1/learning-sessions/{session_id}")
    assert after_delete.status_code == 200
    assert after_delete.json()["project_id"] is None


def test_sqlite_check_constraints_enforce_learning_integrity(app: FastAPI) -> None:
    with TestClient(app):
        engine = app.state.engine

        with pytest.raises(IntegrityError):
            with engine.begin() as conn:
                conn.execute(
                    text(
                        "INSERT INTO learning_sessions "
                        "(topic, duration_minutes, session_date, created_at, updated_at) "
                        "VALUES ('Python', 0, '2026-12-08', "
                        "'2026-12-08 00:00:00.000000', '2026-12-08 00:00:00.000000')"
                    )
                )
