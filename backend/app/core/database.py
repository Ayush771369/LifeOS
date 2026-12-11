"""SQLAlchemy engine, SQLite pragmas, UTCDateTime type, and session lifecycle."""

from collections.abc import Callable, Iterator
from datetime import datetime, timezone
from pathlib import Path

from fastapi import Request
from sqlalchemy import Engine, String, create_engine, event, inspect, text
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker
from sqlalchemy.pool import StaticPool
from sqlalchemy.types import TypeDecorator

from app.core.config import is_in_memory_sqlite
from app.core.exceptions import SchemaVersionError

UTC_FORMAT = "%Y-%m-%d %H:%M:%S.%f"
UTC_FALLBACK_FORMAT = "%Y-%m-%d %H:%M:%S"


class Base(DeclarativeBase):
    """Declarative base for all SQLAlchemy ORM models."""


class UTCDateTime(TypeDecorator[datetime]):
    """Store UTC datetimes in a single canonical string format for SQLite ordering."""

    impl = String(26)
    cache_ok = True

    def process_bind_param(self, value: datetime | None, dialect: object) -> str | None:
        if value is None:
            return None
        if value.tzinfo is None:
            raise ValueError("UTCDateTime requires a timezone-aware datetime.")
        return value.astimezone(timezone.utc).strftime(UTC_FORMAT)

    def process_result_value(self, value: str | datetime | None, dialect: object) -> datetime | None:
        if value is None:
            return None
        if isinstance(value, datetime):
            if value.tzinfo is None:
                return value.replace(tzinfo=timezone.utc)
            return value.astimezone(timezone.utc)
        try:
            parsed = datetime.strptime(value, UTC_FORMAT)
        except ValueError:
            parsed = datetime.strptime(value, UTC_FALLBACK_FORMAT)
        return parsed.replace(tzinfo=timezone.utc)


def _ensure_sqlite_parent_dir(database_url: str) -> None:
    prefix = "sqlite:///"
    if is_in_memory_sqlite(database_url) or not database_url.startswith(prefix):
        return
    db_path = Path(database_url[len(prefix) :])
    db_path.parent.mkdir(parents=True, exist_ok=True)


def create_db_engine(database_url: str) -> Engine:
    """Create a SQLite SQLAlchemy engine with per-connection safety pragmas."""
    in_memory = is_in_memory_sqlite(database_url)
    _ensure_sqlite_parent_dir(database_url)

    if in_memory:
        engine = create_engine(
            database_url,
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )
    else:
        engine = create_engine(
            database_url,
            connect_args={"check_same_thread": False, "timeout": 15},
        )

    @event.listens_for(engine, "connect")
    def _set_sqlite_pragmas(dbapi_connection: object, _connection_record: object) -> None:
        cursor = dbapi_connection.cursor()  # type: ignore[attr-defined]
        try:
            cursor.execute("PRAGMA foreign_keys = ON")
            cursor.execute("PRAGMA busy_timeout = 5000")
            cursor.execute("PRAGMA synchronous = NORMAL")
        finally:
            cursor.close()

    return engine


def create_session_factory(engine: Engine) -> sessionmaker[Session]:
    """Build a configured SQLAlchemy sessionmaker."""
    return sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


def initialize_database(
    engine: Engine,
    expected_schema_version: int,
    register_models: Callable[[], None],
    is_memory: bool = False,
) -> None:
    """Configure WAL mode, check `PRAGMA user_version`, and run `create_all`."""
    register_models()

    if not is_memory:
        with engine.connect() as conn:
            conn.execute(text("PRAGMA journal_mode = WAL"))

    with engine.begin() as conn:
        current_version = int(conn.execute(text("PRAGMA user_version")).scalar_one())
        existing_tables = inspect(conn).get_table_names()

        if current_version == 0:
            if existing_tables:
                raise SchemaVersionError(
                    "Existing SQLite database has tables without a schema version. "
                    "Back up or recreate the database file instead of modifying it automatically."
                )
            Base.metadata.create_all(bind=conn)
            conn.execute(text(f"PRAGMA user_version = {int(expected_schema_version)}"))
        elif current_version == expected_schema_version:
            Base.metadata.create_all(bind=conn)
        else:
            raise SchemaVersionError(
                f"Database schema version {current_version} does not match expected version "
                f"{expected_schema_version}. Because create_all does not migrate existing tables, "
                "please back up and recreate the local database file."
            )


def get_db(request: Request) -> Iterator[Session]:
    """Yield a request-scoped database session with commit/rollback boundaries."""
    session_factory: sessionmaker[Session] = request.app.state.session_factory
    db = session_factory()
    try:
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()
