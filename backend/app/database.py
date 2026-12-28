from sqlalchemy import create_engine, event
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config import DATABASE_URL


class Base(DeclarativeBase):
    pass


is_sqlite = DATABASE_URL.startswith("sqlite")
engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False} if is_sqlite else {},
)
SessionLocal = sessionmaker(bind=engine)


def _lower(value):
    return None if value is None else value.lower()


if is_sqlite:

    @event.listens_for(engine, "connect")
    def configure_sqlite(connection, _record):
        # SQLite's own lower() only handles ASCII letters.
        connection.create_function("lower", 1, _lower, deterministic=True)
        connection.execute("PRAGMA foreign_keys=ON")


def get_db():
    with SessionLocal() as db:
        yield db
