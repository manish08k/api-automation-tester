"""
SQLAlchemy engine / session setup.

NOTE: for this demo project tables are created with `Base.metadata.create_all`
on application startup rather than via Alembic migrations, to keep the
project scoped and easy for one person to run end to end. See README
"Project limitations" for the production alternative.
"""
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

from app.config import get_settings

settings = get_settings()

engine = create_engine(settings.database_url, pool_pre_ping=True)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()


def get_db():
    """FastAPI dependency that yields a DB session and always closes it."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
