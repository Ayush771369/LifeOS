"""Tests for daily tasks: CRUD, filters, timezone boundaries, and project FK integrity."""

from datetime import datetime, timezone

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError


def test_create_get_and_delete_task(client: TestClient) -> None:
    response = client.post(
        "/api/v1/tasks",
        json={
            "title": "  Write Milestone 3 tests  ",
            "description": "   ",
            "priority": "high",
            "due_date": "2026-12-08",
        },
    )

    assert response.status_code == 201
    created = response.json()
    assert created["title"] == "Write Milestone 3 tests"
    assert created["description"] is None
    assert created["status"] == "todo"
    assert created["priority"] == "high"
    assert created["due_date"] == "2026-12-08"
    assert created["completed_at"] is None
    assert created["project_id"] is None

    fetched = client.get(f"/api/v1/tasks/{created['id']}")
    assert fetched.status_code == 200
    assert fetched.json()["title"] == "Write Milestone 3 tests"

    deleted = client.delete(f"/api/v1/tasks/{created['id']}")
    assert deleted.status_code == 204
    assert client.get(f"/api/v1/tasks/{created['id']}").status_code == 404


def test_task_status_transitions_maintain_completed_at_invariant(client: TestClient) -> None:
    created = client.post("/api/v1/tasks", json={"title": "Ship feature"}).json()
    task_id = created["id"]

    in_progress = client.patch(f"/api/v1/tasks/{task_id}", json={"status": "in_progress"})
    assert in_progress.status_code == 200
    assert in_progress.json()["completed_at"] is None

    done = client.patch(f"/api/v1/tasks/{task_id}", json={"status": "done"})
    assert done.status_code == 200
    completed_at = done.json()["completed_at"]
    assert completed_at is not None

    # Updating title while staying done preserves existing completed_at
    edited_while_done = client.patch(
        f"/api/v1/tasks/{task_id}",
        json={"title": "Ship feature v1"},
    )
    assert edited_while_done.status_code == 200
    assert edited_while_done.json()["completed_at"] == completed_at

    # Reopening clears completed_at
    reopened = client.patch(f"/api/v1/tasks/{task_id}", json={"status": "todo"})
    assert reopened.status_code == 200
    assert reopened.json()["completed_at"] is None

    # Creating directly as done sets completed_at immediately
    created_done = client.post(
        "/api/v1/tasks",
        json={"title": "Already finished", "status": "done"},
    )
    assert created_done.status_code == 201
    assert created_done.json()["completed_at"] is not None


def test_filter_tasks_by_status_priority_and_project(client: TestClient) -> None:
    project_id = client.post("/api/v1/projects", json={"name": "LifeOS"}).json()["id"]

    client.post(
        "/api/v1/tasks",
        json={"title": "T1", "status": "todo", "priority": "low", "project_id": project_id},
    )
    client.post(
        "/api/v1/tasks",
        json={"title": "T2", "status": "in_progress", "priority": "high", "project_id": project_id},
    )
    client.post(
        "/api/v1/tasks",
        json={"title": "T3", "status": "in_progress", "priority": "high"},
    )
    client.post(
        "/api/v1/tasks",
        json={"title": "T4", "status": "done", "priority": "high"},
    )

    by_status = client.get("/api/v1/tasks", params={"status": "in_progress"}).json()
    assert {t["title"] for t in by_status} == {"T2", "T3"}

    by_status_priority = client.get(
        "/api/v1/tasks",
        params={"status": "in_progress", "priority": "high"},
    ).json()
    assert {t["title"] for t in by_status_priority} == {"T2", "T3"}

    by_project = client.get("/api/v1/tasks", params={"project_id": project_id}).json()
    assert [t["title"] for t in by_project] == ["T2", "T1"]

    unassigned = client.get("/api/v1/tasks", params={"unassigned": True}).json()
    assert [t["title"] for t in unassigned] == ["T3", "T4"]

    conflict_filter = client.get(
        "/api/v1/tasks",
        params={"project_id": project_id, "unassigned": True},
    )
    assert conflict_filter.status_code == 422


