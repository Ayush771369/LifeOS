"""FastAPI application factory and API router registration."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.config import Settings, is_in_memory_sqlite
from app.core.database import (
    create_db_engine,
    create_session_factory,
    get_db,
    initialize_database,
)
from app.core.exceptions import register_exception_handlers
from app.modules.dashboard.router import router as dashboard_router
from app.modules.learning.router import router as learning_router
from app.modules.projects.router import router as projects_router
from app.modules.tasks.router import router as tasks_router


def register_models() -> None:
    """Import all domain model modules so `Base.metadata` discovers every table."""
    import app.modules.learning.models  # noqa: F401
    import app.modules.projects.models  # noqa: F401
    import app.modules.tasks.models  # noqa: F401


def create_app(settings: Settings | None = None) -> FastAPI:
    """Create and configure the LifeOS FastAPI application."""
    resolved_settings = settings or Settings()

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        db_url = resolved_settings.resolved_database_url
        engine = create_db_engine(db_url)
        initialize_database(
            engine=engine,
            expected_schema_version=resolved_settings.schema_version,
            register_models=register_models,
            is_memory=is_in_memory_sqlite(db_url),
        )
        app.state.settings = resolved_settings
        app.state.engine = engine
        app.state.session_factory = create_session_factory(engine)
        try:
            yield
        finally:
            engine.dispose()

    app = FastAPI(title=resolved_settings.app_name, lifespan=lifespan)

    app.add_middleware(
        CORSMiddleware,
        allow_origins=resolved_settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    register_exception_handlers(app)

    @app.get(f"{resolved_settings.api_prefix}/health", tags=["health"])
    def health_check(db: Session = Depends(get_db)) -> dict[str, object]:
        db_ok = db.execute(text("SELECT 1")).scalar_one() == 1
        fk_enabled = db.execute(text("PRAGMA foreign_keys")).scalar_one() == 1
        journal_mode = str(db.execute(text("PRAGMA journal_mode")).scalar_one())
        return {
            "status": "ok" if (db_ok and fk_enabled) else "degraded",
            "database": "ok" if db_ok else "error",
            "foreign_keys_enabled": fk_enabled,
            "journal_mode": journal_mode,
        }

    app.include_router(projects_router, prefix=resolved_settings.api_prefix)
    app.include_router(tasks_router, prefix=resolved_settings.api_prefix)
    app.include_router(learning_router, prefix=resolved_settings.api_prefix)
    app.include_router(dashboard_router, prefix=resolved_settings.api_prefix)

    return app
