"""The connection to the database."""

from sqlmodel import Session, create_engine

from app.config import settings

# FastAPI runs our endpoints in several threads. SQLite needs this option to allow that.
connect_args = {"check_same_thread": False} if settings.database_url.startswith("sqlite") else {}

engine = create_engine(settings.database_url, connect_args=connect_args)


def get_session():
    """Open one database session per request, and always close it afterwards."""
    with Session(engine) as session:
        yield session