def test_due_today_and_overdue_respect_local_date_and_timezone(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    client.post(
        "/api/v1/tasks",
        json={"title": "Dec 8 open", "status": "todo", "due_date": "2026-12-08"},
    )
    client.post(
        "/api/v1/tasks",
        json={"title": "Dec 8 done", "status": "done", "due_date": "2026-12-08"},
    )
    client.post(
        "/api/v1/tasks",
        json={"title": "Dec 9 open", "status": "in_progress", "due_date": "2026-12-09"},
    )

    # Mock current UTC instant to 2026-12-08 20:00:00Z:
    # In UTC it is 2026-12-08; in Asia/Kolkata (+05:30) it is already 2026-12-09 01:30.
    class FrozenDateTime(datetime):
        @classmethod
        def now(cls, tz=None):  # type: ignore[override]
            base = datetime(2026, 12, 8, 20, 0, 0, tzinfo=timezone.utc)
            return base.astimezone(tz) if tz is not None else base.replace(tzinfo=None)

    monkeypatch.setattr("app.core.time.datetime", FrozenDateTime)

    utc_today = client.get("/api/v1/tasks", params={"due": "today", "tz": "UTC"}).json()
    assert {t["title"] for t in utc_today} == {"Dec 8 open", "Dec 8 done"}

    ist_today = client.get("/api/v1/tasks", params={"due": "today", "tz": "Asia/Kolkata"}).json()
    assert [t["title"] for t in ist_today] == ["Dec 9 open"]

    # Dec 8 open is overdue in Asia/Kolkata on Dec 9, while Dec 8 done is excluded from overdue
    ist_overdue = client.get(
        "/api/v1/tasks",
        params={"due": "overdue", "tz": "Asia/Kolkata"},
    ).json()
    assert [t["title"] for t in ist_overdue] == ["Dec 8 open"]

    # Explicit local_date overrides clock
    explicit_today = client.get(
        "/api/v1/tasks",
        params={"due": "today", "local_date": "2026-12-08", "tz": "Asia/Kolkata"},
    ).json()
    assert {t["title"] for t in explicit_today} == {"Dec 8 open", "Dec 8 done"}

    bad_tz = client.get("/api/v1/tasks", params={"due": "today", "tz": "Invalid/Zone"})
    assert bad_tz.status_code == 422


def test_task_project_linking_archive_guard_and_on_delete_set_null(client: TestClient) -> None:
    missing_project = client.post(
        "/api/v1/tasks",
        json={"title": "Orphan", "project_id": 999},
    )
    assert missing_project.status_code == 404

    project_id = client.post("/api/v1/projects", json={"name": "Parent"}).json()["id"]
    task_id = client.post(
        "/api/v1/tasks",
        json={"title": "Child task", "project_id": project_id},
    ).json()["id"]

    # Archive parent project: linking a NEW task fails, updating existing task still works
    assert client.post(f"/api/v1/projects/{project_id}/archive").status_code == 200

    new_linked = client.post(
        "/api/v1/tasks",
        json={"title": "Blocked child", "project_id": project_id},
    )
    assert new_linked.status_code == 409

    existing_updated = client.patch(
        f"/api/v1/tasks/{task_id}",
        json={"status": "in_progress"},
    )
    assert existing_updated.status_code == 200
    assert existing_updated.json()["project_id"] == project_id

    # Clearing project_id via PATCH works, then re-linking to active project and deleting parent sets NULL
    unlinked = client.patch(f"/api/v1/tasks/{task_id}", json={"project_id": None})
    assert unlinked.status_code == 200
    assert unlinked.json()["project_id"] is None

    assert client.post(f"/api/v1/projects/{project_id}/unarchive").status_code == 200
    assert client.patch(f"/api/v1/tasks/{task_id}", json={"project_id": project_id}).status_code == 200

    assert client.delete(f"/api/v1/projects/{project_id}").status_code == 204
    after_project_delete = client.get(f"/api/v1/tasks/{task_id}")
    assert after_project_delete.status_code == 200
    assert after_project_delete.json()["project_id"] is None


def test_sqlite_check_constraints_enforce_task_integrity(app: FastAPI) -> None:
    with TestClient(app):
        engine = app.state.engine

        # status='done' without completed_at violates CHECK constraint
        with pytest.raises(IntegrityError):
            with engine.begin() as conn:
                conn.execute(
                    text(
                        "INSERT INTO tasks (title, status, priority, completed_at, created_at, updated_at) "
                        "VALUES ('Bad done', 'done', 'medium', NULL, "
                        "'2026-12-08 00:00:00.000000', '2026-12-08 00:00:00.000000')"
                    )
                )

        # status='todo' with completed_at set violates CHECK constraint
        with pytest.raises(IntegrityError):
            with engine.begin() as conn:
                conn.execute(
                    text(
                        "INSERT INTO tasks (title, status, priority, completed_at, created_at, updated_at) "
                        "VALUES ('Bad todo', 'todo', 'medium', '2026-12-08 01:00:00.000000', "
                        "'2026-12-08 00:00:00.000000', '2026-12-08 00:00:00.000000')"
                    )
                )
