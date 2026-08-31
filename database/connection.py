"""DB connection used by the TEST framework to independently verify
what the API claims to have done -- a separate SQLAlchemy engine from
the application's own, on purpose (tests should not trust the app's
internal state, they should verify the actual persisted data)."""
from contextlib import contextmanager

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from config.settings import get_config

_config = get_config()
_engine = create_engine(_config.database_url, pool_pre_ping=True)
_SessionLocal = sessionmaker(bind=_engine)


@contextmanager
def db_session():
    session = _SessionLocal()
    try:
        yield session
    finally:
        session.close()
