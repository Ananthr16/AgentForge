"""Database configuration and session management."""

from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

from .config import config

# SQLite at backend/data/agentforge.db (dirs created in lifespan)
DATABASE_PATH = config.DATA_DIR / "agentforge.db"
DATABASE_URL = f"sqlite:///{DATABASE_PATH}"

engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False},
    echo=False,
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

# Import models to register with Base
from .models import repository, run  # noqa: E402, F401


def init_db():
    """Create all tables. Call during application startup."""
    Base.metadata.create_all(bind=engine)


def get_db():
    """Dependency for FastAPI to yield database sessions."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
