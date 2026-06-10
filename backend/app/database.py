"""Database setup.

SQLAlchemy 2.0 style. SQLite by default (zero-setup local dev), PostgreSQL by
changing DATABASE_URL — nothing else in the codebase needs to know which.

For full-text search on SQLite we maintain an FTS5 virtual table (sheets_fts)
kept in sync with the sheets table via triggers. On Postgres the search
service falls back to ILIKE (upgrade path: tsvector).
"""
from sqlalchemy import create_engine, event, text
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config import get_settings


class Base(DeclarativeBase):
    pass


def _make_engine():
    settings = get_settings()
    kwargs = {}
    if settings.database_url.startswith("sqlite"):
        # SQLite default: one connection per thread. FastAPI may hand a session
        # to a different thread, so relax that check (safe with sessionmaker).
        kwargs["connect_args"] = {"check_same_thread": False}
    return create_engine(settings.database_url, **kwargs)


engine = _make_engine()
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)

# Each entry is a complete statement — triggers contain ';' inside BEGIN/END,
# so we must NOT split a blob on semicolons.
_FTS_STATEMENTS = [
    """CREATE VIRTUAL TABLE IF NOT EXISTS sheets_fts USING fts5(
        text_content, content='sheets', content_rowid='id')""",
    """CREATE TRIGGER IF NOT EXISTS sheets_ai AFTER INSERT ON sheets BEGIN
        INSERT INTO sheets_fts(rowid, text_content) VALUES (new.id, new.text_content);
    END""",
    """CREATE TRIGGER IF NOT EXISTS sheets_ad AFTER DELETE ON sheets BEGIN
        INSERT INTO sheets_fts(sheets_fts, rowid, text_content)
        VALUES ('delete', old.id, old.text_content);
    END""",
    """CREATE TRIGGER IF NOT EXISTS sheets_au AFTER UPDATE ON sheets BEGIN
        INSERT INTO sheets_fts(sheets_fts, rowid, text_content)
        VALUES ('delete', old.id, old.text_content);
        INSERT INTO sheets_fts(rowid, text_content) VALUES (new.id, new.text_content);
    END""",
]


def init_db() -> None:
    """Create all tables (and the FTS index on SQLite)."""
    # Import models so they register on Base.metadata before create_all.
    from app import models  # noqa: F401

    Base.metadata.create_all(bind=engine)
    if engine.dialect.name == "sqlite":
        with engine.begin() as conn:
            for stmt in _FTS_STATEMENTS:
                conn.execute(text(stmt))


def get_db():
    """FastAPI dependency — one session per request, always closed."""
    db: Session = SessionLocal()
    try:
        yield db
    finally:
        db.close()
