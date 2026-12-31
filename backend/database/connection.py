import os
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base
from backend.config.config import get_settings

settings = get_settings()

connect_args = {}
if settings.DATABASE_URL.startswith("sqlite"):
    connect_args = {"check_same_thread": False}
    # Ensure parent directory exists for file-backed SQLite databases (e.g., /data/cropsense_prod.db)
    raw_path = settings.DATABASE_URL.replace("sqlite:///", "", 1)
    if raw_path and raw_path != ":memory:" and not raw_path.startswith("file:"):
        parent_dir = os.path.dirname(os.path.abspath(raw_path))
        if parent_dir:
            os.makedirs(parent_dir, exist_ok=True)

engine = create_engine(
    settings.DATABASE_URL,
    connect_args=connect_args
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()


def get_db():
    db = SessionLocal()
    try:
        yield db
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()
