"""Tests for the dashboard read-aggregator and UTC/local timezone boundaries."""

from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import text


def test_dashboard_aggregates_tasks_projects_and_learning(client: TestClient) -> None:
    # Projects: 1 active, 1 paused, 1 active-but-archived
    p_active = client.post(
        "/api/v1/projects",
        json={"name": "Active Project", "status": "active"},
    ).json()["id"]
    client.post("/api/v1/projects", json={"name": "Paused Project", "status": "paused"})
    p_archived = client.post(
        "/api/v1/projects",
        json={"name": "Archived Active", "status": "active"},
    ).json()["id"]
    client.post(f"/api/v1/projects/{p_archived}/archive")

    # Tasks: 1 overdue open, 1 today open, 1 today done, 1 future open
    client.post(
        "/api/v1/tasks",
        json={"title": "Overdue", "status": "todo", "due_date": "2026-12-07"},
    )
    client.post(
        "/api/v1/tasks",
        json={
            "title": "Today Open",
            "status": "in_progress",
            "priority": "high",
            "due_date": "2026-12-08",
            "project_id": p_active,
        },
    )
    client.post(
        "/api/v1/tasks",
        json={"title": "Today Done", "status": "done", "due_date": "2026-12-08"},
    )
    client.post(
        "/api/v1/tasks",
        json={"title": "Tomorrow", "status": "todo", "due_date": "2026-12-09"},
    )

    # Learning sessions: 1 today (45m), 1 earlier (75m) -> 120m = 2.0h total
    client.post(
        "/api/v1/learning-sessions",
        json={"topic": "SQLite", "duration_minutes": 45, "session_date": "2026-12-08"},
    )
    client.post(
        "/api/v1/learning-sessions",
        json={"topic": "React", "duration_minutes": 75, "session_date": "2026-12-06"},
    )

    resp = client.get(
        "/api/v1/dashboard",
        params={"local_date": "2026-12-08", "tz": "Asia/Kolkata"},
    )
    assert resp.status_code == 200
    data = resp.json()

    assert data["local_date"] == "2026-12-08"
    assert data["tz"] == "Asia/Kolkata"
    assert [t["title"] for t in data["todays_tasks"]] == ["Today Open"]
    assert [t["title"] for t in data["overdue_tasks"]] == ["Overdue"]
    assert [t["title"] for t in data["completed_today_tasks"]] == ["Today Done"]
    assert data["completed_today_count"] == 1
    assert data["total_completed_count"] == 1
    assert [p["name"] for p in data["active_projects"]] == ["Active Project"]
    assert data["active_projects_count"] == 1
    assert data["total_learning_minutes"] == 120
    assert data["total_learning_hours"] == 2.0
    assert data["today_learning_minutes"] == 45


def test_dashboard_completed_today_respects_iana_timezone_boundaries(app: FastAPI) -> None:
    with TestClient(app) as client:
        engine = app.state.engine

        # Insert 4 completed tasks spanning the UTC vs Asia/Kolkata (+05:30) day boundary:
        # - 2026-12-07 18:29:59 UTC -> Dec 7 in UTC, Dec 7 23:59:59 in IST
        # - 2026-12-07 18:30:00 UTC -> Dec 7 in UTC, Dec 8 00:00:00 in IST
        # - 2026-12-08 18:29:59 UTC -> Dec 8 in UTC, Dec 8 23:59:59 in IST
        # - 2026-12-08 18:30:00 UTC -> Dec 8 in UTC, Dec 9 00:00:00 in IST
        rows = [
            ("Dec7_Both", "2026-12-07 18:29:59.000000"),
            ("Dec7UTC_Dec8IST", "2026-12-07 18:30:00.000000"),
            ("Dec8_Both", "2026-12-08 18:29:59.000000"),
            ("Dec8UTC_Dec9IST", "2026-12-08 18:30:00.000000"),
        ]
        with engine.begin() as conn:
            for title, completed_at in rows:
                conn.execute(
                    text(
                        "INSERT INTO tasks (title, status, priority, completed_at, created_at, updated_at) "
                        "VALUES (:title, 'done', 'medium', :completed_at, :completed_at, :completed_at)"
                    ),
                    {"title": title, "completed_at": completed_at},
                )

        utc_dash = client.get(
            "/api/v1/dashboard",
            params={"local_date": "2026-12-08", "tz": "UTC"},
        ).json()
        assert [t["title"] for t in utc_dash["completed_today_tasks"]] == [
            "Dec8UTC_Dec9IST",
            "Dec8_Both",
        ]
        assert utc_dash["completed_today_count"] == 2
        assert utc_dash["total_completed_count"] == 4

        ist_dash = client.get(
            "/api/v1/dashboard",
            params={"local_date": "2026-12-08", "tz": "Asia/Kolkata"},
        ).json()
        assert [t["title"] for t in ist_dash["completed_today_tasks"]] == [
            "Dec8_Both",
            "Dec7UTC_Dec8IST",
        ]
        assert ist_dash["completed_today_count"] == 2
        assert ist_dash["total_completed_count"] == 4

        bad_tz = client.get("/api/v1/dashboard", params={"tz": "Not/A_Timezone"})
        assert bad_tz.status_code == 422
