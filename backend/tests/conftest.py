"""Shared pytest fixtures with isolated per-test SQLite databases."""

from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.main import create_app


@pytest.fixture()
def test_settings(tmp_path: Path) -> Settings:
    """Provide isolated file-backed SQLite settings for each test."""
    db_path = tmp_path / "test_lifeos.db"
    return Settings(
        app_env="test",
        database_url=f"sqlite:///{db_path.as_posix()}",
        cors_origins=["http://localhost:5173"],
    )


@pytest.fixture()
def app(test_settings: Settings) -> FastAPI:
    """Create a FastAPI app instance configured for testing."""
    return create_app(settings=test_settings)


@pytest.fixture()
def client(app: FastAPI) -> Iterator[TestClient]:
    """Yield a TestClient that enters the FastAPI lifespan context."""
    with TestClient(app) as test_client:
        yield test_client
