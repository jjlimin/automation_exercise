from sqlalchemy import NullPool, create_engine, event, make_url
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config import DATABASE_URL


class Base(DeclarativeBase):
    pass


url = make_url(DATABASE_URL)
is_sqlite = url.get_backend_name() == "sqlite"
options = {}
if is_sqlite:
    options["connect_args"] = {"check_same_thread": False}
    if url.database and url.database != ":memory:":
        # Opening a SQLite file is cheap. A limited pool would let many parallel
        # requests block every worker thread while waiting for a connection.
        options["poolclass"] = NullPool

engine = create_engine(url, **options)
# Keep saved values readable after commit, even if the row is deleted meanwhile.
SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)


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
