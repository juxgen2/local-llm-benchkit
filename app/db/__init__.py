"""Database access: engine factory and declarative base."""

from sqlalchemy import Engine, event
from sqlalchemy.orm import DeclarativeBase, sessionmaker


class Base(DeclarativeBase):
    """Declarative base. Business tables are added by later lots."""


def create_engine_for(database_url: str) -> Engine:
    """Create a SQLite engine with WAL, foreign keys and a busy timeout.

    In-memory databases skip WAL (not supported for ``:memory:``).
    """
    from sqlalchemy import create_engine

    is_memory = database_url.startswith("sqlite:///:memory:")
    engine = create_engine(database_url, future=True)

    @event.listens_for(engine, "connect")
    def _set_sqlite_pragmas(dbapi_connection, _connection_record) -> None:
        cursor = dbapi_connection.cursor()
        if not is_memory:
            cursor.execute("PRAGMA journal_mode=WAL")
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.execute("PRAGMA busy_timeout=5000")
        cursor.close()

    return engine


def get_sessionmaker(engine: Engine) -> sessionmaker:
    return sessionmaker(bind=engine, expire_on_commit=False)
