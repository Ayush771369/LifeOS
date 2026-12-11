"""Tests for the projects module: CRUD, validation, archiving, and DB constraints."""

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError


def test_create_and_get_project(client: TestClient) -> None:
    response = client.post(
        "/api/v1/projects",
        json={
            "name": "  Build LifeOS  ",
            "description": "   ",
            "deadline": "2026-12-31",
        },
    )

    assert response.status_code == 201
    created = response.json()
    assert created["id"] == 1
    assert created["name"] == "Build LifeOS"
    assert created["description"] is None
    assert created["status"] == "active"
    assert created["deadline"] == "2026-12-31"
    assert created["archived_at"] is None
    assert created["created_at"] is not None
    assert created["updated_at"] is not None

    fetched = client.get(f"/api/v1/projects/{created['id']}")
    assert fetched.status_code == 200
    assert fetched.json()["name"] == "Build LifeOS"


def test_create_project_validation_rejects_invalid_inputs(client: TestClient) -> None:
    empty_name = client.post("/api/v1/projects", json={"name": "   "})
    assert empty_name.status_code == 422

    bad_status = client.post(
        "/api/v1/projects",
        json={"name": "Valid", "status": "archived"},
    )
    assert bad_status.status_code == 422

    extra_field = client.post(
        "/api/v1/projects",
        json={"name": "Valid", "unknown": 123},
    )
    assert extra_field.status_code == 422


def test_list_projects_filters_by_status_and_orders_by_deadline(client: TestClient) -> None:
    client.post("/api/v1/projects", json={"name": "No deadline", "status": "active"})
    client.post(
        "/api/v1/projects",
        json={"name": "Later", "status": "active", "deadline": "2026-12-30"},
    )
    client.post(
        "/api/v1/projects",
        json={"name": "Sooner", "status": "active", "deadline": "2026-12-15"},
    )
    client.post("/api/v1/projects", json={"name": "Planned one", "status": "planned"})

    all_projects = client.get("/api/v1/projects")
    assert all_projects.status_code == 200
    assert [p["name"] for p in all_projects.json()] == [
        "Sooner",
        "Later",
        "Planned one",
        "No deadline",
    ]

    active_only = client.get("/api/v1/projects", params={"status": "active"})
    assert active_only.status_code == 200
    assert [p["name"] for p in active_only.json()] == ["Sooner", "Later", "No deadline"]


def test_update_project_partial_and_clear_nullable_fields(client: TestClient) -> None:
    created = client.post(
        "/api/v1/projects",
        json={
            "name": "Initial",
            "description": "Details",
            "status": "planned",
            "deadline": "2026-12-20",
        },
    ).json()

    updated = client.patch(
        f"/api/v1/projects/{created['id']}",
        json={"status": "paused", "description": None, "deadline": None},
    )
    assert updated.status_code == 200
    body = updated.json()
    assert body["name"] == "Initial"
    assert body["status"] == "paused"
    assert body["description"] is None
    assert body["deadline"] is None

    null_name = client.patch(f"/api/v1/projects/{created['id']}", json={"name": None})
    assert null_name.status_code == 422

    null_status = client.patch(f"/api/v1/projects/{created['id']}", json={"status": None})
    assert null_status.status_code == 422


def test_archive_and_unarchive_preserve_status_and_visibility(client: TestClient) -> None:
    created = client.post(
        "/api/v1/projects",
        json={"name": "Completed Project", "status": "completed"},
    ).json()
    project_id = created["id"]

    # Archive preserves workflow status ('completed') and hides from default list
    archived = client.post(f"/api/v1/projects/{project_id}/archive")
    assert archived.status_code == 200
    assert archived.json()["status"] == "completed"
    assert archived.json()["archived_at"] is not None

    default_list = client.get("/api/v1/projects")
    assert default_list.status_code == 200
    assert default_list.json() == []

    with_archived = client.get("/api/v1/projects", params={"include_archived": True})
    assert with_archived.status_code == 200
    assert [p["id"] for p in with_archived.json()] == [project_id]

    # Archiving twice conflicts
    duplicate_archive = client.post(f"/api/v1/projects/{project_id}/archive")
    assert duplicate_archive.status_code == 409
    assert duplicate_archive.json()["code"] == "conflict"

    # Unarchive restores visibility and preserves status
    unarchived = client.post(f"/api/v1/projects/{project_id}/unarchive")
    assert unarchived.status_code == 200
    assert unarchived.json()["status"] == "completed"
    assert unarchived.json()["archived_at"] is None

    # Unarchiving non-archived project conflicts
    duplicate_unarchive = client.post(f"/api/v1/projects/{project_id}/unarchive")
    assert duplicate_unarchive.status_code == 409


def test_delete_project_and_missing_returns_404(client: TestClient) -> None:
    created = client.post("/api/v1/projects", json={"name": "Disposable"}).json()
    project_id = created["id"]

    deleted = client.delete(f"/api/v1/projects/{project_id}")
    assert deleted.status_code == 204

    missing = client.get(f"/api/v1/projects/{project_id}")
    assert missing.status_code == 404
    assert missing.json()["code"] == "not_found"


def test_sqlite_check_constraints_enforce_project_integrity(app: FastAPI) -> None:
    with TestClient(app):
        engine = app.state.engine

        with pytest.raises(IntegrityError):
            with engine.begin() as conn:
                conn.execute(
                    text(
                        "INSERT INTO projects (name, status, created_at, updated_at) "
                        "VALUES ('   ', 'active', '2026-12-08 00:00:00.000000', '2026-12-08 00:00:00.000000')"
                    )
                )

        with pytest.raises(IntegrityError):
            with engine.begin() as conn:
                conn.execute(
                    text(
                        "INSERT INTO projects (name, status, created_at, updated_at) "
                        "VALUES ('Valid', 'archived', '2026-12-08 00:00:00.000000', '2026-12-08 00:00:00.000000')"
                    )
                )
